"""Shared API building blocks, so each record type needs only its model and
a viewset naming its list columns.

The Next.js screens are generic (DEC-064): they ask a route for its fields
with an OPTIONS request (KnitMetadata below) and build the list and form
from the answer, the way Frappe built forms from a DocType. Beyond plain
fields a record type can have:

- child tables (`child_tables` on the model: {"persons": (Model, "lead")}),
  edited as rows inside the parent's form and saved with it;
- a lifecycle (core.lifecycle): a read-only status moved by the transition
  action, offering only `allowed_next`;
- record actions such as Convert (`record_actions` on the viewset);
- per-record write rights (`user_can_write` on the model), for records that
  are private to some people, such as leads.
"""

import json
from copy import copy
from functools import cache
from pathlib import Path

from django.core.exceptions import PermissionDenied as ModelPermissionDenied
from django.core.exceptions import ValidationError as ModelValidationError
from django.db import models, transaction
from django.http import HttpResponse
from rest_framework import exceptions, filters, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.metadata import SimpleMetadata
from rest_framework.pagination import PageNumberPagination
from rest_framework.relations import RelatedField
from rest_framework.response import Response

from accounts.models import SYSTEM_MANAGER

from . import lifecycle


def as_api_error(error):
    if isinstance(error, ModelPermissionDenied):
        return exceptions.PermissionDenied(str(error))
    return serializers.ValidationError(
        error.message_dict if hasattr(error, "error_dict") else {"non_field_errors": error.messages}
    )


class RolePermission(permissions.BasePermission):
    """Anyone signed in may read; only the view's write_roles may change, and
    only records the model lets them change (user_can_write).

    A superuser may always write.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.has_role(*getattr(view, "write_roles", (SYSTEM_MANAGER,)))

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user_can_write(request.user) if hasattr(obj, "user_can_write") else True


class RecordSerializer(serializers.ModelSerializer):
    """Adds `display`, the record's own name, and `<link>_display` for every
    link, so a list or form can show names without a second request. Runs
    the model's clean() so its rules hold through the API too. Child tables
    are saved with their parent: rows sent back keep their id, new rows have
    none, and rows left out are deleted."""

    display = serializers.ReadOnlyField(source="__str__")

    class Meta:
        exclude = ["created_by", "updated_by"]

    def get_field_names(self, declared_fields, info):
        # In the model's own order, so a form reads as the model was written,
        # rather than DRF's plain-fields-then-links order. Child tables last.
        order = {field.name: index for index, field in enumerate(self.Meta.model._meta.get_fields())}
        tables = getattr(self.Meta.model, "child_tables", {})
        return sorted(
            super().get_field_names(declared_fields, info),
            key=lambda name: (name in tables, order.get(name, len(order))),
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for field in instance._meta.concrete_fields:
            if isinstance(field, models.ForeignKey) and field.name in data:
                target = getattr(instance, field.name)
                data[f"{field.name}_display"] = str(target) if target is not None else None
        if isinstance(instance, lifecycle.StatusRecord):
            data["allowed_next"] = instance.allowed_next()
            data["next_steps"] = next_steps(instance)
        if hasattr(instance, "field_options"):
            data.update({f"{name}_options": options for name, options in instance.field_options().items()})
        user = getattr(self.context.get("request"), "user", None)
        view = self.context.get("view")
        if user is not None and view is not None and not isinstance(self.parent, serializers.ListSerializer) and self.parent is None:
            data["can_write"] = view.can_write(instance)
            data["can_move"] = view.can_move(instance)
            data["actions"] = view.available_actions(instance)
            # Read-only facts beside the form (Where Used) and things the
            # person should know before going on (a build below safety stock).
            data["info_panels"] = instance.info_panels() if hasattr(instance, "info_panels") else []
            data["warnings"] = instance.warnings() if hasattr(instance, "warnings") else []
        return data

    def validate(self, attrs):
        attrs = super().validate(attrs)
        tables = getattr(self.Meta.model, "child_tables", {})
        candidate = copy(self.instance) if self.instance else self.Meta.model()
        for key, value in attrs.items():
            if key not in tables:
                setattr(candidate, key, value)
        try:
            candidate.clean()
            if hasattr(candidate, "clean_children"):
                candidate.clean_children({key: attrs[key] for key in tables if key in attrs})
        except (ModelValidationError, ModelPermissionDenied) as error:
            raise as_api_error(error)
        return attrs

    def _save_children(self, parent, rows_by_table):
        for table, rows in rows_by_table.items():
            model, parent_field = parent.child_tables[table]
            kept = []
            for index, row in enumerate(rows):
                row = dict(row)
                row_id = row.pop("id", None)
                existing = model.objects.filter(pk=row_id, **{parent_field: parent}).first() if row_id else None
                child = existing or model(**{parent_field: parent})
                for key, value in row.items():
                    setattr(child, key, value)
                child.idx = index
                child.save()
                kept.append(child.pk)
            model.objects.filter(**{parent_field: parent}).exclude(pk__in=kept).delete()

    def _split(self, validated_data):
        tables = getattr(self.Meta.model, "child_tables", {})
        return {key: validated_data.pop(key) for key in list(validated_data) if key in tables}

    def create(self, validated_data):
        children = self._split(validated_data)
        with transaction.atomic():
            instance = super().create(validated_data)
            self._save_children(instance, children)
            if hasattr(instance, "after_save"):
                instance.after_save()
        return instance

    def update(self, instance, validated_data):
        children = self._split(validated_data)
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            self._save_children(instance, children)
            # The rows were loaded with the record; read them again after saving.
            getattr(instance, "_prefetched_objects_cache", {}).clear()
            if hasattr(instance, "after_save"):
                instance.after_save()
        return instance


class ChildSerializer(RecordSerializer):
    """A row of a child table: its parent link is implied, and `id` may be
    sent back so an edited row is updated rather than replaced."""

    id = serializers.IntegerField(required=False)

    def to_representation(self, instance):
        data = serializers.ModelSerializer.to_representation(self, instance)
        for field in instance._meta.concrete_fields:
            if isinstance(field, models.ForeignKey) and field.name in data:
                target = getattr(instance, field.name)
                data[f"{field.name}_display"] = str(target) if target is not None else None
        return data


@cache
def serializer_for(model_class):
    declared = {}
    for table, (child_model, parent_field) in getattr(model_class, "child_tables", {}).items():
        own = {field.name for field in child_model._meta.get_fields()}
        exclude = [name for name in ("created_by", "updated_by", parent_field, "idx") if name in own]
        child = type(
            f"{child_model.__name__}Serializer",
            (ChildSerializer,),
            {"Meta": type("Meta", (), {"model": child_model, "exclude": exclude})},
        )
        declared[table] = child(many=True, required=False)
    own = {field.name for field in model_class._meta.get_fields()}
    exclude = [name for name in ("created_by", "updated_by") if name in own]
    return type(
        f"{model_class.__name__}Serializer",
        (RecordSerializer,),
        {**declared, "Meta": type("Meta", (), {"model": model_class, "exclude": exclude})},
    )


class Pages(PageNumberPagination):
    page_size_query_param = "page_size"
    # Frappe's list offers 20, 100, 500 and 2500 rows a page.
    max_page_size = 2500


class FieldFilter(filters.BaseFilterBackend):
    """?company=3 filters on a field of the model; unknown names are ignored."""

    def filter_queryset(self, request, queryset, view):
        names = {field.attname for field in queryset.model._meta.concrete_fields} | {
            field.name for field in queryset.model._meta.concrete_fields
        }
        wanted = {key: value for key, value in request.query_params.items() if key in names}
        return queryset.filter(**wanted) if wanted else queryset


def next_steps(record):
    """The status buttons, as the old engine's next_steps gave them: whether a
    move locks the record, ends its life, or is the ordinary next step."""
    flow = (frappe_layouts().get(record._meta.label_lower) or {}).get("status_flow") or {}
    path = flow.get("happy_path") or []
    allowed = record.allowed_next()
    forward = None
    if record.status in path and path.index(record.status) + 1 < len(path):
        forward = path[path.index(record.status) + 1]
    return [
        {
            "status": target,
            "locks": target in (flow.get("locking") or []),
            "terminal": not record.lifecycle.allowed_next(target),
            "is_forward": target == forward,
        }
        for target in allowed
    ]


@cache
def frappe_layouts():
    """Form and list layouts copied from the Frappe build (import_frappe_layout)."""
    path = Path(__file__).with_name("frappe_layout.json")
    return json.loads(path.read_text(encoding="utf-8"))["layouts"] if path.exists() else {}


class KnitMetadata(SimpleMetadata):
    """What a screen needs to draw a record type: its title, list columns,
    form sections, and for each link field the route of what it points at."""

    def determine_metadata(self, request, view):
        data = super().determine_metadata(request, view)
        model = view.queryset.model
        # The fields are described for everyone, so a person who may only
        # read still sees a labelled form; can_write says whether to offer Save.
        data.update(
            fields=self.get_serializer_info(view.get_serializer()),
            can_write=bool(data.pop("actions", None)),
            title=getattr(view, "title", data.get("name")),
            list_display=list(getattr(view, "list_display", ())),
            fieldsets=getattr(view, "fieldsets", None),
            layout=(layout := frappe_layouts().get(model._meta.label_lower)),
            # A child table's grid shows the columns its own DocType listed.
            child_layouts={
                name: child
                for name, field in ((layout or {}).get("fields") or {}).items()
                if field.get("fieldtype") == "Table"
                for child in [next((entry for entry in frappe_layouts().values() if entry["doctype"] == field.get("options")), None)]
                if child
            },
            searchable=bool(getattr(view, "search_fields", ())),
            # Fields the list offers as dropdown filters, and lists of
            # related records shown inside the form (a lead's tasks).
            list_filters=list(getattr(view, "list_filters", ())),
            related_lists=list(getattr(view, "related_lists", ())),
            record_type=model._meta.label_lower,
            has_status=issubclass(model, lifecycle.StatusRecord),
            printable=getattr(view, "printer", None) is not None,
            # Choices a new record narrows to, e.g. no Stage Detail at New Lead.
            new_options={f"{name}_options": options for name, options in model().field_options().items()}
            if hasattr(model, "field_options") else {},
        )
        return data

    def get_field_info(self, field):
        info = super().get_field_info(field)
        model = getattr(getattr(field.parent, "Meta", None), "model", None)
        try:
            model_field = model._meta.get_field(field.source) if model is not None else None
        except Exception:
            model_field = None
        if isinstance(field, RelatedField):
            from config.urls import route_of

            # A read-only link has no queryset; its target is on the model field.
            target = field.queryset.model if field.queryset is not None else getattr(model_field, "related_model", None)
            info["related"] = route_of(target) if target is not None else None
        if field.style.get("base_template") == "textarea.html":
            info["multiline"] = True
        # A new record's form starts from the model's defaults (Is active
        # ticked, currency INR), which DRF leaves to the model and so omits.
        if (
            hasattr(model_field, "has_default") and not field.read_only
            and model_field.has_default() and not callable(model_field.default)
        ):
            info["default"] = model_field.default if isinstance(model_field.default, (bool, int, str)) else str(model_field.default)
        return info


class RecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    metadata_class = KnitMetadata
    pagination_class = Pages
    filter_backends = [FieldFilter, filters.SearchFilter, filters.OrderingFilter]
    write_roles = (SYSTEM_MANAGER,)
    list_display = ()
    #: [(name, label, test)] -- test(record) says whether to offer it now.
    record_actions = ()

    def get_serializer_class(self):
        return self.serializer_class or serializer_for(self.queryset.model)

    def can_move(self, record):
        """May this person change the record's status (or act on it)?"""
        user = self.request.user
        if not user.has_role(*self.write_roles):
            return False
        return record.user_can_write(user) if hasattr(record, "user_can_write") else True

    def can_write(self, record):
        """May this person edit the record's fields? Not once it is posted."""
        return self.can_move(record) and not (hasattr(record, "is_locked") and record.is_locked())

    def available_actions(self, record):
        if not self.can_move(record):
            return []
        return [{"name": name, "label": label} for name, label, test in self.record_actions if test(record)]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        if hasattr(serializer.instance, "is_locked") and serializer.instance.is_locked():
            raise exceptions.ValidationError({"non_field_errors": [
                f"This record is {serializer.instance.status} and can no longer be changed; cancel it instead."]})
        serializer.save(updated_by=self.request.user)

    def perform_destroy(self, instance):
        if hasattr(instance, "can_delete") and not instance.can_delete():
            raise exceptions.ValidationError({"non_field_errors": ["This record has been posted; cancel it instead of deleting it."]})
        try:
            instance.delete()
        except models.ProtectedError:
            raise exceptions.ValidationError({"non_field_errors": ["Other records use this one, so it cannot be deleted."]})

    @action(detail=False, methods=["get"], url_path="group-by")
    def group_by(self, request):
        """The list sidebar's "Assigned To" and "Created By" counts (Frappe's group-by sidebar)."""
        model = self.queryset.model
        field = request.query_params.get("field")
        allowed = {"created_by", "assigned_to"} & {f.name for f in model._meta.concrete_fields}
        if field not in allowed:
            raise exceptions.NotFound("This list cannot be grouped by that.")
        counts = (self.filter_queryset(self.get_queryset()).exclude(**{f"{field}__isnull": True})
                  .values(field).annotate(count=models.Count("id")).order_by("-count"))
        target = model._meta.get_field(field).related_model
        names = {row.pk: (row.get_full_name() if hasattr(row, "get_full_name") else "") or str(row)
                 for row in target.objects.filter(pk__in=[c[field] for c in counts])}
        return Response([{"value": c[field], "label": names.get(c[field], str(c[field])), "count": c["count"]} for c in counts])

    #: A function from a record to its printed HTML (sales.printing), if any.
    printer = None

    @action(detail=True, methods=["get"], url_path="print")
    def print_document(self, request, pk=None):
        if self.printer is None:
            raise exceptions.NotFound("This record has no printed form.")
        return HttpResponse(self.printer(self.get_object()), content_type="text/html; charset=utf-8")

    def act(self, make, *args):
        """Run a document action, turning a refused rule into a 400."""
        try:
            return make(self.get_object(), *args, self.request.user)
        except (ModelValidationError, ModelPermissionDenied) as error:
            raise as_api_error(error)

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        record = self.get_object()
        if not isinstance(record, lifecycle.StatusRecord):
            raise exceptions.NotFound("This record has no status.")
        try:
            lifecycle.transition(record, request.data.get("to"), request.user, request.data.get("reason") or "")
        except (ModelValidationError, ModelPermissionDenied) as error:
            raise as_api_error(error)
        return Response(self.get_serializer(record).data)

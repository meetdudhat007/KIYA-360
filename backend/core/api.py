"""Shared API building blocks, so each record type needs only its model,
a serializer line and a viewset with its list columns.

The Next.js screens are generic: they ask a route for its fields with an
OPTIONS request (KnitMetadata below) and build the list and form from the
answer, the way Frappe built forms from a DocType.
"""

from copy import copy
from functools import cache

from django.core.exceptions import ValidationError as ModelValidationError
from django.db import models
from rest_framework import filters, permissions, serializers, viewsets
from rest_framework.metadata import SimpleMetadata
from rest_framework.pagination import PageNumberPagination
from rest_framework.relations import RelatedField

from accounts.models import SYSTEM_MANAGER


class RolePermission(permissions.BasePermission):
    """Anyone signed in may read; only the view's write_roles may change.

    A view lists the roles allowed to write as `write_roles`. A superuser may
    always write.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.has_role(*getattr(view, "write_roles", (SYSTEM_MANAGER,)))


class RecordSerializer(serializers.ModelSerializer):
    """Adds `display`, the record's own name, and `<link>_display` for every
    link, so a list or form can show names without a second request. Runs
    the model's clean() so its rules hold through the API too."""

    display = serializers.ReadOnlyField(source="__str__")

    class Meta:
        exclude = ["created_by", "updated_by"]

    def get_field_names(self, declared_fields, info):
        # In the model's own order, so a form reads as the model was written,
        # rather than DRF's plain-fields-then-links order.
        order = {field.name: index for index, field in enumerate(self.Meta.model._meta.get_fields())}
        return sorted(super().get_field_names(declared_fields, info), key=lambda name: order.get(name, len(order)))

    def to_representation(self, instance):
        data = super().to_representation(instance)
        for field in instance._meta.concrete_fields:
            if isinstance(field, models.ForeignKey) and field.name in data:
                target = getattr(instance, field.name)
                data[f"{field.name}_display"] = str(target) if target is not None else None
        return data

    def validate(self, attrs):
        attrs = super().validate(attrs)
        candidate = copy(self.instance) if self.instance else self.Meta.model()
        for key, value in attrs.items():
            setattr(candidate, key, value)
        try:
            candidate.clean()
        except ModelValidationError as error:
            raise serializers.ValidationError(
                error.message_dict if hasattr(error, "error_dict") else {"non_field_errors": error.messages}
            )
        return attrs


@cache
def serializer_for(model_class):
    return type(
        f"{model_class.__name__}Serializer",
        (RecordSerializer,),
        {"Meta": type("Meta", (RecordSerializer.Meta,), {"model": model_class})},
    )


class Pages(PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 100


class FieldFilter(filters.BaseFilterBackend):
    """?company=3 filters on a field of the model; unknown names are ignored."""

    def filter_queryset(self, request, queryset, view):
        names = {field.attname for field in queryset.model._meta.concrete_fields} | {
            field.name for field in queryset.model._meta.concrete_fields
        }
        wanted = {key: value for key, value in request.query_params.items() if key in names}
        return queryset.filter(**wanted) if wanted else queryset


class KnitMetadata(SimpleMetadata):
    """What a screen needs to draw a record type: its title, list columns,
    form sections, and for each link field the route of what it points at."""

    def determine_metadata(self, request, view):
        data = super().determine_metadata(request, view)
        # The fields are described for everyone, so a person who may only
        # read still sees a labelled form; can_write says whether to offer Save.
        data.update(
            fields=self.get_serializer_info(view.get_serializer()),
            can_write=bool(data.pop("actions", None)),
            title=getattr(view, "title", data.get("name")),
            list_display=list(getattr(view, "list_display", ())),
            fieldsets=getattr(view, "fieldsets", None),
            searchable=bool(getattr(view, "search_fields", ())),
        )
        return data

    def get_field_info(self, field):
        info = super().get_field_info(field)
        if isinstance(field, RelatedField):
            from config.urls import route_of

            info["related"] = route_of(field.queryset.model)
        if field.style.get("base_template") == "textarea.html":
            info["multiline"] = True
        # A new record's form starts from the model's defaults (Is active
        # ticked, currency INR), which DRF leaves to the model and so omits.
        model = getattr(getattr(field.parent, "Meta", None), "model", None)
        if model is not None and not field.read_only:
            try:
                model_field = model._meta.get_field(field.source)
            except Exception:
                model_field = None
            if model_field is not None and model_field.has_default() and not callable(model_field.default):
                info["default"] = model_field.default if isinstance(model_field.default, (bool, int, str)) else str(model_field.default)
        return info


class RecordViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    metadata_class = KnitMetadata
    pagination_class = Pages
    filter_backends = [FieldFilter, filters.SearchFilter, filters.OrderingFilter]
    write_roles = (SYSTEM_MANAGER,)
    list_display = ()

    def get_serializer_class(self):
        return self.serializer_class or serializer_for(self.queryset.model)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

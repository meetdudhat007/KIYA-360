"""The search index -- the only writer of SearchIndex (L. Search).

One row per document, rewritten whenever the document or one of its rows is
saved and removed when it is deleted, so a document is findable the moment it
exists. A row holds what a person could type: the number, and the text,
choice, date and link values of the document and its child rows -- not
amounts. A query matches when every word appears, so part of a number finds
it. An exact or leading number match ranks first, and a ledger row ranks
below the document it came from. A scan of one narrow table is right at this
size; past about a hundred thousand documents, a FULLTEXT index on `content`
would replace it without changing anything above search().

Permission is checked per result through the record's own list, so a row in
the index never shows a document the person could not open.
"""

from django.db import models
from django.db.models import Case, IntegerField, Q, Value, When

from .models import SearchIndex

TEXT = (models.CharField, models.TextField, models.DateField, models.ForeignKey, models.OneToOneField)
SKIP = {"password", "created_at", "updated_at", "created_by", "updated_by"}

_routes = _parents = None


def routes():
    """{model: (route, viewset)} for every record type with a screen."""
    global _routes
    if _routes is None:
        from config.urls import router

        _routes = {viewset.queryset.model: (prefix, viewset) for prefix, viewset, _ in router.registry
                   if prefix not in ("users",)}
    return _routes


def parents():
    """{child model: (parent model, parent field)} from every child_tables."""
    global _parents
    if _parents is None:
        _parents = {child: (model, field) for model in routes() for child, field in getattr(model, "child_tables", {}).values()}
    return _parents


def values(record):
    out = []
    for field in record._meta.concrete_fields:
        if field.name in SKIP or not isinstance(field, TEXT) or field.primary_key:
            continue
        if field.is_relation:
            value = getattr(record, field.name) if getattr(record, field.attname) else None
        else:
            value = getattr(record, field.attname)
        if value not in (None, ""):
            out.append(str(value))
    return out


def content(record):
    out = values(record)
    for child, field in getattr(type(record), "child_tables", {}).values():
        for row in child.objects.filter(**{field: record}):
            out += values(row)
    return " ".join(out)


def index(record):
    model = type(record)
    if model not in routes():
        return
    route, viewset = routes()[model]
    number = getattr(record, "code", "") or ""
    title = str(record)[:200]
    status = getattr(record, "status", "")
    subtitle = " · ".join(part for part in (status, number if number and number not in title else "") if part)
    SearchIndex.objects.filter(record_type=model._meta.label_lower, record_id=record.pk).delete()
    row = SearchIndex(record_type=model._meta.label_lower, record_id=record.pk, label=getattr(viewset, "title", "") or model._meta.verbose_name.title(),
                      number=number, title=title, subtitle=subtitle[:200], route=f"/{route}/{record.pk}",
                      company_id=getattr(record, "company_id", None), weight=0 if "post" in viewset.http_method_names else 1,
                      content=content(record))
    row._by_indexer = True
    row.save()


def remove(record):
    SearchIndex.objects.filter(record_type=type(record)._meta.label_lower, record_id=record.pk).delete()


def on_save(sender, instance, raw=False, **kwargs):
    if raw:
        return
    if sender in routes():
        index(instance)
    elif sender in parents():
        model, field = parents()[sender]
        parent = model.objects.filter(pk=getattr(instance, f"{field}_id")).first()
        if parent is not None:
            index(parent)


def on_delete(sender, instance, **kwargs):
    if sender in routes():
        remove(instance)
    elif sender in parents():
        on_save(sender, instance)


def rebuild():
    SearchIndex.objects.all().delete()
    count = 0
    for model in routes():
        for record in model.objects.all():
            index(record)
            count += 1
    return count


def search(text, request, limit=20):
    words = (text or "").split()
    if not words:
        return []
    query = Q()
    for word in words:
        query &= Q(content__icontains=word)
    exact = text.strip()
    rows = SearchIndex.objects.filter(query).annotate(rank=Case(
        When(number__iexact=exact, then=Value(0)), When(number__istartswith=exact, then=Value(1)),
        When(title__istartswith=exact, then=Value(2)), default=Value(3), output_field=IntegerField(),
    )).order_by("rank", "weight", "-record_id")
    by_type = {model._meta.label_lower: (model, viewset) for model, (_, viewset) in routes().items()}
    out = []
    for row in rows[: limit * 3]:
        model, viewset = by_type.get(row.record_type, (None, None))
        if model is None or not readable(viewset, request, row.record_id):
            continue
        out.append({"label": row.title, "description": " · ".join(p for p in (row.label, row.subtitle) if p), "route": row.route})
        if len(out) >= limit:
            break
    return out


def readable(viewset, request, pk):
    view = viewset()
    view.request, view.kwargs, view.format_kwarg, view.action = request, {}, None, "list"
    return view.get_queryset().filter(pk=pk).exists()

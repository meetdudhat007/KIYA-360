from accounts.models import SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for

from . import models as m


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display, "search_fields": search_fields,
         "ordering_fields": "__all__", "write_roles": (SYSTEM_MANAGER,), **extra},
    )


ROUTES = {
    "boms": viewset(m.BOM, "BOM", ["code", "item", "quantity", "version", "is_active"], ["code", "item__item_code"]),
    "work-orders": viewset(m.WorkOrder, "Work Order", ["code", "production_item", "qty_to_produce", "status", "posting_date", "produced_unit_cost"],
                           ["code", "production_item__item_code"], list_filters=["status"]),
    "material-plans": viewset(m.MaterialPlan, "Material Plan", ["code", "title", "sales_order", "bom", "plan_date"], ["code", "title"]),
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

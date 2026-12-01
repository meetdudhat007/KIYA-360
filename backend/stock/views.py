from accounts.models import SALES_MANAGER, SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for

from . import models as m


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display,
         "search_fields": search_fields, "ordering_fields": "__all__", **extra},
    )


ROUTES = {
    "items": viewset(
        m.Item, "Item", ["item_code", "item_name", "item_group", "stock_uom", "is_main_product", "disabled"],
        ["item_code", "item_name", "hsn_sac_code", "description"],
        list_filters=["item_group", "is_main_product"],
        queryset=m.Item.objects.select_related("item_group", "stock_uom").prefetch_related("raw_materials"),
    ),
    "item-groups": viewset(m.ItemGroup, "Item Group", ["item_group_name", "parent", "is_group"], ["item_group_name"]),
    "brands": viewset(m.Brand, "Brand", ["brand_name"], ["brand_name"]),
    "price-lists": viewset(m.PriceList, "Price List", ["price_list_name", "applies_to", "currency", "is_default", "disabled"], ["price_list_name"]),
    "item-prices": viewset(
        m.ItemPrice, "Item Price", ["item", "price_list", "uom", "rate", "valid_from", "valid_upto"], ["item__item_code", "item__item_name"],
        list_filters=["price_list"], write_roles=(SYSTEM_MANAGER, SALES_MANAGER),
    ),
    "warehouses": viewset(m.Warehouse, "Warehouse", ["warehouse_name", "company", "parent", "location"], ["warehouse_name"]),
    "bins": viewset(m.Bin, "Bin", ["bin_code", "warehouse", "aisle", "rack", "shelf"], ["bin_code"], list_filters=["warehouse"]),
    "product-builds": viewset(
        m.ProductBuild, "Product Build", ["code", "product", "qty", "status", "posting_date", "unit_cost"], ["code", "product__item_code"],
        list_filters=["status"],
    ),
    # Read-only: only stock.ledger writes movements (N. Stock).
    "stock-ledger": viewset(
        m.StockLedgerEntry, "Stock Ledger Entry",
        ["posting_date", "item", "warehouse", "actual_qty", "rate", "value_change", "voucher_type", "voucher_no", "is_cancelled"],
        ["voucher_no", "item__item_code"], list_filters=["item", "warehouse", "voucher_type"],
        http_method_names=["get", "head", "options"],
        queryset=m.StockLedgerEntry.objects.select_related("item", "warehouse"),
    ),
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

"""Stock reports. What is held is summed from the ledger here; it is stored
nowhere (N. Stock)."""

from django.db.models import Sum

from .models import StockLedgerEntry, num


def stock_balance(params, user):
    entries = StockLedgerEntry.objects.filter(is_cancelled=False)
    if params.get("item"):
        entries = entries.filter(item_id=params["item"])
    if params.get("warehouse"):
        entries = entries.filter(warehouse_id=params["warehouse"])
    rows = (
        entries.values("item__item_code", "item__item_name", "warehouse__warehouse_name")
        .annotate(qty=Sum("actual_qty"), value=Sum("value_change"))
        .order_by("item__item_code", "warehouse__warehouse_name")
    )
    return {
        "title": "Stock Balance",
        "filters": [{"key": "item", "label": "Item", "related": "items"}, {"key": "warehouse", "label": "Warehouse", "related": "warehouses"}],
        "columns": [
            {"key": "item", "label": "Item"},
            {"key": "warehouse", "label": "Warehouse"},
            {"key": "qty", "label": "Quantity", "align": "right"},
            {"key": "value", "label": "Value", "align": "right", "money": True},
        ],
        "rows": [
            {"item": row["item__item_code"] if row["item__item_name"] in ("", row["item__item_code"]) else f"{row['item__item_code']}: {row['item__item_name']}",
             "warehouse": row["warehouse__warehouse_name"], "qty": num(row["qty"]), "value": str(row["value"])}
            for row in rows if row["qty"]
        ],
    }

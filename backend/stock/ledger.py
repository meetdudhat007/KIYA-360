"""The only writer of stock movements (N. Stock).

Stock held is derived from the ledger and stored nowhere. A receipt must
carry a cost; an issue is costed by the item's valuation method -- FIFO
takes the oldest stock first, Moving Average the running blend -- and may
not take more than is held. Cancelling a document reverses its movements.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from .models import ZERO, StockLedgerEntry, num


def _active(item, warehouse):
    return StockLedgerEntry.objects.filter(item=item, warehouse=warehouse, is_cancelled=False)


def held(item, warehouse=None):
    entries = StockLedgerEntry.objects.filter(item=item, is_cancelled=False)
    if warehouse is not None:
        entries = entries.filter(warehouse=warehouse)
    return entries.aggregate(total=Sum("actual_qty"))["total"] or ZERO


def _queue(item, warehouse):
    """The FIFO layers left: [[qty, rate], ...], oldest first."""
    layers = []
    for entry in _active(item, warehouse).order_by("posting_date", "id"):
        if entry.actual_qty > 0:
            layers.append([entry.actual_qty, entry.rate])
            continue
        out = -entry.actual_qty
        while out > 0 and layers:
            take = min(out, layers[0][0])
            layers[0][0] -= take
            out -= take
            if layers[0][0] == 0:
                layers.pop(0)
    return layers


def issue_cost(item, warehouse, qty):
    """What taking `qty` out would cost, without taking it."""
    have = held(item, warehouse)
    if qty > have:
        raise ValidationError(f"{item.item_code}: needs {num(qty)}, has {num(have)} in {warehouse} ({num(qty - have)} short).")
    if item.valuation_method == "Moving Average":
        value = _active(item, warehouse).aggregate(total=Sum("value_change"))["total"] or ZERO
        return (value / have * qty).quantize(Decimal("0.01")) if have else ZERO
    cost, left = ZERO, qty
    for layer_qty, rate in _queue(item, warehouse):
        take = min(left, layer_qty)
        cost += take * rate
        left -= take
        if left == 0:
            break
    return cost.quantize(Decimal("0.01"))


def receive(item, warehouse, qty, rate, voucher_type, voucher_no, posting_date, remarks=""):
    if qty <= 0:
        raise ValidationError("A receipt brings in more than nothing.")
    if rate is None or rate <= 0:
        raise ValidationError(f"{item.item_code} cannot be received at no cost; enter its rate.")
    return StockLedgerEntry.objects.create(
        item=item, warehouse=warehouse, company=warehouse.company, posting_date=posting_date,
        voucher_type=voucher_type, voucher_no=voucher_no, actual_qty=qty, rate=rate,
        value_change=(qty * rate).quantize(Decimal("0.01")), remarks=remarks,
    )


def issue(item, warehouse, qty, voucher_type, voucher_no, posting_date, remarks=""):
    if qty <= 0:
        raise ValidationError("An issue takes out more than nothing.")
    cost = issue_cost(item, warehouse, qty)
    return StockLedgerEntry.objects.create(
        item=item, warehouse=warehouse, company=warehouse.company, posting_date=posting_date,
        voucher_type=voucher_type, voucher_no=voucher_no, actual_qty=-qty,
        rate=(cost / qty).quantize(Decimal("0.0001")), value_change=-cost, remarks=remarks,
    )


@transaction.atomic
def cancel(voucher_type, voucher_no):
    """Reverse every live movement of a document; mark both sides cancelled."""
    entries = list(StockLedgerEntry.objects.select_for_update().filter(voucher_type=voucher_type, voucher_no=voucher_no, is_cancelled=False))
    for entry in entries:
        StockLedgerEntry.objects.create(
            item=entry.item, warehouse=entry.warehouse, company=entry.company, posting_date=entry.posting_date,
            voucher_type=voucher_type, voucher_no=voucher_no, actual_qty=-entry.actual_qty, rate=entry.rate,
            value_change=-entry.value_change, is_cancelled=True, remarks=f"Reverses entry {entry.pk}",
        )
    StockLedgerEntry.objects.filter(pk__in=[entry.pk for entry in entries]).update(is_cancelled=True)
    return len(entries)


@transaction.atomic
def build(product_build):
    """Take the raw materials out, put the product in at their cost."""
    short = [
        f"{item.item_code} needs {num(need)}, has {num(have)} ({num(need - have)} short)"
        for item, need, have in product_build.needs() if need > have
    ]
    if short:
        raise ValidationError("Not enough stock in " + str(product_build.source_warehouse) + ": " + "; ".join(short) + ". Nothing was moved.")
    total = ZERO
    for item, need, _ in product_build.needs():
        total += -issue(item, product_build.source_warehouse, need, "Product Build", product_build.code, product_build.posting_date).value_change
    unit = (total / product_build.qty).quantize(Decimal("0.0001"))
    receive(product_build.product, product_build.target_warehouse, product_build.qty, unit, "Product Build",
            product_build.code, product_build.posting_date)
    return total, unit

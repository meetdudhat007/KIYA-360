"""A supplier's scorecard, worked out from their receipts over the period
when it moves to Calculating."""

from decimal import Decimal

from .models import GoodsReceiptItem

ZERO = Decimal("0")


def calculate(card):
    lines = GoodsReceiptItem.objects.filter(goods_receipt__supplier=card.supplier, goods_receipt__status="Accepted & Staged")
    if card.period_start:
        lines = lines.filter(goods_receipt__receipt_date__gte=card.period_start)
    if card.period_end:
        lines = lines.filter(goods_receipt__receipt_date__lte=card.period_end)
    arrived = sum((line.qty_arrived for line in lines), ZERO)
    accepted = sum((line.accepted_qty or ZERO for line in lines), ZERO)
    if arrived:
        card.acceptance_rate = (accepted / arrived * 100).quantize(Decimal("0.01"))
        card.quality_rejection_ppm = ((arrived - accepted) / arrived * 1_000_000).quantize(Decimal("0.01"))
    on_time = [line for line in lines.select_related("goods_receipt__purchase_order") if line.goods_receipt.purchase_order_id]
    if on_time:
        due = {}
        for line in on_time:
            for ordered in line.goods_receipt.purchase_order.items.all():
                if ordered.item_id == line.item_id and ordered.schedule_date:
                    due[line.pk] = line.goods_receipt.receipt_date <= ordered.schedule_date
        if due:
            card.on_time_delivery_rate = (Decimal(sum(due.values())) / len(due) * 100).quantize(Decimal("0.01"))

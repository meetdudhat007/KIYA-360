"""Each document made from the last, without re-typing -- T. Order to
invoice, DEC-039, BRD section 11.

An opportunity becomes a quotation; an Accepted quotation becomes a sales
order at the agreed net rate (discount included); a confirmed order becomes
a delivery note for what is still to go, counting dispatches already
drafted; a dispatch becomes an invoice at the order's rates. None is made
twice from the same source, and making the next document does not move the
source's own status.
"""

from collections import defaultdict
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import DeliveryNote, DeliveryNoteItem, Quotation, SalesInvoice, SalesOrder

ZERO = Decimal("0")
LIVE_DELIVERY = ("Draft", "Dispatched / In Transit", "Delivered")


def _copy(source, target, lines, **extra):
    for index, line in enumerate(lines):
        target.items.create(idx=index, **line, **extra)
    target.after_save()
    return target


@transaction.atomic
def quotation_from_opportunity(opportunity, user):
    from stock.models import Item

    if Quotation.objects.filter(opportunity=opportunity).exclude(status__in=("Declined", "Expired")).exists():
        raise ValidationError(f"{opportunity.code} already has a live quotation.")
    lines = []
    for row in opportunity.items.all():
        item = Item.objects.filter(item_code=row.item_code).first()
        if item is None:
            raise ValidationError(f"{row.item_code or 'A line'} is not an item yet; add it under Items first.")
        lines.append({"item": item, "description": row.description, "qty": row.qty, "rate": None})
    if not lines:
        raise ValidationError(f"{opportunity.code} has no lines to quote.")
    from stock.models import PriceList

    quotation = Quotation.objects.create(customer=opportunity.customer, company=opportunity.company, opportunity=opportunity,
                                         subject=opportunity.title, terms=opportunity.company.quotation_terms,
                                         price_list=PriceList.objects.filter(applies_to="Selling", is_default=True, disabled=False).first(),
                                         created_by=user, updated_by=user)
    from stock.pricing import price_for

    for line in lines:
        price = None
        if quotation.price_list_id:
            price = price_for(line["item"], quotation.price_list)
        line["rate"] = price.rate if price else (opportunity.estimated_deal_value / line["qty"] if len(lines) == 1 and opportunity.estimated_deal_value else None)
    return _copy(opportunity, quotation, lines)


@transaction.atomic
def order_from_quotation(quotation, user):
    if quotation.status != "Accepted":
        raise ValidationError(f"{quotation.code} is {quotation.status}; only an Accepted quotation can be ordered.")
    if SalesOrder.objects.filter(quotation=quotation).exclude(status="Cancelled").exists():
        raise ValidationError(f"{quotation.code} already has a sales order.")
    order = SalesOrder.objects.create(
        customer=quotation.customer, company=quotation.company, quotation=quotation, currency=quotation.currency,
        price_list=quotation.price_list, tax_template=quotation.tax_template, payment_terms=quotation.payment_terms,
        order_date=timezone.localdate(), created_by=user, updated_by=user,
    )
    return _copy(quotation, order, [
        {"item": line.item, "description": line.description, "qty": line.qty, "uom": line.uom,
         "rate": (line.amount / line.qty).quantize(Decimal("0.01")), "price_list_rate": line.price_list_rate}
        for line in quotation.items.all()
    ])


def outstanding_by_item(order, excluding=None):
    """What of each item the order still has to dispatch."""
    left = defaultdict(lambda: ZERO)
    for line in order.items.all():
        left[line.item_id] += line.qty
    sent = DeliveryNoteItem.objects.filter(delivery_note__sales_order=order, delivery_note__status__in=LIVE_DELIVERY)
    if excluding is not None:
        sent = sent.exclude(delivery_note=excluding)
    for line in sent:
        left[line.item_id] -= line.qty
    return left


def check_dispatch(note):
    left = outstanding_by_item(note.sales_order, excluding=note)
    for line in note.items.select_related("item"):
        if line.qty > left.get(line.item_id, ZERO):
            raise ValidationError(f"{line.item.item_code}: {note.sales_order.code} has only {left.get(line.item_id, ZERO).normalize():f} left to dispatch.")
        left[line.item_id] -= line.qty


@transaction.atomic
def delivery_from_order(order, warehouse, user):
    if order.status not in ("Confirmed / Booked", "In Fulfillment"):
        raise ValidationError(f"{order.code} is {order.status}; only a confirmed order can be dispatched.")
    left = outstanding_by_item(order)
    lines = [{"item": line.item, "description": line.description, "qty": min(line.qty, left[line.item_id])}
             for line in order.items.all() if left[line.item_id] > 0]
    for line in lines:
        left[line["item"].pk] -= line["qty"]
    lines = [line for line in lines if line["qty"] > 0]
    if not lines:
        raise ValidationError(f"Everything on {order.code} has already been dispatched or drafted for dispatch.")
    note = DeliveryNote.objects.create(
        customer=order.customer, sales_order=order, company=order.company, source_warehouse=warehouse,
        delivery_note_date=timezone.localdate(), ship_to_address=order.shipping_address, created_by=user, updated_by=user,
    )
    for index, line in enumerate(lines):
        note.items.create(idx=index, **line)
    return note


@transaction.atomic
def invoice_from_delivery(note, user):
    if note.status not in ("Dispatched / In Transit", "Delivered"):
        raise ValidationError(f"{note.code} has not been dispatched yet.")
    if SalesInvoice.objects.filter(delivery_note=note).exclude(status="Cancelled").exists():
        raise ValidationError(f"{note.code} is already invoiced.")
    order = note.sales_order
    rates = {line.item_id: line for line in order.items.all()} if order else {}
    invoice = SalesInvoice.objects.create(
        customer=note.customer, company=note.company, sales_order=order, delivery_note=note, posting_date=timezone.localdate(),
        currency=order.currency if order else "INR", price_list=order.price_list if order else None,
        tax_template=order.tax_template if order else None, payment_terms=order.payment_terms if order else "",
        created_by=user, updated_by=user,
    )
    lines = []
    for line in note.items.all():
        ordered = rates.get(line.item_id)
        lines.append({"item": line.item, "description": line.description, "qty": line.qty,
                      "uom": ordered.uom if ordered else None, "rate": ordered.rate if ordered else None,
                      "price_list_rate": ordered.price_list_rate if ordered else None})
    if any(line["rate"] is None for line in lines):
        from . import pricing

        pricing.fill_rates(invoice.price_list, lines)
    return _copy(note, invoice, lines)

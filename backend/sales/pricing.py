"""Pricing and totals shared by every selling and buying document, so a
quotation, the order made from it and the invoice that follows cannot
disagree about what a line is worth (D. Customer to Cash, O. Pricing).

A rate nobody typed comes from the document's price list and is recorded as
the list rate; a rate somebody typed is never overwritten; nobody types the
list rate. A selling document will not price from a buying list, nor a
buying document from a selling list.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError

from stock.pricing import price_for

ZERO = Decimal("0")
CENT = Decimal("0.01")


def check_list(price_list, side):
    if price_list is None:
        return
    if price_list.applies_to != side:
        raise ValidationError({"price_list": f"{price_list} is a {price_list.applies_to.lower()} list; this document needs a {side.lower()} one."})
    if price_list.disabled:
        raise ValidationError({"price_list": f"{price_list} is disabled."})


def fill_rates(price_list, rows, on=None):
    """Rows are dicts of validated line data; fills `rate` and `price_list_rate`."""
    for row in rows:
        item = row.get("item")
        if item is None or price_list is None:
            continue
        price = price_for(item, price_list, row.get("uom"), on)
        if price is not None:
            row["price_list_rate"] = price.rate
            if row.get("rate") in (None, ""):
                row["rate"] = price.rate
        if row.get("rate") in (None, ""):
            raise ValidationError({"items": f"{item.item_code} has no rate and no price in {price_list}; enter a rate."})


def line_amount(qty, rate, discount=ZERO):
    if discount is not None and not ZERO <= discount <= 100:
        raise ValidationError({"items": "A discount runs from 0 to 100%."})
    return (Decimal(qty) * Decimal(rate) * (1 - Decimal(discount or 0) / 100)).quantize(CENT)


def tax_lines(net, template):
    """[(component, rate, amount, account or None)] for a tax template."""
    if template is None or not net:
        return []
    return [
        (row.tax_component, row.rate, (Decimal(net) * row.rate / 100).quantize(CENT), row.tax_account)
        for row in template.taxes.select_related("tax_account")
    ]


def apply_totals(document):
    """Line amounts, net, tax and grand total, from the saved lines."""
    net = ZERO
    for line in document.items.all():
        amount = line_amount(line.qty, line.rate or ZERO, getattr(line, "discount_percentage", ZERO))
        if line.amount != amount:
            line.amount = amount
            line.save(update_fields=["amount"])
        net += amount
    taxes = sum((amount for _, _, amount, _ in tax_lines(net, document.tax_template)), ZERO)
    document.net_total, document.total_taxes, document.grand_total = net, taxes, net + taxes
    type(document).objects.filter(pk=document.pk).update(net_total=net, total_taxes=taxes, grand_total=net + taxes)

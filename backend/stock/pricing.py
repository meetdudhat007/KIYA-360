"""Which price applies, and main products priced from their raw materials
(O. Pricing, X. Product grouping).

A price applies on a date if it has started and not expired; for a unit,
the price for that unit wins over one for the stock unit; where two still
apply, the later decision -- the one changed last -- wins. A disabled list
is refused rather than used.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone

from .models import ZERO, ItemPrice, ItemRawMaterial


def price_for(item, price_list, uom=None, on=None):
    if price_list.disabled:
        raise ValidationError(f"Price list {price_list} is disabled.")
    on = on or timezone.localdate()
    candidates = ItemPrice.objects.filter(item=item, price_list=price_list, rate__isnull=False).filter(
        Q(valid_from__isnull=True) | Q(valid_from__lte=on), Q(valid_upto__isnull=True) | Q(valid_upto__gte=on)
    )
    if uom is not None and uom.pk != item.stock_uom_id:
        candidates = candidates.filter(uom=uom)
    else:
        candidates = candidates.filter(Q(uom__isnull=True) | Q(uom_id=item.stock_uom_id))
    return candidates.order_by("-updated_at", "-id").first()


def material_price(item_price):
    """(material cost, rate, raw materials without a price) for a main product."""
    cost, missing = ZERO, []
    for row in item_price.item.raw_materials.select_related("item"):
        price = price_for(row.item, item_price.cost_price_list)
        if price is None:
            missing.append(row.item.item_code)
            continue
        cost += row.qty * price.rate
    margin = item_price.margin or ZERO
    rate = cost * (1 + margin / 100) if item_price.margin_type == "Percentage" else cost + margin
    return cost.quantize(Decimal("0.01")), rate.quantize(Decimal("0.01")), missing


def reprice_dependents(item, price_list, seen=None):
    """A raw material's price moved: re-price every main product priced from
    that list that uses it, and so on up through sub-groups."""
    seen = seen or set()
    products = ItemRawMaterial.objects.filter(item=item).values_list("product_id", flat=True)
    for dependent in ItemPrice.objects.filter(item_id__in=products, priced_from_materials=True, cost_price_list=price_list):
        if dependent.pk in seen:
            continue
        seen.add(dependent.pk)
        dependent.save()

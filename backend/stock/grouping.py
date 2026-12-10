"""Where an item is used, counting through sub-groups (X. Product grouping)."""

from collections import defaultdict

from .models import ItemRawMaterial


def where_used(item):
    """[(product, total count of `item` in one product, direct count)]."""
    totals, direct = defaultdict(lambda: 0), defaultdict(lambda: 0)
    frontier = [(item.pk, 1)]
    seen_paths = 0
    while frontier and seen_paths < 10_000:
        next_frontier = []
        for item_id, multiplier in frontier:
            for row in ItemRawMaterial.objects.filter(item_id=item_id).select_related("product"):
                count = row.qty * multiplier
                totals[row.product] += count
                if item_id == item.pk:
                    direct[row.product] += row.qty
                next_frontier.append((row.product_id, count))
                seen_paths += 1
        frontier = next_frontier
    return sorted(((product, totals[product], direct[product]) for product in totals), key=lambda entry: entry[0].item_code)

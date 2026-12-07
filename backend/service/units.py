"""Units dispatched become the installed base -- FR-AST-001.

A delivery note dispatching a serial-tracked item registers one Asset per
serial number for its customer, the start of the unit's warranty and service
history. Cancelling the dispatch removes them again, but is refused once a
unit has been put into service, because its history depends on it.
"""

from django.core.exceptions import ValidationError

from .models import Asset


def register(note):
    for line in note.items.select_related("item"):
        if not line.item.is_serial_tracked:
            continue
        for serial in line.serials():
            Asset.objects.create(asset_name=line.item.item_name or line.item.item_code, item=line.item, serial_number=serial,
                                 company=note.company, customer=note.customer, delivery_note=note,
                                 sales_order=note.sales_order, site_address=note.ship_to_address)


def release(note):
    units = Asset.objects.filter(delivery_note=note)
    moved_on = [unit.code for unit in units if unit.status != "Registered"]
    if moved_on:
        raise ValidationError(f"{', '.join(moved_on)} delivered on {note.code} have been put into service, so it cannot be cancelled.")
    units.delete()

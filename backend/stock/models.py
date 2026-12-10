"""Inventory and stock -- step 4 of docs/rebuild/00-plan.md.

Ported from the Frappe build's Inventory, Stock and Warehouse modules.
Stock is never stored: what is held is the sum of the stock ledger, which
only stock.ledger writes and nobody edits (N. Stock). Main products list
their raw materials, are priced from them, and are built from them
(X. Product grouping, DEC-054).
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord, Record
from masters.models import UOM, Location

ZERO = Decimal("0")


def num(value):
    """A quantity as people write it: 6, not 6.000000; 2.5, not 2.500."""
    return f"{Decimal(value).normalize():f}"


class Brand(Record):
    """FR-INV-001."""

    brand_name = models.CharField("brand", max_length=140, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["brand_name"]

    def __str__(self):
        return self.brand_name


class ItemGroup(Record):
    """FR-INV-001. A category; only a group can hold others."""

    item_group_name = models.CharField(max_length=140, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    is_group = models.BooleanField(default=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["item_group_name"]

    def __str__(self):
        return self.item_group_name

    def clean(self):
        from crm.models import TreeRecord

        TreeRecord.clean(self)


class Item(Record):
    """FR-INV-001. Known by its item code, which the user chooses."""

    VALUATION = [("FIFO", "FIFO"), ("Moving Average", "Moving Average")]  # LIFO is not offered (N. Stock)

    item_code = models.CharField(max_length=140, unique=True)
    item_name = models.CharField(max_length=140, blank=True)
    item_group = models.ForeignKey(ItemGroup, null=True, blank=True, on_delete=models.PROTECT, verbose_name="category")
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.PROTECT)
    stock_uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, verbose_name="stock unit")
    hsn_sac_code = models.CharField("HSN / SAC code", max_length=20, blank=True, help_text="Printed on invoices against each line.")
    description = models.TextField(blank=True)
    is_sales_item = models.BooleanField(default=True)
    is_purchase_item = models.BooleanField(default=True)
    is_batch_tracked = models.BooleanField(default=False)
    is_serial_tracked = models.BooleanField(default=False, help_text="Each unit carries its own serial number when it leaves.")
    warranty_period_months = models.PositiveIntegerField("standard warranty (months)", null=True, blank=True)
    valuation_method = models.CharField(max_length=20, choices=VALUATION, default="FIFO")
    safety_stock = models.DecimalField(max_digits=18, decimal_places=3, default=ZERO, help_text="Warn when a build would leave less than this.")
    is_main_product = models.BooleanField(default=False, help_text="Tick for a product built from raw materials listed below.")
    raw_material_count = models.PositiveIntegerField("raw materials used", default=0, editable=False)
    total_units = models.DecimalField("total units used", max_digits=18, decimal_places=3, default=ZERO, editable=False)
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["item_code"]

    def __str__(self):
        return f"{self.item_code}: {self.item_name}" if self.item_name and self.item_name != self.item_code else self.item_code

    def save(self, *args, **kwargs):
        if not self.item_name:
            self.item_name = self.item_code
        super().save(*args, **kwargs)

    def clean_children(self, tables):
        rows = tables.get("raw_materials")
        if rows is None:
            return
        if rows and not self.is_main_product:
            raise ValidationError({"raw_materials": "Only a main product lists raw materials. Tick Main Product first."})
        seen = set()
        for row in rows:
            material = row["item"]
            if material.pk == self.pk:
                raise ValidationError({"raw_materials": f"{self.item_code} cannot be one of its own raw materials."})
            if material.pk in seen:
                raise ValidationError({"raw_materials": f"{material.item_code} is listed twice; put the whole count on one line."})
            seen.add(material.pk)
            if not row.get("qty") or row["qty"] <= 0:
                raise ValidationError({"raw_materials": f"{material.item_code} needs a count of more than nothing."})
            if self.pk and self.pk in contained_in(material):
                raise ValidationError({"raw_materials": f"{material.item_code} already contains {self.item_code}, so this would loop."})

    def after_save(self):
        rows = list(self.raw_materials.all())
        self.raw_material_count, self.total_units = len(rows), sum((row.qty for row in rows), ZERO)
        Item.objects.filter(pk=self.pk).update(raw_material_count=self.raw_material_count, total_units=self.total_units)

    def info_panels(self):
        from .grouping import where_used

        used = where_used(self)
        if not used:
            return []
        return [{"title": "Where used", "lines": [
            f"{product.item_code} takes {num(total)}" + (f" ({num(direct)} direct, {num(total - direct)} through sub-groups)" if total != direct else "")
            for product, total, direct in used
        ]}]


def contained_in(item):
    """The ids of every item inside `item`, at any depth."""
    found, frontier = set(), {item.pk}
    while frontier:
        frontier = set(ItemRawMaterial.objects.filter(product_id__in=frontier).values_list("item_id", flat=True)) - found
        found |= frontier
    return found


class ItemRawMaterial(models.Model):
    """One raw material of a main product, and how many go into one."""

    product = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="raw_materials")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="used_in", verbose_name="raw material")
    qty = models.DecimalField("count", max_digits=18, decimal_places=3)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{num(self.qty)} x {self.item}"


Item.child_tables = {"raw_materials": (ItemRawMaterial, "product")}


class PriceList(Record):
    """FR-SALES-004."""

    price_list_name = models.CharField(max_length=140, unique=True)
    currency = models.CharField(max_length=3, default="INR")
    applies_to = models.CharField(max_length=10, choices=[("Selling", "Selling"), ("Buying", "Buying")])
    is_default = models.BooleanField(default=False)
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["price_list_name"]

    def __str__(self):
        return self.price_list_name


class ItemPrice(NumberedRecord):
    """FR-SALES-004. A main product's price can be its raw materials' cost
    from another list plus a margin, kept up to date as those prices move."""

    naming_pattern = "PRC-.######"

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="prices")
    price_list = models.ForeignKey(PriceList, on_delete=models.CASCADE, related_name="prices")
    uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, verbose_name="unit", help_text="Leave empty for the item's stock unit.")
    rate = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    valid_from = models.DateField(null=True, blank=True)
    valid_upto = models.DateField(null=True, blank=True)
    priced_from_materials = models.BooleanField(
        default=False, help_text="For a main product: price it from its raw materials plus the margin, instead of typing a rate.",
    )
    cost_price_list = models.ForeignKey(
        PriceList, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="raw material prices from",
    )
    margin_type = models.CharField(max_length=12, choices=[("Percentage", "Percentage"), ("Amount", "Amount")], default="Percentage")
    margin = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    material_cost = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    unpriced_materials = models.TextField("raw materials without a price", blank=True, editable=False)

    class Meta:
        ordering = ["item__item_code", "price_list__price_list_name"]

    def __str__(self):
        return f"{self.item.item_code} in {self.price_list}: {self.rate}"

    def clean(self):
        if self.valid_from and self.valid_upto and self.valid_upto < self.valid_from:
            raise ValidationError({"valid_upto": "A price cannot end before it starts."})
        if self.priced_from_materials:
            if not self.item.is_main_product:
                raise ValidationError({"priced_from_materials": "Only a main product is priced from its raw materials."})
            if not self.cost_price_list_id:
                raise ValidationError({"cost_price_list": "Say which list the raw material prices come from."})
        elif self.rate is None or self.rate < 0:
            raise ValidationError({"rate": "Enter a rate of zero or more."})

    def save(self, *args, **kwargs):
        if self.priced_from_materials:
            from .pricing import material_price

            self.material_cost, self.rate, missing = material_price(self)
            self.unpriced_materials = ", ".join(missing)
        super().save(*args, **kwargs)
        from .pricing import reprice_dependents

        reprice_dependents(self.item, self.price_list)


class Warehouse(Record):
    """FR-WH-001."""

    warehouse_name = models.CharField(max_length=140, unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children", verbose_name="parent warehouse")
    location = models.ForeignKey(Location, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["warehouse_name"]

    def __str__(self):
        return self.warehouse_name

    def clean(self):
        self.refuse_self_reference("parent")
        seen, above = {self.pk}, self.parent
        while above is not None:
            if above.pk in seen:
                raise ValidationError({"parent": "This would put the warehouse inside itself."})
            seen.add(above.pk)
            above = above.parent


class Bin(Record):
    """FR-WH-002. A place inside a warehouse."""

    bin_code = models.CharField(max_length=60, unique=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="bins")
    aisle = models.CharField(max_length=20, blank=True)
    rack = models.CharField(max_length=20, blank=True)
    shelf = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ["bin_code"]

    def __str__(self):
        return self.bin_code


class StockLedgerEntry(models.Model):
    """FR-INV-002. One movement in or out. Written only by stock.ledger;
    never edited or deleted -- a cancelled movement is reversed by a second
    entry and both are marked cancelled."""

    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    posting_date = models.DateField()
    voucher_type = models.CharField(max_length=60)
    voucher_no = models.CharField(max_length=60)
    actual_qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)
    rate = models.DecimalField(max_digits=18, decimal_places=4)
    value_change = models.DecimalField(max_digits=18, decimal_places=2)
    is_cancelled = models.BooleanField(default=False)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["posting_date", "id"]
        verbose_name_plural = "stock ledger entries"
        indexes = [models.Index(fields=["item", "warehouse", "posting_date"]), models.Index(fields=["voucher_type", "voucher_no"])]

    def __str__(self):
        return f"{self.voucher_no}: {num(self.actual_qty)} {self.item.item_code} @ {self.warehouse}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("A stock movement cannot be edited; cancel its document instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("A stock movement cannot be deleted; cancel its document instead.")


BUILD_LIFECYCLE = Lifecycle(initial="Draft", transitions={"Draft": ["Built", "Cancelled"], "Built": ["Cancelled"], "Cancelled": []})


class ProductBuild(NumberedRecord, StatusRecord):
    """FR-INV-002. Takes a main product's raw materials out of one warehouse
    and puts the product into another, at what the materials cost."""

    naming_pattern = "PB-.YYYY.-.####"
    lifecycle = BUILD_LIFECYCLE

    product = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+", verbose_name="main product")
    qty = models.DecimalField("quantity to build", max_digits=18, decimal_places=3)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=BUILD_LIFECYCLE.choices(), default="Draft", editable=False)
    posting_date = models.DateField("build date")
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+", verbose_name="raw materials from")
    target_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+", verbose_name="finished product to")
    total_material_cost = models.DecimalField("material cost", max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    unit_cost = models.DecimalField("cost per product built", max_digits=18, decimal_places=4, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code}: {num(self.qty)} x {self.product.item_code}" if self.code else str(self.product)

    def clean(self):
        if self.product_id and not self.product.is_main_product:
            raise ValidationError({"product": f"{self.product.item_code} is not a main product, so it has no raw materials to build from."})
        if self.qty is not None and self.qty <= 0:
            raise ValidationError({"qty": "Build at least one."})

    def can_delete(self):
        return self.status == "Draft"

    def needs(self):
        from .ledger import held

        return [
            (row.item, row.qty * self.qty, held(row.item, self.source_warehouse))
            for row in self.product.raw_materials.select_related("item")
        ]

    def warnings(self):
        if self.status != "Draft":
            return []
        return [
            f"{item.item_code}: {num(have - need)} left against safety stock {num(item.safety_stock)}"
            for item, need, have in self.needs()
            if need <= have and have - need < item.safety_stock
        ]

    def info_panels(self):
        if self.status != "Draft":
            return []
        return [{"title": "Raw materials needed", "lines": [
            f"{item.item_code}: needs {num(need)}, {num(have)} in {self.source_warehouse}" + ("  (short)" if need > have else "")
            for item, need, have in self.needs()
        ]}]

    def on_status_change(self, old, new):
        from . import ledger

        if new == "Built":
            self.total_material_cost, self.unit_cost = ledger.build(self)
        elif new == "Cancelled" and old == "Built":
            ledger.cancel("Product Build", self.code)

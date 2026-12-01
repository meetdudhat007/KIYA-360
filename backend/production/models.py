"""Manufacturing and material planning -- step 8 of docs/rebuild/00-plan.md.

Ported from the Frappe build's Manufacturing and MRP modules (DEC-040,
U. Production). A work order reaching Completed takes its BOM's materials
out at FIFO cost and brings the finished item in at their total cost; it is
refused, with nothing moved, if anything is short. It writes no ledger
entry, because materials and finished goods are both Stock In Hand.
Cancelling puts the materials back unless the finished goods have gone.
Labour and overhead are not added to the cost (not built in Frappe either).
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord
from masters.models import UOM
from sales.models import SalesOrder
from stock import ledger
from stock.models import Item, Warehouse, num

ZERO = Decimal("0")


class BOM(NumberedRecord):
    """FR-MFG-001. What makes `quantity` of an item."""

    naming_pattern = "BOM-.YYYY.-.####"

    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="boms")
    quantity = models.DecimalField(max_digits=18, decimal_places=3, default=Decimal("1"), help_text="How many this list of materials makes.")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    version = models.CharField(max_length=40, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["item__item_code", "-created_at"]
        verbose_name = "BOM"

    def __str__(self):
        return f"{self.code} - {self.item.item_code}" if self.code else str(self.item)

    def clean(self):
        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError({"quantity": "A BOM makes more than nothing."})

    def clean_children(self, tables):
        rows = tables.get("items")
        if rows is None:
            if self.pk is None:
                raise ValidationError({"items": "List at least one material."})
            return
        if not rows:
            raise ValidationError({"items": "List at least one material."})
        for row in rows:
            if row["item"].pk == self.item_id:
                raise ValidationError({"items": f"{row['item'].item_code} cannot be a material of itself."})
            if not row.get("qty") or row["qty"] <= 0:
                raise ValidationError({"items": f"{row['item'].item_code} needs a quantity of more than nothing."})

    def materials_for(self, qty):
        return [(row.item, (row.qty * qty / self.quantity).quantize(Decimal("0.001"))) for row in self.items.select_related("item")]


class BOMItem(models.Model):
    bom = models.ForeignKey(BOM, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)
    uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="unit")

    class Meta:
        ordering = ["idx", "id"]


BOM.child_tables = {"items": (BOMItem, "bom")}


WORK_ORDER = Lifecycle(initial="Not Started", transitions={
    "Not Started": ["In Process", "Cancelled"],
    "In Process": ["Completed", "Stopped", "Cancelled"],
    "Stopped": ["In Process", "Cancelled"],
    "Completed": ["Cancelled"],
    "Cancelled": [],
})


class WorkOrder(NumberedRecord, StatusRecord):
    """FR-MFG-002."""

    naming_pattern = "WO-.YYYY.-.####"
    lifecycle = WORK_ORDER

    production_item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    bom = models.ForeignKey(BOM, on_delete=models.PROTECT, related_name="+", verbose_name="BOM")
    qty_to_produce = models.DecimalField(max_digits=18, decimal_places=3)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=20, choices=WORK_ORDER.choices(), default="Not Started", editable=False)
    posting_date = models.DateField(null=True, blank=True, help_text="When production was completed; today if empty.")
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+", verbose_name="raw materials from")
    target_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+", verbose_name="finished goods to")
    sales_order = models.ForeignKey(SalesOrder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    routing_sequence = models.TextField(blank=True)
    assigned_workstations = models.TextField(blank=True)
    total_material_cost = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    produced_unit_cost = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code}: {num(self.qty_to_produce)} x {self.production_item.item_code}" if self.code else "New work order"

    def clean(self):
        if self.bom_id and self.production_item_id and self.bom.item_id != self.production_item_id:
            raise ValidationError({"bom": f"{self.bom} makes {self.bom.item.item_code}, not {self.production_item.item_code}."})
        if self.qty_to_produce is not None and self.qty_to_produce <= 0:
            raise ValidationError({"qty_to_produce": "Produce more than nothing."})

    def info_panels(self):
        if self.pk and self.status == "Completed":
            return [{"title": "Materials used", "lines": [
                f"{row.item.item_code}: {num(row.required_qty)} at {row.valuation_rate} = {row.cost_amount}"
                for row in self.materials.select_related("item")
            ]}]
        if not self.pk or self.status == "Cancelled":
            return []
        return [{"title": "Materials needed", "lines": [
            f"{item.item_code}: needs {num(need)}, {num(ledger.held(item, self.source_warehouse))} in {self.source_warehouse}"
            for item, need in self.bom.materials_for(self.qty_to_produce)
        ]}]

    def on_status_change(self, old, new):
        if new == "Completed":
            self._complete()
        elif new == "Cancelled" and old == "Completed":
            if ledger.held(self.production_item, self.target_warehouse) < self.qty_to_produce:
                raise ValidationError(f"The goods {self.code} made have already gone from {self.target_warehouse}, so it cannot be cancelled.")
            ledger.cancel("Work Order", self.code)

    @transaction.atomic
    def _complete(self):
        when = self.posting_date or timezone.localdate()
        needs = self.bom.materials_for(self.qty_to_produce)
        short = [f"{item.item_code} needs {num(need)}, has {num(ledger.held(item, self.source_warehouse))}"
                 for item, need in needs if need > ledger.held(item, self.source_warehouse)]
        if short:
            raise ValidationError(f"Not enough in {self.source_warehouse}: " + "; ".join(short) + ". Nothing was moved.")
        self.materials.all().delete()
        total = ZERO
        for index, (item, need) in enumerate(needs):
            entry = ledger.issue(item, self.source_warehouse, need, "Work Order", self.code, when)
            cost = -entry.value_change
            total += cost
            self.materials.create(idx=index, item=item, required_qty=need, valuation_rate=entry.rate, cost_amount=cost)
        unit = (total / self.qty_to_produce).quantize(Decimal("0.0001"))
        ledger.receive(self.production_item, self.target_warehouse, self.qty_to_produce, unit, "Work Order", self.code, when)
        self.total_material_cost, self.produced_unit_cost, self.posting_date = total, unit, when


class WorkOrderItem(models.Model):
    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="materials")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    required_qty = models.DecimalField(max_digits=18, decimal_places=3)
    valuation_rate = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    cost_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["idx", "id"]


class MaterialPlan(NumberedRecord):
    """FR-MRP-001. What a sales order needs made, against what is held."""

    naming_pattern = "MRP-.YYYY.-.####"

    title = models.CharField(max_length=140)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    sales_order = models.ForeignKey(SalesOrder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    bom = models.ForeignKey(BOM, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", verbose_name="BOM")
    plan_qty = models.DecimalField("quantity to plan for", max_digits=18, decimal_places=3, null=True, blank=True,
                                   help_text="Left empty: what the sales order asks of the BOM's item.")
    plan_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title

    def info_panels(self):
        return [{"title": "Plan", "lines": [
            f"{row.item.item_code}: needs {num(row.required_qty)}, holds {num(row.on_hand_qty)}"
            + (f", short {num(row.shortage_qty)}" if row.shortage_qty else ", enough")
            for row in self.items.select_related("item")
        ]}] if self.pk and self.bom_id else []

    def after_save(self):
        """Re-plan every save: required from the BOM, against all stock held."""
        self.items.all().delete()
        if not self.bom_id:
            return
        qty = self.plan_qty
        if qty is None and self.sales_order_id:
            qty = sum((line.qty for line in self.sales_order.items.filter(item=self.bom.item)), ZERO)
        for index, (item, need) in enumerate(self.bom.materials_for(qty or Decimal("1"))):
            have = ledger.held(item)
            self.items.create(idx=index, item=item, required_qty=need, on_hand_qty=have, shortage_qty=max(need - have, ZERO),
                              required_by=self.plan_date)


class MaterialPlanItem(models.Model):
    plan = models.ForeignKey(MaterialPlan, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    required_qty = models.DecimalField(max_digits=18, decimal_places=3)
    on_hand_qty = models.DecimalField(max_digits=18, decimal_places=3)
    shortage_qty = models.DecimalField(max_digits=18, decimal_places=3)
    required_by = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{self.item.item_code}: short {num(self.shortage_qty)}"

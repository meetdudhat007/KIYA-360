"""After-sale service -- step 9 of docs/rebuild/00-plan.md.

Ported from the Frappe build's Asset Management and Maintenance modules
(V. After-sale service). An Asset here is a unit installed at a customer's
site, not the business's own fixed asset: it is never depreciated.

- A serial-tracked item dispatched on a delivery note registers one asset per
  serial number (units.py). Commissioning needs a date and drafts the maker's
  warranty from the item's warranty months.
- What a unit's agreements cover is judged from contract dates on the day the
  fault was reported (entitlement.py); a warranty wins over a paid contract.
- A field work order reaching Work Complete takes its spare parts out of
  stock: warranty parts are charged to Warranty Expense, the rest to Cost of
  Goods Sold (DEC-041). Labour and travel move nothing until invoiced.
"""

import calendar
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord
from crm.models import Customer
from finance import gl
from finance.models import PostedDocument
from sales.models import DeliveryNote, SalesInvoice, SalesOrder
from stock import ledger
from stock.models import Item, Warehouse, num

ZERO = Decimal("0")
COMMISSIONED = "Commissioned / Operational"
RETIRED = ("Decommissioned", "Scrapped")


def add_months(day, months):
    month = day.month - 1 + months
    year, month = day.year + month // 12, month % 12 + 1
    return day.replace(year=year, month=month, day=min(day.day, calendar.monthrange(year, month)[1]))


ASSET = Lifecycle(initial="Registered", transitions={
    "Registered": [COMMISSIONED, "Scrapped"],
    COMMISSIONED: ["Decommissioned", "Degraded / Limited", "Under Maintenance"],
    "Under Maintenance": [COMMISSIONED, "Decommissioned", "Degraded / Limited"],
    "Degraded / Limited": ["Decommissioned", "Under Maintenance"],
    "Decommissioned": ["Scrapped"],
    "Scrapped": [],
})


class Asset(NumberedRecord, StatusRecord):
    """FR-AST-001..003. A unit sold and still serviced (the installed base)."""

    naming_pattern = "AST-.YYYY.-.####"
    lifecycle = ASSET

    asset_name = models.CharField("asset name / model", max_length=140)
    asset_identifier = models.CharField("asset / machine identifier", max_length=140, blank=True)
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    serial_number = models.CharField(max_length=140, blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    parent_asset = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="parts",
                                     verbose_name="parent equipment")
    iot_identifier = models.CharField("MAC / IoT identifier", max_length=140, blank=True)
    commissioning_date = models.DateField(null=True, blank=True, help_text="The day it was installed and handed over; the warranty runs from it.")
    status = models.CharField(max_length=30, choices=ASSET.choices(), default="Registered", editable=False)
    delivery_note = models.ForeignKey(DeliveryNote, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="delivered on")
    sales_order = models.ForeignKey(SalesOrder, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    site_address = models.TextField("installation site address", blank=True)
    site_contact_person = models.CharField(max_length=140, blank=True)
    operating_parameters = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        name = f"{self.asset_name} {self.serial_number}".strip()
        return f"{self.code} - {name}" if self.code else name

    def clean(self):
        self.refuse_self_reference("parent_asset")
        if self.item_id and self.serial_number:
            clash = Asset.objects.filter(item_id=self.item_id, serial_number=self.serial_number).exclude(pk=self.pk).first()
            if clash:
                raise ValidationError({"serial_number": f"{self.item.item_code} serial {self.serial_number} is already registered as {clash.code}. "
                                                        "One unit needs one record, or its history would split in two."})

    def on_status_change(self, old, new):
        if new != COMMISSIONED:
            return
        if not self.commissioning_date:
            raise ValidationError("Enter the commissioning date first: the day the unit was installed and handed over.")
        if self.delivery_note_id and self.commissioning_date < self.delivery_note.delivery_note_date:
            raise ValidationError(f"The commissioning date is before the unit was dispatched on {self.delivery_note.delivery_note_date:%d-%m-%Y}.")
        if old == "Registered":
            self.draft_warranty()

    def draft_warranty(self):
        """The maker's warranty, drafted for someone to tick what it covers and put in force."""
        months = self.item.warranty_period_months if self.item_id else None
        if not months or ServiceContract.objects.filter(asset=self, contract_type="Standard Warranty").exists():
            return None
        start = self.commissioning_date
        return ServiceContract.objects.create(asset=self, company=self.company, contract_type="Standard Warranty",
                                              start_date=start, end_date=add_months(start, months) - timedelta(days=1))

    def info_panels(self):
        if not self.pk:
            return []
        from .history import history

        events, totals = history(self)
        return [
            {"title": "History", "lines": events or ["Nothing recorded yet."]},
            {"title": "Totals", "lines": totals},
        ]


ACTIVE, EXPIRING, EXPIRED = "Active / In Coverage", "Expiring Soon", "Expired"
CONTRACT = Lifecycle(initial="Draft", transitions={
    "Draft": [ACTIVE, "Voided / Terminated"],
    ACTIVE: [EXPIRED, EXPIRING, "Voided / Terminated"],
    EXPIRING: [EXPIRED, "Voided / Terminated"],
    EXPIRED: [],
    "Voided / Terminated": [],
})
WARRANTY_TYPES = ("Standard Warranty", "Extended Warranty")


class ServiceContract(NumberedRecord, StatusRecord):
    """FR-AST-003 / FR-MFS-006. Cover is read from its dates (entitlement.py)."""

    naming_pattern = "SC-.YYYY.-.####"
    lifecycle = CONTRACT

    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="contracts")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 help_text="Taken from the asset when left empty.")
    contract_type = models.CharField(max_length=30, choices=[(t, t) for t in ("Standard Warranty", "Extended Warranty", "AMC", "CMC")])
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    sla_tier = models.CharField("SLA tier", max_length=140, blank=True)
    status = models.CharField(max_length=30, choices=CONTRACT.choices(), default="Draft", editable=False)
    parts_covered = models.BooleanField(default=False)
    labor_covered = models.BooleanField("labour covered", default=False)
    travel_covered = models.BooleanField(default=False)
    exclusions = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.contract_type}" if self.code else self.contract_type

    def save(self, *args, **kwargs):
        if not self.customer_id and self.asset_id:
            self.customer_id = self.asset.customer_id
        super().save(*args, **kwargs)

    def clean(self):
        if self.start_date and self.end_date and self.end_date <= self.start_date:
            raise ValidationError({"end_date": "A contract must end after it begins."})

    def on_status_change(self, old, new):
        if new == ACTIVE and not (self.start_date and self.end_date):
            raise ValidationError("Enter the start and end dates before putting this cover in force.")


REQUEST = Lifecycle(initial="Logged / Open", transitions={
    "Logged / Open": ["Cancelled", "Triaged"],
    "Triaged": ["Cancelled", "Dispatched / Scheduled", "Resolved"],
    "Dispatched / Scheduled": ["Cancelled", "Work In Progress"],
    "Work In Progress": ["Resolved"],
    "Resolved": ["Closed"],
    "Closed": [],
    "Cancelled": [],
})
REQUEST_FINISHED = ("Resolved", "Closed", "Cancelled")


class ServiceRequest(NumberedRecord, StatusRecord):
    """FR-MFS-004. The customer's call, with the cover on the day it came in."""

    naming_pattern = "SR-.YYYY.-.####"
    lifecycle = REQUEST

    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="requests", verbose_name="installed asset")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 help_text="Taken from the asset when left empty.")
    request_timestamp = models.DateTimeField(null=True, blank=True, help_text="Now, when left empty.")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    fault_symptom_code = models.CharField(max_length=140, blank=True)
    priority = models.CharField("urgency / priority", max_length=140, blank=True)
    status = models.CharField(max_length=30, choices=REQUEST.choices(), default="Logged / Open", editable=False)
    contact_details = models.CharField(max_length=140, blank=True)
    warranty_status = models.CharField("warranty / contract cover", max_length=140, blank=True, editable=False)
    covering_contract = models.ForeignKey(ServiceContract, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False)
    problem_description = models.TextField()
    site_access_constraints = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.asset.asset_name}" if self.code else "New service request"

    def clean(self):
        if not self.asset_id:
            return
        if self.asset.status in RETIRED:
            raise ValidationError({"asset": f"{self.asset.code} is {self.asset.status} and no longer in service."})
        if self.customer_id and self.asset.customer_id and self.customer_id != self.asset.customer_id:
            raise ValidationError({"customer": f"{self.asset.code} belongs to {self.asset.customer}, not {self.customer}. "
                                               "Log the request against the customer who owns the unit."})

    def save(self, *args, **kwargs):
        from . import entitlement

        self.request_timestamp = self.request_timestamp or timezone.now()
        if not self.customer_id:
            self.customer_id = self.asset.customer_id
        self.warranty_status, self.covering_contract = entitlement.summary(self.asset, timezone.localdate(self.request_timestamp))
        super().save(*args, **kwargs)


DISPATCH = Lifecycle(initial="Unassigned", transitions={
    "Unassigned": ["Assigned"],
    "Assigned": ["Dispatched / En Route", "Reassigned", "Rescheduled"],
    "Dispatched / En Route": ["On Site", "Reassigned", "Rescheduled"],
    "On Site": ["Rescheduled", "Work Started"],
    "Work Started": [],
    "Reassigned": ["Assigned"],
    "Rescheduled": ["Assigned"],
})


def active_technician(user):
    if user is not None and not user.is_active:
        raise ValidationError({"assigned_technician": f"{user} is a disabled login and cannot be sent to a site."})


class ServiceDispatch(NumberedRecord, StatusRecord):
    """FR-MFS-007. Sending an engineer to a request."""

    naming_pattern = "DSP-.YYYY.-.####"
    lifecycle = DISPATCH

    service_request = models.ForeignKey(ServiceRequest, on_delete=models.PROTECT, related_name="dispatches")
    assigned_technician = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    scheduled_datetime = models.DateTimeField("scheduled appointment", null=True, blank=True)
    required_competencies = models.TextField(blank=True)
    status = models.CharField(max_length=30, choices=DISPATCH.choices(), default="Unassigned", editable=False)
    site_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    site_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "service dispatches"

    def __str__(self):
        return f"{self.code} - {self.service_request.code}" if self.code else "New dispatch"

    def clean(self):
        active_technician(self.assigned_technician if self.assigned_technician_id else None)


class MaintenanceSchedule(NumberedRecord):
    """FR-MFS-003. Visits to one unit every so many days."""

    naming_pattern = "MS-.YYYY.-.####"

    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="schedules")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                 help_text="Taken from the asset when left empty.")
    service_contract = models.ForeignKey(ServiceContract, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    trigger_type = models.CharField(max_length=20, choices=[("Calendar Days", "Calendar Days")], default="Calendar Days")
    trigger_value = models.PositiveIntegerField("interval (days)")
    next_due_date = models.DateField("next visit due", null=True, blank=True)
    last_done_date = models.DateField("last visit", null=True, blank=True, editable=False)
    tasks = models.TextField("maintenance tasks / checklist", blank=True)

    class Meta:
        ordering = ["next_due_date", "-created_at"]

    def __str__(self):
        return f"{self.code} - {self.asset.asset_name}" if self.code else "New schedule"

    def clean(self):
        if not self.trigger_value:
            raise ValidationError({"trigger_value": "Say how many days apart the visits are."})
        if self.asset_id and self.asset.status in RETIRED:
            raise ValidationError({"asset": f"{self.asset.code} is {self.asset.status} and needs no visits."})

    def save(self, *args, **kwargs):
        if not self.customer_id and self.asset_id:
            self.customer_id = self.asset.customer_id
        super().save(*args, **kwargs)

    def refresh(self, done=None, gone=None):
        """Last visit from the completed preventive jobs, and the next one an interval on.
        `done` / `gone` is a job being completed / cancelled right now."""
        jobs = FieldWorkOrder.objects.filter(maintenance_schedule=self, work_type=PREVENTIVE, status__in=DONE)
        if gone is not None:
            jobs = jobs.exclude(pk=gone.pk)
        dates = [job.posting_date for job in jobs if job.posting_date and (done is None or job.pk != done.pk)]
        if done is not None:
            dates.append(done.posting_date)
        self.last_done_date = max(dates) if dates else None
        if self.last_done_date:
            self.next_due_date = self.last_done_date + timedelta(days=self.trigger_value)
        MaintenanceSchedule.objects.filter(pk=self.pk).update(last_done_date=self.last_done_date, next_due_date=self.next_due_date)


PREVENTIVE = "Preventive Maintenance"
OPEN = ("Scheduled", "In Progress", "Pending Parts / On Hold")
DONE = ("Work Complete", "Customer Signed Off", "Closed")
#: What may still be written once the parts have left stock.
AFTER_WORK = ("customer_signature", "findings")
JOB = Lifecycle(initial="Scheduled", transitions={
    "Scheduled": ["Cancelled", "In Progress"],
    "In Progress": ["Cancelled", "Pending Parts / On Hold", "Work Complete"],
    "Pending Parts / On Hold": ["Cancelled", "In Progress"],
    "Work Complete": ["Cancelled", "Customer Signed Off"],
    "Customer Signed Off": ["Cancelled", "Closed"],
    "Closed": [],
    "Cancelled": [],
})
PART, LABOUR, TRAVEL = "Spare Part", "Labour", "Travel"
BILLABLE, WARRANTY, CONTRACT_COVERED = "Billable to Customer", "Warranty Covered", "Contract Covered"


class FieldWorkOrder(NumberedRecord, PostedDocument):
    """FR-MFS-002 / 005 / 007. A job on an installed unit. Separate from the
    manufacturing work order on purpose."""

    naming_pattern = "FWO-.YYYY.-.####"
    lifecycle = JOB
    # At Work Complete only the signature and findings may still change (clean).
    draft_statuses = OPEN + ("Work Complete",)

    work_type = models.CharField(max_length=30, choices=[(t, t) for t in ("Installation", PREVENTIVE, "Breakdown Repair")])
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name="jobs")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+", editable=False)
    service_request = models.ForeignKey(ServiceRequest, null=True, blank=True, on_delete=models.PROTECT, related_name="jobs")
    maintenance_schedule = models.ForeignKey(MaintenanceSchedule, null=True, blank=True, on_delete=models.PROTECT, related_name="jobs")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=JOB.choices(), default="Scheduled", editable=False)
    posting_date = models.DateField("work date", null=True, blank=True, help_text="Today when the work is completed, if empty.")
    assigned_technician = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    planned_start = models.DateTimeField(null=True, blank=True)
    planned_end = models.DateTimeField(null=True, blank=True)
    actual_labor_hours = models.DecimalField("actual labour hours", max_digits=8, decimal_places=2, null=True, blank=True)
    travel_hours = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    sop = models.TextField("standard operating procedures", blank=True)
    findings = models.TextField("findings / action notes", blank=True)
    customer_signature = models.CharField(max_length=140, blank=True, help_text="Who signed for the work on the customer's side.")
    warranty_entitlement = models.BooleanField("under cover", default=False, editable=False)
    covering_contract = models.ForeignKey(ServiceContract, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False)
    parts_warehouse = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="spare parts from")
    parts_cost = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    sales_invoice = models.ForeignKey(SalesInvoice, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
                                      editable=False, verbose_name="service invoice")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.work_type}" if self.code else "New field work order"

    def can_delete(self):
        return self.pk is None or self.status in OPEN

    def save(self, *args, **kwargs):
        if self.asset_id:
            self.customer_id = self.asset.customer_id
        super().save(*args, **kwargs)

    def clean(self):
        if self.pk and self.status == "Work Complete":
            before = FieldWorkOrder.objects.get(pk=self.pk)
            changed = [field.verbose_name for field in self._meta.concrete_fields
                       if field.editable and field.name not in AFTER_WORK and getattr(before, field.attname) != getattr(self, field.attname)]
            if changed:
                raise ValidationError(f"The work is complete and its parts have left stock; only the signature and findings can change ({', '.join(changed)}).")
        active_technician(self.assigned_technician if self.assigned_technician_id else None)
        if self.service_request_id and self.asset_id and self.service_request.asset_id != self.asset_id:
            raise ValidationError({"service_request": f"{self.service_request.code} was raised for {self.service_request.asset.code}, not this asset."})
        if self.maintenance_schedule_id and self.asset_id and self.maintenance_schedule.asset_id != self.asset_id:
            raise ValidationError({"maintenance_schedule": f"{self.maintenance_schedule.code} is another asset's schedule."})
        if self.planned_start and self.planned_end and self.planned_end <= self.planned_start:
            raise ValidationError({"planned_end": "The planned end is not after the planned start."})

    def clean_children(self, tables):
        rows = tables.get("items")
        if rows is None:
            return
        if self.pk and self.status == "Work Complete":
            before = [(row.line_type, row.item_id, row.qty) for row in self.items.all()]
            if before != [(row["line_type"], row["item"].pk, row["qty"]) for row in rows]:
                raise ValidationError({"items": "The work is complete; its parts and charges can no longer change."})
            return
        for row in rows:
            if row.get("qty") is None or row["qty"] <= 0:
                raise ValidationError({"items": f"{row['item'].item_code}: the quantity must be more than nothing."})

    def cover_date(self):
        if self.service_request_id and self.service_request.request_timestamp:
            return timezone.localdate(self.service_request.request_timestamp)
        return self.posting_date or timezone.localdate()

    def after_save(self):
        if self.status in OPEN:
            self.apply_cover()

    def apply_cover(self):
        """Each line's cover from the unit's agreements on the cover date; never typed."""
        from . import entitlement

        contracts = entitlement.contracts_on(self.asset, self.cover_date())
        self.covering_contract = contracts[0] if contracts else None
        self.warranty_entitlement = bool(contracts)
        FieldWorkOrder.objects.filter(pk=self.pk).update(covering_contract=self.covering_contract, warranty_entitlement=self.warranty_entitlement)
        for row in self.items.all():
            cover = entitlement.cover_for(row.line_type, contracts)
            if row.coverage != cover:
                FieldWorkOrderItem.objects.filter(pk=row.pk).update(coverage=cover)

    def parts(self):
        return [row for row in self.items.select_related("item") if row.line_type == PART]

    def on_status_change(self, old, new):
        if new == "Work Complete":
            self._complete()
        elif new == "Customer Signed Off" and not self.customer_signature.strip():
            raise ValidationError("Record who signed for the work on the customer's side first.")
        elif new == "Cancelled":
            if self.sales_invoice_id and self.sales_invoice.status != "Cancelled":
                raise ValidationError(f"This job is billed on {self.sales_invoice.code}. Cancel that invoice first.")
            if old in DONE:
                ledger.cancel("Field Work Order", self.code)
                gl.cancel("Field Work Order", self.code)
        if self.maintenance_schedule_id and self.work_type == PREVENTIVE and new in ("Work Complete", "Cancelled"):
            self.maintenance_schedule.refresh(done=self if new == "Work Complete" else None, gone=self if new == "Cancelled" else None)

    @transaction.atomic
    def _complete(self):
        if not self.actual_labor_hours or self.actual_labor_hours <= 0:
            raise ValidationError("Record the hours spent on the job before marking the work complete.")
        self.posting_date = self.posting_date or timezone.localdate()
        self.apply_cover()
        parts = self.parts()
        if not parts:
            return
        if not self.parts_warehouse_id:
            raise ValidationError("Say which store or van the spare parts came from (Spare parts from).")
        needed = {}
        for row in parts:
            needed[row.item] = needed.get(row.item, ZERO) + row.qty
        short = [f"{item.item_code} needs {num(qty)}, has {num(ledger.held(item, self.parts_warehouse))}"
                 for item, qty in needed.items() if qty > ledger.held(item, self.parts_warehouse)]
        if short:
            raise ValidationError(f"Not enough in {self.parts_warehouse}: " + "; ".join(short) + ".")
        warranty = other = ZERO
        for row in parts:
            entry = ledger.issue(row.item, self.parts_warehouse, row.qty, "Field Work Order", self.code, self.posting_date,
                                 remarks=f"Used on {self.code} for {self.asset.code}")
            row.valuation_rate, row.stock_value = entry.rate, -entry.value_change
            row.save(update_fields=["valuation_rate", "stock_value"])
            if row.coverage == WARRANTY:
                warranty += row.stock_value
            else:
                other += row.stock_value
        self.parts_cost = warranty + other
        if not self.parts_cost:
            return
        books = gl.books(self.company)
        lines = []
        if warranty:
            lines.append(gl.Line(gl.default(self.company, "warranty_expense", "warranty expense"), debit=warranty,
                                 cost_center=books.cost_center, remarks="Spare parts given under warranty"))
        if other:
            lines.append(gl.Line(gl.default(self.company, "cogs", "cost of goods sold"), debit=other,
                                 cost_center=books.cost_center, remarks="Spare parts used"))
        lines.append(gl.Line(gl.default(self.company, "stock", "stock in hand"), credit=self.parts_cost))
        gl.post("Field Work Order", self.code, self.company, self.posting_date, lines)


class FieldWorkOrderItem(models.Model):
    work_order = models.ForeignKey(FieldWorkOrder, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    line_type = models.CharField("type", max_length=20, choices=[(t, t) for t in (PART, LABOUR, TRAVEL)])
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)
    coverage = models.CharField("cover", max_length=30, default=BILLABLE, editable=False)
    valuation_rate = models.DecimalField("cost", max_digits=18, decimal_places=4, null=True, blank=True, editable=False)
    stock_value = models.DecimalField("cost total", max_digits=18, decimal_places=2, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["idx", "id"]


FieldWorkOrder.child_tables = {"items": (FieldWorkOrderItem, "work_order")}

"""Procure to pay -- step 7 of docs/rebuild/00-plan.md.

Suppliers, sourcing, requisitions, requests for quotation, supplier
quotations, purchase orders, goods receipts, putaway, supplier bills and
debit notes, ported from the Frappe build's Procurement, Supplier Management
and Finance modules with their lifecycles (03-lifecycles.md).

A purchase order posts nothing. A goods receipt puts only what was accepted
into stock, valued, owed to Stock Received But Not Billed (DEC-030); goods
turned away at the gate never enter stock. The supplier's bill clears what
the receipt put there, shows any difference, records the supplier's own tax
figure as recoverable and expenses freight (DEC-020, DEC-033; P. Procure to
Pay).
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord, Record
from finance.models import PostedDocument, TaxTemplate
from masters.models import UOM
from sales import pricing
from stock.models import Bin, Item, PriceList, Warehouse, num

ZERO = Decimal("0")


def money(**extra):
    return models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, **extra)


def lines_required(record, tables, name="items"):
    rows = tables.get(name)
    if rows is None:
        if record.pk is None:
            raise ValidationError({name: "Add at least one line."})
        return None
    if not rows:
        raise ValidationError({name: "Add at least one line."})
    return rows


class SupplierGroup(Record):
    supplier_group_name = models.CharField(max_length=140, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    is_group = models.BooleanField(default=False)

    class Meta:
        ordering = ["supplier_group_name"]

    def __str__(self):
        return self.supplier_group_name

    def clean(self):
        from crm.models import TreeRecord

        TreeRecord.clean(self)


SUPPLIER = Lifecycle(initial="Prospect / Draft", transitions={
    "Prospect / Draft": ["Under Compliance Review"],
    "Under Compliance Review": ["Approved / Active", "Deactivated / Blacklisted"],
    "Approved / Active": ["Suspended / On Hold", "Deactivated / Blacklisted"],
    "Suspended / On Hold": ["Approved / Active", "Deactivated / Blacklisted"],
    "Deactivated / Blacklisted": [],
})


class Supplier(Record, StatusRecord):
    """FR-PROC-001. Only an approved supplier is ordered from."""

    lifecycle = SUPPLIER

    supplier_name = models.CharField(max_length=140, unique=True)
    trade_name = models.CharField(max_length=140, blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    supplier_group = models.ForeignKey(SupplierGroup, null=True, blank=True, on_delete=models.PROTECT)
    supplier_classification = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=30, choices=SUPPLIER.choices(), default="Prospect / Draft", editable=False)
    tax_registration_number = models.CharField("GSTIN", max_length=20, blank=True)
    default_currency = models.CharField(max_length=3, default="INR")
    payment_terms = models.TextField(blank=True)
    corporate_address = models.TextField(blank=True)
    contact_person = models.CharField(max_length=140, blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    contact_email = models.EmailField(blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    bank_ifsc = models.CharField("IFSC", max_length=20, blank=True)
    bank_swift = models.CharField("SWIFT", max_length=20, blank=True)
    bank_iban = models.CharField("IBAN", max_length=40, blank=True)

    class Meta:
        ordering = ["supplier_name"]

    def __str__(self):
        return self.supplier_name


SOURCING = Lifecycle(initial="Initiated", transitions={
    "Initiated": ["Supplier Discovery", "Rejected / Ineligible"],
    "Supplier Discovery": ["Evaluation / Auditing", "Rejected / Ineligible"],
    "Evaluation / Auditing": ["Qualified", "Rejected / Ineligible"],
    "Qualified": [], "Rejected / Ineligible": [],
})


class SourcingProject(NumberedRecord, StatusRecord):
    """DR-P2P-001."""

    naming_pattern = "SRC-.YYYY.-.####"
    lifecycle = SOURCING

    title = models.CharField(max_length=140)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=SOURCING.choices(), default="Initiated", editable=False)
    commodity_categories = models.TextField(blank=True)
    estimated_annual_spend = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    technical_capability_criteria = models.TextField(blank=True)
    quality_certification_requirements = models.TextField(blank=True)
    geographical_constraints = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title


class PurchaseRequisition(NumberedRecord):
    """DR-P2P-002. What somebody needs bought."""

    naming_pattern = "PR-.YYYY.-.####"

    title = models.CharField(max_length=140)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    required_by = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title

    def clean_children(self, tables):
        lines_required(self, tables)


class PurchaseRequisitionItem(models.Model):
    requisition = models.ForeignKey(PurchaseRequisition, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)
    required_by = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["idx", "id"]


PurchaseRequisition.child_tables = {"items": (PurchaseRequisitionItem, "requisition")}


RFQ = Lifecycle(initial="Draft", transitions={
    "Draft": ["Published / Sent", "Cancelled"],
    "Published / Sent": ["Bidding Open", "Cancelled"],
    "Bidding Open": ["Bidding Closed", "Cancelled"],
    "Bidding Closed": ["Evaluated", "Cancelled"],
    "Evaluated": [], "Cancelled": [],
})


class RequestForQuotation(NumberedRecord, StatusRecord):
    """DR-P2P-003."""

    naming_pattern = "RFQ-.YYYY.-.####"
    lifecycle = RFQ

    title = models.CharField(max_length=140)
    requisition = models.ForeignKey(PurchaseRequisition, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=20, choices=RFQ.choices(), default="Draft", editable=False)
    bid_closing_date = models.DateField(null=True, blank=True)
    delivery_deadline = models.DateField(null=True, blank=True)
    technical_drawings_boq = models.TextField("technical drawings / BOQ", blank=True)
    terms_and_conditions = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "request for quotation"
        verbose_name_plural = "requests for quotation"

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title


class RFQSupplier(models.Model):
    rfq = models.ForeignKey(RequestForQuotation, on_delete=models.CASCADE, related_name="suppliers")
    idx = models.PositiveIntegerField(default=0)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="+")
    responded = models.BooleanField(default=False)

    class Meta:
        ordering = ["idx", "id"]


class RFQItem(models.Model):
    rfq = models.ForeignKey(RequestForQuotation, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)

    class Meta:
        ordering = ["idx", "id"]


RequestForQuotation.child_tables = {"suppliers": (RFQSupplier, "rfq"), "items": (RFQItem, "rfq")}


class BuyingDocument(NumberedRecord, PostedDocument):
    """What a priced buying document has; totals from its lines."""

    price_side = "Buying"

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    currency = models.CharField(max_length=3, default="INR")
    net_total = money(editable=False)
    grand_total = money(editable=False)
    payment_terms = models.TextField(blank=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.supplier}" if self.code else "New"


class BuyingLine(models.Model):
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3, default=Decimal("1"))
    rate = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, editable=False)

    class Meta:
        abstract = True
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{num(self.qty)} x {self.item.item_code}"


SUPPLIER_QUOTATION = Lifecycle(initial="Draft / Received", transitions={
    "Draft / Received": ["Under Evaluation"],
    "Under Evaluation": ["Shortlisted", "Rejected", "Expired"],
    "Shortlisted": ["Awarded", "Rejected", "Expired"],
    "Awarded": [], "Rejected": [], "Expired": [],
})


class SupplierQuotation(BuyingDocument):
    """DR-P2P-004. The supplier's own prices, which an order made from it
    keeps rather than re-pricing from a list (O. Pricing)."""

    naming_pattern = "SQ-.YYYY.-.####"
    lifecycle = SUPPLIER_QUOTATION
    draft_statuses = tuple(SUPPLIER_QUOTATION.states)

    rfq = models.ForeignKey(RequestForQuotation, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", verbose_name="RFQ")
    status = models.CharField(max_length=20, choices=SUPPLIER_QUOTATION.choices(), default="Draft / Received", editable=False)
    valid_till = models.DateField(null=True, blank=True)
    technical_score = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    taxes = models.TextField(blank=True, help_text="Tax as the supplier stated it.")

    def clean_children(self, tables):
        rows = lines_required(self, tables)
        for row in rows or []:
            if row.get("rate") in (None, ""):
                raise ValidationError({"items": f"{row['item'].item_code}: a supplier's quotation states its rate."})

    def after_save(self):
        _totals(self)


class SupplierQuotationItem(BuyingLine):
    supplier_quotation = models.ForeignKey(SupplierQuotation, on_delete=models.CASCADE, related_name="items")
    lead_time_days = models.PositiveIntegerField(null=True, blank=True)


SupplierQuotation.child_tables = {"items": (SupplierQuotationItem, "supplier_quotation")}


def _totals(document):
    net = ZERO
    for line in document.items.all():
        amount = pricing.line_amount(line.qty, line.rate or ZERO, getattr(line, "discount_percentage", ZERO))
        if line.amount != amount:
            line.amount = amount
            line.save(update_fields=["amount"])
        net += amount
    extra = getattr(document, "freight_and_ancillary", ZERO) + getattr(document, "statutory_tax_amount", ZERO)
    if getattr(document, "tax_template_id", None) and not hasattr(document, "statutory_tax_amount"):
        extra += sum((amount for _, _, amount, _ in pricing.tax_lines(net, document.tax_template)), ZERO)
    document.net_total, document.grand_total = net, net + extra
    type(document).objects.filter(pk=document.pk).update(net_total=net, grand_total=net + extra)


ORDER = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval", "Cancelled"],
    "Pending Approval": ["Draft", "Approved / Ordered", "Cancelled"],
    "Approved / Ordered": ["Partially Received", "Completed / Closed", "On Hold", "Cancelled"],
    "Partially Received": ["Completed / Closed", "On Hold", "Cancelled"],
    "On Hold": ["Approved / Ordered", "Cancelled"],
    "Completed / Closed": [], "Cancelled": [],
})


class PurchaseOrder(BuyingDocument):
    """FR-PROC-004. Posts nothing; only an approved supplier is ordered from."""

    naming_pattern = "PO-.YYYY.-.####"
    lifecycle = ORDER

    status = models.CharField(max_length=20, choices=ORDER.choices(), default="Draft", editable=False)
    supplier_quotation = models.ForeignKey(SupplierQuotation, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order_date = models.DateField(null=True, blank=True)
    ship_to_warehouse = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    price_list = models.ForeignKey(PriceList, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    tax_template = models.ForeignKey(TaxTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    total_taxes = money(editable=False)
    incoterms = models.CharField(max_length=60, blank=True)

    def clean(self):
        pricing.check_list(self.price_list, "Buying")

    def clean_children(self, tables):
        rows = lines_required(self, tables)
        if rows is not None and not self.supplier_quotation_id:
            pricing.fill_rates(self.price_list, rows, self.order_date)

    def on_status_change(self, old, new):
        if new == "Approved / Ordered" and self.supplier.status != "Approved / Active":
            raise ValidationError(f"{self.supplier} is {self.supplier.status}; only an approved supplier can be ordered from.")

    def after_save(self):
        _totals(self)
        taxes = sum((amount for _, _, amount, _ in pricing.tax_lines(self.net_total, self.tax_template)), ZERO)
        self.total_taxes = taxes
        PurchaseOrder.objects.filter(pk=self.pk).update(total_taxes=taxes)


class PurchaseOrderItem(BuyingLine):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="items")
    description = models.TextField(blank=True)
    uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="unit")
    price_list_rate = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    discount_percentage = models.DecimalField("discount %", max_digits=5, decimal_places=2, default=ZERO)
    schedule_date = models.DateField("required by", null=True, blank=True)


PurchaseOrder.child_tables = {"items": (PurchaseOrderItem, "purchase_order")}


RECEIPT = Lifecycle(initial="Draft / Gate Logged", transitions={
    "Draft / Gate Logged": ["Received in Bay", "Rejected at Gate", "Cancelled"],
    "Received in Bay": ["Pending Inspection", "Cancelled"],
    "Pending Inspection": ["Accepted & Staged", "Rejected at Gate", "Cancelled"],
    "Accepted & Staged": ["Cancelled"],
    "Rejected at Gate": [], "Cancelled": [],
})


class GoodsReceipt(NumberedRecord, PostedDocument):
    """FR-PROC-005. Stock enters only on Accepted & Staged, and only what was
    accepted (N. Stock); each accepted line gets a putaway task."""

    naming_pattern = "GRN-.YYYY.-.####"
    lifecycle = RECEIPT
    draft_statuses = ("Draft / Gate Logged", "Received in Bay", "Pending Inspection")

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="+")
    purchase_order = models.ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="receipts")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=RECEIPT.choices(), default="Draft / Gate Logged", editable=False)
    receipt_date = models.DateField()
    receiving_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+")
    challan_number = models.CharField(max_length=60, blank=True)
    challan_date = models.DateField(null=True, blank=True)
    carrier_name = models.CharField(max_length=140, blank=True)
    vehicle_number = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.supplier}" if self.code else "New goods receipt"

    def clean(self):
        if self.purchase_order_id and self.purchase_order.supplier_id != self.supplier_id:
            raise ValidationError({"purchase_order": f"{self.purchase_order} is another supplier's order."})

    def clean_children(self, tables):
        for row in lines_required(self, tables) or []:
            arrived, rejected = row.get("qty_arrived") or ZERO, row.get("qty_rejected_on_arrival") or ZERO
            if arrived <= 0:
                raise ValidationError({"items": f"{row['item'].item_code}: nothing arrived."})
            if rejected < 0 or rejected > arrived:
                raise ValidationError({"items": f"{row['item'].item_code}: cannot reject more than arrived."})
            accepted = row.get("accepted_qty")
            if accepted is None:
                row["accepted_qty"] = arrived - rejected
            elif accepted < 0 or accepted > arrived - rejected:
                raise ValidationError({"items": f"{row['item'].item_code}: at most {num(arrived - rejected)} can be accepted."})

    def value(self):
        return sum((line.accepted_qty * line.rate for line in self.items.all()), ZERO).quantize(Decimal("0.01"))

    def on_status_change(self, old, new):
        from . import posting

        if new == "Accepted & Staged":
            posting.receive(self)
        elif new == "Cancelled" and old == "Accepted & Staged":
            posting.undo_receipt(self)


class GoodsReceiptItem(models.Model):
    goods_receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    qty_arrived = models.DecimalField(max_digits=18, decimal_places=3)
    qty_rejected_on_arrival = models.DecimalField(max_digits=18, decimal_places=3, default=ZERO)
    accepted_qty = models.DecimalField(max_digits=18, decimal_places=3, null=True, blank=True,
                                       help_text="Left empty: what arrived less what was rejected at the gate.")
    rate = models.DecimalField(max_digits=18, decimal_places=2)
    batch_no = models.CharField(max_length=60, blank=True)
    expiry_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{num(self.accepted_qty or 0)} x {self.item.item_code}"


GoodsReceipt.child_tables = {"items": (GoodsReceiptItem, "goods_receipt")}


PUTAWAY = Lifecycle(initial="Task Generated", transitions={
    "Task Generated": ["Assigned", "Cancelled"],
    "Assigned": ["Moving", "Cancelled"],
    "Moving": ["Completed / Binned", "Cancelled"],
    "Completed / Binned": [], "Cancelled": [],
})


class PutawayTask(NumberedRecord, StatusRecord):
    """FR-WH-003. Made for each accepted line of a receipt."""

    naming_pattern = "PUT-.YYYY.-.####"
    lifecycle = PUTAWAY

    goods_receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="putaway_tasks")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    accepted_qty = models.DecimalField(max_digits=18, decimal_places=3, editable=False)
    target_bin = models.ForeignKey(Bin, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=20, choices=PUTAWAY.choices(), default="Task Generated", editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code}: {num(self.accepted_qty)} x {self.item.item_code}" if self.code else "Putaway"

    def on_status_change(self, old, new):
        if new == "Completed / Binned" and not self.target_bin_id:
            raise ValidationError("Say which bin the goods went into.")


BILL = Lifecycle(initial="Draft", transitions={
    "Draft": ["On Hold / Variance Pending", "Matched & Approved", "Cancelled"],
    "On Hold / Variance Pending": ["Matched & Approved", "Cancelled"],
    "Matched & Approved": ["Partly Paid", "Paid in Full", "Cancelled"],
    "Partly Paid": ["Paid in Full", "Cancelled"],
    "Paid in Full": [], "Cancelled": [],
})


class SupplierInvoice(BuyingDocument):
    """FR-FIN-002. Approval creates the payable (DEC-020, DEC-033)."""

    naming_pattern = "PINV-.YYYY.-.####"
    lifecycle = BILL
    draft_statuses = ("Draft", "On Hold / Variance Pending")
    paid_status, part_paid_status, unpaid_status = "Paid in Full", "Partly Paid", "Matched & Approved"

    status = models.CharField(max_length=30, choices=BILL.choices(), default="Draft", editable=False)
    bill_no = models.CharField("supplier's bill no.", max_length=60, blank=True)
    bill_date = models.DateField()
    purchase_order = models.ForeignKey(PurchaseOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    goods_receipt = models.ForeignKey(GoodsReceipt, null=True, blank=True, on_delete=models.PROTECT, related_name="bills")
    freight_and_ancillary = money()
    tax_template = models.ForeignKey(TaxTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     help_text="Records the treatment; the tax figure is the supplier's own.")
    statutory_tax_amount = money(help_text="The tax as the supplier billed it; recorded, not recalculated.")

    def clean(self):
        if self.goods_receipt_id and self.goods_receipt.supplier_id != self.supplier_id:
            raise ValidationError({"goods_receipt": f"{self.goods_receipt} came from another supplier."})

    def clean_children(self, tables):
        lines_required(self, tables)

    def after_save(self):
        _totals(self)

    def allowed_next(self):
        return [move for move in super().allowed_next() if move not in ("Partly Paid", "Paid in Full")]

    def outstanding(self):
        from finance import gl

        return gl.outstanding("Supplier Invoice", self.code, "Payable") if self.code else ZERO

    def info_panels(self):
        if self.is_locked() and self.status != "Cancelled":
            return [{"title": "Payment", "lines": [f"Outstanding: {self.outstanding()}"]}]
        return []

    def on_status_change(self, old, new):
        from . import posting

        if new == "Matched & Approved" and old in self.draft_statuses:
            posting.post_bill(self)
        elif new == "Cancelled" and old not in self.draft_statuses:
            posting.undo(self)


class SupplierInvoiceItem(BuyingLine):
    supplier_invoice = models.ForeignKey(SupplierInvoice, on_delete=models.CASCADE, related_name="items")


SupplierInvoice.child_tables = {"items": (SupplierInvoiceItem, "supplier_invoice")}


RETURN = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval", "Cancelled"],
    "Pending Approval": ["Draft", "Issued", "Cancelled"],
    "Issued": ["Cancelled"], "Cancelled": [],
})


class DebitNote(BuyingDocument):
    """FR-PROC-006. What we sent back reduces what we owe (R. Returns)."""

    naming_pattern = "DBN-.YYYY.-.####"
    lifecycle = RETURN

    status = models.CharField(max_length=20, choices=RETURN.choices(), default="Draft", editable=False)
    supplier_invoice = models.ForeignKey(SupplierInvoice, null=True, blank=True, on_delete=models.PROTECT, related_name="debit_notes")
    posting_date = models.DateField()
    reason = models.TextField()
    statutory_tax_amount = money(help_text="Tax reversed with the goods.")

    def clean(self):
        if self.supplier_invoice_id and self.supplier_invoice.supplier_id != self.supplier_id:
            raise ValidationError({"supplier_invoice": f"{self.supplier_invoice} is another supplier's bill."})

    def clean_children(self, tables):
        lines_required(self, tables)

    def after_save(self):
        _totals(self)

    def on_status_change(self, old, new):
        from . import posting

        if new == "Issued":
            posting.post_debit_note(self)
        elif new == "Cancelled" and old == "Issued":
            posting.undo(self)


class DebitNoteItem(BuyingLine):
    debit_note = models.ForeignKey(DebitNote, on_delete=models.CASCADE, related_name="items")


DebitNote.child_tables = {"items": (DebitNoteItem, "debit_note")}


SCORECARD = Lifecycle(initial="Period Open", transitions={
    "Period Open": ["Calculating"], "Calculating": ["Published / Rated"], "Published / Rated": ["Archived"], "Archived": [],
})


class SupplierScorecard(NumberedRecord, StatusRecord):
    """FR-SRM. How a supplier did over a period."""

    naming_pattern = "SCR-.YYYY.-.####"
    lifecycle = SCORECARD

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="+")
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=SCORECARD.choices(), default="Period Open", editable=False)
    on_time_delivery_rate = models.DecimalField("on-time delivery %", max_digits=5, decimal_places=2, null=True, blank=True)
    acceptance_rate = models.DecimalField("acceptance %", max_digits=5, decimal_places=2, null=True, blank=True)
    quality_rejection_ppm = models.DecimalField("rejections (ppm)", max_digits=12, decimal_places=2, null=True, blank=True)
    price_variance = models.DecimalField("price variance %", max_digits=6, decimal_places=2, null=True, blank=True)
    response_turnaround_hours = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.supplier}" if self.code else str(self.supplier)

    def on_status_change(self, old, new):
        if new == "Calculating":
            from .scorecard import calculate

            calculate(self)

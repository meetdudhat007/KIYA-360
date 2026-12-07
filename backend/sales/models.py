"""Customer to cash -- step 6 of docs/rebuild/00-plan.md.

Enquiry, quotation, sales order, delivery note, sales invoice, credit note
and payment, ported from the Frappe build's Sales and Finance modules with
their lifecycles (docs/rebuild/03-lifecycles.md). Each document is made from
the last with its lines carried across (T. Order to invoice); posting goes
through stock.ledger and finance.gl only.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from core.lifecycle import Lifecycle
from core.models import Company, NumberedRecord
from crm.models import Customer, Opportunity
from finance.models import Account, PostedDocument, TaxTemplate
from masters.models import UOM
from stock.models import Item, PriceList, Warehouse, num

from . import pricing

ZERO = Decimal("0")


def money(**extra):
    return models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, **extra)


class SellingDocument(NumberedRecord, PostedDocument):
    """What every priced selling document has. Totals are worked out from
    the lines on every save and cannot be typed."""

    price_side = "Selling"

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    currency = models.CharField(max_length=3, default="INR")
    price_list = models.ForeignKey(PriceList, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                   help_text="Rates left empty are taken from this list.")
    tax_template = models.ForeignKey(TaxTemplate, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    net_total = money(editable=False)
    total_taxes = money(editable=False)
    grand_total = money(editable=False)
    payment_terms = models.TextField(blank=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.customer}" if self.code else "New"

    def clean(self):
        pricing.check_list(self.price_list, self.price_side)
        if self.tax_template_id and self.company_id and self.tax_template.company_id != self.company_id:
            raise ValidationError({"tax_template": f"{self.tax_template} belongs to another company."})

    def clean_children(self, tables):
        rows = tables.get("items")
        if rows is None:
            if self.pk is None:
                raise ValidationError({"items": "Add at least one line."})
            return
        if not rows:
            raise ValidationError({"items": "Add at least one line."})
        for row in rows:
            if row.get("qty") is None or row["qty"] <= 0:
                raise ValidationError({"items": f"{row.get('item') or 'A line'}: the quantity must be more than nothing."})
            pricing.line_amount(1, 1, row.get("discount_percentage") or ZERO)
        pricing.fill_rates(self.price_list, rows, getattr(self, "posting_date", None))

    def after_save(self):
        pricing.apply_totals(self)

    def tax_panel(self):
        lines = [f"{component} {rate.normalize():f}%: {amount}" for component, rate, amount, _ in pricing.tax_lines(self.net_total, self.tax_template)]
        return [{"title": "Totals", "lines": [f"Net total: {self.net_total}", *lines, f"Grand total: {self.grand_total}"]}] if self.pk else []

    def info_panels(self):
        return self.tax_panel()


class SellingLine(models.Model):
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(blank=True, help_text="One point per line; printed under the item.")
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3, default=Decimal("1"))
    uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="unit")
    rate = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, help_text="Leave empty to take the price list's rate.")
    price_list_rate = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)
    amount = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, editable=False)

    class Meta:
        abstract = True
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{num(self.qty)} x {self.item.item_code}"


ENQUIRY = Lifecycle(initial="Received", transitions={
    "Received": ["Under Review", "Declined / Regret"],
    "Under Review": ["Feasibility Confirmed", "Declined / Regret"],
    "Feasibility Confirmed": ["Quoted", "Declined / Regret"],
    "Quoted": [],
    "Declined / Regret": [],
})


class Enquiry(NumberedRecord, PostedDocument):
    """DR-C2C-003. A customer's request for a price, before a quotation."""

    naming_pattern = "ENQ-.YYYY.-.####"
    lifecycle = ENQUIRY
    draft_statuses = tuple(ENQUIRY.states)

    title = models.CharField(max_length=140)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="+")
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=ENQUIRY.choices(), default="Received", editable=False)
    receipt_date = models.DateField(null=True, blank=True)
    response_deadline = models.DateField(null=True, blank=True)
    technical_specifications = models.TextField(blank=True)
    delivery_location = models.TextField(blank=True)
    customer_target_price = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title


class EnquiryItem(models.Model):
    enquiry = models.ForeignKey(Enquiry, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item_code = models.CharField(max_length=140, blank=True)
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3, default=Decimal("1"))
    uom = models.ForeignKey(UOM, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="unit")

    class Meta:
        ordering = ["idx", "id"]


Enquiry.child_tables = {"items": (EnquiryItem, "enquiry")}


QUOTATION = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval"],
    "Pending Approval": ["Draft", "Issued / Sent"],
    "Issued / Sent": ["Accepted", "Declined", "Expired"],
    "Accepted": ["Ordered", "Expired"],
    "Ordered": [],
    "Expired": [],
    "Declined": [],
})


class Quotation(SellingDocument):
    """FR-SALES-002 / FR-SALES-004. Prints as the client's proposal (DEC-062)."""

    naming_pattern = "QTN-.YYYY.-.####"
    lifecycle = QUOTATION

    status = models.CharField(max_length=20, choices=QUOTATION.choices(), default="Draft", editable=False)
    enquiry = models.ForeignKey(Enquiry, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    opportunity = models.ForeignKey(Opportunity, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    valid_till = models.DateField(null=True, blank=True)
    subject = models.CharField(max_length=255, blank=True, help_text="Printed under Commercial Proposal.")
    terms = models.TextField("terms and conditions", blank=True,
                             help_text="One term per line. Filled from the company's default terms when left empty.")

    class Meta(SellingDocument.Meta):
        pass

    def clean(self):
        super().clean()
        if not self.terms and self.company_id:
            self.terms = self.company.quotation_terms


class QuotationItem(SellingLine):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="items")
    discount_percentage = models.DecimalField("discount %", max_digits=5, decimal_places=2, default=ZERO)
    delivery = models.CharField("delivery date", max_length=60, blank=True, help_text="A date, or words such as After erection.")

    class Meta(SellingLine.Meta):
        pass


Quotation.child_tables = {"items": (QuotationItem, "quotation")}


ORDER = Lifecycle(initial="Draft", transitions={
    "Draft": ["Confirmed / Booked", "Cancelled"],
    "Confirmed / Booked": ["In Fulfillment", "On Hold", "Cancelled"],
    "In Fulfillment": ["Delivered", "On Hold", "Cancelled"],
    "On Hold": ["In Fulfillment", "Cancelled"],
    "Delivered": ["Closed"],
    "Closed": [],
    "Cancelled": [],
})


class SalesOrder(SellingDocument):
    """FR-SALES-003. Confirming it checks the customer's credit (Q)."""

    naming_pattern = "SO-.YYYY.-.####"
    lifecycle = ORDER

    status = models.CharField(max_length=20, choices=ORDER.choices(), default="Draft", editable=False)
    quotation = models.ForeignKey(Quotation, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order_date = models.DateField(null=True, blank=True)
    customer_po_number = models.CharField("buyer's order no.", max_length=60, blank=True)
    customer_po_date = models.DateField("buyer's order date", null=True, blank=True)
    billing_address = models.TextField(blank=True)
    shipping_address = models.TextField(blank=True)

    class Meta(SellingDocument.Meta):
        pass

    def on_status_change(self, old, new):
        if new == "Confirmed / Booked":
            from .credit import check

            check(self.customer, self.grand_total, "order")


class SalesOrderItem(SellingLine):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name="items")
    delivery_date = models.DateField(null=True, blank=True)

    class Meta(SellingLine.Meta):
        pass


SalesOrder.child_tables = {"items": (SalesOrderItem, "sales_order")}


DELIVERY = Lifecycle(initial="Draft", transitions={
    "Draft": ["Dispatched / In Transit", "Cancelled"],
    "Dispatched / In Transit": ["Delivered", "Return Initiated", "Cancelled"],
    "Delivered": ["Return Initiated"],
    "Return Initiated": [],
    "Cancelled": [],
})


class DeliveryNote(NumberedRecord, PostedDocument):
    """FR-SALES-005. Dispatching takes the goods out of stock at what they
    cost and books that cost of sale; it prints no money (S. Printing)."""

    naming_pattern = "DN-.YYYY.-.####"
    lifecycle = DELIVERY

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="+")
    sales_order = models.ForeignKey(SalesOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="deliveries")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=DELIVERY.choices(), default="Draft", editable=False)
    source_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="+")
    delivery_note_date = models.DateField()
    packing_slip_id = models.CharField(max_length=60, blank=True)
    tracking_number = models.CharField("dispatch doc no.", max_length=60, blank=True)
    carrier_details = models.TextField("dispatch through", blank=True)
    vehicle_number = models.CharField(max_length=30, blank=True)
    driver_details = models.TextField(blank=True)
    ship_to_address = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.customer}" if self.code else "New delivery note"

    def clean(self):
        if self.sales_order_id and self.sales_order.customer_id != self.customer_id:
            raise ValidationError({"sales_order": f"{self.sales_order} is another customer's order."})

    def clean_children(self, tables):
        rows = tables.get("items")
        if rows is None:
            if self.pk is None:
                raise ValidationError({"items": "Add at least one line."})
            return
        if not rows:
            raise ValidationError({"items": "Add at least one line."})
        for row in rows:
            if row.get("qty") is None or row["qty"] <= 0:
                raise ValidationError({"items": f"{row['item'].item_code}: the quantity must be more than nothing."})

    def on_status_change(self, old, new):
        from . import posting

        from service import units

        if new == "Dispatched / In Transit":
            posting.dispatch(self)
            units.register(self)
        elif new == "Cancelled" and old in ("Dispatched / In Transit",):
            units.release(self)
            posting.undo(self)


class DeliveryNoteItem(models.Model):
    delivery_note = models.ForeignKey(DeliveryNote, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="+")
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3)
    serial_numbers = models.TextField(blank=True, help_text="One per line, one per unit, for a serial-tracked item.")
    valuation_rate = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True, editable=False)
    stock_value = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True, editable=False)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{num(self.qty)} x {self.item.item_code}"

    def serials(self):
        return [serial.strip() for serial in self.serial_numbers.splitlines() if serial.strip()]


DeliveryNote.child_tables = {"items": (DeliveryNoteItem, "delivery_note")}


INVOICE = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval", "Posted / Unpaid", "Cancelled"],
    "Pending Approval": ["Draft", "Posted / Unpaid", "Cancelled"],
    "Posted / Unpaid": ["Partly Paid", "Paid", "Overdue", "Cancelled"],
    "Partly Paid": ["Paid", "Overdue", "Cancelled"],
    "Overdue": ["Partly Paid", "Paid", "Cancelled"],
    "Paid": ["Posted / Unpaid", "Partly Paid", "Overdue", "Cancelled"],
    "Cancelled": [],
})


class SalesInvoice(SellingDocument):
    """FR-FIN-003. Posting books what the customer owes (E. Ledger), after a
    credit check (Q); what is still owed is read from the ledger (M)."""

    naming_pattern = "SINV-.YYYY.-.####"
    lifecycle = INVOICE
    #: Moved by payments and the clock, not by people.
    system_statuses = ("Partly Paid", "Paid", "Overdue", "Posted / Unpaid")
    paid_status, part_paid_status, unpaid_status = "Paid", "Partly Paid", "Posted / Unpaid"

    status = models.CharField(max_length=20, choices=INVOICE.choices(), default="Draft", editable=False)
    posting_date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    sales_order = models.ForeignKey(SalesOrder, null=True, blank=True, on_delete=models.PROTECT, related_name="invoices")
    delivery_note = models.ForeignKey(DeliveryNote, null=True, blank=True, on_delete=models.PROTECT, related_name="invoices")

    class Meta(SellingDocument.Meta):
        pass

    def clean(self):
        super().clean()
        if self.due_date and self.posting_date and self.due_date < self.posting_date:
            raise ValidationError({"due_date": "Payment cannot fall due before the invoice date."})

    def outstanding(self):
        from finance import gl

        return gl.outstanding("Sales Invoice", self.code, "Receivable") if self.code else ZERO

    def allowed_next(self):
        # Paid, Partly Paid and Overdue follow payments and the clock; a
        # person posts the invoice or cancels it.
        posted = self.status not in ("Draft", "Pending Approval")
        return [move for move in super().allowed_next()
                if move not in self.system_statuses or (move == "Posted / Unpaid" and not posted)]

    def info_panels(self):
        panels = self.tax_panel()
        if self.is_locked() and self.status != "Cancelled":
            panels.append({"title": "Payment", "lines": [f"Outstanding: {self.outstanding()}"]})
        return panels

    def on_status_change(self, old, new):
        from . import posting

        if old in ("Draft", "Pending Approval") and new == "Posted / Unpaid":
            from .credit import check

            check(self.customer, self.grand_total, "invoice")
            posting.post_invoice(self)
        elif new == "Cancelled" and old not in ("Draft", "Pending Approval"):
            posting.undo(self)


class SalesInvoiceItem(SellingLine):
    sales_invoice = models.ForeignKey(SalesInvoice, on_delete=models.CASCADE, related_name="items")
    income_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                       help_text="Leave empty for the company's default income account.")

    class Meta(SellingLine.Meta):
        pass


SalesInvoice.child_tables = {"items": (SalesInvoiceItem, "sales_invoice")}


RETURN = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval", "Cancelled"],
    "Pending Approval": ["Draft", "Issued", "Cancelled"],
    "Issued": ["Cancelled"],
    "Cancelled": [],
})


class CreditNote(SellingDocument):
    """FR-SALES-007. Money given back to a customer: it reduces what an
    invoice owes, or, naming none, is held for the customer (R. Returns)."""

    naming_pattern = "CRN-.YYYY.-.####"
    lifecycle = RETURN

    status = models.CharField(max_length=20, choices=RETURN.choices(), default="Draft", editable=False)
    sales_invoice = models.ForeignKey(SalesInvoice, null=True, blank=True, on_delete=models.PROTECT, related_name="credit_notes")
    posting_date = models.DateField()
    reason = models.TextField()

    class Meta(SellingDocument.Meta):
        pass

    def clean(self):
        super().clean()
        if self.sales_invoice_id and self.sales_invoice.customer_id != self.customer_id:
            raise ValidationError({"sales_invoice": f"{self.sales_invoice} is another customer's invoice."})

    def on_status_change(self, old, new):
        from . import posting

        if new == "Issued":
            posting.post_credit_note(self)
        elif new == "Cancelled" and old == "Issued":
            posting.undo(self)


class CreditNoteItem(SellingLine):
    credit_note = models.ForeignKey(CreditNote, on_delete=models.CASCADE, related_name="items")

    class Meta(SellingLine.Meta):
        pass


CreditNote.child_tables = {"items": (CreditNoteItem, "credit_note")}


PAYMENT = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Bank Authorization", "Cancelled"],
    "Pending Bank Authorization": ["Disbursed / Cleared", "Rejected / Bounced", "Cancelled"],
    "Disbursed / Cleared": ["Cancelled"],
    "Rejected / Bounced": [],
    "Cancelled": [],
})


class PaymentEntry(NumberedRecord, PostedDocument):
    """FR-FIN-004. Money received from a customer or paid to a supplier,
    settling their invoices (M. Settlement). It posts when the bank clears
    it; whatever is not allocated is held for the party as an advance."""

    naming_pattern = "PAY-.YYYY.-.####"
    lifecycle = PAYMENT
    draft_statuses = ("Draft", "Pending Bank Authorization")

    payment_direction = models.CharField(max_length=10, choices=[("Receive", "Receive"), ("Pay", "Pay")], default="Receive")
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    supplier = models.ForeignKey("buying.Supplier", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    status = models.CharField(max_length=30, choices=PAYMENT.choices(), default="Draft", editable=False)
    payment_date = models.DateField()
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    bank_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="+", help_text="A bank or cash account.")
    reference_number = models.CharField(max_length=60, blank=True)
    write_off_residue = models.BooleanField(
        default=False, help_text="Write off what an invoice still owes after this payment, if it is within the company's tolerance.",
    )
    allocated_total = money(editable=False)
    unallocated_amount = money(editable=False)

    class Meta:
        ordering = ["-payment_date", "-id"]
        verbose_name_plural = "payment entries"

    def __str__(self):
        return f"{self.code} - {self.party()}" if self.code else "New payment"

    def party(self):
        return self.customer or self.supplier

    def clean(self):
        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "A payment is for more than nothing."})
        if self.bank_account_id and self.bank_account.account_type not in ("Bank", "Cash"):
            raise ValidationError({"bank_account": f"{self.bank_account} is not a bank or cash account; money cannot move through it."})
        if self.payment_direction == "Receive" and not self.customer_id:
            raise ValidationError({"customer": "Say which customer paid."})
        if self.payment_direction == "Pay" and not self.supplier_id:
            raise ValidationError({"supplier": "Say which supplier is paid."})
        if self.customer_id and self.supplier_id:
            raise ValidationError({"supplier": "A payment is with one party: a customer or a supplier."})

    def clean_children(self, tables):
        from .settlement import check_allocations

        rows = tables.get("allocations")
        if rows is not None:
            check_allocations(self, rows)

    def after_save(self):
        allocated = sum((row.allocated_amount for row in self.allocations.all()), ZERO)
        self.allocated_total, self.unallocated_amount = allocated, self.amount - allocated
        PaymentEntry.objects.filter(pk=self.pk).update(allocated_total=allocated, unallocated_amount=self.amount - allocated)

    def on_status_change(self, old, new):
        from . import settlement

        if new == "Disbursed / Cleared":
            settlement.post_payment(self)
        elif new == "Cancelled" and old == "Disbursed / Cleared":
            settlement.cancel_payment(self)


class PaymentAllocation(models.Model):
    payment = models.ForeignKey(PaymentEntry, on_delete=models.CASCADE, related_name="allocations")
    idx = models.PositiveIntegerField(default=0)
    sales_invoice = models.ForeignKey(SalesInvoice, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    supplier_invoice = models.ForeignKey("buying.SupplierInvoice", null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    allocated_amount = models.DecimalField(max_digits=18, decimal_places=2)

    class Meta:
        ordering = ["idx", "id"]

    def document(self):
        return self.sales_invoice or self.supplier_invoice


PaymentEntry.child_tables = {"allocations": (PaymentAllocation, "payment")}


class StockReservation(NumberedRecord):
    """FR-INV-002. Stock held for an order. A plain record, as in the Frappe
    build: it does not yet stop the stock being dispatched elsewhere."""

    naming_pattern = "RSV-.YYYY.-.####"

    sales_order = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="reservations")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    warehouse = models.ForeignKey(Warehouse, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reserved_qty = models.DecimalField("reserved quantity", max_digits=18, decimal_places=3, null=True, blank=True)
    batch_no = models.CharField("batch number", max_length=140, blank=True)
    serial_numbers = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.sales_order.code}" if self.code else "New reservation"

    def clean(self):
        if self.reserved_qty is not None and self.reserved_qty <= 0:
            raise ValidationError({"reserved_qty": "Reserve more than nothing."})

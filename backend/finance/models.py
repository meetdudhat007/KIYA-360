"""Accounting core -- step 5 of docs/rebuild/00-plan.md.

Ported from the Frappe build's Finance and Tax modules. The general ledger
is written only by finance.gl and never edited (E. Ledger, F. Guards): a
posting must balance, cannot hit a group account, and is undone by a
reversing posting. Each company gets a complete chart of accounts and its
default accounts when it is created (finance.chart).
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord, Record

ZERO = Decimal("0")
ROOT_TYPES = [(name, name) for name in ("Asset", "Liability", "Equity", "Income", "Expense")]
ACCOUNT_TYPES = [(name, name) for name in (
    "Receivable", "Payable", "Bank", "Cash", "Stock", "Tax", "Fixed Asset", "Accumulated Depreciation", "Depreciation",
    "Equity", "Income Account", "Expense Account", "Cost of Goods Sold", "Stock Received But Not Billed", "Round Off",
)]


def tree_clean(record, kind):
    parent = record.parent
    if parent is None:
        return
    if not parent.is_group:
        raise ValidationError({"parent": f"{parent} is not a group, so no {kind} can sit under it."})
    if parent.company_id != record.company_id:
        raise ValidationError({"parent": f"{parent} belongs to another company."})
    seen = {record.pk}
    while parent is not None:
        if parent.pk in seen:
            raise ValidationError({"parent": f"This would put the {kind} under itself."})
        seen.add(parent.pk)
        parent = parent.parent


class Account(Record):
    """FR-FIN-001."""

    account_name = models.CharField(max_length=140)
    account_number = models.CharField(max_length=20, blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="accounts")
    root_type = models.CharField(max_length=10, choices=ROOT_TYPES)
    account_type = models.CharField(max_length=40, choices=ACCOUNT_TYPES, blank=True)
    currency = models.CharField(max_length=3, default="INR")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children", verbose_name="parent account")
    is_group = models.BooleanField(default=False)
    balance_must_be = models.CharField(max_length=6, choices=[("Debit", "Debit"), ("Credit", "Credit")], blank=True)
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["company", "root_type", "account_name"]
        constraints = [models.UniqueConstraint(fields=["company", "account_name"], name="one_account_name_per_company")]

    def __str__(self):
        return f"{self.account_name} - {self.company.abbreviation}" if self.company_id and self.company.abbreviation else self.account_name

    def clean(self):
        tree_clean(self, "account")
        if self.parent is not None and self.parent.root_type != self.root_type:
            raise ValidationError({"root_type": f"An account under {self.parent} must be {self.parent.root_type} too."})


class CostCenter(Record):
    """FR-FIN-006."""

    cost_center_name = models.CharField(max_length=140)
    cost_center_number = models.CharField(max_length=20, blank=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="cost_centers")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    is_group = models.BooleanField(default=False)
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["company", "cost_center_name"]
        constraints = [models.UniqueConstraint(fields=["company", "cost_center_name"], name="one_cost_center_name_per_company")]

    def __str__(self):
        return f"{self.cost_center_name} - {self.company.abbreviation}" if self.company_id and self.company.abbreviation else self.cost_center_name

    def clean(self):
        tree_clean(self, "cost centre")


class CompanyAccounts(models.Model):
    """The accounts each kind of posting goes to, per company (DEC-021,
    DEC-030, DEC-033, DEC-037, DEC-041). Filled in by finance.chart."""

    company = models.OneToOneField(Company, on_delete=models.CASCADE, related_name="books")

    def account(name):  # noqa: N805 -- a field factory, used only below
        return models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name=name)

    receivable = account("default receivable account")
    payable = account("default payable account")
    income = account("default income account")
    expense = account("default expense account")
    cash = account("default cash account")
    bank = account("default bank account")
    round_off = account("round off account")
    stock = account("default stock account")
    freight = account("default freight account")
    cogs = account("default cost of goods sold account")
    stock_received_but_not_billed = account("stock received but not billed")
    output_tax = account("default output tax account")
    input_tax = account("default input tax account")
    sales_returns = account("default sales returns account")
    purchase_returns = account("default purchase returns account")
    service_income = account("default service income account")
    warranty_expense = account("default warranty expense account")
    cost_center = models.ForeignKey(CostCenter, null=True, blank=True, on_delete=models.PROTECT, related_name="+", verbose_name="default cost centre")
    write_off_tolerance = models.DecimalField(
        max_digits=18, decimal_places=2, default=ZERO,
        help_text="A residue up to this much may be written off when a payment is settled, if asked.",
    )
    del account

    class Meta:
        verbose_name = "company accounts"
        verbose_name_plural = "company accounts"

    def __str__(self):
        return f"Accounts of {self.company}"


class FiscalYear(Record):
    year_name = models.CharField(max_length=40, unique=True)
    year_start_date = models.DateField()
    year_end_date = models.DateField()
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-year_start_date"]

    def __str__(self):
        return self.year_name

    def clean(self):
        if self.year_start_date and self.year_end_date and self.year_end_date <= self.year_start_date:
            raise ValidationError({"year_end_date": "A year ends after it starts."})


class GLEntry(models.Model):
    """FR-FIN-001. One line of a posting. Written only by finance.gl."""

    posting_date = models.DateField()
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="+")
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    cost_center = models.ForeignKey(CostCenter, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    party_type = models.CharField(max_length=20, blank=True, help_text="Customer or Supplier")
    party_id = models.BigIntegerField(null=True, blank=True)
    voucher_type = models.CharField(max_length=60)
    voucher_no = models.CharField(max_length=60)
    against_voucher_type = models.CharField(max_length=60, blank=True)
    against_voucher = models.CharField(max_length=60, blank=True)
    remarks = models.TextField(blank=True)
    is_cancelled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["posting_date", "id"]
        verbose_name = "GL entry"
        verbose_name_plural = "GL entries"
        indexes = [
            models.Index(fields=["voucher_type", "voucher_no"]),
            models.Index(fields=["against_voucher_type", "against_voucher"]),
            models.Index(fields=["party_type", "party_id"]),
        ]

    def __str__(self):
        return f"{self.voucher_no}: {self.account} Dr {self.debit} Cr {self.credit}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("A ledger entry cannot be edited; cancel its document instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("A ledger entry cannot be deleted; cancel its document instead.")


class PostedDocument(StatusRecord):
    """A document whose moves post to the books. Once past its draft
    statuses it refuses edits (F. Guards): it is cancelled instead."""

    draft_statuses = ("Draft", "Pending Approval")

    class Meta:
        abstract = True

    def is_locked(self):
        return self.pk is not None and self.status not in self.draft_statuses

    def can_delete(self):
        return not self.is_locked()


JOURNAL_LIFECYCLE = Lifecycle(initial="Draft", transitions={
    "Draft": ["Pending Approval", "Posted", "Cancelled"],
    "Pending Approval": ["Draft", "Posted", "Cancelled"],
    "Posted": ["Cancelled"],
    "Cancelled": [],
})


class JournalEntry(NumberedRecord, PostedDocument):
    """FR-FIN-001. Must balance before it is even saved."""

    naming_pattern = "JV-.YYYY.-.####"
    lifecycle = JOURNAL_LIFECYCLE
    ENTRY_TYPES = [(name, name) for name in ("Journal Entry", "Bank Entry", "Cash Entry", "Opening Entry", "Write Off Entry")]

    posting_date = models.DateField()
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPES, default="Journal Entry")
    status = models.CharField(max_length=20, choices=JOURNAL_LIFECYCLE.choices(), default="Draft", editable=False)
    reference_number = models.CharField(max_length=140, blank=True)
    reference_date = models.DateField(null=True, blank=True)
    total_debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, editable=False)
    total_credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO, editable=False)
    user_remark = models.TextField("remark", blank=True)

    class Meta:
        ordering = ["-posting_date", "-id"]
        verbose_name_plural = "journal entries"

    def __str__(self):
        return self.code or "New journal entry"

    def clean_children(self, tables):
        rows = tables.get("accounts")
        if rows is None:
            if self.pk is None:
                raise ValidationError({"accounts": "A journal entry needs at least two lines."})
            return
        if len(rows) < 2:
            raise ValidationError({"accounts": "A journal entry needs at least two lines."})
        debit = sum((row.get("debit") or ZERO for row in rows), ZERO)
        credit = sum((row.get("credit") or ZERO for row in rows), ZERO)
        for row in rows:
            account = row["account"]
            if (row.get("debit") or ZERO) and (row.get("credit") or ZERO):
                raise ValidationError({"accounts": f"{account}: a line is either a debit or a credit, not both."})
            if account.is_group:
                raise ValidationError({"accounts": f"{account} is a group; post to one of the accounts under it."})
            if self.company_id and account.company_id != self.company_id:
                raise ValidationError({"accounts": f"{account} belongs to another company."})
        if debit != credit:
            raise ValidationError({"accounts": f"Debits ({debit}) and credits ({credit}) must be equal; they differ by {abs(debit - credit)}."})

    def after_save(self):
        rows = list(self.accounts.all())
        self.total_debit = sum((row.debit for row in rows), ZERO)
        self.total_credit = sum((row.credit for row in rows), ZERO)
        JournalEntry.objects.filter(pk=self.pk).update(total_debit=self.total_debit, total_credit=self.total_credit)

    def on_status_change(self, old, new):
        from . import gl

        if new == "Posted":
            gl.post("Journal Entry", self.code, self.company, self.posting_date, [
                gl.Line(row.account, row.debit, row.credit, cost_center=row.cost_center, remarks=self.user_remark)
                for row in self.accounts.select_related("account", "cost_center")
            ])
        elif new == "Cancelled" and old == "Posted":
            gl.cancel("Journal Entry", self.code)


class JournalEntryAccount(models.Model):
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="accounts")
    idx = models.PositiveIntegerField(default=0)
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="+")
    debit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    credit = models.DecimalField(max_digits=18, decimal_places=2, default=ZERO)
    cost_center = models.ForeignKey(CostCenter, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{self.account}: Dr {self.debit} Cr {self.credit}"


JournalEntry.child_tables = {"accounts": (JournalEntryAccount, "journal_entry")}


class ModeOfPayment(Record):
    """FR-FIN-004."""

    mode_name = models.CharField(max_length=60, unique=True)
    payment_type = models.CharField(max_length=10, choices=[("Cash", "Cash"), ("Bank", "Bank"), ("General", "General")], default="Bank")
    default_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["mode_name"]
        verbose_name_plural = "modes of payment"

    def __str__(self):
        return self.mode_name


class PaymentTerm(Record):
    """FR-FIN-003."""

    term_name = models.CharField(max_length=140, unique=True)
    credit_days = models.PositiveIntegerField(default=0)
    invoice_portion = models.DecimalField("invoice portion %", max_digits=5, decimal_places=2, default=Decimal("100"))
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["term_name"]

    def __str__(self):
        return self.term_name


class PaymentTermsTemplate(Record):
    """FR-FIN-003. The portions must add up to the whole invoice."""

    template_name = models.CharField(max_length=140, unique=True)

    class Meta:
        ordering = ["template_name"]

    def __str__(self):
        return self.template_name

    def clean_children(self, tables):
        rows = tables.get("terms")
        if rows is None:
            return
        if not rows:
            raise ValidationError({"terms": "Add at least one term."})
        total = sum((row.get("invoice_portion") or ZERO for row in rows), ZERO)
        if total != 100:
            raise ValidationError({"terms": f"The portions add up to {total}%; they must make 100%."})


class PaymentTermsTemplateRow(models.Model):
    template = models.ForeignKey(PaymentTermsTemplate, on_delete=models.CASCADE, related_name="terms")
    idx = models.PositiveIntegerField(default=0)
    payment_term = models.ForeignKey(PaymentTerm, on_delete=models.PROTECT, related_name="+")
    credit_days = models.PositiveIntegerField(default=0)
    invoice_portion = models.DecimalField("invoice portion %", max_digits=5, decimal_places=2)

    class Meta:
        ordering = ["idx", "id"]


PaymentTermsTemplate.child_tables = {"terms": (PaymentTermsTemplateRow, "template")}


class TaxTemplate(Record):
    """FR-TAX-001. Tax by component, e.g. CGST 9% + SGST 9%. A component
    may name the account it posts to; one that does not uses the company's
    output or input tax account, and if there is none the posting is
    refused rather than guessed (J. Tax, DEC-021)."""

    template_name = models.CharField(max_length=140, unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    place_of_supply = models.CharField(max_length=60, blank=True)

    class Meta:
        ordering = ["template_name"]

    def __str__(self):
        return self.template_name

    @property
    def total_rate(self):
        return sum((row.rate for row in self.taxes.all()), ZERO)


class TaxTemplateRow(models.Model):
    template = models.ForeignKey(TaxTemplate, on_delete=models.CASCADE, related_name="taxes")
    idx = models.PositiveIntegerField(default=0)
    tax_component = models.CharField(max_length=60)
    rate = models.DecimalField("rate %", max_digits=6, decimal_places=3)
    tax_account = models.ForeignKey(Account, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{self.tax_component} {self.rate.normalize():f}%"


TaxTemplate.child_tables = {"taxes": (TaxTemplateRow, "template")}

"""What every KNIT 360 record shares, and the Company that owns them."""

from django.conf import settings
from django.db import models


class Record(models.Model):
    """Who made a record and when, and who last changed it."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name="+",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name="+",
    )

    class Meta:
        abstract = True

    def refuse_self_reference(self, *fields):
        """A record may not point at itself through any of `fields`."""
        from django.core.exceptions import ValidationError

        for field in fields:
            if self.pk and getattr(self, f"{field}_id") == self.pk:
                raise ValidationError({field: "A record cannot point at itself."})


class StatusLog(models.Model):
    """Every status move, for the record's history (core.lifecycle)."""

    record_type = models.CharField(max_length=100)
    record_id = models.BigIntegerField()
    from_status = models.CharField(max_length=60)
    to_status = models.CharField(max_length=60)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    at = models.DateTimeField(auto_now_add=True)
    #: Why, for a move that ends the record's life (asked by the status button).
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["at", "id"]
        indexes = [models.Index(fields=["record_type", "record_id"])]


class Comment(models.Model):
    """A note on any record, optionally typed -- after a call the rep picks
    Call and writes what was said (the lead page's comments in the Frappe
    build)."""

    TYPES = [(name, name) for name in ("Call", "Meeting", "Email", "Other")]

    record_type = models.CharField(max_length=100)
    record_id = models.BigIntegerField()
    comment_type = models.CharField("type", max_length=20, choices=TYPES, blank=True)
    text = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["record_type", "record_id"])]


class Notification(models.Model):
    """A message in someone's bell, such as a task falling due."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    text = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]


class NamingSeries(models.Model):
    """The last number handed out for each prefix, e.g. QTN-2026- -> 41."""

    prefix = models.CharField(max_length=100, unique=True)
    current = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.prefix}{self.current}"


class NumberedRecord(Record):
    """A record known by a document number from `naming_pattern`, assigned
    when it is first saved and never changed."""

    naming_pattern = None
    code = models.CharField("number", max_length=40, unique=True, editable=False)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.code:
            from .naming import next_name

            self.code = next_name(self.naming_pattern)
        super().save(*args, **kwargs)


class Company(Record):
    """FR-PADM-1.1.1, ported from the Frappe build's KNIT 360 Company.

    The details printed on every document live here rather than in any
    template, so another client gets their own (DEC-038, DEC-061, DEC-062).
    The default-account fields arrive with the accounts module.
    """

    company_name = models.CharField(max_length=140, unique=True)
    abbreviation = models.CharField(
        max_length=10, blank=True,
        help_text="Short code added to account and cost centre names, so two companies can both own an account called Debtors.",
    )
    business_type = models.CharField(max_length=140, blank=True)
    legal_entity = models.CharField(max_length=140, blank=True)
    default_currency = models.CharField(max_length=3, default="INR")
    country = models.CharField(max_length=100, default="India")
    tax_registration_number = models.CharField(
        "GSTIN", max_length=20, blank=True,
        help_text="Printed on invoices; the company's PAN and state are read out of it.",
    )
    registered_address = models.TextField(blank=True, help_text="The address printed on every document the company issues.")
    contact_phone = models.CharField(max_length=40, blank=True)
    contact_email = models.EmailField(blank=True, help_text="Printed on documents, and the address replies are expected at.")
    fiscal_year_start_date = models.DateField(null=True, blank=True)
    fiscal_year_end_date = models.DateField(null=True, blank=True)

    logo = models.FileField(upload_to="company/", blank=True, help_text="Printed at the top of invoices, orders and quotations.")
    bank_name = models.CharField(max_length=140, blank=True)
    bank_account_number = models.CharField(max_length=40, blank=True)
    bank_branch = models.CharField(max_length=140, blank=True)
    bank_ifsc = models.CharField("IFSC code", max_length=20, blank=True)

    quotation_intro_title = models.CharField(
        "introduction heading", max_length=140, blank=True,
        help_text="The heading over the introduction on every quotation, e.g. Working Ethics.",
    )
    quotation_intro = models.TextField("introduction", blank=True, help_text="Printed near the top of every quotation.")
    quotation_terms = models.TextField(
        "default terms and conditions", blank=True,
        help_text="One term per line. Copied into each new quotation, where it can be changed.",
    )

    class Meta:
        ordering = ["company_name"]
        verbose_name_plural = "companies"

    def __str__(self):
        return self.company_name


class SearchIndex(models.Model):
    """One row per document, written only by core.search (L. Search)."""

    record_type = models.CharField(max_length=100)
    record_id = models.BigIntegerField()
    label = models.CharField("record type", max_length=100)
    number = models.CharField(max_length=60, blank=True)
    title = models.CharField(max_length=200)
    subtitle = models.CharField(max_length=200, blank=True)
    route = models.CharField(max_length=120)
    company_id = models.BigIntegerField(null=True, blank=True)
    #: 1 for a row the system writes (a ledger entry), so it ranks below documents.
    weight = models.PositiveSmallIntegerField(default=0)
    content = models.TextField()
    indexed_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["record_type", "record_id"]), models.Index(fields=["number"])]
        verbose_name_plural = "search index"

    def save(self, *args, **kwargs):
        if not getattr(self, "_by_indexer", False):
            from django.core.exceptions import ValidationError

            raise ValidationError("A search index row describes a document; change the document itself, or rebuild the index.")
        super().save(*args, **kwargs)

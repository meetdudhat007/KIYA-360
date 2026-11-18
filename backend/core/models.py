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

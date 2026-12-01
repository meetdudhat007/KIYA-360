from .api import RecordViewSet
from .models import Company


class CompanyViewSet(RecordViewSet):
    """FR-PADM-1.1.1. Every signed-in person reads it, because documents print
    from it; only a System Manager changes it."""

    queryset = Company.objects.all()
    title = "Company"
    list_display = ["company_name", "tax_registration_number", "contact_phone", "default_currency"]
    search_fields = ["company_name", "tax_registration_number"]
    fieldsets = [
        {"title": "Details", "fields": ["company_name", "abbreviation", "legal_entity", "business_type",
                                        "tax_registration_number", "default_currency", "country",
                                        "fiscal_year_start_date", "fiscal_year_end_date"]},
        {"title": "Contact", "fields": ["registered_address", "contact_phone", "contact_email"]},
        {"title": "Printed on invoices and orders", "fields": ["logo", "bank_name", "bank_account_number", "bank_branch", "bank_ifsc"]},
        {"title": "Quotation", "fields": ["quotation_intro_title", "quotation_intro", "quotation_terms"]},
    ]

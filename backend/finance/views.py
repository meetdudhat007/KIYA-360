from accounts.models import SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for

from . import models as m


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display,
         "search_fields": search_fields, "ordering_fields": "__all__", "write_roles": (SYSTEM_MANAGER,), **extra},
    )


ROUTES = {
    "accounts": viewset(
        m.Account, "Account", ["account_name", "company", "root_type", "account_type", "parent", "is_group"],
        ["account_name", "account_number"], list_filters=["company", "root_type", "is_group"],
        queryset=m.Account.objects.select_related("company", "parent"),
    ),
    "cost-centers": viewset(m.CostCenter, "Cost Centre", ["cost_center_name", "company", "parent", "is_group"], ["cost_center_name"]),
    "company-accounts": viewset(
        m.CompanyAccounts, "Company Accounts", ["company", "receivable", "payable", "income", "bank", "cash"], ["company__company_name"],
        http_method_names=["get", "head", "options", "patch", "put"],
    ),
    "fiscal-years": viewset(m.FiscalYear, "Fiscal Year", ["year_name", "year_start_date", "year_end_date", "is_closed"], ["year_name"]),
    "journal-entries": viewset(
        m.JournalEntry, "Journal Entry", ["code", "posting_date", "entry_type", "status", "total_debit", "user_remark"],
        ["code", "user_remark", "reference_number"], list_filters=["status", "entry_type"],
        queryset=m.JournalEntry.objects.prefetch_related("accounts"),
    ),
    # Read-only: only finance.gl writes the ledger (F. Guards).
    "gl-entries": viewset(
        m.GLEntry, "GL Entry", ["posting_date", "account", "debit", "credit", "voucher_type", "voucher_no", "against_voucher", "is_cancelled"],
        ["voucher_no", "against_voucher"], list_filters=["account", "voucher_type"],
        http_method_names=["get", "head", "options"], queryset=m.GLEntry.objects.select_related("account", "account__company"),
    ),
    "modes-of-payment": viewset(m.ModeOfPayment, "Mode of Payment", ["mode_name", "payment_type", "default_account", "disabled"], ["mode_name"]),
    "payment-terms": viewset(m.PaymentTerm, "Payment Term", ["term_name", "credit_days", "invoice_portion"], ["term_name"]),
    "payment-terms-templates": viewset(m.PaymentTermsTemplate, "Payment Terms Template", ["template_name"], ["template_name"]),
    "tax-templates": viewset(m.TaxTemplate, "Tax Template", ["template_name", "company", "place_of_supply"], ["template_name"]),
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

"""Every company gets a complete chart of accounts and its default accounts
when it is created (E. Ledger), as in the Frappe build's chart_of_accounts.

Tax charged to customers is a liability and tax paid to suppliers an asset
(DEC-021); stock is an asset and goods received but not billed a liability
(DEC-030); freight is a direct expense (DEC-033); returns have their own
accounts (DEC-037); service income and warranty expense are kept apart
(DEC-041).
"""

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from core.models import Company

from .models import Account, CompanyAccounts, CostCenter

# (name, account type or None for a group, children)
TREE = {
    "Assets": ("Asset", [
        ("Current Assets", None, [
            ("Accounts Receivable", None, [("Debtors", "Receivable", [])]),
            ("Bank Accounts", None, [("Bank Account", "Bank", [])]),
            ("Cash In Hand", None, [("Cash", "Cash", [])]),
            ("Stock Assets", None, [("Stock In Hand", "Stock", [])]),
            ("Tax Assets", None, [("Input Tax Credit", "Tax", [])]),
        ]),
        ("Fixed Assets", None, [
            ("Plant and Machinery", "Fixed Asset", []),
            ("Accumulated Depreciation", "Accumulated Depreciation", []),
        ]),
    ]),
    "Liabilities": ("Liability", [
        ("Current Liabilities", None, [
            ("Accounts Payable", None, [("Creditors", "Payable", [])]),
            ("Duties and Taxes", None, [("Output Tax Payable", "Tax", [])]),
            ("Stock Liabilities", None, [("Stock Received But Not Billed", "Stock Received But Not Billed", [])]),
        ]),
    ]),
    "Equity": ("Equity", [
        ("Share Capital", "Equity", []),
        ("Retained Earnings", "Equity", []),
    ]),
    "Income": ("Income", [
        ("Direct Income", None, [
            ("Sales", "Income Account", []),
            ("Service Revenue", "Income Account", []),
            ("Sales Returns", "Income Account", []),
        ]),
        ("Indirect Income", None, [("Other Income", "Income Account", [])]),
    ]),
    "Expenses": ("Expense", [
        ("Cost of Goods Sold", "Cost of Goods Sold", []),
        ("Direct Expenses", None, [
            ("Freight and Forwarding", "Expense Account", []),
            ("Purchase Returns", "Expense Account", []),
            ("Warranty Expense", "Expense Account", []),
        ]),
        ("Indirect Expenses", None, [
            ("Administrative Expenses", "Expense Account", []),
            ("Depreciation", "Depreciation", []),
            ("Round Off", "Round Off", []),
        ]),
    ]),
}

DEFAULTS = {
    "receivable": "Debtors",
    "payable": "Creditors",
    "income": "Sales",
    "expense": "Administrative Expenses",
    "cash": "Cash",
    "bank": "Bank Account",
    "round_off": "Round Off",
    "output_tax": "Output Tax Payable",
    "input_tax": "Input Tax Credit",
    "stock": "Stock In Hand",
    "cogs": "Cost of Goods Sold",
    "stock_received_but_not_billed": "Stock Received But Not Billed",
    "freight": "Freight and Forwarding",
    "sales_returns": "Sales Returns",
    "purchase_returns": "Purchase Returns",
    "service_income": "Service Revenue",
    "warranty_expense": "Warranty Expense",
}

BALANCE = {"Asset": "Debit", "Expense": "Debit", "Liability": "Credit", "Equity": "Credit", "Income": "Credit"}


def abbreviation(company):
    if not company.abbreviation:
        company.abbreviation = "".join(word[0] for word in company.company_name.split() if word[0].isalnum())[:5].upper() or "CO"
        Company.objects.filter(pk=company.pk).update(abbreviation=company.abbreviation)
    return company.abbreviation


def _walk(company, nodes, root_type, parent, made):
    for name, account_type, children in nodes:
        account, _ = Account.objects.get_or_create(
            company=company, account_name=name,
            defaults={"root_type": root_type, "account_type": account_type or "", "parent": parent,
                      "is_group": account_type is None, "balance_must_be": BALANCE[root_type] if parent is None else ""},
        )
        made[name] = account
        _walk(company, children, root_type, account, made)


@transaction.atomic
def setup(company):
    """Idempotent: an account already there is kept, a missing one made."""
    abbreviation(company)
    made = {}
    for root, (root_type, children) in TREE.items():
        _walk(company, [(root, None, children)], root_type, None, made)
    main, _ = CostCenter.objects.get_or_create(company=company, cost_center_name="Main", defaults={"is_group": False})
    books, _ = CompanyAccounts.objects.get_or_create(company=company)
    for field, name in DEFAULTS.items():
        if getattr(books, f"{field}_id") is None:
            setattr(books, field, made[name])
    if books.cost_center_id is None:
        books.cost_center = main
    books.save()
    return books


@receiver(post_save, sender=Company)
def books_for_a_new_company(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        setup(instance)

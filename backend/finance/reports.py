"""Finance reports, summed from the general ledger."""

from django.db.models import Sum

from .models import ZERO, GLEntry


def _filtered(params):
    entries = GLEntry.objects.filter(is_cancelled=False)
    if params.get("company"):
        entries = entries.filter(company_id=params["company"])
    if params.get("from_date"):
        entries = entries.filter(posting_date__gte=params["from_date"])
    if params.get("to_date"):
        entries = entries.filter(posting_date__lte=params["to_date"])
    return entries


DATES = [{"key": "company", "label": "Company", "related": "companies"},
         {"key": "from_date", "label": "From", "type": "date"}, {"key": "to_date", "label": "To", "type": "date"}]


def trial_balance(params, user):
    rows = (
        _filtered(params).values("account__account_name", "account__root_type", "company__abbreviation")
        .annotate(debit=Sum("debit"), credit=Sum("credit")).order_by("account__root_type", "account__account_name")
    )
    lines, total_debit, total_credit = [], ZERO, ZERO
    for row in rows:
        net = row["debit"] - row["credit"]
        if not net:
            continue
        debit, credit = (net, ZERO) if net > 0 else (ZERO, -net)
        total_debit += debit
        total_credit += credit
        lines.append({"account": f"{row['account__account_name']} - {row['company__abbreviation']}", "root_type": row["account__root_type"],
                      "debit": str(debit) if debit else "", "credit": str(credit) if credit else ""})
    return {
        "title": "Trial Balance",
        "filters": DATES,
        "columns": [{"key": "account", "label": "Account"}, {"key": "root_type", "label": "Type"},
                    {"key": "debit", "label": "Debit", "align": "right", "money": True},
                    {"key": "credit", "label": "Credit", "align": "right", "money": True}],
        "rows": lines,
        "totals": {"account": "Total", "debit": str(total_debit), "credit": str(total_credit)},
    }


def general_ledger(params, user):
    entries = _filtered(params).select_related("account", "account__company").order_by("posting_date", "id")
    if params.get("account"):
        entries = entries.filter(account_id=params["account"])
    if params.get("voucher_no"):
        entries = entries.filter(voucher_no=params["voucher_no"])
    balance, lines = ZERO, []
    for entry in entries[:2000]:
        balance += entry.debit - entry.credit
        lines.append({"date": entry.posting_date.strftime("%d-%m-%Y"), "account": str(entry.account),
                      "voucher": f"{entry.voucher_type} {entry.voucher_no}", "against": entry.against_voucher,
                      "debit": str(entry.debit) if entry.debit else "", "credit": str(entry.credit) if entry.credit else "",
                      "balance": str(balance)})
    return {
        "title": "General Ledger",
        "filters": [*DATES, {"key": "account", "label": "Account", "related": "accounts"}],
        "columns": [{"key": "date", "label": "Date"}, {"key": "account", "label": "Account"}, {"key": "voucher", "label": "Document"},
                    {"key": "against", "label": "Against"}, {"key": "debit", "label": "Debit", "align": "right", "money": True},
                    {"key": "credit", "label": "Credit", "align": "right", "money": True},
                    {"key": "balance", "label": "Balance", "align": "right", "money": True}],
        "rows": lines,
    }

"""Leave balances, summed from the leave ledger; stored nowhere (I. HR leave)."""

from django.db.models import Q, Sum

from stock.models import num

from .models import LeaveLedgerEntry


def leave_balances(params, user):
    entries = LeaveLedgerEntry.objects.filter(is_cancelled=False)
    if params.get("employee"):
        entries = entries.filter(employee_id=params["employee"])
    if params.get("leave_type"):
        entries = entries.filter(leave_type_id=params["leave_type"])
    rows = entries.values("employee__employee_name", "leave_type__leave_type_name").annotate(
        allocated=Sum("leaves", filter=Q(leaves__gt=0)), balance=Sum("leaves"),
    ).order_by("employee__employee_name", "leave_type__leave_type_name")
    return {
        "title": "Leave Balances",
        "filters": [{"key": "employee", "label": "Employee", "related": "employees"}, {"key": "leave_type", "label": "Leave type", "related": "leave-types"}],
        "columns": [
            {"key": "employee", "label": "Employee"},
            {"key": "leave_type", "label": "Leave type"},
            {"key": "allocated", "label": "Allocated", "align": "right"},
            {"key": "taken", "label": "Taken", "align": "right"},
            {"key": "balance", "label": "Balance", "align": "right"},
        ],
        "rows": [
            {"employee": row["employee__employee_name"], "leave_type": row["leave_type__leave_type_name"], "allocated": num(row["allocated"] or 0),
             "taken": num((row["allocated"] or 0) - row["balance"]), "balance": num(row["balance"])}
            for row in rows
        ],
    }

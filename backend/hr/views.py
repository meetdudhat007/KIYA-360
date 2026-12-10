from accounts.models import SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for

from . import models as m


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display, "search_fields": search_fields,
         "ordering_fields": "__all__", "write_roles": (SYSTEM_MANAGER,), **extra},
    )


ROUTES = {
    "leave-applications": viewset(m.LeaveApplication, "Leave Application",
                                  ["code", "employee", "leave_type", "from_date", "to_date", "total_leave_days", "status"],
                                  ["code", "employee__employee_name"], list_filters=["status", "employee", "leave_type"]),
    "leave-allocations": viewset(m.LeaveAllocation, "Leave Allocation",
                                 ["code", "employee", "leave_type", "leave_period", "total_leaves_allocated", "status"],
                                 ["code", "employee__employee_name"], list_filters=["status", "employee", "leave_type"]),
    "leave-types": viewset(m.LeaveType, "Leave Type", ["leave_type_name", "is_paid_leave", "allow_negative_balance", "max_leaves_allowed"],
                           ["leave_type_name"]),
    "leave-periods": viewset(m.LeavePeriod, "Leave Period", ["period_name", "company", "from_date", "to_date", "is_active"], ["period_name"]),
    "holiday-lists": viewset(m.HolidayList, "Holiday List", ["holiday_list_name", "company", "from_date", "to_date", "total_holidays"],
                             ["holiday_list_name"]),
    # Read-only: only hr.leave writes the ledger.
    "leave-ledger": viewset(m.LeaveLedgerEntry, "Leave Ledger Entry",
                            ["posting_date", "employee", "leave_type", "leaves", "voucher_type", "voucher_no", "is_cancelled"],
                            ["voucher_no", "employee__employee_name"], list_filters=["employee", "leave_type"],
                            http_method_names=["get", "head", "options"]),
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

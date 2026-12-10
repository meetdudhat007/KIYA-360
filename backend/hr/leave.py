"""The leave ledger -- the only writer of LeaveLedgerEntry (I. HR leave)."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum

from stock.models import num

from .models import ZERO, LeaveLedgerEntry


def post(voucher_type, voucher_no, employee, leave_type, company, posting_date, leaves, from_date=None, to_date=None,
         leave_period=None, remarks=""):
    """One entry: positive grants days, negative uses them."""
    if not leaves:
        raise ValidationError(f"{voucher_type} {voucher_no}: an entry of zero days moves nothing.")
    if LeaveLedgerEntry.objects.filter(voucher_type=voucher_type, voucher_no=voucher_no, is_cancelled=False).exists():
        raise ValidationError(f"{voucher_type} {voucher_no} is already on the leave ledger. Cancel it before posting again.")
    return LeaveLedgerEntry.objects.create(employee=employee, leave_type=leave_type, company=company, posting_date=posting_date,
                                           leaves=leaves, from_date=from_date, to_date=to_date, leave_period=leave_period,
                                           voucher_type=voucher_type, voucher_no=voucher_no, remarks=remarks)


@transaction.atomic
def reverse(voucher_type, voucher_no):
    """Write the opposite of a document's live entries and flag both cancelled."""
    originals = list(LeaveLedgerEntry.objects.select_for_update().filter(voucher_type=voucher_type, voucher_no=voucher_no, is_cancelled=False))
    for row in originals:
        LeaveLedgerEntry.objects.create(employee=row.employee, leave_type=row.leave_type, company=row.company, posting_date=row.posting_date,
                                        leaves=-row.leaves, from_date=row.from_date, to_date=row.to_date, leave_period=row.leave_period,
                                        voucher_type=voucher_type, voucher_no=voucher_no, is_cancelled=True, remarks=f"Reverses entry {row.pk}")
    LeaveLedgerEntry.objects.filter(pk__in=[row.pk for row in originals]).update(is_cancelled=True)
    return len(originals)


def balance(employee, leave_type, on=None, company=None):
    """Days available: the sum of every live entry up to `on`, and nothing else."""
    entries = LeaveLedgerEntry.objects.filter(employee=employee, leave_type=leave_type, is_cancelled=False)
    if company is not None:
        entries = entries.filter(company=company)
    if on is not None:
        entries = entries.filter(posting_date__lte=on)
    return entries.aggregate(total=Sum("leaves"))["total"] or ZERO


def check_can_use(employee, leave_type, days, on, company):
    available = balance(employee, leave_type, on, company)
    if days > available and not leave_type.allow_negative_balance:
        raise ValidationError(f"{employee} has {num(available)} day(s) of {leave_type} available and this application is for {num(days)}. "
                              "Allocate more leave, or allow a negative balance on the leave type.")

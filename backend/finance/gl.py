"""The only writer of the general ledger (E. Ledger, F. Guards).

A posting is a list of lines that must balance, each on a ledger (not
group) account of the posting company. Cancelling a document writes the
same lines reversed and marks both sides cancelled, so the books show what
happened and still net to nil. What a party owes, and what is still owed on
a document, are read from here -- never from a stored total (M. Settlement).
"""

from dataclasses import dataclass
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q, Sum

from .models import ZERO, Account, CompanyAccounts, GLEntry

CENT = Decimal("0.01")


@dataclass
class Line:
    account: Account
    debit: Decimal = ZERO
    credit: Decimal = ZERO
    party_type: str = ""
    party_id: int | None = None
    against_voucher_type: str = ""
    against_voucher: str = ""
    cost_center: object = None
    remarks: str = ""


def books(company):
    try:
        return company.books
    except CompanyAccounts.DoesNotExist:
        raise ValidationError(f"{company} has no chart of accounts yet.")


def default(company, name, purpose):
    account = getattr(books(company), name)
    if account is None:
        raise ValidationError(f"{company} has no {purpose} account set, so this cannot be posted. Set it under Company Accounts.")
    return account


@transaction.atomic
def post(voucher_type, voucher_no, company, posting_date, lines):
    lines = [line for line in lines if (line.debit or ZERO) or (line.credit or ZERO)]
    if not lines:
        raise ValidationError("There is nothing to post.")
    debit = sum((Decimal(line.debit or 0).quantize(CENT) for line in lines), ZERO)
    credit = sum((Decimal(line.credit or 0).quantize(CENT) for line in lines), ZERO)
    if debit != credit:
        raise ValidationError(f"The posting does not balance: debits {debit}, credits {credit}.")
    for line in lines:
        if line.account.is_group:
            raise ValidationError(f"{line.account} is a group; a posting must go to an account under it.")
        if line.account.disabled:
            raise ValidationError(f"{line.account} is disabled.")
        if line.account.company_id != company.pk:
            raise ValidationError(f"{line.account} belongs to another company.")
    return [
        GLEntry.objects.create(
            posting_date=posting_date, account=line.account, company=company,
            debit=Decimal(line.debit or 0).quantize(CENT), credit=Decimal(line.credit or 0).quantize(CENT),
            cost_center=line.cost_center, party_type=line.party_type, party_id=line.party_id,
            voucher_type=voucher_type, voucher_no=voucher_no,
            against_voucher_type=line.against_voucher_type, against_voucher=line.against_voucher, remarks=line.remarks,
        )
        for line in lines
    ]


@transaction.atomic
def cancel(voucher_type, voucher_no):
    entries = list(GLEntry.objects.select_for_update().filter(voucher_type=voucher_type, voucher_no=voucher_no, is_cancelled=False))
    for entry in entries:
        GLEntry.objects.create(
            posting_date=entry.posting_date, account=entry.account, company=entry.company,
            debit=entry.credit, credit=entry.debit, cost_center=entry.cost_center,
            party_type=entry.party_type, party_id=entry.party_id, voucher_type=voucher_type, voucher_no=voucher_no,
            against_voucher_type=entry.against_voucher_type, against_voucher=entry.against_voucher,
            remarks=f"Reverses entry {entry.pk}", is_cancelled=True,
        )
    GLEntry.objects.filter(pk__in=[entry.pk for entry in entries]).update(is_cancelled=True)
    return len(entries)


def _net(entries):
    totals = entries.filter(is_cancelled=False).aggregate(debit=Sum("debit"), credit=Sum("credit"))
    return (totals["debit"] or ZERO) - (totals["credit"] or ZERO)


def balance(account, upto=None):
    """Debit minus credit on an account, including everything under it."""
    ids, frontier = {account.pk}, {account.pk}
    while frontier:
        frontier = set(Account.objects.filter(parent_id__in=frontier).values_list("pk", flat=True)) - ids
        ids |= frontier
    entries = GLEntry.objects.filter(account_id__in=ids)
    if upto:
        entries = entries.filter(posting_date__lte=upto)
    return _net(entries)


def party_balance(party_type, party_id, account_type):
    """What a party owes us (Receivable) or we owe them (Payable, as a
    positive number), across all their documents and advances."""
    net = _net(GLEntry.objects.filter(party_type=party_type, party_id=party_id, account__account_type=account_type))
    return net if account_type == "Receivable" else -net


def outstanding(voucher_type, voucher_no, account_type):
    """What is still owed on one document: its own posting to the party
    account, less everything posted against it since."""
    entries = GLEntry.objects.filter(account__account_type=account_type).filter(
        Q(voucher_type=voucher_type, voucher_no=voucher_no, against_voucher="")
        | Q(against_voucher_type=voucher_type, against_voucher=voucher_no)
    )
    net = _net(entries)
    return net if account_type == "Receivable" else -net

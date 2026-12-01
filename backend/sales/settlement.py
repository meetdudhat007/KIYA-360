"""Payments settling invoices -- M. Settlement, FR-FIN-004.

What is owed is read from the ledger, not from a stored total. Allocating
more than an invoice owes is refused, not quietly capped; a payment cannot
allocate more than it is worth, or settle another party's invoice. What is
not allocated is held for the party as an advance. A small residue is
written off only when asked and only within the company's tolerance.
Cancelling a payment puts the debt back.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError

from core.lifecycle import transition
from finance import gl

ZERO = Decimal("0")


def _side(payment):
    return ("Receivable", "Customer", payment.customer_id) if payment.payment_direction == "Receive" else (
        "Payable", "Supplier", getattr(payment, "supplier_id", None))


def check_allocations(payment, rows):
    account_type, party_type, party_id = _side(payment)
    total = ZERO
    for row in rows:
        document = row.get("sales_invoice") or row.get("supplier_invoice")
        amount = row.get("allocated_amount") or ZERO
        if document is None:
            raise ValidationError({"allocations": "Each line names the invoice it settles."})
        owner = getattr(document, "customer_id", None) or getattr(document, "supplier_id", None)
        if owner != party_id:
            raise ValidationError({"allocations": f"{document.code} is another party's invoice."})
        owed = document.outstanding()
        if amount <= 0:
            raise ValidationError({"allocations": f"{document.code}: allocate more than nothing."})
        if amount > owed:
            raise ValidationError({"allocations": f"{document.code} owes {owed}; {amount} cannot be allocated to it."})
        total += amount
    if payment.amount is not None and total > payment.amount:
        raise ValidationError({"allocations": f"The allocations ({total}) are more than the payment ({payment.amount})."})


def post_payment(payment):
    account_type, party_type, party_id = _side(payment)
    company = payment.company
    party_account = gl.default(company, "receivable" if account_type == "Receivable" else "payable", account_type.lower())
    receive = payment.payment_direction == "Receive"
    rows = list(payment.allocations.all())
    check_allocations(payment, [{"sales_invoice": row.sales_invoice, "supplier_invoice": getattr(row, "supplier_invoice", None),
                                 "allocated_amount": row.allocated_amount} for row in rows])
    lines = [gl.Line(payment.bank_account, **{"debit" if receive else "credit": payment.amount})]
    party = {"party_type": party_type, "party_id": party_id}
    side = "credit" if receive else "debit"
    for row in rows:
        document = row.document()
        lines.append(gl.Line(party_account, **{side: row.allocated_amount}, **party,
                             against_voucher_type=document._meta.verbose_name.title(), against_voucher=document.code))
    advance = payment.amount - sum((row.allocated_amount for row in rows), ZERO)
    if advance:
        lines.append(gl.Line(party_account, **{side: advance}, **party, remarks="Advance, not yet allocated"))
    if payment.write_off_residue:
        tolerance = gl.books(company).write_off_tolerance
        for row in rows:
            document = row.document()
            residue = document.outstanding() - row.allocated_amount
            if residue <= 0:
                continue
            if residue > tolerance:
                raise ValidationError(f"{document.code} would still owe {residue}, more than the write-off tolerance of {tolerance}.")
            lines += [
                gl.Line(gl.default(company, "round_off", "round off"), **{"debit" if receive else "credit": residue}),
                gl.Line(party_account, **{side: residue}, **party,
                        against_voucher_type=document._meta.verbose_name.title(), against_voucher=document.code, remarks="Written off"),
            ]
    gl.post("Payment Entry", payment.code, company, payment.payment_date, lines)
    for row in rows:
        refresh_status(row.document())


def cancel_payment(payment):
    gl.cancel("Payment Entry", payment.code)
    for row in payment.allocations.all():
        refresh_status(row.document())


def refresh_status(invoice):
    """Paid, partly paid or unpaid, from what the ledger says is owed --
    for a sales invoice or a supplier's bill alike."""
    if invoice.status in (*invoice.draft_statuses, "Cancelled"):
        return
    owed = invoice.outstanding()
    target = invoice.paid_status if owed <= 0 else (invoice.unpaid_status if owed >= invoice.grand_total else invoice.part_paid_status)
    if target == invoice.unpaid_status and invoice.status == "Overdue":
        return
    if target != invoice.status and target in invoice.lifecycle.allowed_next(invoice.status):
        transition(invoice, target, None)

"""What buying documents post, through stock.ledger and finance.gl only
(P. Procure to Pay, R. Returns).

Goods receipt, on Accepted & Staged:
    debit  Stock In Hand                   what was accepted, at its rate
    credit Stock Received But Not Billed   the same -- ours, owed, unpriced

Supplier bill, on Matched & Approved (DEC-020, DEC-033):
    credit Creditors                       the whole bill: goods, freight, tax
    debit  Stock Received But Not Billed   what the named receipt put there,
                                           read back from the ledger
    debit  the expense account             any difference, either way; or the
                                           whole goods total with no receipt
    debit  Input Tax Credit                the supplier's own tax figure
    debit  Freight and Forwarding          freight and ancillary charges

Debit note, on Issued: Creditors down against the bill, Purchase Returns
and Input Tax Credit given back.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q, Sum

from finance import gl
from finance.models import GLEntry
from stock import ledger

ZERO = Decimal("0")


def receive(receipt):
    from .models import PutawayTask

    total = ZERO
    for line in receipt.items.select_related("item"):
        if line.accepted_qty and line.accepted_qty > 0:
            entry = ledger.receive(line.item, receipt.receiving_warehouse, line.accepted_qty, line.rate,
                                   "Goods Receipt", receipt.code, receipt.receipt_date)
            total += entry.value_change
            PutawayTask.objects.create(goods_receipt=receipt, company=receipt.company, item=line.item,
                                       accepted_qty=line.accepted_qty, created_by=receipt.updated_by)
    if total:
        gl.post("Goods Receipt", receipt.code, receipt.company, receipt.receipt_date, [
            gl.Line(gl.default(receipt.company, "stock", "stock in hand"), debit=total),
            gl.Line(gl.default(receipt.company, "stock_received_but_not_billed", "stock received but not billed"), credit=total),
        ])
    if receipt.purchase_order_id:
        _advance_order(receipt.purchase_order, receipt)


def _advance_order(order, receipt):
    """Partially Received or Completed, counting the receipt being accepted
    now, which is not saved as accepted until this move finishes."""
    from core.lifecycle import transition

    from .models import GoodsReceiptItem

    received = list(GoodsReceiptItem.objects.filter(goods_receipt__purchase_order=order, goods_receipt__status="Accepted & Staged")
                    .exclude(goods_receipt=receipt)) + list(receipt.items.all())
    got = {}
    for line in received:
        got[line.item_id] = got.get(line.item_id, ZERO) + (line.accepted_qty or ZERO)
    complete = all(got.get(line.item_id, ZERO) >= line.qty for line in order.items.all())
    target = "Completed / Closed" if complete else "Partially Received"
    if target != order.status and target in order.lifecycle.allowed_next(order.status):
        transition(order, target, None)


def undo_receipt(receipt):
    if receipt.bills.exclude(status="Cancelled").exists():
        raise ValidationError(f"{receipt.code} has been billed; cancel the bill first.")
    if receipt.putaway_tasks.filter(status="Completed / Binned").exists():
        raise ValidationError(f"Goods from {receipt.code} are already binned.")
    ledger.cancel("Goods Receipt", receipt.code)
    gl.cancel("Goods Receipt", receipt.code)
    receipt.putaway_tasks.exclude(status="Cancelled").update(status="Cancelled")


def awaiting_bill(receipt):
    """What the receipt put into Stock Received But Not Billed and no bill
    has cleared yet -- from the ledger, not recomputed."""
    account = gl.default(receipt.company, "stock_received_but_not_billed", "stock received but not billed")
    totals = GLEntry.objects.filter(account=account, is_cancelled=False).filter(
        Q(voucher_type="Goods Receipt", voucher_no=receipt.code) | Q(against_voucher_type="Goods Receipt", against_voucher=receipt.code)
    ).aggregate(debit=Sum("debit"), credit=Sum("credit"))
    return (totals["credit"] or ZERO) - (totals["debit"] or ZERO)


def post_bill(bill):
    company = bill.company
    party = {"party_type": "Supplier", "party_id": bill.supplier_id}
    lines = [gl.Line(gl.default(company, "payable", "payable"), credit=bill.grand_total, **party, remarks=f"Bill {bill.bill_no}".strip())]
    held = ZERO
    if bill.goods_receipt_id:
        held = awaiting_bill(bill.goods_receipt)
        if held:
            lines.append(gl.Line(gl.default(company, "stock_received_but_not_billed", "stock received but not billed"), debit=held,
                                 against_voucher_type="Goods Receipt", against_voucher=bill.goods_receipt.code))
    difference = bill.net_total - held
    if difference:
        expense = gl.default(company, "expense", "expense")
        lines.append(gl.Line(expense, **({"debit": difference} if difference > 0 else {"credit": -difference}),
                             remarks="Price difference from the receipt" if bill.goods_receipt_id else "Billed with no receipt"))
    if bill.statutory_tax_amount:
        lines.append(gl.Line(gl.default(company, "input_tax", "input tax"), debit=bill.statutory_tax_amount, remarks="Supplier's tax, recoverable"))
    if bill.freight_and_ancillary:
        lines.append(gl.Line(gl.default(company, "freight", "freight"), debit=bill.freight_and_ancillary, remarks="Freight and ancillary, expensed"))
    gl.post("Supplier Invoice", bill.code, company, bill.bill_date, lines)


def post_debit_note(note):
    company = note.company
    if note.supplier_invoice_id:
        owed = note.supplier_invoice.outstanding()
        if note.grand_total > owed:
            raise ValidationError(f"The debit note ({note.grand_total}) is larger than what {note.supplier_invoice.code} still owes ({owed}).")
    against = note.supplier_invoice.code if note.supplier_invoice_id else ""
    lines = [
        gl.Line(gl.default(company, "payable", "payable"), debit=note.grand_total, party_type="Supplier", party_id=note.supplier_id,
                against_voucher_type="Supplier Invoice" if against else "", against_voucher=against),
        gl.Line(gl.default(company, "purchase_returns", "purchase returns"), credit=note.net_total),
    ]
    if note.statutory_tax_amount:
        lines.append(gl.Line(gl.default(company, "input_tax", "input tax"), credit=note.statutory_tax_amount))
    gl.post("Debit Note", note.code, company, note.posting_date, lines)
    if note.supplier_invoice_id:
        from sales.settlement import refresh_status

        refresh_status(note.supplier_invoice)


def undo(document):
    kind = document._meta.verbose_name.title()
    gl.cancel(kind, document.code)
    bill = getattr(document, "supplier_invoice", None)
    if bill is not None:
        from sales.settlement import refresh_status

        refresh_status(bill)

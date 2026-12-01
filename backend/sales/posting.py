"""What selling documents post, through stock.ledger and finance.gl only.

- A dispatch takes the goods out of stock at what they cost (FIFO or moving
  average) and books that cost: cost of goods sold up, stock in hand down
  (perpetual inventory, DEC-030), so the stock account agrees with the stock
  ledger. A serial-tracked item needs one serial number per unit, and the
  same number cannot be delivered twice (V. After-sale service).
- An invoice books what the customer owes, the income line by line, and tax
  component by component to its tax account -- never to round-off, and
  refused rather than guessed if there is nowhere to post it (J. Tax).
- A credit note gives the income back to Sales Returns and the tax back
  with it, against the invoice if it names one (R. Returns).
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Sum

from finance import gl
from stock import ledger

from . import pricing

ZERO = Decimal("0")


def _tax_lines(document, side, against=""):
    """Tax rows as ledger lines; side 'credit' for output tax charged."""
    lines = []
    for component, rate, amount, account in pricing.tax_lines(document.net_total, document.tax_template):
        if not amount:
            continue
        account = account or gl.books(document.company).output_tax
        if account is None:
            raise ValidationError(f"{component} has no account to post to, and {document.company} has no output tax account.")
        lines.append(gl.Line(account, **{side: amount}, remarks=f"{component} {rate.normalize():f}%"))
    return lines


def dispatch(note):
    from .models import DeliveryNoteItem

    for line in note.items.select_related("item"):
        if line.item.is_serial_tracked:
            serials = line.serials()
            if len(serials) != line.qty or len(set(serials)) != len(serials):
                raise ValidationError(f"{line.item.item_code} is serial-tracked: give one serial number per unit ({line.qty.normalize():f}).")
            taken = DeliveryNoteItem.objects.filter(
                item=line.item, delivery_note__status__in=("Dispatched / In Transit", "Delivered"),
            ).exclude(delivery_note=note)
            used = {serial for other in taken for serial in other.serials()}
            twice = sorted(used & set(serials))
            if twice:
                raise ValidationError(f"{line.item.item_code} serial {', '.join(twice)} has already been delivered.")
    if note.sales_order_id:
        from .flow import check_dispatch

        check_dispatch(note)
    total = ZERO
    for line in note.items.select_related("item"):
        entry = ledger.issue(line.item, note.source_warehouse, line.qty, "Delivery Note", note.code, note.delivery_note_date)
        line.valuation_rate, line.stock_value = entry.rate, -entry.value_change
        line.save(update_fields=["valuation_rate", "stock_value"])
        total += -entry.value_change
    books = gl.books(note.company)
    if total:
        gl.post("Delivery Note", note.code, note.company, note.delivery_note_date, [
            gl.Line(gl.default(note.company, "cogs", "cost of goods sold"), debit=total, cost_center=books.cost_center),
            gl.Line(gl.default(note.company, "stock", "stock in hand"), credit=total),
        ])


def post_invoice(invoice):
    company = invoice.company
    books = gl.books(company)
    lines = [gl.Line(gl.default(company, "receivable", "receivable"), debit=invoice.grand_total,
                     party_type="Customer", party_id=invoice.customer_id, remarks=f"Invoice {invoice.code}")]
    for line in invoice.items.select_related("income_account"):
        account = line.income_account or gl.default(company, "income", "income")
        lines.append(gl.Line(account, credit=line.amount, cost_center=books.cost_center))
    lines += _tax_lines(invoice, "credit")
    gl.post("Sales Invoice", invoice.code, company, invoice.posting_date, lines)


def post_credit_note(note):
    company = note.company
    if not note.items.exists():
        raise ValidationError("A return note with no lines gives nothing back.")
    if note.sales_invoice_id:
        owed = note.sales_invoice.outstanding()
        if note.grand_total > owed:
            raise ValidationError(f"The credit note ({note.grand_total}) is larger than what {note.sales_invoice.code} still owes ({owed}).")
    against = note.sales_invoice.code if note.sales_invoice_id else ""
    lines = [gl.Line(gl.default(company, "sales_returns", "sales returns"), debit=note.net_total)]
    lines += _tax_lines(note, "debit")
    lines.append(gl.Line(gl.default(company, "receivable", "receivable"), credit=note.grand_total, party_type="Customer",
                         party_id=note.customer_id, against_voucher_type="Sales Invoice" if against else "", against_voucher=against))
    gl.post("Credit Note", note.code, company, note.posting_date, lines)
    if note.sales_invoice_id:
        from .settlement import refresh_status

        refresh_status(note.sales_invoice)


def undo(document):
    """Cancel a posted document: reverse its stock and ledger postings."""
    kind = document._meta.verbose_name.title()
    ledger.cancel(kind, document.code)
    gl.cancel(kind, document.code)
    invoice = getattr(document, "sales_invoice", None)
    if invoice is not None:
        from .settlement import refresh_status

        refresh_status(invoice)


def stock_value_agrees(company):
    """The stock account's balance against the stock ledger's value."""
    from stock.models import StockLedgerEntry

    ledger_value = StockLedgerEntry.objects.filter(company=company, is_cancelled=False).aggregate(v=Sum("value_change"))["v"] or ZERO
    return gl.balance(gl.books(company).stock), ledger_value

"""Printed documents -- S. Printing, DEC-038, DEC-061, DEC-062.

The sales order and invoice print in the client's GST tax-invoice layout,
the quotation as the client's commercial proposal, and the delivery note and
credit note in a plain layout -- the delivery note with no money at all.
Everything about the seller comes off the Company record and nothing about
any client is written into a template. Figures are worked out here so the
templates only lay them out. The browser prints them, or saves them as PDF.
"""

from decimal import Decimal

from django.template.loader import render_to_string

from stock.models import num

from . import pricing

STATES = {
    "01": "Jammu & Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana",
    "07": "Delhi", "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh",
    "13": "Nagaland", "14": "Manipur", "15": "Mizoram", "16": "Tripura", "17": "Meghalaya", "18": "Assam", "19": "West Bengal",
    "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh", "24": "Gujarat",
    "26": "Dadra & Nagar Haveli and Daman & Diu", "27": "Maharashtra", "29": "Karnataka", "30": "Goa", "31": "Lakshadweep",
    "32": "Kerala", "33": "Tamil Nadu", "34": "Puducherry", "35": "Andaman & Nicobar", "36": "Telangana",
    "37": "Andhra Pradesh", "38": "Ladakh",
}

ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve", "Thirteen",
        "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _below_hundred(n):
    return ONES[n] if n < 20 else (TENS[n // 10] + (" " + ONES[n % 10] if n % 10 else ""))


def _below_thousand(n):
    hundreds, rest = divmod(n, 100)
    return " ".join(part for part in ((ONES[hundreds] + " Hundred") if hundreds else "", _below_hundred(rest) if rest else "") if part)


def words(amount):
    """Indian Rupees One Lakh Sixty Thousand Three Hundred Sixty Two Only."""
    amount = Decimal(amount or 0).quantize(Decimal("0.01"))
    rupees, paise = int(amount), int((amount - int(amount)) * 100)
    if not rupees and not paise:
        return ""
    parts = []
    for size, name in ((10 ** 7, "Crore"), (10 ** 5, "Lakh"), (1000, "Thousand")):
        count, rupees = divmod(rupees, size)
        if count:
            parts.append(f"{words_plain(count)} {name}")
    if rupees:
        parts.append(_below_thousand(rupees))
    text = "Indian Rupees " + " ".join(parts) if parts else "Indian Rupees Zero"
    if paise:
        text += f" and {_below_hundred(paise)} Paise"
    return text + " Only"


def words_plain(n):
    if n < 1000:
        return _below_thousand(n)
    parts = []
    for size, name in ((10 ** 7, "Crore"), (10 ** 5, "Lakh"), (1000, "Thousand")):
        count, n = divmod(n, size)
        if count:
            parts.append(f"{words_plain(count)} {name}")
    if n:
        parts.append(_below_thousand(n))
    return " ".join(parts)


def inr(value, decimals=True):
    """1,35,900.00 -- Indian digit grouping."""
    value = Decimal(value or 0).quantize(Decimal("0.01"))
    sign, value = ("-" if value < 0 else ""), abs(value)
    whole, fraction = f"{value:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    text = ",".join(groups + [tail]) if groups else tail
    return sign + text + (f".{fraction}" if decimals or fraction != "00" else "")


def day(value, fmt="%d-%m-%Y"):
    return value.strftime(fmt) if value else ""


def _seller(company):
    gstin = company.tax_registration_number or ""
    return {
        "name": company.company_name, "address": company.registered_address, "phone": company.contact_phone,
        "email": company.contact_email, "gstin": gstin, "state": STATES.get(gstin[:2], ""), "state_code": gstin[:2],
        "pan": gstin[2:12], "logo": company.logo.url if company.logo else "",
        "bank": {"name": company.bank_name, "account": company.bank_account_number,
                 "branch": " & ".join(part for part in (company.bank_branch, company.bank_ifsc) if part)},
    }


def _party(title, customer, address, gstin):
    gstin = gstin or ""
    return {"title": title, "name": customer.customer_name, "address": address or customer.address, "gstin": gstin,
            "state": STATES.get(gstin[:2], ""), "state_code": gstin[:2]}


def _lines(document, rate_field="rate"):
    taxes = pricing.tax_lines(document.net_total, document.tax_template)
    total_rate = sum((rate for _, rate, _, _ in taxes), Decimal("0"))
    return [{
        "index": index, "name": line.item.item_name or line.item.item_code,
        "points": [point.strip() for point in (line.description or "").splitlines() if point.strip()],
        "hsn": line.item.hsn_sac_code, "gst": f"{total_rate.normalize():f}%" if taxes else "", "qty": num(line.qty),
        "unit": str(line.uom or line.item.stock_uom or ""), "rate": inr(getattr(line, rate_field) or 0),
        "discount": f"{line.discount_percentage.normalize():f}" if getattr(line, "discount_percentage", 0) else "",
        "amount": inr(line.amount), "delivery": getattr(line, "delivery", ""),
    } for index, line in enumerate(document.items.select_related("item", "uom", "item__stock_uom"), start=1)]


def tax_document(document, heading, copy_label, facts, references, box_label, box_text, declaration, footer, ship_address, bill_address):
    taxes = pricing.tax_lines(document.net_total, document.tax_template)
    tax_total = sum((amount for _, _, amount, _ in taxes), Decimal("0"))
    customer = document.customer
    lines = _lines(document)
    return render_to_string("print/tax_document.html", {
        "doc": document, "heading": heading, "copy_label": copy_label, "seller": _seller(document.company),
        "facts": [facts[i:i + 2] for i in range(0, len(facts), 2)],
        "references": [references[i:i + 2] for i in range(0, len(references), 2)],
        "ship_to": _party("Consignee (Ship To)", customer, ship_address, customer.gstin),
        "bill_to": _party("Buyer (Bill To)", customer, bill_address, customer.gstin),
        "box_label": box_label, "box_text": box_text, "lines": lines, "filler": max(12 - len(lines), 1) * 18,
        "taxes": [{"component": c, "rate": f"{r.normalize():f}%", "amount": inr(a)} for c, r, a, _ in taxes],
        "round_off": inr(document.grand_total - document.net_total - tax_total), "net": inr(document.net_total),
        "grand": inr(document.grand_total), "tax_total": inr(tax_total),
        "grand_words": words(document.grand_total), "tax_words": words(tax_total),
        "declaration": declaration, "footer": footer,
    })


def print_invoice(invoice):
    order, note = invoice.sales_order, invoice.delivery_note
    return tax_document(
        invoice, "TAX INVOICE", "Original For Recipient",
        [("Invoice No.", invoice.code), ("Invoice Date", day(invoice.posting_date)), ("Delivery Note", note.code if note else ""),
         ("Mode/Terms of Payment", invoice.payment_terms), ("Sales Order", order.code if order else ""), ("Due Date", day(invoice.due_date))],
        [("Buyer's Order No.", order.customer_po_number if order else ""), ("Order Date", day(order.customer_po_date) if order else ""),
         ("Dispatch Doc No.", note.tracking_number if note else ""), ("Delivery Note Date", day(note.delivery_note_date) if note else ""),
         ("Dispatch Through", note.carrier_details if note else ""), ("Destination", note.ship_to_address if note else "")],
        "Terms of Delivery:", "",
        "We declare that this invoice shows the actual price of the goods described and that all particulars are true and correct.",
        "This is a Computer Generated Invoice",
        (note.ship_to_address if note else "") or (order.shipping_address if order else ""), order.billing_address if order else "",
    )


def print_order(order):
    dates = [line.delivery_date for line in order.items.all() if line.delivery_date]
    return tax_document(
        order, "SALES ORDER", "",
        [("Order No.", order.code), ("Order Date", day(order.order_date or order.created_at)),
         ("Quotation", order.quotation.code if order.quotation else ""), ("Mode/Terms of Payment", order.payment_terms)],
        [("Buyer's Order No.", order.customer_po_number), ("Buyer's Order Date", day(order.customer_po_date))],
        "Terms of Delivery:", f"Delivery by {day(max(dates))}" if dates else "",
        "We acknowledge your order on the terms above.", "This is a Computer Generated Sales Order",
        order.shipping_address, order.billing_address,
    )


def print_quotation(quotation):
    company, customer = quotation.company, quotation.customer
    contact = customer.contacts.order_by("-is_primary", "created_at").first()
    signer = quotation.created_by
    terms = ([f"Payment Terms: {quotation.payment_terms}"] if quotation.payment_terms else []) + [
        line.strip() for line in (quotation.terms or "").splitlines() if line.strip()
    ] + ([f"Validity: Till {day(quotation.valid_till, '%d/%m/%Y')}"] if quotation.valid_till else [])
    taxes = pricing.tax_lines(quotation.net_total, quotation.tax_template)

    def split(term):
        label, sep, rest = term.partition(":")
        return {"label": label, "rest": rest} if sep and len(label) < 40 else {"label": "", "rest": term}

    return render_to_string("print/proposal.html", {
        "doc": quotation, "seller": _seller(company), "customer": customer, "contact": contact,
        "dated": day(quotation.created_at, "%d/%m/%Y"),
        "intro_title": (company.quotation_intro_title or "About Us").upper(),
        "intro": [para for para in (company.quotation_intro or "").splitlines() if para.strip()],
        "lines": [{**line, "rate": inr(line["rate"].replace(",", ""), decimals=False) if line["rate"] else ""} for line in _lines(quotation)],
        "net": inr(quotation.net_total, decimals=False), "grand": inr(quotation.grand_total, decimals=False),
        "taxes": [{"component": c, "rate": f"{r.normalize():f}", "amount": inr(a, decimals=False)} for c, r, a, _ in taxes],
        "terms": [split(term) for term in terms],
        "signer": {"name": signer.full_name if signer else "", "phone": signer.mobile_no if signer else ""},
    })


def print_plain(document, heading, party_label, facts, columns, money):
    rows = []
    for line in document.items.select_related("item"):
        row = {"name": line.item.item_name or line.item.item_code, "points": [p for p in (line.description or "").splitlines() if p.strip()],
               "qty": num(line.qty), "serials": ", ".join(line.serials()) if hasattr(line, "serials") else ""}
        if money:
            row.update(rate=inr(line.rate or 0), amount=inr(line.amount))
        rows.append(row)
    return render_to_string("print/document.html", {
        "doc": document, "heading": heading, "seller": _seller(document.company), "party_label": party_label,
        "party": document.customer, "facts": [(k, v) for k, v in facts if v], "rows": rows, "money": money,
        "totals": [("Net total", inr(document.net_total)), *[(f"{c} at {r.normalize():f}%", inr(a)) for c, r, a, _ in pricing.tax_lines(document.net_total, document.tax_template)],
                   ("Total", inr(document.grand_total))] if money else [],
        "words": words(document.grand_total) if money else "",
    })


def print_delivery_note(note):
    return print_plain(note, "DELIVERY NOTE", "Deliver to", [
        ("Date", day(note.delivery_note_date)), ("Sales order", note.sales_order.code if note.sales_order else ""),
        ("Dispatch through", note.carrier_details), ("Vehicle", note.vehicle_number), ("Ship to", note.ship_to_address),
    ], None, money=False)


def print_credit_note(note):
    return print_plain(note, "CREDIT NOTE", "Credited to", [
        ("Date", day(note.posting_date)), ("Against invoice", note.sales_invoice.code if note.sales_invoice else ""), ("Reason", note.reason),
    ], None, money=True)

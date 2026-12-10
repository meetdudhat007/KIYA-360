"""Customer-to-cash checks the Frappe build passed (02-proven-behaviour.md,
groups D, J, M, O, Q, R, S and T, and the dispatch rules of V), rebuilt."""

from datetime import date, timedelta
from decimal import Decimal as D

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company
from crm.models import Customer
from finance import gl
from finance.models import Account, TaxTemplate
from stock import ledger
from stock.models import Item, ItemPrice, PriceList, Warehouse

from . import posting, printing
from .models import SalesInvoice

DAY = "2026-12-01"


class Sales(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co", tax_registration_number="24BGPPA9556D1ZC",
                                              bank_name="Test Bank", bank_account_number="000111")
        self.customer = Customer.objects.create(customer_name="A V Foundry", company=self.company, gstin="24ACDFA9942L1Z3")
        self.stores = Warehouse.objects.create(warehouse_name="Stores", company=self.company)
        self.coil = Item.objects.create(item_code="COIL", item_name="Induction Coil", hsn_sac_code="85043100")
        self.selling = PriceList.objects.create(price_list_name="Standard Selling", applies_to="Selling", is_default=True)
        self.buying = PriceList.objects.create(price_list_name="Standard Buying", applies_to="Buying")
        ItemPrice.objects.create(item=self.coil, price_list=self.selling, rate=D("1000"))
        self.gst = TaxTemplate.objects.create(template_name="GST 18%", company=self.company)
        self.gst.taxes.create(tax_component="CGST", rate=D("9"))
        self.gst.taxes.create(tax_component="SGST", rate=D("9"))
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)

    # helpers ---------------------------------------------------------------

    def post(self, route, body, status=201):
        response = self.api.post(f"/api/{route}", body, format="json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def move(self, route, record, *statuses):
        for to in statuses:
            response = self.api.post(f"/api/{route}/{record['id']}/transition", {"to": to}, format="json")
            self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def invoice(self, qty=1, rate=None, post=True, customer=None, **extra):
        line = {"item": self.coil.pk, "qty": qty}
        if rate is not None:
            line["rate"] = rate
        invoice = self.post("sales-invoices", {"customer": (customer or self.customer).pk, "company": self.company.pk,
                                                "posting_date": DAY, "price_list": self.selling.pk, "items": [line], **extra})
        return self.move("sales-invoices", invoice, "Posted / Unpaid") if post else invoice

    def account(self, name):
        return Account.objects.get(company=self.company, account_name=name)

    def owed(self, invoice):
        return SalesInvoice.objects.get(pk=invoice["id"]).outstanding()

    # D and O. Pricing and totals ------------------------------------------

    def test_a_rate_nobody_typed_comes_from_the_list_and_a_typed_one_is_kept(self):
        quotation = self.post("quotations", {"customer": self.customer.pk, "company": self.company.pk, "price_list": self.selling.pk,
                                              "items": [{"item": self.coil.pk, "qty": 2}, {"item": self.coil.pk, "qty": 1, "rate": "900"}]})
        lines = quotation["items"]
        self.assertEqual([(line["rate"], line["price_list_rate"]) for line in lines], [("1000.00", "1000.00"), ("900.00", "1000.00")])
        self.assertEqual(quotation["net_total"], "2900.00")

    def test_quotation_lines_compute_amounts_discounts_and_tax(self):
        quotation = self.post("quotations", {"customer": self.customer.pk, "company": self.company.pk, "tax_template": self.gst.pk,
                                              "items": [{"item": self.coil.pk, "qty": 2, "rate": "1000", "discount_percentage": "10"}]})
        self.assertEqual((quotation["net_total"], quotation["total_taxes"], quotation["grand_total"]), ("1800.00", "324.00", "2124.00"))
        refused = self.api.post("/api/quotations", {"customer": self.customer.pk, "company": self.company.pk,
                                                     "items": [{"item": self.coil.pk, "qty": 1, "rate": "1", "discount_percentage": "120"}]}, format="json")
        self.assertIn("0 to 100", str(refused.json()))

    def test_a_sale_will_not_price_from_a_buying_list_and_nobody_types_the_list_rate(self):
        refused = self.api.post("/api/quotations", {"customer": self.customer.pk, "company": self.company.pk, "price_list": self.buying.pk,
                                                     "items": [{"item": self.coil.pk, "qty": 1}]}, format="json")
        self.assertIn("buying list", str(refused.json()))
        meta = self.api.options("/api/quotations").json()["fields"]["items"]["child"]["children"]
        self.assertTrue(meta["price_list_rate"]["read_only"])

    # T. Order to invoice --------------------------------------------------

    def test_an_accepted_quotation_becomes_an_order_then_a_dispatch_then_an_invoice_once(self):
        ledger.receive(self.coil, self.stores, D(10), D(600), "Goods Receipt", "GR-1", date(2026, 11, 1))
        gl.post("Goods Receipt", "GR-1", self.company, date(2026, 11, 1), [  # as a goods receipt will post (step 7)
            gl.Line(self.account("Stock In Hand"), debit=D(6000)), gl.Line(self.account("Stock Received But Not Billed"), credit=D(6000))])
        quotation = self.post("quotations", {"customer": self.customer.pk, "company": self.company.pk, "tax_template": self.gst.pk,
                                              "items": [{"item": self.coil.pk, "qty": 3, "rate": "1000", "discount_percentage": "10"}]})
        refused = self.api.post(f"/api/quotations/{quotation['id']}/make-order")
        self.assertIn("only an Accepted quotation", str(refused.json()))
        self.move("quotations", quotation, "Pending Approval", "Issued / Sent", "Accepted")
        order_id = self.api.post(f"/api/quotations/{quotation['id']}/make-order").json()["id"]
        self.assertEqual(self.api.post(f"/api/quotations/{quotation['id']}/make-order").status_code, 400)
        order = self.api.get(f"/api/sales-orders/{order_id}").json()
        self.assertEqual((order["items"][0]["rate"], order["grand_total"]), ("900.00", "3186.00"))
        self.move("sales-orders", order, "Confirmed / Booked")
        note_id = self.api.post(f"/api/sales-orders/{order_id}/make-delivery").json()["id"]
        note = self.api.get(f"/api/delivery-notes/{note_id}").json()
        too_many = self.api.patch(f"/api/delivery-notes/{note_id}", {"items": [{**note["items"][0], "qty": 4}]}, format="json")
        self.assertEqual(too_many.status_code, 200)
        self.assertIn("only 3 left", str(self.api.post(f"/api/delivery-notes/{note_id}/transition", {"to": "Dispatched / In Transit"}, format="json").json()))
        self.api.patch(f"/api/delivery-notes/{note_id}", {"items": [{**note["items"][0], "qty": 3}]}, format="json")
        self.move("delivery-notes", note, "Dispatched / In Transit")
        self.assertEqual(ledger.held(self.coil), D(7))
        stock_gl, stock_ledger = posting.stock_value_agrees(self.company)
        self.assertEqual(stock_gl, stock_ledger)
        self.assertEqual(gl.balance(self.account("Cost of Goods Sold")), D("1800"))
        invoice_id = self.api.post(f"/api/delivery-notes/{note_id}/make-invoice").json()["id"]
        self.assertEqual(self.api.post(f"/api/delivery-notes/{note_id}/make-invoice").status_code, 400)
        invoice = self.api.get(f"/api/sales-invoices/{invoice_id}").json()
        self.assertEqual((invoice["items"][0]["rate"], invoice["grand_total"]), ("900.00", "3186.00"))

    # E, J. Posting --------------------------------------------------------

    def test_an_invoice_posts_the_receivable_income_and_each_tax_to_a_tax_account(self):
        invoice = self.invoice(2, "1000", tax_template=self.gst.pk)
        self.assertEqual(self.owed(invoice), D("2360"))
        self.assertEqual(gl.balance(self.account("Debtors")), D("2360"))
        self.assertEqual(gl.balance(self.account("Sales")), D("-2000"))
        self.assertEqual(gl.balance(self.account("Output Tax Payable")), D("-360"))
        self.assertEqual(gl.balance(self.account("Round Off")), D("0"))
        self.assertIn("can no longer be changed", str(self.api.patch(f"/api/sales-invoices/{invoice['id']}", {"payment_terms": "x"}, format="json").json()))

    def test_tax_with_nowhere_to_post_is_refused_not_guessed(self):
        books = self.company.books
        books.output_tax = None
        books.save()
        invoice = self.invoice(1, "100", post=False, tax_template=self.gst.pk)
        refused = self.api.post(f"/api/sales-invoices/{invoice['id']}/transition", {"to": "Posted / Unpaid"}, format="json")
        self.assertIn("no output tax account", str(refused.json()))

    # Q. Credit control ----------------------------------------------------

    def test_credit_limits_and_holds(self):
        self.customer.credit_limit = D("1500")
        self.customer.save()
        self.invoice(1, "1000")
        refused = self.api.post(f"/api/sales-invoices/{self.invoice(1, '1000', post=False)['id']}/transition", {"to": "Posted / Unpaid"}, format="json")
        self.assertIn("over their credit limit", str(refused.json()))
        self.customer.credit_limit = None
        self.customer.credit_hold = True
        self.customer.save()
        refused = self.api.post(f"/api/sales-invoices/{self.invoice(1, '1', post=False)['id']}/transition", {"to": "Posted / Unpaid"}, format="json")
        self.assertIn("credit hold", str(refused.json()))

    def test_a_payment_gives_the_headroom_back_and_a_blank_limit_is_no_limit(self):
        self.customer.credit_limit = D("1500")
        self.customer.save()
        first = self.invoice(1, "1000")
        self.pay(D("1000"), [(first, "1000")])
        self.invoice(1, "1000")
        self.customer.credit_limit = None
        self.customer.save()
        self.invoice(1, "99999")

    # M. Settlement --------------------------------------------------------

    def pay(self, amount, allocations=(), write_off=False, status=201):
        payment = self.api.post("/api/payments", {
            "customer": self.customer.pk, "company": self.company.pk, "payment_date": DAY, "amount": str(amount),
            "bank_account": self.account("Bank Account").pk, "write_off_residue": write_off,
            "allocations": [{"sales_invoice": invoice["id"], "allocated_amount": str(value)} for invoice, value in allocations],
        }, format="json")
        self.assertEqual(payment.status_code, status, payment.content)
        if status != 201:
            return payment.json()
        return self.move("payments", payment.json(), "Pending Bank Authorization", "Disbursed / Cleared")

    def test_a_receipt_settles_an_invoice_and_a_part_payment_says_what_is_left(self):
        invoice = self.invoice(1, "1000")
        self.pay(D("400"), [(invoice, "400")])
        self.assertEqual(self.owed(invoice), D("600"))
        self.assertEqual(SalesInvoice.objects.get(pk=invoice["id"]).status, "Partly Paid")
        payment = self.pay(D("600"), [(invoice, "600")])
        self.assertEqual(SalesInvoice.objects.get(pk=invoice["id"]).status, "Paid")
        self.assertEqual(gl.balance(self.account("Bank Account")), D("1000"))
        self.move("payments", payment, "Cancelled")
        self.assertEqual(self.owed(invoice), D("600"))

    def test_allocation_limits_and_parties(self):
        invoice = self.invoice(1, "1000")
        self.assertIn("owes 1000.00", str(self.pay(D("2000"), [(invoice, "1500")], status=400)))
        self.assertIn("more than the payment", str(self.pay(D("100"), [(invoice, "500")], status=400)))
        other = Customer.objects.create(customer_name="Someone Else", company=self.company)
        theirs = self.invoice(1, "100", customer=other)
        self.assertIn("another party", str(self.pay(D("100"), [(theirs, "100")], status=400)))

    def test_one_payment_settles_several_invoices_and_an_overpayment_is_held(self):
        first, second = self.invoice(1, "1000"), self.invoice(1, "500")
        payment = self.pay(D("2000"), [(first, "1000"), (second, "500")])
        self.assertEqual((self.owed(first), self.owed(second)), (D("0"), D("0")))
        self.assertEqual(payment["unallocated_amount"], "500.00")
        self.assertEqual(gl.party_balance("Customer", self.customer.pk, "Receivable"), D("-500"))

    def test_money_moves_only_through_bank_or_cash(self):
        refused = self.api.post("/api/payments", {"customer": self.customer.pk, "company": self.company.pk, "payment_date": DAY,
                                                   "amount": "10", "bank_account": self.account("Sales").pk}, format="json")
        self.assertIn("not a bank or cash account", str(refused.json()))

    def test_a_small_residue_is_written_off_only_when_asked_and_within_tolerance(self):
        books = self.company.books
        books.write_off_tolerance = D("5")
        books.save()
        invoice = self.invoice(1, "1000")
        self.pay(D("997"), [(invoice, "997")])
        self.assertEqual(self.owed(invoice), D("3"))
        second = self.invoice(1, "1000")
        self.pay(D("997"), [(second, "997")], write_off=True)
        self.assertEqual(self.owed(second), D("0"))
        third = self.invoice(1, "1000")
        payment = self.api.post("/api/payments", {"customer": self.customer.pk, "company": self.company.pk, "payment_date": DAY, "amount": "900",
                                                   "bank_account": self.account("Bank Account").pk, "write_off_residue": True,
                                                   "allocations": [{"sales_invoice": third["id"], "allocated_amount": "900"}]}, format="json").json()
        self.move("payments", payment, "Pending Bank Authorization")
        refused = self.api.post(f"/api/payments/{payment['id']}/transition", {"to": "Disbursed / Cleared"}, format="json")
        self.assertIn("more than the write-off tolerance", str(refused.json()))

    # R. Returns -----------------------------------------------------------

    def credit(self, invoice=None, rate="100", status=201, customer=None):
        note = self.api.post("/api/credit-notes", {
            "customer": (customer or self.customer).pk, "company": self.company.pk, "posting_date": DAY, "reason": "Damaged",
            "tax_template": self.gst.pk, "sales_invoice": invoice["id"] if invoice else None,
            "items": [{"item": self.coil.pk, "qty": 1, "rate": rate}],
        }, format="json")
        self.assertEqual(note.status_code, status, note.content)
        return note.json()

    def test_credit_notes_reduce_close_and_respect_the_invoice(self):
        invoice = self.invoice(1, "1000", tax_template=self.gst.pk)
        note = self.credit(invoice, "100")
        self.move("credit-notes", note, "Pending Approval", "Issued")
        self.assertEqual(self.owed(invoice), D("1062"))
        self.assertEqual(gl.balance(self.account("Sales Returns")), D("100"))
        self.assertEqual(gl.balance(self.account("Output Tax Payable")), D("-162"))
        too_big = self.credit(invoice, "2000")
        self.move("credit-notes", too_big, "Pending Approval")
        refused = self.api.post(f"/api/credit-notes/{too_big['id']}/transition", {"to": "Issued"}, format="json")
        self.assertIn("larger than what", str(refused.json()))
        whole = self.credit(invoice, "900")
        self.move("credit-notes", whole, "Pending Approval", "Issued")
        self.assertEqual(self.owed(invoice), D("0"))
        self.assertEqual(SalesInvoice.objects.get(pk=invoice["id"]).status, "Paid")
        self.move("credit-notes", whole, "Cancelled")
        self.assertEqual(self.owed(invoice), D("1062"))
        other = Customer.objects.create(customer_name="Someone Else", company=self.company)
        self.assertIn("another customer", str(self.credit(invoice, customer=other, status=400)))

    def test_a_credit_note_naming_no_invoice_is_owed_to_the_customer_and_needs_lines(self):
        note = self.credit(None, "100")
        self.move("credit-notes", note, "Pending Approval", "Issued")
        self.assertEqual(gl.party_balance("Customer", self.customer.pk, "Receivable"), D("-118"))
        refused = self.api.post("/api/credit-notes", {"customer": self.customer.pk, "company": self.company.pk, "posting_date": DAY,
                                                       "reason": "x", "items": []}, format="json")
        self.assertIn("at least one line", str(refused.json()))

    # V. Dispatch with serial numbers -------------------------------------

    def test_a_serial_tracked_item_needs_one_serial_per_unit_and_never_the_same_twice(self):
        furnace = Item.objects.create(item_code="FURNACE", is_serial_tracked=True)
        ledger.receive(furnace, self.stores, D(3), D(100000), "Goods Receipt", "GR-1", date(2026, 11, 1))
        note = lambda serials: self.post("delivery-notes", {  # noqa: E731
            "customer": self.customer.pk, "company": self.company.pk, "source_warehouse": self.stores.pk, "delivery_note_date": DAY,
            "items": [{"item": furnace.pk, "qty": 2, "serial_numbers": serials}]})
        refused = self.api.post(f"/api/delivery-notes/{note('KF-1')['id']}/transition", {"to": "Dispatched / In Transit"}, format="json")
        self.assertIn("one serial number per unit", str(refused.json()))
        self.move("delivery-notes", note("KF-1\nKF-2"), "Dispatched / In Transit")
        again = note("KF-2\nKF-3")
        refused = self.api.post(f"/api/delivery-notes/{again['id']}/transition", {"to": "Dispatched / In Transit"}, format="json")
        self.assertIn("KF-2 has already been delivered", str(refused.json()))

    # S. Printing ----------------------------------------------------------

    def test_documents_print_in_the_clients_layouts(self):
        invoice = self.invoice(13, "10000", tax_template=self.gst.pk)
        page = self.api.get(f"/api/sales-invoices/{invoice['id']}/print").content.decode()
        for fragment in ("TAX INVOICE", invoice["code"], "85043100", "CGST", "9%", "1,53,400.00",
                         "Indian Rupees One Lakh Fifty Three Thousand Four Hundred Only", "BGPPA9556D", "Gujarat", "Test Bank", "24ACDFA9942L1Z3"):
            self.assertIn(fragment, page)
        note = self.post("delivery-notes", {"customer": self.customer.pk, "company": self.company.pk, "source_warehouse": self.stores.pk,
                                             "delivery_note_date": DAY, "items": [{"item": self.coil.pk, "qty": 1}]})
        page = self.api.get(f"/api/delivery-notes/{note['id']}/print").content.decode()
        self.assertIn("DELIVERY NOTE", page)
        self.assertNotIn("1,000", page)
        self.company.quotation_intro_title, self.company.quotation_intro = "Working Ethics", "We serve well."
        self.company.save()
        quotation = self.post("quotations", {"customer": self.customer.pk, "company": self.company.pk, "subject": "Commissioning",
                                              "items": [{"item": self.coil.pk, "qty": 1, "rate": "130000", "delivery": "After erection"}]})
        page = self.api.get(f"/api/quotations/{quotation['id']}/print").content.decode()
        for fragment in ("QUOTATION", "WORKING ETHICS", "We serve well.", "Commissioning", "After erection", "1,30,000"):
            self.assertIn(fragment, page)

    def test_amounts_in_words(self):
        self.assertEqual(printing.words(D("160362")), "Indian Rupees One Lakh Sixty Thousand Three Hundred Sixty Two Only")
        self.assertEqual(printing.words(D("24462")), "Indian Rupees Twenty Four Thousand Four Hundred Sixty Two Only")
        self.assertEqual(printing.inr(D("135900")), "1,35,900.00")

    def test_an_overdue_invoice_is_marked_by_the_clock(self):
        from .jobs import mark_overdue

        invoice = self.invoice(1, "100", due_date=(date(2026, 12, 1) - timedelta(days=0)).isoformat())
        SalesInvoice.objects.filter(pk=invoice["id"]).update(due_date=date(2020, 1, 1))
        self.assertEqual(mark_overdue(), 1)
        self.assertEqual(SalesInvoice.objects.get(pk=invoice["id"]).status, "Overdue")

    # Stock reservation ------------------------------------------------------

    def test_stock_is_reserved_for_an_order_and_a_nil_reservation_refused(self):
        order = self.post("sales-orders", {"customer": self.customer.pk, "company": self.company.pk, "items": [{"item": self.coil.pk, "qty": 2}]})
        body = {"sales_order": order["id"], "company": self.company.pk, "item": self.coil.pk, "warehouse": self.stores.pk}
        self.assertIn("more than nothing", str(self.post("stock-reservations", {**body, "reserved_qty": 0}, status=400)))
        self.assertTrue(self.post("stock-reservations", {**body, "reserved_qty": 2})["code"].startswith("RSV-"))

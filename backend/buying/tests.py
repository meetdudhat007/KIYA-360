"""Procure-to-pay checks the Frappe build passed (02-proven-behaviour.md,
groups N, O, P and R), rebuilt."""

from decimal import Decimal as D

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.lifecycle import transition
from core.models import Company
from finance import gl
from finance.models import Account, GLEntry
from stock import ledger
from stock.models import Item, ItemPrice, PriceList, Warehouse

from .models import PurchaseOrder, Supplier, SupplierInvoice

DAY = "2026-12-01"


class Buying(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.stores = Warehouse.objects.create(warehouse_name="Stores", company=self.company)
        self.coil = Item.objects.create(item_code="COIL")
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.user = user
        self.api = APIClient()
        self.api.force_authenticate(user)
        self.supplier = Supplier.objects.create(supplier_name="Kelvinotherm", company=self.company)
        for status in ("Under Compliance Review", "Approved / Active"):
            transition(self.supplier, status, user)

    def post(self, route, body, status=201):
        response = self.api.post(f"/api/{route}", body, format="json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def move(self, route, record, *statuses, status=200):
        for to in statuses:
            response = self.api.post(f"/api/{route}/{record['id']}/transition", {"to": to}, format="json")
            self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def account(self, name):
        return gl.balance(Account.objects.get(company=self.company, account_name=name))

    def receipt(self, arrived, rejected=0, rate="100", order=None, accept=True):
        receipt = self.post("goods-receipts", {
            "supplier": self.supplier.pk, "company": self.company.pk, "receipt_date": DAY, "receiving_warehouse": self.stores.pk,
            "purchase_order": order["id"] if order else None,
            "items": [{"item": self.coil.pk, "qty_arrived": arrived, "qty_rejected_on_arrival": rejected, "rate": rate}],
        })
        if accept:
            receipt = self.move("goods-receipts", receipt, "Received in Bay", "Pending Inspection", "Accepted & Staged")
        return receipt

    def bill(self, net_rate, qty=10, receipt=None, freight="0", tax="0", approve=True):
        bill = self.post("supplier-invoices", {
            "supplier": self.supplier.pk, "company": self.company.pk, "bill_date": DAY, "bill_no": "B-1",
            "goods_receipt": receipt["id"] if receipt else None, "freight_and_ancillary": freight, "statutory_tax_amount": tax,
            "items": [{"item": self.coil.pk, "qty": qty, "rate": net_rate}],
        })
        return self.move("supplier-invoices", bill, "Matched & Approved") if approve else bill

    # N. Stock at the gate ------------------------------------------------

    def test_goods_turned_away_never_enter_stock_and_only_what_was_accepted_is_put_away(self):
        receipt = self.receipt(10, rejected=2)
        self.assertEqual(ledger.held(self.coil, self.stores), D(8))
        tasks = self.api.get(f"/api/putaway-tasks?goods_receipt={receipt['id']}").json()["results"]
        self.assertEqual([task["accepted_qty"] for task in tasks], ["8.000"])
        turned = self.receipt(5, accept=False)
        self.move("goods-receipts", turned, "Rejected at Gate")
        self.assertEqual(ledger.held(self.coil, self.stores), D(8))
        self.assertEqual(self.account("Stock In Hand"), D(800))
        self.assertEqual(self.account("Stock Received But Not Billed"), D(-800))

    # O and P. Ordering -----------------------------------------------------

    def test_a_purchase_order_posts_nothing_and_needs_an_approved_supplier(self):
        buying = PriceList.objects.create(price_list_name="Buying", applies_to="Buying")
        ItemPrice.objects.create(item=self.coil, price_list=buying, rate=D("90"))
        order = self.post("purchase-orders", {"supplier": self.supplier.pk, "company": self.company.pk, "price_list": buying.pk,
                                               "items": [{"item": self.coil.pk, "qty": 10}]})
        self.assertEqual(order["grand_total"], "900.00")
        self.move("purchase-orders", order, "Pending Approval", "Approved / Ordered")
        self.assertFalse(GLEntry.objects.exists())
        prospect = Supplier.objects.create(supplier_name="New Co", company=self.company)
        other = self.post("purchase-orders", {"supplier": prospect.pk, "company": self.company.pk, "items": [{"item": self.coil.pk, "qty": 1, "rate": "5"}]})
        self.move("purchase-orders", other, "Pending Approval")
        refused = self.api.post(f"/api/purchase-orders/{other['id']}/transition", {"to": "Approved / Ordered"}, format="json")
        self.assertIn("only an approved supplier", str(refused.json()))

    def test_a_suppliers_own_quoted_price_is_left_alone(self):
        buying = PriceList.objects.create(price_list_name="Buying", applies_to="Buying")
        ItemPrice.objects.create(item=self.coil, price_list=buying, rate=D("90"))
        quote = self.post("supplier-quotations", {"supplier": self.supplier.pk, "company": self.company.pk, "items": [{"item": self.coil.pk, "qty": 10, "rate": "75"}]})
        order = self.post("purchase-orders", {"supplier": self.supplier.pk, "company": self.company.pk, "price_list": buying.pk,
                                               "supplier_quotation": quote["id"], "items": [{"item": self.coil.pk, "qty": 10, "rate": "75"}]})
        self.assertEqual(order["items"][0]["rate"], "75.00")

    def test_receiving_against_an_order_moves_it_along(self):
        order = self.post("purchase-orders", {"supplier": self.supplier.pk, "company": self.company.pk, "items": [{"item": self.coil.pk, "qty": 10, "rate": "100"}]})
        self.move("purchase-orders", order, "Pending Approval", "Approved / Ordered")
        self.receipt(6, order=order)
        self.assertEqual(PurchaseOrder.objects.get(pk=order["id"]).status, "Partially Received")
        self.receipt(4, order=order)
        self.assertEqual(PurchaseOrder.objects.get(pk=order["id"]).status, "Completed / Closed")

    # P. The supplier's bill ----------------------------------------------

    def test_the_bill_clears_the_receipt_and_creates_the_whole_payable(self):
        receipt = self.receipt(10, rate="100")
        self.bill("100", receipt=receipt, freight="50", tax="180")
        self.assertEqual(self.account("Stock Received But Not Billed"), D(0))
        self.assertEqual(self.account("Creditors"), D(-1230))
        self.assertEqual(self.account("Input Tax Credit"), D(180))
        self.assertEqual(self.account("Freight and Forwarding"), D(50))
        self.assertEqual(self.account("Administrative Expenses"), D(0))

    def test_a_bill_above_or_below_the_receipt_shows_the_difference(self):
        above = self.receipt(10, rate="100")
        self.bill("110", receipt=above)
        self.assertEqual(self.account("Administrative Expenses"), D(100))
        below = self.receipt(10, rate="100")
        self.bill("95", receipt=below)
        self.assertEqual(self.account("Administrative Expenses"), D(50))
        self.assertEqual(self.account("Stock Received But Not Billed"), D(0))

    def test_a_bill_with_no_receipt_is_an_expense_outright(self):
        self.bill("100", qty=3)
        self.assertEqual(self.account("Administrative Expenses"), D(300))
        self.assertEqual(self.account("Creditors"), D(-300))

    def test_paying_a_supplier_settles_and_closes_the_bill_and_cancelling_a_bill_reverses_it(self):
        bill = self.bill("100", qty=10)
        payment = self.post("payments", {"payment_direction": "Pay", "supplier": self.supplier.pk, "company": self.company.pk,
                                          "payment_date": DAY, "amount": "600", "bank_account": Account.objects.get(company=self.company, account_name="Bank Account").pk,
                                          "allocations": [{"supplier_invoice": bill["id"], "allocated_amount": "600"}]})
        self.move("payments", payment, "Pending Bank Authorization", "Disbursed / Cleared")
        self.assertEqual((SupplierInvoice.objects.get(pk=bill["id"]).outstanding(), SupplierInvoice.objects.get(pk=bill["id"]).status), (D(400), "Partly Paid"))
        payment = self.post("payments", {"payment_direction": "Pay", "supplier": self.supplier.pk, "company": self.company.pk,
                                          "payment_date": DAY, "amount": "400", "bank_account": Account.objects.get(company=self.company, account_name="Bank Account").pk,
                                          "allocations": [{"supplier_invoice": bill["id"], "allocated_amount": "400"}]})
        self.move("payments", payment, "Pending Bank Authorization", "Disbursed / Cleared")
        self.assertEqual(SupplierInvoice.objects.get(pk=bill["id"]).status, "Paid in Full")
        self.assertEqual(self.account("Creditors"), D(0))
        second = self.bill("100", qty=1)
        self.move("supplier-invoices", second, "Cancelled")
        self.assertEqual(self.account("Administrative Expenses"), D(1000))
        self.assertEqual(GLEntry.objects.filter(voucher_no=second["code"]).count(), 4)

    # R. Debit notes --------------------------------------------------------

    def test_a_debit_note_reduces_what_we_owe_has_its_own_account_and_stays_with_its_supplier(self):
        bill = self.bill("100", qty=10)
        note = self.post("debit-notes", {"supplier": self.supplier.pk, "company": self.company.pk, "posting_date": DAY, "reason": "Damaged",
                                          "supplier_invoice": bill["id"], "items": [{"item": self.coil.pk, "qty": 2, "rate": "100"}]})
        self.move("debit-notes", note, "Pending Approval", "Issued")
        self.assertEqual(SupplierInvoice.objects.get(pk=bill["id"]).outstanding(), D(800))
        self.assertEqual(self.account("Purchase Returns"), D(-200))
        other = Supplier.objects.create(supplier_name="Other Supplier", company=self.company)
        refused = self.api.post("/api/debit-notes", {"supplier": other.pk, "company": self.company.pk, "posting_date": DAY, "reason": "x",
                                                      "supplier_invoice": bill["id"], "items": [{"item": self.coil.pk, "qty": 1, "rate": "1"}]}, format="json")
        self.assertIn("another supplier", str(refused.json()))

    def test_the_buying_ledger_balances(self):
        receipt = self.receipt(10, rate="100")
        self.bill("120", receipt=receipt, tax="216", freight="40")
        totals = self.api.get("/api/reports/trial-balance").json()["totals"]
        self.assertEqual(totals["debit"], totals["credit"])

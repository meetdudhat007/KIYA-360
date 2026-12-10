"""After-sale service checks the Frappe build passed (02-proven-behaviour.md, group V)."""

from datetime import date
from decimal import Decimal as D

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company
from crm.models import Customer
from finance import gl
from finance.models import Account
from sales import posting
from stock import ledger
from stock.models import Item, ItemPrice, PriceList, Warehouse

from . import entitlement
from .models import Asset, ServiceContract

DAY = "2026-12-01"


class Service(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.customer = Customer.objects.create(customer_name="A V Foundry", company=self.company)
        self.stores = Warehouse.objects.create(warehouse_name="Stores", company=self.company)
        self.van = Warehouse.objects.create(warehouse_name="Service Van", company=self.company)
        self.furnace = Item.objects.create(item_code="FURNACE", item_name="Induction Furnace", is_serial_tracked=True, warranty_period_months=12)
        self.coil = Item.objects.create(item_code="COIL")
        self.visit = Item.objects.create(item_code="LABOUR-HR")
        self.selling = PriceList.objects.create(price_list_name="Standard Selling", applies_to="Selling", is_default=True)
        ItemPrice.objects.create(item=self.coil, price_list=self.selling, rate=D("1500"))
        ItemPrice.objects.create(item=self.visit, price_list=self.selling, rate=D("800"))
        self.stock_in(self.furnace, self.stores, 2, 100000)
        self.stock_in(self.coil, self.van, 4, 500)
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)

    # helpers ---------------------------------------------------------------

    def account(self, name):
        return Account.objects.get(company=self.company, account_name=name)

    def stock_in(self, item, warehouse, qty, rate):
        ledger.receive(item, warehouse, D(qty), D(rate), "Goods Receipt", f"GR-{item.item_code}", date(2026, 11, 1))
        gl.post("Goods Receipt", f"GR-{item.item_code}", self.company, date(2026, 11, 1), [
            gl.Line(self.account("Stock In Hand"), debit=D(qty * rate)),
            gl.Line(self.account("Stock Received But Not Billed"), credit=D(qty * rate))])

    def post(self, route, body, status=201):
        response = self.api.post(f"/api/{route}", body, format="json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def move(self, route, record, *statuses, ok=True):
        for to in statuses:
            response = self.api.post(f"/api/{route}/{record['id']}/transition", {"to": to}, format="json")
            if ok:
                self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def dispatch(self, serials="KF-1"):
        note = self.post("delivery-notes", {"customer": self.customer.pk, "company": self.company.pk, "source_warehouse": self.stores.pk,
                                            "delivery_note_date": DAY, "ship_to_address": "Plot 4, GIDC",
                                            "items": [{"item": self.furnace.pk, "qty": len(serials.split()), "serial_numbers": serials}]})
        self.move("delivery-notes", note, "Dispatched / In Transit")
        return note

    def installed(self, commissioned="2026-12-05"):
        self.dispatch()
        asset = Asset.objects.get(serial_number="KF-1")
        self.api.patch(f"/api/assets/{asset.pk}", {"commissioning_date": commissioned}, format="json")
        self.move("assets", {"id": asset.pk}, "Commissioned / Operational")
        return Asset.objects.get(pk=asset.pk)

    def warranty_in_force(self, asset, **covers):
        contract = ServiceContract.objects.get(asset=asset, contract_type="Standard Warranty")
        self.api.patch(f"/api/service-contracts/{contract.pk}", covers, format="json")
        self.move("service-contracts", {"id": contract.pk}, "Active / In Coverage")
        return contract

    def request(self, asset, when="2026-12-20T10:00:00", **extra):
        return self.post("service-requests", {"asset": asset.pk, "company": self.company.pk, "request_timestamp": when,
                                              "problem_description": "Coil overheating", **extra})

    def job(self, asset, lines, **extra):
        return self.post("field-work-orders", {"work_type": "Breakdown Repair", "asset": asset.pk, "company": self.company.pk,
                                               "parts_warehouse": self.van.pk, "posting_date": "2026-12-21", "items": lines, **extra})

    # V. After-sale service ------------------------------------------------

    def test_a_dispatched_serial_tracked_furnace_becomes_an_installed_unit(self):
        self.dispatch("KF-1 KF-2".replace(" ", "\n"))
        units = Asset.objects.order_by("serial_number")
        self.assertEqual([(u.serial_number, u.customer, u.status, u.site_address) for u in units],
                         [("KF-1", self.customer, "Registered", "Plot 4, GIDC"), ("KF-2", self.customer, "Registered", "Plot 4, GIDC")])
        refused = self.api.post("/api/assets", {"asset_name": "Copy", "company": self.company.pk, "item": self.furnace.pk, "serial_number": "KF-1"}, format="json")
        self.assertIn("already registered", str(refused.json()))

    def test_commissioning_needs_a_date_and_drafts_the_makers_warranty(self):
        self.dispatch()
        asset = Asset.objects.get()
        refused = self.move("assets", {"id": asset.pk}, "Commissioned / Operational", ok=False)
        self.assertIn("commissioning date first", str(refused))
        self.api.patch(f"/api/assets/{asset.pk}", {"commissioning_date": "2026-11-20"}, format="json")
        self.assertIn("before the unit was dispatched", str(self.move("assets", {"id": asset.pk}, "Commissioned / Operational", ok=False)))
        self.api.patch(f"/api/assets/{asset.pk}", {"commissioning_date": "2026-12-05"}, format="json")
        self.move("assets", {"id": asset.pk}, "Commissioned / Operational")
        warranty = ServiceContract.objects.get()
        self.assertEqual((warranty.contract_type, warranty.status, warranty.start_date, warranty.end_date, warranty.customer),
                         ("Standard Warranty", "Draft", date(2026, 12, 5), date(2027, 12, 4), self.customer))

    def test_cover_is_judged_on_the_day_the_fault_was_reported(self):
        asset = self.installed()
        self.warranty_in_force(asset, parts_covered=True)
        inside = self.request(asset, "2027-12-04T18:00:00")
        outside = self.request(asset, "2027-12-05T09:00:00")
        self.assertEqual((inside["warranty_status"], outside["warranty_status"]),
                         ("Standard Warranty to 04-12-2027: parts", "Not covered"))
        self.assertEqual(entitlement.cover_for("Spare Part", entitlement.contracts_on(asset, date(2027, 12, 4))), "Warranty Covered")

    def test_a_request_against_another_customers_unit_is_refused(self):
        asset = self.installed()
        other = Customer.objects.create(customer_name="Someone Else", company=self.company)
        refused = self.api.post("/api/service-requests", {"asset": asset.pk, "company": self.company.pk, "customer": other.pk,
                                                          "problem_description": "x"}, format="json")
        self.assertIn("belongs to A V Foundry", str(refused.json()))

    def test_repair_parts_leave_stock_warranty_to_warranty_expense_and_only_billable_lines_are_invoiced(self):
        asset = self.installed()
        self.warranty_in_force(asset, parts_covered=True)
        request = self.request(asset)
        job_id = self.api.post(f"/api/service-requests/{request['id']}/make-job").json()["id"]
        job = self.api.patch(f"/api/field-work-orders/{job_id}", {
            "parts_warehouse": self.van.pk, "posting_date": "2026-12-21",
            "items": [{"line_type": "Spare Part", "item": self.coil.pk, "qty": 2}, {"line_type": "Labour", "item": self.visit.pk, "qty": 3}]},
            format="json").json()
        self.assertEqual([row["coverage"] for row in job["items"]], ["Warranty Covered", "Billable to Customer"])
        self.move("field-work-orders", job, "In Progress")
        self.assertIn("hours spent", str(self.move("field-work-orders", job, "Work Complete", ok=False)))
        self.api.patch(f"/api/field-work-orders/{job_id}", {"actual_labor_hours": "3"}, format="json")
        done = self.move("field-work-orders", job, "Work Complete")
        self.assertEqual((done["parts_cost"], ledger.held(self.coil, self.van)), ("1000.00", D(2)))
        self.assertEqual(gl.balance(self.account("Warranty Expense")), D(1000))
        self.assertIn("signed for the work", str(self.move("field-work-orders", job, "Customer Signed Off", ok=False)))
        changed = self.api.patch(f"/api/field-work-orders/{job_id}", {"actual_labor_hours": "9"}, format="json")
        self.assertIn("only the signature and findings", str(changed.json()))
        self.api.patch(f"/api/field-work-orders/{job_id}", {"customer_signature": "R. Patel"}, format="json")
        self.move("field-work-orders", job, "Customer Signed Off")
        invoice_id = self.api.post(f"/api/field-work-orders/{job_id}/make-invoice").json()["id"]
        invoice = self.api.get(f"/api/sales-invoices/{invoice_id}").json()
        self.assertEqual([(line["item"], line["qty"], line["rate"]) for line in invoice["items"]], [(self.visit.pk, "3.000", "800.00")])
        self.assertEqual(invoice["items"][0]["income_account"], self.account("Service Revenue").pk)
        self.assertEqual(self.api.post(f"/api/field-work-orders/{job_id}/make-invoice").status_code, 400)
        self.move("sales-invoices", invoice, "Posted / Unpaid")
        self.assertIn("Cancel that invoice first", str(self.move("field-work-orders", job, "Cancelled", ok=False)))
        self.move("sales-invoices", invoice, "Cancelled")
        self.move("field-work-orders", job, "Cancelled")
        self.assertEqual((ledger.held(self.coil, self.van), gl.balance(self.account("Warranty Expense"))), (D(4), D(0)))
        stock_gl, stock_ledger = posting.stock_value_agrees(self.company)
        self.assertEqual(stock_gl, stock_ledger)

    def test_a_planned_visit_moves_the_next_due_date_on(self):
        asset = self.installed()
        plan = self.post("maintenance-schedules", {"asset": asset.pk, "company": self.company.pk, "trigger_value": 90,
                                                   "next_due_date": "2026-12-15", "tasks": "Check coil and cooling"})
        job_id = self.api.post(f"/api/maintenance-schedules/{plan['id']}/make-job").json()["id"]
        job = self.api.patch(f"/api/field-work-orders/{job_id}", {"posting_date": "2026-12-16", "actual_labor_hours": "2"}, format="json").json()
        self.assertEqual(job["sop"], "Check coil and cooling")
        self.move("field-work-orders", job, "In Progress", "Work Complete")
        plan = self.api.get(f"/api/maintenance-schedules/{plan['id']}").json()
        self.assertEqual((plan["last_done_date"], plan["next_due_date"]), ("2026-12-16", "2027-03-16"))

    def test_a_contract_past_its_end_date_is_marked_expired_by_the_daily_job(self):
        asset = self.installed()
        contract = self.warranty_in_force(asset, labor_covered=True, start_date="2025-01-10", end_date="2026-01-09")
        self.assertEqual(entitlement.expire_contracts(), [contract.code])
        self.assertEqual(ServiceContract.objects.get().status, "Expired")
        self.assertEqual(entitlement.expire_contracts(), [])

    def test_a_units_history_shows_its_whole_life_and_its_dispatch_cannot_then_be_cancelled(self):
        asset = self.installed()
        self.request(asset)
        page = self.api.get(f"/api/assets/{asset.pk}").json()
        history = "\n".join(page["info_panels"][0]["lines"])
        for fragment in ("Delivered on DN-", "Became Commissioned / Operational", "Standard Warranty SC-", "Service request SR-"):
            self.assertIn(fragment, history)
        note = {"id": asset.delivery_note_id}
        self.assertIn("put into service", str(self.move("delivery-notes", note, "Cancelled", ok=False)))

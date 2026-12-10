"""Production checks the Frappe build passed (02-proven-behaviour.md, group U)."""

from datetime import date
from decimal import Decimal as D

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company
from finance.models import GLEntry
from stock import ledger
from stock.models import Item, Warehouse


class Production(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.raw = Warehouse.objects.create(warehouse_name="Raw", company=self.company)
        self.done = Warehouse.objects.create(warehouse_name="Finished", company=self.company)
        self.coil, self.wire, self.furnace = (Item.objects.create(item_code=code) for code in ("COIL", "WIRE", "FURNACE"))
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)
        self.bom = self.post("boms", {"item": self.furnace.pk, "quantity": 2, "company": self.company.pk,
                                      "items": [{"item": self.coil.pk, "qty": 4}, {"item": self.wire.pk, "qty": 2}]})

    def post(self, route, body, status=201):
        response = self.api.post(f"/api/{route}", body, format="json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def order(self, qty=2, bom=None, item=None):
        return self.post("work-orders", {"production_item": (item or self.furnace).pk, "bom": (bom or self.bom)["id"], "qty_to_produce": qty,
                                          "company": self.company.pk, "source_warehouse": self.raw.pk, "target_warehouse": self.done.pk,
                                          "posting_date": "2026-12-01"})

    def move(self, order, *statuses):
        for to in statuses:
            response = self.api.post(f"/api/work-orders/{order['id']}/transition", {"to": to}, format="json")
        return response

    def stock_up(self):
        ledger.receive(self.coil, self.raw, D(10), D(50), "Goods Receipt", "GR-1", date(2026, 11, 1))
        ledger.receive(self.wire, self.raw, D(10), D(20), "Goods Receipt", "GR-1", date(2026, 11, 1))

    def test_completing_production_uses_materials_brings_in_goods_and_moves_no_accounts(self):
        self.stock_up()
        done = self.move(self.order(2), "In Process", "Completed").json()
        self.assertEqual((done["status"], done["total_material_cost"], done["produced_unit_cost"]), ("Completed", "240.00", "120.0000"))
        self.assertEqual((ledger.held(self.coil), ledger.held(self.wire), ledger.held(self.furnace, self.done)), (D(6), D(8), D(2)))
        self.assertFalse(GLEntry.objects.filter(voucher_type="Work Order").exists())

    def test_production_cannot_use_materials_that_are_not_in_stock(self):
        refused = self.move(self.order(2), "In Process", "Completed")
        self.assertIn("COIL needs 4, has 0", str(refused.json()))
        self.assertEqual(ledger.held(self.furnace), D(0))

    def test_a_work_order_cannot_use_another_items_bom(self):
        refused = self.api.post("/api/work-orders", {"production_item": self.coil.pk, "bom": self.bom["id"], "qty_to_produce": 1,
                                                      "company": self.company.pk, "source_warehouse": self.raw.pk, "target_warehouse": self.done.pk}, format="json")
        self.assertIn("makes FURNACE, not COIL", str(refused.json()))

    def test_cancelling_puts_the_materials_back_unless_the_goods_have_gone(self):
        self.stock_up()
        order = self.order(2)
        self.move(order, "In Process", "Completed")
        self.move(order, "Cancelled")
        self.assertEqual((ledger.held(self.coil), ledger.held(self.furnace)), (D(10), D(0)))
        second = self.order(2)
        self.move(second, "In Process", "Completed")
        ledger.issue(self.furnace, self.done, D(1), "Delivery Note", "DN-1", date(2026, 12, 2))
        refused = self.move(second, "Cancelled")
        self.assertIn("already gone", str(refused.json()))

    def test_a_material_plan_shows_what_is_short(self):
        self.stock_up()
        plan = self.post("material-plans", {"title": "Next month", "company": self.company.pk, "bom": self.bom["id"], "plan_qty": 6})
        self.assertEqual(plan["info_panels"][0]["lines"], ["COIL: needs 12, holds 10, short 2", "WIRE: needs 6, holds 10, enough"])

"""The stock, pricing and product-grouping checks the Frappe build passed
(02-proven-behaviour.md, groups N, O and X), rebuilt."""

from datetime import date, timedelta
from decimal import Decimal as D

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company
from masters.models import UOM

from . import ledger, pricing
from .models import Item, ItemPrice, PriceList, StockLedgerEntry, Warehouse

TODAY = date(2026, 12, 1)


class Stock(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.stores = Warehouse.objects.create(warehouse_name="Stores", company=self.company)
        self.finished = Warehouse.objects.create(warehouse_name="Finished Goods", company=self.company)
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)

    def item(self, code, method="FIFO", **extra):
        return Item.objects.create(item_code=code, valuation_method=method, **extra)

    def receive(self, item, qty, rate, voucher="GR-1"):
        return ledger.receive(item, self.stores, D(qty), D(rate), "Goods Receipt", voucher, TODAY)

    # N. Stock --------------------------------------------------------------

    def test_a_receipt_raises_stock_and_carries_its_value_and_the_stock_is_derived(self):
        coil = self.item("COIL")
        entry = self.receive(coil, 10, "12.50")
        self.assertEqual((entry.actual_qty, entry.value_change), (D("10"), D("125.00")))
        self.assertEqual(ledger.held(coil, self.stores), D("10"))
        self.assertFalse(any(field.name in ("qty", "stock", "actual_qty") for field in Item._meta.fields))

    def test_fifo_costs_the_oldest_stock_first(self):
        coil = self.item("COIL")
        self.receive(coil, 10, 10, "GR-1")
        self.receive(coil, 10, 20, "GR-2")
        out = ledger.issue(coil, self.stores, D(15), "Delivery Note", "DN-1", TODAY)
        self.assertEqual(out.value_change, D("-200.00"))  # 10 at 10 + 5 at 20
        self.assertEqual(ledger.held(coil), D("5"))

    def test_weighted_average_costs_the_blend_instead_and_lifo_is_not_offered(self):
        coil = self.item("COIL", method="Moving Average")
        self.receive(coil, 10, 10, "GR-1")
        self.receive(coil, 10, 20, "GR-2")
        self.assertEqual(ledger.issue(coil, self.stores, D(15), "Delivery Note", "DN-1", TODAY).value_change, D("-225.00"))
        self.assertNotIn("LIFO", [value for value, _ in Item.VALUATION])

    def test_issuing_more_than_is_held_and_receiving_at_no_cost_are_refused(self):
        coil = self.item("COIL")
        self.receive(coil, 5, 10)
        with self.assertRaisesMessage(ValidationError, "1 short"):
            ledger.issue(coil, self.stores, D(6), "Delivery Note", "DN-1", TODAY)
        with self.assertRaisesMessage(ValidationError, "at no cost"):
            self.receive(coil, 5, 0, "GR-2")

    def test_cancelling_reverses_a_movement_and_no_movement_can_be_edited_or_deleted(self):
        coil = self.item("COIL")
        entry = self.receive(coil, 5, 10)
        ledger.cancel("Goods Receipt", "GR-1")
        self.assertEqual(ledger.held(coil), D("0"))
        self.assertEqual(StockLedgerEntry.objects.filter(voucher_no="GR-1").count(), 2)
        entry.refresh_from_db()
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()
        self.assertEqual(self.api.post("/api/stock-ledger", {}, format="json").status_code, 405)

    # O. Pricing ------------------------------------------------------------

    def test_which_price_applies(self):
        coil = self.item("COIL", stock_uom=UOM.objects.create(uom_name="Nos"))
        box = UOM.objects.create(uom_name="Box")
        selling = PriceList.objects.create(price_list_name="Standard Selling", applies_to="Selling")
        price = lambda rate, **extra: ItemPrice.objects.create(item=coil, price_list=selling, rate=D(rate), **extra)  # noqa: E731
        price("100")
        price("90", valid_upto=TODAY - timedelta(days=1))
        price("80", valid_from=TODAY + timedelta(days=1))
        self.assertEqual(pricing.price_for(coil, selling, on=TODAY).rate, D("100"))
        price("110")
        self.assertEqual(pricing.price_for(coil, selling, on=TODAY).rate, D("110"))
        price("1200", uom=box)
        self.assertEqual(pricing.price_for(coil, selling, uom=box, on=TODAY).rate, D("1200"))
        selling.disabled = True
        selling.save()
        with self.assertRaisesMessage(ValidationError, "disabled"):
            pricing.price_for(coil, selling, on=TODAY)

    # X. Product grouping --------------------------------------------------

    def group(self, product, *rows):
        return self.api.patch(f"/api/items/{product.pk}", {"is_main_product": True, "raw_materials": [
            {"item": item.pk, "qty": qty} for item, qty in rows
        ]}, format="json")

    def test_a_main_product_lists_and_counts_its_raw_materials_and_refuses_bad_lines(self):
        board, coil, wire = self.item("BOARD"), self.item("COIL"), self.item("WIRE")
        self.assertEqual(self.group(board, (coil, 2), (wire, 3)).json()["raw_material_count"], 2)
        board.refresh_from_db()
        self.assertEqual(board.total_units, D("5"))
        self.assertIn("own raw materials", str(self.group(board, (board, 1)).json()))
        self.assertIn("listed twice", str(self.group(board, (coil, 1), (coil, 2)).json()))
        self.assertIn("more than nothing", str(self.group(board, (coil, 0)).json()))
        top = self.item("TOP")
        self.group(top, (board, 1))
        self.assertIn("loop", str(self.group(board, (top, 1)).json()))

    def test_where_used_counts_through_sub_groups(self):
        coil, sub, top = self.item("COIL"), self.item("SUB"), self.item("TOP")
        self.group(sub, (coil, 3))
        self.group(top, (coil, 1), (sub, 2))
        lines = self.api.get(f"/api/items/{coil.pk}").json()["info_panels"][0]["lines"]
        self.assertEqual(lines, ["SUB takes 3", "TOP takes 7 (1 direct, 6 through sub-groups)"])

    def test_a_products_price_is_material_cost_plus_margin_and_follows_its_materials(self):
        coil, wire, board = self.item("COIL"), self.item("WIRE"), self.item("BOARD")
        self.group(board, (coil, 2), (wire, 1))
        buying = PriceList.objects.create(price_list_name="Buying", applies_to="Buying")
        selling = PriceList.objects.create(price_list_name="Selling", applies_to="Selling")
        coil_price = ItemPrice.objects.create(item=coil, price_list=buying, rate=D("10"))
        product = ItemPrice.objects.create(item=board, price_list=selling, priced_from_materials=True, cost_price_list=buying, margin=D("20"))
        self.assertEqual((product.material_cost, product.rate, product.unpriced_materials), (D("20.00"), D("24.00"), "WIRE"))
        ItemPrice.objects.create(item=wire, price_list=buying, rate=D("15"))
        coil_price.rate = D("15")
        coil_price.save()
        product.refresh_from_db()
        self.assertEqual((product.material_cost, product.rate, product.unpriced_materials), (D("45.00"), D("54.00"), ""))

    def build(self, product, qty):
        response = self.api.post("/api/product-builds", {
            "product": product.pk, "qty": qty, "company": self.company.pk, "posting_date": "2026-12-01",
            "source_warehouse": self.stores.pk, "target_warehouse": self.finished.pk,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_building_takes_materials_out_puts_the_product_in_and_cancelling_puts_it_back(self):
        coil, wire, board = self.item("COIL", safety_stock=D("10")), self.item("WIRE"), self.item("BOARD")
        self.group(board, (coil, 4), (wire, 1))
        self.receive(coil, 21, 10)
        self.receive(wire, 3, 50, "GR-2")
        build = self.build(board, 3)
        self.assertEqual(build["warnings"], ["COIL: 9 left against safety stock 10"])
        built = self.api.post(f"/api/product-builds/{build['id']}/transition", {"to": "Built"}, format="json").json()
        self.assertEqual((built["status"], built["unit_cost"]), ("Built", "90.0000"))
        self.assertEqual((ledger.held(coil), ledger.held(board, self.finished)), (D("9"), D("3")))
        self.assertEqual(self.api.delete(f"/api/product-builds/{build['id']}").status_code, 400)
        self.api.post(f"/api/product-builds/{build['id']}/transition", {"to": "Cancelled"}, format="json")
        self.assertEqual((ledger.held(coil), ledger.held(board)), (D("21"), D("0")))

    def test_a_build_short_of_stock_is_stopped_naming_what_is_missing(self):
        coil, board = self.item("COIL"), self.item("BOARD")
        self.group(board, (coil, 6))
        self.receive(coil, 5, 10)
        build = self.build(board, 1)
        refused = self.api.post(f"/api/product-builds/{build['id']}/transition", {"to": "Built"}, format="json")
        self.assertIn("COIL needs 6, has 5 (1 short)", str(refused.json()))
        self.assertEqual(ledger.held(coil), D("5"))

    def test_the_stock_balance_report_sums_the_ledger(self):
        coil = self.item("COIL")
        self.receive(coil, 10, 10)
        ledger.issue(coil, self.stores, D(4), "Delivery Note", "DN-1", TODAY)
        rows = self.api.get("/api/reports/stock-balance").json()["rows"]
        self.assertEqual(rows, [{"item": "COIL", "warehouse": "Stores", "qty": "6", "value": "60.00"}])

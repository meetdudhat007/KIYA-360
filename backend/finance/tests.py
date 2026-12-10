"""The ledger and guard checks the Frappe build passed (02-proven-behaviour.md,
groups E, F and J), rebuilt."""

from decimal import Decimal as D

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company

from . import gl
from .models import Account, GLEntry


class Ledger(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)

    def account(self, name):
        return Account.objects.get(company=self.company, account_name=name)

    def journal(self, *lines, **extra):
        return self.api.post("/api/journal-entries", {
            "company": self.company.pk, "posting_date": "2026-12-01",
            "accounts": [{"account": self.account(name).pk, "debit": debit, "credit": credit} for name, debit, credit in lines],
            **extra,
        }, format="json")

    def test_a_company_created_the_ordinary_way_gets_a_complete_chart_and_defaults(self):
        self.assertEqual(self.company.abbreviation, "KTC")
        books = self.company.books
        self.assertEqual(str(books.receivable), "Debtors - KTC")
        self.assertEqual((books.output_tax.root_type, books.input_tax.root_type), ("Liability", "Asset"))
        self.assertTrue(all(getattr(books, f"{field}_id") for field in ("payable", "income", "bank", "cash", "stock", "cogs", "round_off", "cost_center")))
        self.assertGreaterEqual(Account.objects.filter(company=self.company).count(), 35)

    def test_a_balanced_journal_posts_and_the_ledger_and_trial_balance_agree(self):
        entry = self.journal(("Cash", "500", "0"), ("Share Capital", "0", "500")).json()
        posted = self.api.post(f"/api/journal-entries/{entry['id']}/transition", {"to": "Posted"}, format="json").json()
        self.assertEqual((posted["status"], posted["total_debit"]), ("Posted", "500.00"))
        self.assertEqual(gl.balance(self.account("Cash")), D("500"))
        self.assertEqual(gl.balance(self.account("Current Assets")), D("500"))
        totals = self.api.get("/api/reports/trial-balance").json()["totals"]
        self.assertEqual((totals["debit"], totals["credit"]), ("500.00", "500.00"))

    def test_an_unbalanced_journal_is_refused_before_it_is_saved(self):
        response = self.journal(("Cash", "500", "0"), ("Share Capital", "0", "400"))
        self.assertIn("differ by 100", str(response.json()))
        self.assertFalse(GLEntry.objects.exists())

    def test_a_posting_to_a_group_account_is_refused(self):
        self.assertIn("group", str(self.journal(("Current Assets", "10", "0"), ("Share Capital", "0", "10")).json()))
        with self.assertRaisesMessage(ValidationError, "group"):
            gl.post("Test", "T-1", self.company, "2026-12-01",
                    [gl.Line(self.account("Current Assets"), debit=D(1)), gl.Line(self.account("Cash"), credit=D(1))])

    def test_cancelling_a_posted_entry_reverses_it_to_nil_and_a_posted_entry_refuses_edits(self):
        entry = self.journal(("Cash", "500", "0"), ("Share Capital", "0", "500")).json()
        self.api.post(f"/api/journal-entries/{entry['id']}/transition", {"to": "Posted"}, format="json")
        refused = self.api.patch(f"/api/journal-entries/{entry['id']}", {"user_remark": "changed"}, format="json")
        self.assertIn("can no longer be changed", str(refused.json()))
        self.assertEqual(self.api.delete(f"/api/journal-entries/{entry['id']}").status_code, 400)
        self.api.post(f"/api/journal-entries/{entry['id']}/transition", {"to": "Cancelled"}, format="json")
        self.assertEqual(gl.balance(self.account("Cash")), D("0"))
        self.assertEqual(GLEntry.objects.filter(voucher_no=entry["code"]).count(), 4)

    def test_only_the_ledger_writes_entries_and_none_is_edited(self):
        self.assertEqual(self.api.post("/api/gl-entries", {}, format="json").status_code, 405)
        [entry, _] = gl.post("Test", "T-1", self.company, "2026-12-01",
                             [gl.Line(self.account("Cash"), debit=D(5)), gl.Line(self.account("Share Capital"), credit=D(5))])
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()

    def test_a_payment_terms_template_must_make_the_whole_invoice(self):
        term = self.api.post("/api/payment-terms", {"term_name": "Advance", "invoice_portion": "70"}, format="json").json()
        rest = self.api.post("/api/payment-terms", {"term_name": "On delivery", "invoice_portion": "30"}, format="json").json()
        refused = self.api.post("/api/payment-terms-templates", {"template_name": "70/20", "terms": [
            {"payment_term": term["id"], "invoice_portion": "70"}, {"payment_term": rest["id"], "invoice_portion": "20"}]}, format="json")
        self.assertIn("90", str(refused.json()))
        made = self.api.post("/api/payment-terms-templates", {"template_name": "70/30", "terms": [
            {"payment_term": term["id"], "invoice_portion": "70"}, {"payment_term": rest["id"], "invoice_portion": "30", "credit_days": 30}]}, format="json")
        self.assertEqual(made.status_code, 201, made.content)

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SALES_USER, SYSTEM_MANAGER, User

from .models import Company


def person(email, role):
    user = User.objects.create_user(username=email, email=email, password="a-long-test-pass-1")
    user.groups.add(Group.objects.get(name=role))
    client = APIClient()
    client.force_authenticate(user)
    return user, client


class CompanyAccess(APITestCase):
    def test_nobody_signed_out_sees_a_company(self):
        self.assertEqual(APIClient().get("/api/companies").status_code, 403)

    def test_a_system_manager_creates_one_and_is_recorded_as_its_maker(self):
        manager, client = person("admin@example.com", SYSTEM_MANAGER)
        response = client.post(
            "/api/companies",
            {"company_name": "Kelvin Test Co", "tax_registration_number": "24ABCDE1234F1Z5"},
            format="json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(Company.objects.get(company_name="Kelvin Test Co").created_by, manager)

    def test_a_sales_user_reads_but_cannot_change(self):
        Company.objects.create(company_name="Kelvin Test Co")
        _, client = person("rep@example.com", SALES_USER)
        self.assertEqual(client.get("/api/companies").json()["count"], 1)
        self.assertEqual(client.post("/api/companies", {"company_name": "Other"}, format="json").status_code, 403)

    def test_two_companies_cannot_share_a_name(self):
        Company.objects.create(company_name="Kelvin Test Co")
        _, client = person("admin@example.com", SYSTEM_MANAGER)
        self.assertEqual(client.post("/api/companies", {"company_name": "Kelvin Test Co"}, format="json").status_code, 400)


class Numbering(APITestCase):
    """K. Numbering: each document type counts on its own, and a number
    carries its year, so a new year starts again from 1."""

    def test_two_patterns_count_independently_and_carry_their_year(self):
        from datetime import date

        from .naming import next_name

        when = date(2026, 11, 1)
        self.assertEqual(next_name("QTN-.YYYY.-.####", when), "QTN-2026-0001")
        self.assertEqual(next_name("SO-.YYYY.-.####", when), "SO-2026-0001")
        self.assertEqual(next_name("QTN-.YYYY.-.####", when), "QTN-2026-0002")
        self.assertEqual(next_name("QTN-.YYYY.-.####", date(2027, 1, 1)), "QTN-2027-0001")

    def test_a_pattern_without_a_counter_is_refused(self):
        from .naming import next_name

        with self.assertRaises(ValueError):
            next_name("QTN-.YYYY.")


class Search(APITestCase):
    """L. Search."""

    def setUp(self):
        from crm.models import Customer
        from stock.models import Item

        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.customer = Customer.objects.create(customer_name="A V Foundry", company=self.company)
        self.coil = Item.objects.create(item_code="COIL-25KW")
        self.user, self.api = person("admin@example.com", SYSTEM_MANAGER)

    def find(self, text, client=None):
        return (client or self.api).get("/api/search", {"q": text}).json()["results"]

    def quotation(self):
        response = self.api.post("/api/quotations", {"customer": self.customer.pk, "company": self.company.pk,
                                                     "items": [{"item": self.coil.pk, "qty": 1, "rate": "1000"}]}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_a_new_document_is_found_by_its_number_part_of_it_or_what_is_on_it(self):
        quotation = self.quotation()
        route = f"/quotations/{quotation['id']}"
        self.assertEqual(self.find(quotation["code"])[0]["route"], route)
        self.assertEqual(self.find(quotation["code"][:-2])[0]["route"], route)
        self.assertIn(route, [row["route"] for row in self.find("COIL-25KW foundry")])

    def test_every_document_is_in_the_index_and_a_rebuild_puts_back_the_same(self):
        from . import search
        from .models import SearchIndex

        self.quotation()
        before = set(SearchIndex.objects.values_list("record_type", "record_id"))
        expected = {(model._meta.label_lower, pk) for model in search.routes() for pk in model.objects.values_list("pk", flat=True)}
        self.assertEqual(before, expected)
        self.assertEqual(search.rebuild(), len(expected))
        self.assertEqual(set(SearchIndex.objects.values_list("record_type", "record_id")), expected)

    def test_a_renamed_document_is_found_by_its_new_name_and_a_deleted_one_not_at_all(self):
        self.api.patch(f"/api/customers/{self.customer.pk}", {"customer_name": "Shaifali Steels"}, format="json")
        self.assertEqual(self.find("Foundry"), [])
        self.assertEqual(self.find("Shaifali")[0]["route"], f"/customers/{self.customer.pk}")
        self.api.delete(f"/api/items/{self.coil.pk}")
        self.assertEqual(self.find("COIL-25KW"), [])

    def test_an_index_row_cannot_be_written_by_hand(self):
        from django.core.exceptions import ValidationError

        from .models import SearchIndex

        with self.assertRaises(ValidationError):
            SearchIndex.objects.create(record_type="x", record_id=1, label="x", title="x", route="/x", content="x")
        self.assertEqual(self.api.post("/api/search", {"q": "x"}).status_code, 405)

    def test_a_ledger_row_does_not_outrank_the_document_it_came_from(self):
        response = self.api.post("/api/sales-invoices", {"customer": self.customer.pk, "company": self.company.pk, "posting_date": "2026-12-01",
                                                         "items": [{"item": self.coil.pk, "qty": 1, "rate": "1000"}]}, format="json")
        invoice = response.json()
        self.api.post(f"/api/sales-invoices/{invoice['id']}/transition", {"to": "Posted / Unpaid"}, format="json")
        found = self.find(invoice["code"])
        self.assertGreater(len(found), 1)
        self.assertEqual(found[0]["route"], f"/sales-invoices/{invoice['id']}")

    def test_a_result_is_shown_only_to_someone_who_may_open_it(self):
        response = self.api.post("/api/leads", {"organization_name": "Hidden Metals", "company": self.company.pk,
                                                "persons": [{"person_name": "Kuldip Singh"}]}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        _, rep = person("rep@example.com", SALES_USER)
        route = f"/leads/{response.json()['id']}"
        self.assertIn(route, [row["route"] for row in self.find("Hidden Metals")])
        self.assertNotIn(route, [row["route"] for row in self.find("Hidden Metals", rep)])


class Lifecycles(APITestCase):
    """C. Lifecycle, across every record type that has a status."""

    def governed(self):
        from django.apps import apps

        from .lifecycle import StatusRecord

        models = [model for model in apps.get_models() if issubclass(model, StatusRecord) and model.lifecycle is not None]
        self.assertGreaterEqual(len(models), 30)
        return models

    def test_every_lifecycle_matches_its_status_field_which_people_cannot_type(self):
        for model in self.governed():
            field = model._meta.get_field("status")
            with self.subTest(model=model.__name__):
                self.assertEqual(field.choices, model.lifecycle.choices())
                self.assertEqual(field.default, model.lifecycle.initial)
                self.assertFalse(field.editable)

    def test_every_lifecycle_is_well_formed(self):
        for model in self.governed():
            lifecycle = model.lifecycle
            with self.subTest(model=model.__name__):
                self.assertIn(lifecycle.initial, lifecycle.states)
                for state, targets in lifecycle.transitions.items():
                    self.assertTrue(set(targets) <= set(lifecycle.states), f"{state} -> {targets}")
                    self.assertNotIn(state, targets)
                reached, frontier = {lifecycle.initial}, [lifecycle.initial]
                while frontier:
                    for target in lifecycle.allowed_next(frontier.pop()):
                        if target not in reached:
                            reached.add(target)
                            frontier.append(target)
                self.assertEqual(reached, set(lifecycle.states), "every state can be reached")

    def test_a_legal_move_is_logged_and_an_illegal_or_unknown_one_refused(self):
        from django.core.exceptions import ValidationError

        from crm.models import Customer
        from sales.models import Enquiry

        from .lifecycle import transition
        from .models import StatusLog

        company = Company.objects.create(company_name="Kelvin Test Co")
        user, _ = person("admin@example.com", SYSTEM_MANAGER)
        enquiry = Enquiry.objects.create(title="Furnace", customer=Customer.objects.create(customer_name="A V Foundry", company=company), company=company)
        target = enquiry.allowed_next()[0]
        self.assertTrue(set(enquiry.allowed_next()) <= set(Enquiry.lifecycle.states))
        transition(enquiry, target, user)
        self.assertEqual((enquiry.status, StatusLog.objects.get().to_status), (target, target))
        for bad in ("Not A Status", Enquiry.lifecycle.initial):
            with self.assertRaises(ValidationError):
                transition(enquiry, bad, user)


class SchedulerLock(APITestCase):
    def test_duplicate_scheduler_exits_without_running_jobs_when_locked(self):
        from io import StringIO
        from unittest.mock import patch

        from django.core.management import call_command

        err = StringIO()
        with patch("core.management.commands.run_scheduler.acquire_scheduler_lock", return_value=False):
            with patch("core.management.commands.run_scheduler.run_once") as run_once:
                call_command("run_scheduler", once=True, stderr=err)
        run_once.assert_not_called()
        self.assertIn("Another scheduler instance already holds the lock", err.getvalue())

    def test_mysql_advisory_lock_prevents_a_second_connection_from_acquiring(self):
        import MySQLdb
        from django.conf import settings
        from django.db import connection

        from core.management.commands.run_scheduler import (
            acquire_scheduler_lock,
            ensure_scheduler_lock,
            release_scheduler_lock,
            scheduler_lock_name,
        )

        if connection.vendor != "mysql":
            self.skipTest("MySQL advisory lock test requires MySQL")

        self.assertTrue(acquire_scheduler_lock())
        self.assertTrue(ensure_scheduler_lock())
        db = settings.DATABASES["default"]
        second = MySQLdb.connect(
            host=db["HOST"],
            port=int(db["PORT"] or 3306),
            user=db["USER"],
            passwd=db["PASSWORD"],
            db=db["NAME"],
        )
        try:
            with second.cursor() as cur:
                cur.execute("SELECT GET_LOCK(%s, 0)", [scheduler_lock_name()])
                self.assertEqual(cur.fetchone()[0], 0)
        finally:
            second.close()
            release_scheduler_lock()


class FrappeLayout(APITestCase):
    """DEC-066: the screens draw the Frappe build's workspaces, layouts and status buttons."""

    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.user, self.api = person("admin@example.com", SYSTEM_MANAGER)

    def test_workspaces_follow_the_old_desk(self):
        pages = self.api.get("/api/desk", {"workspace": "CRM"}).json()["workspaces"]
        labels = [page["label"] for page in pages]
        self.assertEqual(labels[:3], ["KNIT 360", "Platform", "CRM"])
        crm = next(page for page in pages if page["label"] == "CRM")
        self.assertEqual([s["label"] for s in crm["shortcuts"]], ["Lead", "Opportunity", "Customer"])
        self.assertEqual([c["name"] for c in crm["number_cards"]], ["Open Leads", "Open Opportunities", "Pipeline Value"])
        self.assertEqual([c["name"] for c in crm["charts"]], ["Leads by Status", "Opportunity Value by Status"])

    def test_form_layout_and_status_steps(self):
        meta = self.api.options("/api/leads").json()
        self.assertEqual(meta["layout"]["doctype"], "KNIT 360 Lead")
        self.assertEqual(meta["layout"]["title_field"], "organization_name")
        sections = [s.get("label") for s in meta["layout"]["tabs"][0]["sections"]]
        self.assertIn("Organization Information", sections)

        from crm.models import Lead

        lead = Lead.objects.create(organization_name="A V Foundry", company=self.company)
        steps = self.api.get(f"/api/leads/{lead.pk}").json()["next_steps"]
        forward = [step["status"] for step in steps if step["is_forward"]]
        self.assertEqual(forward, ["Initial Contact"])
        self.assertTrue(all(step["terminal"] for step in steps if step["status"] in ("Lost", "Not Qualified")))

    def test_list_sidebar_counts_by_creator(self):
        from crm.models import Customer

        Customer.objects.create(customer_name="A V Foundry", company=self.company, created_by=self.user)
        counts = self.api.get("/api/customers/group-by", {"field": "created_by"}).json()
        self.assertEqual(counts, [{"value": self.user.pk, "label": self.user.get_full_name() or str(self.user), "count": 1}])
        self.assertEqual(self.api.get("/api/customers/group-by", {"field": "company"}).status_code, 404)

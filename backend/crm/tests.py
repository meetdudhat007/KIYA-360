"""The CRM checks the Frappe build passed (02-proven-behaviour.md, groups C,
D, H, W and Y), rebuilt against the Django API."""

from datetime import date, timedelta

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SALES_USER, SYSTEM_MANAGER, User
from core.models import Company, StatusLog
from masters.models import Employee

from .models import Contact, Lead, Territory


class CRM(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.admin = self.login("admin", SYSTEM_MANAGER)

    def login(self, name, role=SALES_USER, employee=False, reports_to=None):
        user = User.objects.create_user(username=name, email=f"{name}@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=role))
        client = APIClient()
        client.force_authenticate(user)
        client.user = user
        if employee:
            client.employee = Employee.objects.create(
                employee_name=name, company=self.company, user=user, reports_to=getattr(reports_to, "employee", None)
            )
        return client

    def lead(self, client, **extra):
        body = {
            "organization_name": "Shaifali Steels",
            "company": self.company.pk,
            "persons": [{"person_name": "Kuldip Singh", "phone": "9925196149"}, {"person_name": "Asha Rao"}],
            **extra,
        }
        response = client.post("/api/leads", body, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def move(self, client, lead, to):
        return client.post(f"/api/leads/{lead['id']}/transition", {"to": to}, format="json")

    # D. Customer to Cash --------------------------------------------------

    def test_a_lead_needs_an_organization_and_a_person_and_starts_at_new(self):
        rep = self.login("rep")
        refused = rep.post("/api/leads", {"organization_name": "No People", "company": self.company.pk}, format="json")
        self.assertIn("persons", refused.json())
        lead = self.lead(rep)
        self.assertEqual(lead["status"], "New Lead")
        self.assertTrue(lead["code"].startswith(f"LEAD-{date.today():%Y}-"))

    def test_a_leads_people_are_contacts_from_its_first_save(self):
        lead = self.lead(self.admin)
        self.assertEqual(
            sorted(Contact.objects.filter(lead_id=lead["id"]).values_list("contact_name", flat=True)),
            ["Asha Rao", "Kuldip Singh"],
        )
        persons = lead["persons"]
        self.admin.patch(f"/api/leads/{lead['id']}", {"persons": [{**persons[0], "phone": "111"}]}, format="json")
        self.assertEqual(list(Contact.objects.filter(lead_id=lead["id"]).values_list("contact_name", "phone")), [("Kuldip Singh", "111")])

    def test_a_lead_moves_one_stage_at_a_time_and_every_move_is_logged(self):
        lead = self.lead(self.admin)
        self.assertEqual(self.move(self.admin, lead, "Requirement Received").status_code, 400)
        self.assertEqual(self.move(self.admin, lead, "Somewhere").status_code, 400)
        moved = self.move(self.admin, lead, "Initial Contact").json()
        self.assertEqual(moved["status"], "Initial Contact")
        self.assertEqual(moved["allowed_next"], ["Requirement Pending", "Not Qualified", "Lost"])
        self.assertEqual(StatusLog.objects.filter(record_type="crm.lead", record_id=lead["id"]).count(), 1)
        typed = self.admin.patch(f"/api/leads/{lead['id']}", {"status": "Qualified"}, format="json").json()
        self.assertEqual(typed["status"], "Initial Contact")

    def test_stage_detail_offers_only_the_current_stages_steps_and_clears_on_a_move(self):
        lead = self.lead(self.admin)
        self.assertEqual(self.admin.patch(f"/api/leads/{lead['id']}", {"stage_detail": "Cold Call"}, format="json").status_code, 400)
        self.move(self.admin, lead, "Initial Contact")
        updated = self.admin.patch(f"/api/leads/{lead['id']}", {"stage_detail": "Cold Call"}, format="json").json()
        self.assertEqual(updated["stage_detail_options"], ["WhatsApp Sent", "Email Sent", "Cold Call", "Introductory Meeting"])
        self.assertEqual(self.move(self.admin, lead, "Requirement Pending").json()["stage_detail"], "")

    def test_the_search_box_finds_a_lead_by_any_of_its_words_in_any_order(self):
        self.lead(self.admin)
        self.lead(self.admin, organization_name="A V Foundry", persons=[{"person_name": "Bharat"}])
        self.assertEqual(self.admin.get("/api/leads?search=singh shaifali").json()["count"], 1)
        self.assertEqual(self.admin.get("/api/leads?search=9925196149").json()["count"], 1)
        self.assertEqual(self.admin.get("/api/leads?search=foundry singh").json()["count"], 0)

    # H. Desk actions and D. conversion ------------------------------------

    def test_conversion_is_offered_only_to_a_qualified_lead(self):
        lead = self.lead(self.admin)
        self.assertEqual(self.admin.get(f"/api/leads/{lead['id']}").json()["actions"], [])
        refused = self.admin.post(f"/api/leads/{lead['id']}/convert")
        self.assertIn("must be Qualified", str(refused.json()))

    def test_a_qualified_lead_converts_to_a_customer_contacts_and_an_opportunity(self):
        lead = self.lead(self.admin)
        for stage in ("Initial Contact", "Requirement Pending", "Requirement Received", "Qualified"):
            self.move(self.admin, lead, stage)
        self.assertEqual(self.admin.get(f"/api/leads/{lead['id']}").json()["actions"][0]["name"], "convert")
        result = self.admin.post(f"/api/leads/{lead['id']}/convert").json()
        converted = Lead.objects.get(pk=lead["id"])
        self.assertEqual(converted.status, "Converted")
        self.assertEqual(converted.converted_customer.customer_name, "Shaifali Steels")
        self.assertEqual(converted.converted_customer.phone, "9925196149")
        self.assertEqual(result["opportunity"], converted.converted_opportunity_id)
        contacts = list(converted.converted_customer.contacts.order_by("-is_primary", "contact_name").values_list("contact_name", "is_primary"))
        self.assertEqual(contacts, [("Kuldip Singh", True), ("Asha Rao", False)])
        self.assertEqual(self.admin.post(f"/api/leads/{lead['id']}/convert").status_code, 400)

    # W. Lead access -------------------------------------------------------

    def test_the_assigned_employee_changes_a_lead_and_those_above_only_read_it(self):
        boss = self.login("boss", employee=True)
        rep = self.login("rep", employee=True, reports_to=boss)
        lead = self.lead(self.admin, assigned_to=rep.employee.pk)
        self.assertEqual(rep.patch(f"/api/leads/{lead['id']}", {"lead_source": "Expo"}, format="json").status_code, 200)
        self.assertEqual(boss.get(f"/api/leads/{lead['id']}").status_code, 200)
        self.assertEqual(boss.patch(f"/api/leads/{lead['id']}", {"lead_source": "Web"}, format="json").status_code, 403)
        self.assertEqual(self.move(boss, lead, "Initial Contact").status_code, 403)
        self.assertFalse(boss.get(f"/api/leads/{lead['id']}").json()["can_write"])

    def test_others_with_access_gives_exactly_the_level_named(self):
        reader = self.login("reader", employee=True)
        writer = self.login("writer", employee=True)
        lead = self.lead(self.admin, access=[
            {"employee": reader.employee.pk, "access": "Read Only"},
            {"employee": writer.employee.pk, "access": "Read & Write"},
        ])
        self.assertEqual(reader.patch(f"/api/leads/{lead['id']}", {"lead_source": "x"}, format="json").status_code, 403)
        self.assertEqual(writer.patch(f"/api/leads/{lead['id']}", {"lead_source": "x"}, format="json").status_code, 200)

    def test_a_sales_login_sees_only_the_leads_it_created_or_was_given(self):
        mine = self.login("mine")
        other = self.login("other", employee=True)
        self.lead(mine)
        self.lead(self.admin, organization_name="Somebody Else's")
        self.assertEqual([row["organization_name"] for row in mine.get("/api/leads").json()["results"]], ["Shaifali Steels"])
        self.assertEqual(other.get("/api/leads").json()["count"], 0)
        self.assertEqual(self.admin.get("/api/leads").json()["count"], 2)

    def test_access_waits_for_a_login_and_ends_when_the_employee_leaves(self):
        rep = self.login("rep", employee=True)
        lead = self.lead(self.admin, assigned_to=rep.employee.pk)
        self.assertEqual(rep.get("/api/leads").json()["count"], 1)
        rep.employee.date_of_leaving = date.today() - timedelta(days=1)
        rep.employee.save()
        self.assertEqual(rep.get("/api/leads").json()["count"], 0)
        self.assertEqual(rep.get(f"/api/leads/{lead['id']}").status_code, 404)

    # Y. Lead tasks --------------------------------------------------------

    def test_a_task_is_its_creators_alone_and_only_on_a_lead_they_can_open(self):
        rep = self.login("rep")
        outsider = self.login("outsider")
        lead = self.lead(rep)
        task = {"lead": lead["id"], "task_type": "Call", "due_date": "2026-12-02", "due_time": "10:30", "description": "Follow up"}
        self.assertEqual(rep.post("/api/tasks", task, format="json").status_code, 201)
        self.assertEqual(outsider.post("/api/tasks", task, format="json").status_code, 403)
        self.assertEqual(outsider.get("/api/tasks").json()["count"], 0)
        self.assertEqual(self.admin.get("/api/tasks").json()["count"], 0)
        self.assertEqual(rep.get(f"/api/tasks?lead={lead['id']}").json()["count"], 1)

    # Masters ----------------------------------------------------------------

    def test_a_territory_sits_only_under_a_group_and_never_under_itself(self):
        india = Territory.objects.create(territory_name="India", is_group=True)
        gujarat = Territory.objects.create(territory_name="Gujarat", parent=india, is_group=True)
        self.assertIn("parent", self.admin.patch(f"/api/territories/{india.pk}", {"parent": gujarat.pk}, format="json").json())
        city = Territory.objects.create(territory_name="Ahmedabad")
        self.assertIn("parent", self.admin.post("/api/territories", {"territory_name": "Nikol", "parent": city.pk}, format="json").json())

    def test_an_opportunitys_probability_runs_from_0_to_100(self):
        lead = self.lead(self.admin)
        for stage in ("Initial Contact", "Requirement Pending", "Requirement Received", "Qualified"):
            self.move(self.admin, lead, stage)
        opportunity = self.admin.post(f"/api/leads/{lead['id']}/convert").json()["opportunity"]
        self.assertEqual(self.admin.patch(f"/api/opportunities/{opportunity}", {"probability": "120"}, format="json").status_code, 400)
        self.assertEqual(self.admin.post(f"/api/opportunities/{opportunity}/transition", {"to": "Won"}, format="json").status_code, 400)
        self.assertEqual(self.admin.post(f"/api/opportunities/{opportunity}/transition", {"to": "In Negotiation"}, format="json").status_code, 200)

    def test_every_crm_form_describes_its_fields_and_rows(self):
        from .views import ROUTES

        for route in ROUTES:
            with self.subTest(route=route):
                self.assertEqual(self.admin.options(f"/api/{route}").status_code, 200)
        fields = self.admin.options("/api/leads").json()["fields"]
        self.assertEqual(fields["converted_customer"]["related"], "customers")
        self.assertIn("person_name", fields["persons"]["child"]["children"])
        self.assertEqual(fields["access"]["child"]["children"]["employee"]["related"], "employees")

    # Step 3b: activity, filters, reminders ---------------------------------

    def test_comments_and_status_moves_make_up_a_records_activity_for_those_who_can_open_it(self):
        lead = self.lead(self.admin)
        self.move(self.admin, lead, "Initial Contact")
        posted = self.admin.post("/api/activity", {"record_type": "crm.lead", "record_id": lead["id"], "comment_type": "Call", "text": "Spoke to Kuldip"}, format="json")
        self.assertEqual(posted.status_code, 201)
        activity = self.admin.get(f"/api/activity?record_type=crm.lead&record_id={lead['id']}").json()
        self.assertEqual([(entry["kind"], entry["type"], entry["text"]) for entry in activity],
                         [("status", "", "New Lead → Initial Contact"), ("comment", "Call", "Spoke to Kuldip")])
        outsider = self.login("outsider")
        self.assertEqual(outsider.get(f"/api/activity?record_type=crm.lead&record_id={lead['id']}").status_code, 404)
        self.assertEqual(outsider.post("/api/activity", {"record_type": "crm.lead", "record_id": lead["id"], "text": "x"}, format="json").status_code, 404)

    def test_the_lead_list_offers_its_filters_and_the_form_its_tasks(self):
        meta = self.admin.options("/api/leads").json()
        self.assertEqual(meta["list_filters"], ["status", "assigned_to", "territory"])
        self.assertEqual(meta["related_lists"][0]["route"], "tasks")
        self.lead(self.admin)
        self.assertEqual(self.admin.get("/api/leads?status=New Lead").json()["count"], 1)
        self.assertEqual(self.admin.get("/api/leads?status=Lost").json()["count"], 0)

    def test_the_bell_reminds_a_tasks_creator_once_when_due_and_never_for_a_done_one(self):
        from datetime import datetime, time

        from django.utils import timezone

        from .reminders import send_reminders

        rep = self.login("rep")
        lead = self.lead(rep)
        make = lambda when, done=False: rep.post("/api/tasks", {"lead": lead["id"], "task_type": "Call", "due_date": "2026-12-02", "due_time": when, "description": "Ring", "done": done}, format="json")  # noqa: E731
        make("10:00")
        make("10:00", done=True)
        make("16:00")
        noon = timezone.make_aware(datetime.combine(date(2026, 12, 2), time(12, 0)))
        self.assertEqual(send_reminders(noon), 1)
        self.assertEqual(send_reminders(noon), 0)
        bell = rep.get("/api/bell").json()
        self.assertEqual(bell["unread"], 1)
        self.assertIn("Call at 10:00: Shaifali Steels", bell["results"][0]["text"])
        rep.post("/api/bell")
        self.assertEqual(rep.get("/api/bell").json()["unread"], 0)

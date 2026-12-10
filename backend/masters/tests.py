from datetime import date

from django.contrib.auth.models import Group
from rest_framework.test import APIClient, APITestCase

from accounts.models import SALES_USER, SYSTEM_MANAGER, User
from core.models import Company

from .models import UOM, Department, Employee
from .views import ROUTES


def client_for(role):
    user = User.objects.create_user(username=role, email=f"{role.replace(' ', '.')}@example.com", password="a-long-test-pass-1")
    user.groups.add(Group.objects.get(name=role))
    client = APIClient()
    client.force_authenticate(user)
    return client


class Masters(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.manager = client_for(SYSTEM_MANAGER)

    def test_every_master_reads_for_anyone_and_changes_only_for_a_system_manager(self):
        rep = client_for(SALES_USER)
        for route in ROUTES:
            with self.subTest(route=route):
                self.assertEqual(rep.get(f"/api/{route}").status_code, 200)
                self.assertEqual(rep.post(f"/api/{route}", {}, format="json").status_code, 403)
                self.assertEqual(APIClient().get(f"/api/{route}").status_code, 403)

    def test_a_form_learns_each_link_target_from_the_api(self):
        meta = self.manager.options("/api/employees").json()
        self.assertTrue(meta["can_write"])
        self.assertEqual(meta["fields"]["department"]["related"], "departments")
        self.assertEqual(meta["fields"]["company"]["related"], "companies")
        self.assertTrue(meta["fields"]["employee_name"]["required"])
        read_only = client_for(SALES_USER).options("/api/employees").json()
        self.assertFalse(read_only["can_write"])
        self.assertIn("employee_name", read_only["fields"])

    def test_employees_number_in_order_and_show_their_links_by_name(self):
        department = Department.objects.create(department_name="Service", company=self.company)
        first = self.manager.post(
            "/api/employees",
            {"employee_name": "Bharat", "company": self.company.pk, "department": department.pk},
            format="json",
        ).json()
        second = self.manager.post("/api/employees", {"employee_name": "Asha", "company": self.company.pk}, format="json").json()
        self.assertEqual((first["code"], second["code"]), ("EMP-0001", "EMP-0002"))
        self.assertEqual(first["department_display"], "Service")
        self.assertEqual(first["display"], "Bharat (EMP-0001)")

    def test_an_employee_cannot_leave_before_joining_or_report_to_themselves(self):
        employee = Employee.objects.create(employee_name="Bharat", company=self.company)
        response = self.manager.patch(
            f"/api/employees/{employee.pk}",
            {"date_of_joining": date(2026, 5, 1), "date_of_leaving": date(2026, 4, 1)},
            format="json",
        )
        self.assertIn("date_of_leaving", response.json())
        response = self.manager.patch(f"/api/employees/{employee.pk}", {"reports_to": employee.pk}, format="json")
        self.assertIn("reports_to", response.json())

    def test_departments_cannot_report_in_a_circle(self):
        sales = Department.objects.create(department_name="Sales", company=self.company)
        service = Department.objects.create(department_name="Service", company=self.company, reporting_line=sales)
        response = self.manager.patch(f"/api/departments/{sales.pk}", {"reporting_line": service.pk}, format="json")
        self.assertIn("reporting_line", response.json())

    def test_a_unit_conversion_needs_two_units_a_positive_factor_and_no_twin(self):
        box = UOM.objects.create(uom_name="Box")
        nos = UOM.objects.create(uom_name="Nos")
        post = lambda body: self.manager.post("/api/uom-conversions", body, format="json")  # noqa: E731
        self.assertEqual(post({"from_uom": box.pk, "to_uom": box.pk, "factor": "12"}).status_code, 400)
        self.assertEqual(post({"from_uom": box.pk, "to_uom": nos.pk, "factor": "0"}).status_code, 400)
        created = post({"from_uom": box.pk, "to_uom": nos.pk, "factor": "12"})
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["display"], "1 Box = 12 Nos")
        self.assertEqual(post({"from_uom": box.pk, "to_uom": nos.pk, "factor": "10"}).status_code, 400)

    def test_search_and_field_filters_narrow_a_list(self):
        other = Company.objects.create(company_name="Other Co")
        Department.objects.create(department_name="Sales", company=self.company)
        Department.objects.create(department_name="Stores", company=other)
        self.assertEqual(self.manager.get("/api/departments?search=sto").json()["count"], 1)
        self.assertEqual(self.manager.get(f"/api/departments?company={other.pk}").json()["count"], 1)

    def test_a_form_lists_fields_in_model_order_and_links_users(self):
        meta = self.manager.options("/api/employees").json()["fields"]
        names = [name for name in meta if name not in ("id", "display", "created_at", "updated_at")]
        self.assertEqual(names[:4], ["code", "employee_name", "employee_number", "company"])
        self.assertEqual(meta["user"]["related"], "users")
        self.assertEqual(self.manager.post("/api/users", {}, format="json").status_code, 405)

    def test_a_new_form_starts_from_the_model_defaults(self):
        meta = self.manager.options("/api/employees").json()["fields"]
        self.assertIs(meta["is_active"]["default"], True)
        self.assertEqual(self.manager.options("/api/companies").json()["fields"]["default_currency"]["default"], "INR")

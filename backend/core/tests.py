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

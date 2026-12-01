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

from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient

from .models import ROLES, SALES_USER, User


class SignIn(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="asha", email="asha@example.com", password="a-long-test-pass-1"
        )
        self.user.groups.add(Group.objects.get(name=SALES_USER))
        self.client = APIClient(enforce_csrf_checks=True)

    def sign_in(self, password):
        self.client.get("/api/auth/csrf")
        token = self.client.cookies["csrftoken"].value
        return self.client.post(
            "/api/auth/login",
            {"email": "asha@example.com", "password": password},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_the_right_password_signs_in_and_names_the_roles(self):
        response = self.sign_in("a-long-test-pass-1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me").json()["roles"], [SALES_USER])

    def test_a_wrong_password_is_refused(self):
        self.assertEqual(self.sign_in("wrong").status_code, 400)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 403)

    def test_sign_in_without_the_csrf_token_is_refused(self):
        response = self.client.post(
            "/api/auth/login",
            {"email": "asha@example.com", "password": "a-long-test-pass-1"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_signing_out_ends_the_session(self):
        self.sign_in("a-long-test-pass-1")
        token = self.client.cookies["csrftoken"].value
        self.assertEqual(self.client.post("/api/auth/logout", HTTP_X_CSRFTOKEN=token).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me").status_code, 403)

    def test_the_roles_exist(self):
        self.assertEqual(set(Group.objects.values_list("name", flat=True)) & set(ROLES), set(ROLES))

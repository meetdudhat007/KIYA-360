"""Leave checks the Frappe build passed (02-proven-behaviour.md, group I)."""

from datetime import date
from decimal import Decimal as D

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from accounts.models import SYSTEM_MANAGER, User
from core.models import Company
from masters.models import Employee

from . import leave
from .models import HolidayList, LeaveLedgerEntry, LeavePeriod, LeaveType


class Leave(APITestCase):
    def setUp(self):
        self.company = Company.objects.create(company_name="Kelvin Test Co")
        self.employee = Employee.objects.create(employee_name="Ravi Shah", company=self.company)
        self.casual = LeaveType.objects.create(leave_type_name="Casual Leave", max_leaves_allowed=D(12))
        self.holidays = HolidayList.objects.create(holiday_list_name="2027", company=self.company, from_date=date(2027, 1, 1), to_date=date(2027, 12, 31))
        self.holidays.holidays.create(holiday_date=date(2027, 1, 26), description="Republic Day")
        self.period = LeavePeriod.objects.create(period_name="2027", company=self.company, from_date=date(2027, 1, 1),
                                                 to_date=date(2027, 12, 31), holiday_list=self.holidays)
        user = User.objects.create_user(username="admin", email="admin@example.com", password="a-long-test-pass-1")
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.api = APIClient()
        self.api.force_authenticate(user)

    def post(self, route, body, status=201):
        response = self.api.post(f"/api/{route}", body, format="json")
        self.assertEqual(response.status_code, status, response.content)
        return response.json()

    def move(self, route, record, *statuses):
        for to in statuses:
            response = self.api.post(f"/api/{route}/{record['id']}/transition", {"to": to}, format="json")
        return response

    def allocate(self, days=10, **extra):
        allocation = self.post("leave-allocations", {"employee": self.employee.pk, "leave_type": (extra.pop("leave_type", None) or self.casual).pk,
                                                     "company": self.company.pk, "leave_period": self.period.pk, "from_date": "2027-01-01",
                                                     "to_date": "2027-12-31", "new_leaves_allocated": days, **extra})
        return allocation, self.move("leave-allocations", allocation, "Allocated")

    def apply(self, start, end, status=201, leave_type=None, **extra):
        return self.post("leave-applications", {"employee": self.employee.pk, "leave_type": (leave_type or self.casual).pk,
                                                "company": self.company.pk, "from_date": start, "to_date": end, **extra}, status)

    def balance(self, leave_type=None):
        return leave.balance(self.employee, leave_type or self.casual)

    def test_an_allocation_grants_a_balance_through_the_ledger_and_cancelling_reverses_it_to_nil(self):
        allocation, _ = self.allocate(10)
        self.assertEqual(self.balance(), D(10))
        self.assertEqual(LeaveLedgerEntry.objects.get().leaves, D(10))
        self.move("leave-allocations", allocation, "Cancelled")
        self.assertEqual((self.balance(), LeaveLedgerEntry.objects.count()), (D(0), 2))

    def test_two_allocations_for_the_same_period_are_refused(self):
        self.allocate(5)
        _, refused = self.allocate(3)
        self.assertIn("already has LAL-", str(refused.json()))
        self.assertIn("at most 12", str(self.api.post("/api/leave-allocations", {
            "employee": self.employee.pk, "leave_type": self.casual.pk, "company": self.company.pk, "leave_period": self.period.pk,
            "from_date": "2027-01-01", "to_date": "2027-12-31", "new_leaves_allocated": 13}, format="json").json()))

    def test_an_approved_application_uses_the_balance_and_skips_holidays(self):
        self.allocate(10)
        application = self.apply("2027-01-25", "2027-01-27")
        self.assertEqual((application["total_leave_days"], application["leave_balance"]), ("2.0", "10.0"))
        self.move("leave-applications", application, "Pending Approval", "Approved")
        self.assertEqual(self.balance(), D(8))

    def test_a_half_day_counts_as_half_a_day(self):
        self.allocate(10)
        self.assertEqual(self.apply("2027-02-01", "2027-02-01", half_day=True)["total_leave_days"], "0.5")
        self.assertIn("one date", str(self.apply("2027-02-01", "2027-02-02", status=400, half_day=True)))

    def test_applying_for_more_than_the_balance_is_refused_unless_the_type_allows_a_negative_balance(self):
        self.allocate(2)
        self.assertIn("has 2 day(s)", str(self.apply("2027-03-01", "2027-03-03", status=400)))
        unpaid = LeaveType.objects.create(leave_type_name="Leave Without Pay", allow_negative_balance=True, is_paid_leave=False)
        approved = self.apply("2027-03-01", "2027-03-03", leave_type=unpaid)
        self.move("leave-applications", approved, "Pending Approval", "Approved")
        self.assertEqual(self.balance(unpaid), D(-3))

    def test_overlapping_approved_leave_is_refused_and_a_rejected_application_never_reaches_the_ledger(self):
        self.allocate(10)
        first = self.apply("2027-04-05", "2027-04-07")
        self.move("leave-applications", first, "Pending Approval", "Approved")
        self.assertIn("already has approved leave", str(self.apply("2027-04-07", "2027-04-08", status=400)))
        rejected = self.apply("2027-05-03", "2027-05-04")
        self.move("leave-applications", rejected, "Pending Approval", "Rejected")
        self.assertFalse(LeaveLedgerEntry.objects.filter(voucher_no=rejected["code"]).exists())
        self.assertEqual(self.balance(), D(7))

    def test_a_ledger_entry_cannot_be_edited_deleted_or_written_through_the_api(self):
        self.allocate(4)
        entry = LeaveLedgerEntry.objects.get()
        entry.leaves = D(40)
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            entry.delete()
        self.assertEqual(self.api.post("/api/leave-ledger", {}, format="json").status_code, 405)
        report = self.api.get("/api/reports/leave-balances").json()
        self.assertEqual(report["rows"], [{"employee": "Ravi Shah", "leave_type": "Casual Leave", "allocated": "4", "taken": "0", "balance": "4"}])

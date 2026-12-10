"""Leave -- step 10 of docs/rebuild/00-plan.md (FR-HR-003, I. HR leave).

A balance is never stored. It is the sum of a ledger of signed entries: an
allocation writes a positive number, an approved application a negative one.
Only hr.leave writes the ledger, entries are never edited or deleted, and a
cancellation writes the opposite entry and flags both, as the stock and
general ledgers do.
"""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.lifecycle import Lifecycle
from core.models import Company, NumberedRecord, Record
from finance.models import PostedDocument
from masters.models import Employee
from stock.models import num

ZERO = Decimal("0")


class LeaveType(Record):
    leave_type_name = models.CharField("leave type", max_length=140, unique=True)
    description = models.TextField(blank=True)
    is_paid_leave = models.BooleanField("paid leave", default=True)
    is_carry_forward = models.BooleanField("carry forward", default=False)
    allow_negative_balance = models.BooleanField(default=False)
    include_holidays_in_leave = models.BooleanField("count holidays as leave", default=False)
    max_leaves_allowed = models.DecimalField("maximum leaves per period", max_digits=6, decimal_places=1, null=True, blank=True)

    class Meta:
        ordering = ["leave_type_name"]

    def __str__(self):
        return self.leave_type_name


class HolidayList(Record):
    holiday_list_name = models.CharField(max_length=140, unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField()
    to_date = models.DateField()
    total_holidays = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-from_date"]

    def __str__(self):
        return self.holiday_list_name

    def clean(self):
        if self.from_date and self.to_date and self.from_date > self.to_date:
            raise ValidationError({"to_date": "A holiday list cannot end before it starts."})

    def clean_children(self, tables):
        rows = tables.get("holidays")
        if rows is None:
            return
        seen = set()
        for row in rows:
            day = row["holiday_date"]
            if self.from_date and self.to_date and not self.from_date <= day <= self.to_date:
                raise ValidationError({"holidays": f"{day:%d-%m-%Y} is outside the period this list covers."})
            if day in seen:
                raise ValidationError({"holidays": f"{day:%d-%m-%Y} appears twice. A day is a holiday once."})
            seen.add(day)

    def after_save(self):
        self.total_holidays = self.holidays.count()
        HolidayList.objects.filter(pk=self.pk).update(total_holidays=self.total_holidays)

    def dates(self):
        return set(self.holidays.values_list("holiday_date", flat=True))


class Holiday(models.Model):
    holiday_list = models.ForeignKey(HolidayList, on_delete=models.CASCADE, related_name="holidays")
    idx = models.PositiveIntegerField(default=0)
    holiday_date = models.DateField("date")
    description = models.CharField(max_length=140, blank=True)
    is_weekly_off = models.BooleanField("weekly off", default=False)

    class Meta:
        ordering = ["idx", "id"]


HolidayList.child_tables = {"holidays": (Holiday, "holiday_list")}


class LeavePeriod(Record):
    period_name = models.CharField("leave period", max_length=140, unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField()
    to_date = models.DateField()
    is_active = models.BooleanField("active", default=True)
    holiday_list = models.ForeignKey(HolidayList, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     verbose_name="default holiday list")

    class Meta:
        ordering = ["-from_date"]

    def __str__(self):
        return self.period_name

    def clean(self):
        if not (self.from_date and self.to_date and self.company_id):
            return
        if self.from_date > self.to_date:
            raise ValidationError({"to_date": "A leave period cannot end before it starts."})
        clash = LeavePeriod.objects.filter(company_id=self.company_id, from_date__lte=self.to_date, to_date__gte=self.from_date).exclude(pk=self.pk).first()
        if clash:
            raise ValidationError(f"This period overlaps {clash}. A date must fall in exactly one leave period.")


class LeaveLedgerEntry(models.Model):
    """Written only by hr.leave; never edited or deleted."""

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="+")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    posting_date = models.DateField()
    leaves = models.DecimalField(max_digits=6, decimal_places=1)
    leave_period = models.ForeignKey(LeavePeriod, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    voucher_type = models.CharField(max_length=40)
    voucher_no = models.CharField(max_length=40)
    is_cancelled = models.BooleanField("cancelled", default=False)
    remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-posting_date", "-id"]
        verbose_name_plural = "leave ledger entries"
        indexes = [models.Index(fields=["employee", "leave_type"]), models.Index(fields=["voucher_type", "voucher_no"])]

    def __str__(self):
        return f"{self.voucher_no}: {num(self.leaves)} {self.leave_type} for {self.employee}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("A leave ledger entry cannot be edited; cancel its document instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("A leave ledger entry cannot be deleted; cancel its document instead.")


ALLOCATION = Lifecycle(initial="Draft", transitions={
    "Draft": ["Allocated", "Cancelled"],
    "Allocated": ["Cancelled"],
    "Cancelled": [],
})


class LeaveAllocation(NumberedRecord, PostedDocument):
    """Grants an employee days of one leave type for one period."""

    naming_pattern = "LAL-.YYYY.-.####"
    lifecycle = ALLOCATION

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="+")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    leave_period = models.ForeignKey(LeavePeriod, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField()
    to_date = models.DateField()
    status = models.CharField(max_length=20, choices=ALLOCATION.choices(), default="Draft", editable=False)
    new_leaves_allocated = models.DecimalField(max_digits=6, decimal_places=1)
    carried_forward = models.DecimalField(max_digits=6, decimal_places=1, default=ZERO)
    total_leaves_allocated = models.DecimalField(max_digits=6, decimal_places=1, default=ZERO, editable=False)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.employee}" if self.code else "New leave allocation"

    def save(self, *args, **kwargs):
        self.total_leaves_allocated = (self.new_leaves_allocated or ZERO) + (self.carried_forward or ZERO)
        super().save(*args, **kwargs)

    def clean(self):
        total = (self.new_leaves_allocated or ZERO) + (self.carried_forward or ZERO)
        if total <= 0:
            raise ValidationError({"new_leaves_allocated": "An allocation of nothing grants nothing. Enter the days to allocate."})
        if self.from_date and self.to_date and self.from_date > self.to_date:
            raise ValidationError({"to_date": "An allocation cannot end before it starts."})
        if self.leave_period_id:
            period = self.leave_period
            if not period.is_active:
                raise ValidationError({"leave_period": f"{period} is not active and takes no new allocations."})
            if self.from_date and self.to_date and (self.from_date < period.from_date or self.to_date > period.to_date):
                raise ValidationError({"leave_period": f"This allocation runs outside {period} ({period.from_date:%d-%m-%Y} to {period.to_date:%d-%m-%Y})."})
        if self.leave_type_id and self.leave_type.max_leaves_allowed and total > self.leave_type.max_leaves_allowed:
            raise ValidationError({"new_leaves_allocated": f"{self.leave_type} allows at most {num(self.leave_type.max_leaves_allowed)} day(s) per period, and this allocates {num(total)}."})

    def on_status_change(self, old, new):
        from . import leave

        if new == "Allocated":
            clash = LeaveAllocation.objects.filter(employee=self.employee, leave_type=self.leave_type, leave_period=self.leave_period,
                                                   status="Allocated").exclude(pk=self.pk).first()
            if clash:
                raise ValidationError(f"{self.employee} already has {clash.code} allocating {self.leave_type} for {self.leave_period}. Cancel it, or change the days there.")
            leave.post("Leave Allocation", self.code, self.employee, self.leave_type, self.company, self.from_date,
                       self.total_leaves_allocated, self.from_date, self.to_date, self.leave_period, self.description or "Leave allocated")
        elif new == "Cancelled" and old == "Allocated":
            leave.reverse("Leave Allocation", self.code)


APPLICATION = Lifecycle(initial="Draft", transitions={
    "Draft": ["Cancelled", "Pending Approval"],
    "Pending Approval": ["Approved", "Draft", "Rejected"],
    "Approved": ["Cancelled"],
    "Rejected": ["Draft"],
    "Cancelled": [],
})


class LeaveApplication(NumberedRecord, PostedDocument):
    """A request to use a balance. The days skip holidays; the balance is
    checked on save and again on approval, as it may have moved between."""

    naming_pattern = "LAP-.YYYY.-.####"
    lifecycle = APPLICATION
    draft_statuses = ("Draft", "Rejected")

    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="+")
    leave_type = models.ForeignKey(LeaveType, on_delete=models.PROTECT, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    from_date = models.DateField()
    to_date = models.DateField()
    half_day = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=APPLICATION.choices(), default="Draft", editable=False)
    holiday_list = models.ForeignKey(HolidayList, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
                                     help_text="Left empty: the leave period's default list.")
    total_leave_days = models.DecimalField(max_digits=6, decimal_places=1, default=ZERO, editable=False)
    leave_balance = models.DecimalField("balance before this application", max_digits=6, decimal_places=1, default=ZERO, editable=False)
    posting_date = models.DateField(null=True, blank=True)
    leave_approver = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.employee}" if self.code else "New leave application"

    def holiday_dates(self):
        if self.leave_type.include_holidays_in_leave:
            return set()
        holidays = self.holiday_list
        if holidays is None:
            period = LeavePeriod.objects.filter(company=self.company, from_date__lte=self.from_date, to_date__gte=self.from_date).first()
            holidays = period.holiday_list if period else None
        return holidays.dates() if holidays else set()

    def count_days(self):
        skip = self.holiday_dates()
        days = sum(1 for offset in range((self.to_date - self.from_date).days + 1) if self.from_date + timedelta(days=offset) not in skip)
        return Decimal(days) - (Decimal("0.5") if self.half_day and days else ZERO)

    def clean(self):
        from . import leave

        if not (self.from_date and self.to_date and self.employee_id and self.leave_type_id and self.company_id):
            return
        if self.from_date > self.to_date:
            raise ValidationError({"to_date": "Leave cannot end before it starts."})
        if self.half_day and self.from_date != self.to_date:
            raise ValidationError({"half_day": "A half day applies to one date. Set the same from and to date, or clear the half day."})
        days = self.count_days()
        if days <= 0:
            raise ValidationError("Every day of this application is a holiday, so there is no leave to take.")
        self.not_overlapping()
        leave.check_can_use(self.employee, self.leave_type, days, self.from_date, self.company)

    def save(self, *args, **kwargs):
        from . import leave

        self.posting_date = self.posting_date or timezone.localdate()
        self.total_leave_days = self.count_days()
        self.leave_balance = leave.balance(self.employee, self.leave_type, self.from_date, self.company)
        super().save(*args, **kwargs)

    def not_overlapping(self):
        clash = LeaveApplication.objects.filter(employee_id=self.employee_id, status="Approved", from_date__lte=self.to_date,
                                                to_date__gte=self.from_date).exclude(pk=self.pk).first()
        if clash:
            raise ValidationError(f"{self.employee} already has approved leave in {clash.code} over these dates. Cancel it before applying again.")

    def on_status_change(self, old, new):
        from . import leave

        if new == "Approved":
            self.not_overlapping()
            leave.check_can_use(self.employee, self.leave_type, self.total_leave_days, self.from_date, self.company)
            leave.post("Leave Application", self.code, self.employee, self.leave_type, self.company, self.from_date,
                       -self.total_leave_days, self.from_date, self.to_date, None, self.reason or "Leave taken")
        elif new == "Cancelled" and old == "Approved":
            leave.reverse("Leave Application", self.code)

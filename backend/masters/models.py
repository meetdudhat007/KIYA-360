"""Organisation and reference masters -- step 2 of docs/rebuild/00-plan.md.

Ported from the Frappe build's Platform module (01-frappe-inventory.md).
Each record there was named by a field (branch_name, uom_name, ...); here
that field is unique and the key is an id, so a rename does not break links.
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from core.models import Company, NumberedRecord, Record


def company_link():
    return models.ForeignKey(Company, on_delete=models.PROTECT)


class Branch(Record):
    """FR-PADM-1.1.2."""

    branch_name = models.CharField(max_length=140, unique=True)
    company = company_link()
    address = models.TextField(blank=True)
    contact = models.CharField(max_length=140, blank=True)
    time_zone = models.CharField(max_length=60, blank=True)
    operating_hours_start = models.TimeField(null=True, blank=True)
    operating_hours_end = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["branch_name"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.branch_name


class BusinessUnit(Record):
    """FR-PADM-1.1.3."""

    business_unit_name = models.CharField(max_length=140, unique=True)
    company = company_link()
    product_line = models.CharField(max_length=140, blank=True)
    profit_center = models.CharField(max_length=140, blank=True)
    cost_center = models.CharField(max_length=140, blank=True)

    class Meta:
        ordering = ["business_unit_name"]

    def __str__(self):
        return self.business_unit_name


class Department(Record):
    """FR-PADM-1.1.4."""

    department_name = models.CharField(max_length=140, unique=True)
    company = company_link()
    head = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    cost_center = models.CharField(max_length=140, blank=True)
    reporting_line = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+", verbose_name="reports to"
    )

    class Meta:
        ordering = ["department_name"]

    def __str__(self):
        return self.department_name

    def clean(self):
        self.refuse_self_reference("reporting_line")
        seen, above = {self.pk}, self.reporting_line
        while above is not None:
            if above.pk in seen:
                raise ValidationError({"reporting_line": "This would make departments report to each other in a circle."})
            seen.add(above.pk)
            above = above.reporting_line


class Designation(Record):
    """FR-PADM-1.4.4."""

    designation_name = models.CharField("designation", max_length=140, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["designation_name"]

    def __str__(self):
        return self.designation_name


class Division(Record):
    """FR-PADM-1.1.5."""

    division_name = models.CharField(max_length=140, unique=True)
    company = company_link()
    business_area = models.CharField(max_length=140, blank=True)
    strategy = models.TextField(blank=True)
    kpi = models.TextField("KPI", blank=True)

    class Meta:
        ordering = ["division_name"]

    def __str__(self):
        return self.division_name


class Location(Record):
    """FR-PADM-1.1.6. The Frappe build's map field is not carried: latitude
    and longitude hold the same point without a map widget."""

    location_name = models.CharField(max_length=140, unique=True)
    company = company_link()
    location_type = models.CharField(max_length=140, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ["location_name"]

    def __str__(self):
        return self.location_name

    def clean(self):
        if self.latitude is not None and not -90 <= self.latitude <= 90:
            raise ValidationError({"latitude": "Latitude runs from -90 to 90."})
        if self.longitude is not None and not -180 <= self.longitude <= 180:
            raise ValidationError({"longitude": "Longitude runs from -180 to 180."})


class Employee(NumberedRecord):
    """FR-PADM-1.4.4. Numbered EMP-0001 as in the Frappe build."""

    naming_pattern = "EMP-.####"

    employee_name = models.CharField(max_length=140)
    employee_number = models.CharField(max_length=40, blank=True, help_text="The company's own payroll or staff number, if any.")
    company = company_link()
    designation = models.ForeignKey(Designation, null=True, blank=True, on_delete=models.PROTECT)
    department = models.ForeignKey(Department, null=True, blank=True, on_delete=models.PROTECT)
    reports_to = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    email = models.EmailField("work email", blank=True)
    phone = models.CharField(max_length=40, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="employee",
        verbose_name="linked user", help_text="The login this employee signs in with.",
    )
    date_of_joining = models.DateField(null=True, blank=True)
    date_of_leaving = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["employee_name"]

    def __str__(self):
        return f"{self.employee_name} ({self.code})" if self.code else self.employee_name

    def clean(self):
        self.refuse_self_reference("reports_to")
        if self.date_of_joining and self.date_of_leaving and self.date_of_leaving < self.date_of_joining:
            raise ValidationError({"date_of_leaving": "An employee cannot leave before they joined."})


class Incoterm(Record):
    """FR-SALES-005."""

    code = models.CharField(max_length=10, unique=True)
    title = models.CharField(max_length=140, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.title}" if self.title else self.code


class TermsAndConditions(Record):
    """FR-SALES-002. Plain text, one term per line, the way quotations print
    them (DEC-062)."""

    APPLIES_TO = [("Both", "Both"), ("Selling", "Selling"), ("Buying", "Buying")]

    title = models.CharField(max_length=140, unique=True)
    applies_to = models.CharField(max_length=10, choices=APPLIES_TO, default="Both")
    terms = models.TextField(blank=True)
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["title"]
        verbose_name_plural = "terms and conditions"

    def __str__(self):
        return self.title


class UOM(Record):
    """FR-PADM-1.4.7."""

    CATEGORIES = [(name, name) for name in ("Quantity", "Weight", "Length", "Area", "Volume", "Time", "Temperature")]

    uom_name = models.CharField("unit name", max_length=60, unique=True)
    symbol = models.CharField(max_length=20, blank=True)
    category = models.CharField(max_length=20, choices=CATEGORIES, blank=True)
    must_be_whole_number = models.BooleanField(default=False, help_text="Tick for units that cannot be split, such as Nos.")
    disabled = models.BooleanField(default=False)

    class Meta:
        ordering = ["uom_name"]
        verbose_name = "unit of measure"

    def __str__(self):
        return self.uom_name


class UOMConversion(Record):
    """FR-PADM-1.4.7. One from-unit is `factor` to-units, e.g. 1 Box = 12 Nos."""

    from_uom = models.ForeignKey(UOM, on_delete=models.PROTECT, related_name="+", verbose_name="from unit")
    to_uom = models.ForeignKey(UOM, on_delete=models.PROTECT, related_name="+", verbose_name="to unit")
    factor = models.DecimalField(max_digits=18, decimal_places=6)

    class Meta:
        ordering = ["from_uom__uom_name", "to_uom__uom_name"]
        verbose_name = "unit conversion"
        constraints = [models.UniqueConstraint(fields=["from_uom", "to_uom"], name="one_conversion_per_pair")]

    def __str__(self):
        return f"1 {self.from_uom} = {self.factor.normalize():f} {self.to_uom}"

    def clean(self):
        if self.from_uom_id and self.from_uom_id == self.to_uom_id:
            raise ValidationError({"to_uom": "A unit does not need converting to itself."})
        if self.factor is not None and self.factor <= 0:
            raise ValidationError({"factor": "The factor must be more than zero."})
        if (
            self.from_uom_id and self.to_uom_id
            and UOMConversion.objects.filter(from_uom_id=self.from_uom_id, to_uom_id=self.to_uom_id).exclude(pk=self.pk).exists()
        ):
            raise ValidationError({"to_uom": "These two units already have a conversion."})

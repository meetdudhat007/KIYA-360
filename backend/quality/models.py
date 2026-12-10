"""Quality -- inspections of what arrives, their templates, and reports of
what did not conform (FR-QM, DR-P2P-007), ported from the Frappe build."""

from django.db import models

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord, Record
from stock.models import Item


class InspectionTemplate(Record):
    template_name = models.CharField(max_length=140, unique=True)
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["template_name"]

    def __str__(self):
        return self.template_name


class InspectionParameter(models.Model):
    template = models.ForeignKey(InspectionTemplate, on_delete=models.CASCADE, related_name="parameters")
    idx = models.PositiveIntegerField(default=0)
    parameter = models.CharField(max_length=140)
    specification = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["idx", "id"]


InspectionTemplate.child_tables = {"parameters": (InspectionParameter, "template")}


INSPECTION = Lifecycle(initial="Pending Inspection", transitions={
    "Pending Inspection": ["Under Testing", "Quarantined"],
    "Under Testing": ["Accepted", "Accepted with Concession", "Quarantined", "Rejected"],
    "Quarantined": ["Under Testing", "Rejected"],
    "Accepted": [], "Rejected": [], "Accepted with Concession": [],
})


class QualityInspection(NumberedRecord, StatusRecord):
    """Of goods received, or of anything else worth checking."""

    naming_pattern = "QI-.YYYY.-.####"
    lifecycle = INSPECTION
    TYPES = [(name, name) for name in ("Incoming", "In Process", "Outgoing")]

    inspection_type = models.CharField(max_length=20, choices=TYPES, default="Incoming")
    goods_receipt = models.ForeignKey("buying.GoodsReceipt", null=True, blank=True, on_delete=models.SET_NULL, related_name="inspections")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    batch_no = models.CharField(max_length=60, blank=True)
    inspection_template = models.ForeignKey(InspectionTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    sample_size = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    status = models.CharField(max_length=30, choices=INSPECTION.choices(), default="Pending Inspection", editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.item}" if self.code else "New inspection"

    def after_save(self):
        # A new inspection on a template starts with the template's checks.
        if self.inspection_template_id and not self.readings.exists():
            for index, parameter in enumerate(self.inspection_template.parameters.all()):
                self.readings.create(idx=index, parameter=parameter.parameter, specification=parameter.specification)


class InspectionReading(models.Model):
    inspection = models.ForeignKey(QualityInspection, on_delete=models.CASCADE, related_name="readings")
    idx = models.PositiveIntegerField(default=0)
    parameter = models.CharField(max_length=140)
    specification = models.CharField(max_length=255, blank=True)
    reading = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["idx", "id"]


QualityInspection.child_tables = {"readings": (InspectionReading, "inspection")}


class NonConformanceReport(NumberedRecord):
    naming_pattern = "NCR-.YYYY.-.####"

    title = models.CharField(max_length=140)
    quality_inspection = models.ForeignKey(QualityInspection, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="+")
    item = models.ForeignKey(Item, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    nonconformance_description = models.TextField("what did not conform", blank=True)
    corrective_action = models.TextField(blank=True)
    preventive_action = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.code} - {self.title}" if self.code else self.title

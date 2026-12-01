"""CRM -- step 3 of docs/rebuild/00-plan.md.

Ported from the Frappe build's CRM module. Rules carried across, with the
checks that proved them (02-proven-behaviour.md, groups D, W and Y):

- A lead is organization-first and needs at least one person (DEC-045);
  every person is a Contact from the lead's first save (DEC-049).
- A lead moves through the client's stages one step at a time; Stage
  Detail offers only the current stage's steps and clears when the stage
  moves (DEC-050).
- Leads are private (DEC-048): see crm.access.
- A task is its creator's alone (DEC-055).
"""

from django.core.exceptions import ValidationError
from django.db import models

from core.lifecycle import Lifecycle, StatusRecord
from core.models import Company, NumberedRecord, Record
from masters.models import Employee


class TreeRecord(Record):
    """A master arranged in a tree (territories, customer groups). Only a
    group can have children, and no record can sit under itself."""

    is_group = models.BooleanField(default=False, help_text="Tick if other records sit under this one.")

    class Meta:
        abstract = True

    def clean(self):
        parent = self.parent
        if parent is not None and not parent.is_group:
            raise ValidationError({"parent": f"{parent} is not a group, so nothing can sit under it."})
        seen = {self.pk}
        while parent is not None:
            if parent.pk in seen:
                raise ValidationError({"parent": "This would put the record under itself."})
            seen.add(parent.pk)
            parent = parent.parent


class Territory(TreeRecord):
    """FR-CRM-003."""

    territory_name = models.CharField(max_length=140, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")

    class Meta:
        ordering = ["territory_name"]
        verbose_name_plural = "territories"

    def __str__(self):
        return self.territory_name


class CustomerGroup(TreeRecord):
    """FR-PADM-1.4.1. Its default price list arrives with Sales (step 6)."""

    customer_group_name = models.CharField("customer group", max_length=140, unique=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")

    class Meta:
        ordering = ["customer_group_name"]

    def __str__(self):
        return self.customer_group_name


class Customer(Record):
    """FR-CRM-003. Its default price list arrives with Sales (step 6)."""

    customer_name = models.CharField(max_length=140, unique=True)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    customer_type = models.CharField(max_length=60, blank=True)
    customer_group = models.ForeignKey(CustomerGroup, null=True, blank=True, on_delete=models.PROTECT)
    territory = models.ForeignKey(Territory, null=True, blank=True, on_delete=models.PROTECT)
    default_currency = models.CharField(max_length=3, default="INR")
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.TextField(blank=True)
    gstin = models.CharField(
        "GSTIN", max_length=20, blank=True,
        help_text="Printed on invoices as the buyer's GSTIN; the state is read out of it.",
    )
    credit_limit = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    credit_hold = models.BooleanField("on credit hold", default=False)

    class Meta:
        ordering = ["customer_name"]

    def __str__(self):
        return self.customer_name


class Contact(NumberedRecord):
    """FR-CRM-004. A person at a customer or a lead."""

    naming_pattern = "CON-.YYYY.-.####"

    contact_name = models.CharField(max_length=140)
    organization_name = models.CharField("organization", max_length=140, blank=True)
    customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.CASCADE, related_name="contacts")
    lead = models.ForeignKey("Lead", null=True, blank=True, on_delete=models.SET_NULL, related_name="contacts")
    is_primary = models.BooleanField("primary contact", default=False)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    designation = models.CharField(max_length=140, blank=True)
    department = models.CharField(max_length=140, blank=True)

    class Meta:
        ordering = ["contact_name"]

    def __str__(self):
        return f"{self.contact_name} ({self.organization_name})" if self.organization_name else self.contact_name


LEAD_LIFECYCLE = Lifecycle(
    initial="New Lead",
    transitions={
        "New Lead": ["Initial Contact", "Not Qualified", "Lost"],
        "Initial Contact": ["Requirement Pending", "Not Qualified", "Lost"],
        "Requirement Pending": ["Requirement Received", "Not Qualified", "Lost"],
        "Requirement Received": ["Qualified", "Potential Customer", "Not Qualified", "Lost"],
        "Qualified": ["Converted", "Not Qualified", "Lost"],
        "Potential Customer": ["Qualified", "Not Qualified", "Lost"],
        "Converted": [],
        "Not Qualified": [],
        "Lost": [],
    },
)

#: The small steps within a stage (DEC-050).
STAGE_DETAILS = {
    "Initial Contact": ["WhatsApp Sent", "Email Sent", "Cold Call", "Introductory Meeting"],
    "Requirement Pending": ["Courtesy Meeting", "Courtesy Call"],
    "Requirement Received": ["Requirement Clarification", "Requirement Confirmed"],
}


class Lead(NumberedRecord, StatusRecord):
    """FR-CRM-001."""

    naming_pattern = "LEAD-.YYYY.-.####"
    lifecycle = LEAD_LIFECYCLE

    organization_name = models.CharField(max_length=140)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    status = models.CharField(max_length=40, choices=LEAD_LIFECYCLE.choices(), default="New Lead", editable=False)
    stage_detail = models.CharField(
        max_length=60, blank=True,
        choices=[(step, step) for steps in STAGE_DETAILS.values() for step in steps],
        help_text="The step reached within the current stage.",
    )
    lead_source = models.CharField(max_length=140, blank=True)
    territory = models.ForeignKey(Territory, null=True, blank=True, on_delete=models.PROTECT, verbose_name="assigned territory")
    address = models.CharField(max_length=255, blank=True)
    assigned_to = models.ForeignKey(Employee, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    estimated_requirement = models.TextField(blank=True)
    converted_customer = models.ForeignKey(Customer, null=True, blank=True, on_delete=models.SET_NULL, editable=False, related_name="+")
    converted_opportunity = models.ForeignKey(
        "Opportunity", null=True, blank=True, on_delete=models.SET_NULL, editable=False, related_name="+"
    )

    child_tables = {}  # filled in below, once the row models exist

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.organization_name} ({self.code})" if self.code else self.organization_name

    def field_options(self):
        return {"stage_detail": STAGE_DETAILS.get(self.status, [])}

    def clean(self):
        if self.stage_detail and self.stage_detail not in STAGE_DETAILS.get(self.status, []):
            raise ValidationError({"stage_detail": f"'{self.stage_detail}' is not a step of '{self.status}'."})

    def clean_children(self, tables):
        if "persons" in tables and not tables["persons"]:
            raise ValidationError({"persons": "A lead needs at least one person."})
        if not self.pk and "persons" not in tables:
            raise ValidationError({"persons": "A lead needs at least one person."})

    def on_status_change(self, old, new):
        self.stage_detail = ""

    def user_can_write(self, user):
        from .access import level

        return level(self, user) == "write"

    def after_save(self):
        from .contacts import sync

        sync(self)


class LeadPerson(models.Model):
    """A person at the lead's organization (DEC-045)."""

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="persons")
    idx = models.PositiveIntegerField(default=0)
    person_name = models.CharField(max_length=140)
    designation = models.CharField(max_length=140, blank=True)
    department = models.CharField(max_length=140, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=255, blank=True)
    contact = models.ForeignKey(Contact, null=True, blank=True, on_delete=models.SET_NULL, editable=False, related_name="+")

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return self.person_name



class LeadAccess(models.Model):
    """Someone else given a lead, at Read Only or Read & Write (DEC-048)."""

    READ_ONLY, READ_WRITE = "Read Only", "Read & Write"

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="access")
    idx = models.PositiveIntegerField(default=0)
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    access = models.CharField(max_length=20, choices=[(READ_ONLY, READ_ONLY), (READ_WRITE, READ_WRITE)], default=READ_ONLY)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return f"{self.employee}: {self.access}"



Lead.child_tables = {"persons": (LeadPerson, "lead"), "access": (LeadAccess, "lead")}


OPPORTUNITY_LIFECYCLE = Lifecycle(
    initial="Open",
    transitions={
        "Open": ["In Negotiation", "Lost"],
        "In Negotiation": ["Proposal Sent", "Lost"],
        "Proposal Sent": ["Won", "Lost"],
        "Won": [],
        "Lost": [],
    },
)


class Opportunity(NumberedRecord, StatusRecord):
    """FR-CRM-002."""

    naming_pattern = "OPP-.YYYY.-.####"
    lifecycle = OPPORTUNITY_LIFECYCLE

    title = models.CharField("opportunity title", max_length=140)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT)
    company = models.ForeignKey(Company, on_delete=models.PROTECT)
    status = models.CharField(max_length=40, choices=OPPORTUNITY_LIFECYCLE.choices(), default="Open", editable=False)
    source_lead = models.ForeignKey(Lead, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    expected_closing_date = models.DateField(null=True, blank=True)
    currency = models.CharField(max_length=3, default="INR")
    estimated_deal_value = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    sales_stage = models.CharField(max_length=140, blank=True)
    probability = models.DecimalField("win probability %", max_digits=5, decimal_places=2, null=True, blank=True)
    loss_reason = models.TextField(blank=True)

    child_tables = {}

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "opportunities"

    def __str__(self):
        return f"{self.title} ({self.code})" if self.code else self.title

    def clean(self):
        if self.probability is not None and not 0 <= self.probability <= 100:
            raise ValidationError({"probability": "A probability runs from 0 to 100."})


class OpportunityItem(models.Model):
    """A line of what the customer may buy. Linked to an Item once
    Inventory is rebuilt (step 4); until then the code is text, as it was."""

    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="items")
    idx = models.PositiveIntegerField(default=0)
    item_code = models.CharField(max_length=140, blank=True)
    description = models.TextField(blank=True)
    qty = models.DecimalField("quantity", max_digits=18, decimal_places=3, default=1)

    class Meta:
        ordering = ["idx", "id"]

    def __str__(self):
        return self.item_code or self.description[:40]



Opportunity.child_tables = {"items": (OpportunityItem, "opportunity")}


class Task(NumberedRecord):
    """FR-CRM-005. A reminder on a lead, private to whoever set it (DEC-055)."""

    naming_pattern = "TASK-.YYYY.-.####"
    TYPES = [(name, name) for name in ("Call", "Meeting", "Email", "Other")]

    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="tasks")
    task_type = models.CharField("type", max_length=20, choices=TYPES)
    due_date = models.DateField("date")
    due_time = models.TimeField("time")
    description = models.TextField()
    done = models.BooleanField(default=False)
    reminder_sent = models.BooleanField(default=False, editable=False)

    class Meta:
        ordering = ["due_date", "due_time"]

    def __str__(self):
        return f"{self.task_type}: {self.lead.organization_name} ({self.code})"

    def user_can_write(self, user):
        return self.created_by_id == user.pk


from django.core.exceptions import PermissionDenied, ValidationError
from rest_framework import exceptions
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import SALES_MANAGER, SALES_USER, SYSTEM_MANAGER
from core.api import RecordViewSet, as_api_error, serializer_for

from . import access, conversion
from . import models as m

SALES = (SYSTEM_MANAGER, SALES_MANAGER, SALES_USER)


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display,
         "search_fields": search_fields, "ordering_fields": "__all__", **extra},
    )


class LeadViewSet(RecordViewSet):
    """FR-CRM-001. Private to the people crm.access names (DEC-048)."""

    queryset = m.Lead.objects.select_related("assigned_to", "territory", "company").prefetch_related("persons", "access")
    title = "Lead"
    write_roles = SALES
    list_display = ["code", "organization_name", "status", "stage_detail", "assigned_to", "territory", "created_at"]
    # Every word typed must appear somewhere on the lead, in any order: its
    # number, organization, address, requirement, or any of its people.
    search_fields = [
        "code", "organization_name", "address", "lead_source", "estimated_requirement",
        "persons__person_name", "persons__email", "persons__phone", "persons__designation", "persons__department",
    ]
    ordering_fields = "__all__"
    list_filters = ["status", "assigned_to", "territory"]
    related_lists = [{
        "title": "Tasks", "route": "tasks", "field": "lead",
        "columns": ["due_date", "due_time", "task_type", "description"], "toggle": "done",
    }]
    record_actions = [
        ("convert", "Convert to customer", lambda lead: lead.status == "Qualified" and not lead.converted_opportunity_id),
    ]

    def get_queryset(self):
        return access.visible(super().get_queryset(), self.request.user)

    @action(detail=True, methods=["post"])
    def convert(self, request, pk=None):
        lead = self.get_object()
        customer = None
        if request.data.get("customer"):
            customer = m.Customer.objects.filter(pk=request.data["customer"]).first()
            if customer is None:
                raise exceptions.ValidationError({"customer": "No such customer."})
        try:
            opportunity = conversion.convert(lead, request.user, customer)
        except (ValidationError, PermissionDenied) as error:
            raise as_api_error(error)
        return Response({"opportunity": opportunity.pk, "customer": opportunity.customer_id, "redirect": f"/opportunities/{opportunity.pk}"})


class TaskViewSet(RecordViewSet):
    """FR-CRM-005. Everyone sees only their own tasks, the System Manager
    included, and may set one only on a lead they can open (DEC-055)."""

    queryset = m.Task.objects.select_related("lead")
    title = "Task"
    write_roles = SALES
    list_display = ["due_date", "due_time", "task_type", "lead", "description", "done"]
    search_fields = ["code", "description", "lead__organization_name", "lead__code"]
    ordering_fields = "__all__"

    def get_queryset(self):
        return super().get_queryset().filter(created_by=self.request.user)

    def _check_lead(self, serializer):
        lead = serializer.validated_data.get("lead")
        if lead is not None and access.level(lead, self.request.user) is None:
            raise exceptions.PermissionDenied(f"You cannot open {lead.code}, so you cannot set a task on it.")

    def perform_create(self, serializer):
        self._check_lead(serializer)
        super().perform_create(serializer)

    def perform_update(self, serializer):
        self._check_lead(serializer)
        # A task given a new time is due again, so it may remind again.
        moved = {"due_date", "due_time"} & set(serializer.validated_data)
        serializer.save(updated_by=self.request.user, **({"reminder_sent": False} if moved else {}))


class OpportunityViewSet(RecordViewSet):
    """FR-CRM-002. Becomes a quotation carrying its lines and value (D)."""

    queryset = m.Opportunity.objects.select_related("customer").prefetch_related("items")
    title = "Opportunity"
    list_display = ["code", "title", "customer", "status", "estimated_deal_value", "expected_closing_date"]
    search_fields = ["code", "title", "customer__customer_name"]
    ordering_fields = "__all__"
    list_filters = ["status"]
    record_actions = [("make-quotation", "Make quotation", lambda o: o.status in ("Open", "In Negotiation", "Proposal Sent"))]

    @action(detail=True, methods=["post"], url_path="make-quotation")
    def make_quotation(self, request, pk=None):
        from sales.flow import quotation_from_opportunity

        quotation = self.act(quotation_from_opportunity)
        return Response({"id": quotation.pk, "redirect": f"/quotations/{quotation.pk}"})


ROUTES = {
    "leads": LeadViewSet,
    "tasks": TaskViewSet,
    "contacts": viewset(
        m.Contact, "Contact", ["code", "contact_name", "organization_name", "customer", "phone", "email"],
        ["code", "contact_name", "organization_name", "email", "phone"],
    ),
    "customers": viewset(
        m.Customer, "Customer", ["customer_name", "customer_group", "territory", "phone", "email"],
        ["customer_name", "email", "phone", "gstin"],
    ),
    "customer-groups": viewset(m.CustomerGroup, "Customer Group", ["customer_group_name", "parent", "is_group"], ["customer_group_name"]),
    "territories": viewset(m.Territory, "Territory", ["territory_name", "parent", "is_group"], ["territory_name"]),
    "opportunities": OpportunityViewSet,
}

# Built once here so a mistake in a child table shows at start-up.
for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

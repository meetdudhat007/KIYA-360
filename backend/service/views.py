from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for

from . import flow
from . import models as m
from .models import DONE, REQUEST_FINISHED


def go(route, record):
    return Response({"id": record.pk, "redirect": f"/{route}/{record.pk}"})


class Base(RecordViewSet):
    ordering_fields = "__all__"
    write_roles = (SYSTEM_MANAGER,)


class AssetViewSet(Base):
    queryset = m.Asset.objects.select_related("item", "customer", "delivery_note")
    title = "Asset"
    list_display = ["code", "asset_name", "serial_number", "customer", "status", "commissioning_date"]
    search_fields = ["code", "asset_name", "serial_number", "asset_identifier", "customer__customer_name"]
    list_filters = ["status", "customer"]
    related_lists = [
        {"title": "Contracts", "route": "service-contracts", "field": "asset", "columns": ["contract_type", "start_date", "end_date", "status"]},
        {"title": "Service requests", "route": "service-requests", "field": "asset", "columns": ["request_timestamp", "problem_description", "status"]},
        {"title": "Field work orders", "route": "field-work-orders", "field": "asset", "columns": ["work_type", "posting_date", "status"]},
    ]


class ServiceContractViewSet(Base):
    queryset = m.ServiceContract.objects.select_related("asset", "customer")
    title = "Service Contract"
    list_display = ["code", "asset", "customer", "contract_type", "start_date", "end_date", "status"]
    search_fields = ["code", "asset__asset_name", "asset__serial_number", "customer__customer_name"]
    list_filters = ["status", "contract_type"]


class ServiceRequestViewSet(Base):
    queryset = m.ServiceRequest.objects.select_related("asset", "customer", "covering_contract")
    title = "Service Request"
    list_display = ["code", "asset", "customer", "request_timestamp", "priority", "warranty_status", "status"]
    search_fields = ["code", "asset__asset_name", "asset__serial_number", "customer__customer_name", "problem_description"]
    list_filters = ["status", "customer"]
    record_actions = [
        ("make-dispatch", "Send an engineer", lambda r: r.status not in REQUEST_FINISHED),
        ("make-job", "Make field work order", lambda r: r.status not in REQUEST_FINISHED),
    ]
    related_lists = [
        {"title": "Visits", "route": "service-dispatches", "field": "service_request", "columns": ["assigned_technician", "scheduled_datetime", "status"]},
        {"title": "Field work orders", "route": "field-work-orders", "field": "service_request", "columns": ["work_type", "posting_date", "status"]},
    ]

    @action(detail=True, methods=["post"], url_path="make-dispatch")
    def make_dispatch(self, request, pk=None):
        return go("service-dispatches", self.act(flow.dispatch_from_request))

    @action(detail=True, methods=["post"], url_path="make-job")
    def make_job(self, request, pk=None):
        return go("field-work-orders", self.act(flow.job_from_request))


class ServiceDispatchViewSet(Base):
    queryset = m.ServiceDispatch.objects.select_related("service_request", "assigned_technician")
    title = "Service Dispatch"
    list_display = ["code", "service_request", "assigned_technician", "scheduled_datetime", "status"]
    search_fields = ["code", "service_request__code"]
    list_filters = ["status", "assigned_technician"]


class MaintenanceScheduleViewSet(Base):
    queryset = m.MaintenanceSchedule.objects.select_related("asset", "customer")
    title = "Maintenance Schedule"
    list_display = ["code", "asset", "customer", "trigger_value", "last_done_date", "next_due_date"]
    search_fields = ["code", "asset__asset_name", "asset__serial_number", "customer__customer_name"]
    list_filters = ["customer"]
    record_actions = [("make-job", "Make planned visit", lambda plan: True)]

    @action(detail=True, methods=["post"], url_path="make-job")
    def make_job(self, request, pk=None):
        return go("field-work-orders", self.act(flow.job_from_schedule))


class FieldWorkOrderViewSet(Base):
    queryset = m.FieldWorkOrder.objects.select_related("asset", "customer", "sales_invoice").prefetch_related("items")
    title = "Field Work Order"
    list_display = ["code", "work_type", "asset", "customer", "assigned_technician", "posting_date", "status"]
    search_fields = ["code", "asset__asset_name", "asset__serial_number", "customer__customer_name"]
    list_filters = ["status", "work_type", "assigned_technician"]
    record_actions = [("make-invoice", "Make service invoice", lambda job: job.status in DONE and not (job.sales_invoice_id and job.sales_invoice.status != "Cancelled"))]

    @action(detail=True, methods=["post"], url_path="make-invoice")
    def make_invoice(self, request, pk=None):
        return go("sales-invoices", self.act(flow.invoice_from_job))


ROUTES = {
    "assets": AssetViewSet,
    "service-contracts": ServiceContractViewSet,
    "service-requests": ServiceRequestViewSet,
    "service-dispatches": ServiceDispatchViewSet,
    "maintenance-schedules": MaintenanceScheduleViewSet,
    "field-work-orders": FieldWorkOrderViewSet,
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

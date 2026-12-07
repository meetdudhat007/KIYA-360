from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import SALES_MANAGER, SALES_USER, SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for
from stock.models import Warehouse

from . import flow, printing
from . import models as m

SALES = (SYSTEM_MANAGER, SALES_MANAGER, SALES_USER)
ACCOUNTS = (SYSTEM_MANAGER, SALES_MANAGER)


def made(document):
    return Response({"id": document.pk, "redirect": f"/{ROUTE_OF[type(document)]}/{document.pk}"})


class Base(RecordViewSet):
    ordering_fields = "__all__"
    write_roles = SALES


class EnquiryViewSet(Base):
    queryset = m.Enquiry.objects.select_related("customer")
    title = "Enquiry"
    list_display = ["code", "title", "customer", "status", "response_deadline"]
    search_fields = ["code", "title", "customer__customer_name"]
    list_filters = ["status"]


class QuotationViewSet(Base):
    queryset = m.Quotation.objects.select_related("customer", "company", "tax_template").prefetch_related("items")
    title = "Quotation"
    list_display = ["code", "customer", "subject", "status", "grand_total", "valid_till"]
    search_fields = ["code", "customer__customer_name", "subject"]
    list_filters = ["status", "customer"]
    printer = staticmethod(printing.print_quotation)
    record_actions = [("make-order", "Make sales order", lambda q: q.status == "Accepted")]

    @action(detail=True, methods=["post"], url_path="make-order")
    def make_order(self, request, pk=None):
        return made(self.act(flow.order_from_quotation))


class SalesOrderViewSet(Base):
    queryset = m.SalesOrder.objects.select_related("customer", "company", "tax_template").prefetch_related("items")
    title = "Sales Order"
    list_display = ["code", "customer", "status", "grand_total", "order_date", "customer_po_number"]
    search_fields = ["code", "customer__customer_name", "customer_po_number"]
    list_filters = ["status", "customer"]
    printer = staticmethod(printing.print_order)
    record_actions = [("make-delivery", "Make delivery note", lambda o: o.status in ("Confirmed / Booked", "In Fulfillment"))]

    @action(detail=True, methods=["post"], url_path="make-delivery")
    def make_delivery(self, request, pk=None):
        def make(order, user):
            warehouse = Warehouse.objects.filter(pk=request.data.get("warehouse")).first() or \
                Warehouse.objects.filter(company=order.company).order_by("pk").first()
            if warehouse is None:
                from django.core.exceptions import ValidationError

                raise ValidationError(f"{order.company} has no warehouse to dispatch from.")
            return flow.delivery_from_order(order, warehouse, user)
        return made(self.act(make))


class DeliveryNoteViewSet(Base):
    queryset = m.DeliveryNote.objects.select_related("customer", "sales_order", "source_warehouse").prefetch_related("items")
    title = "Delivery Note"
    list_display = ["code", "customer", "sales_order", "status", "delivery_note_date"]
    search_fields = ["code", "customer__customer_name", "tracking_number"]
    list_filters = ["status", "customer"]
    printer = staticmethod(printing.print_delivery_note)
    record_actions = [("make-invoice", "Make invoice", lambda n: n.status in ("Dispatched / In Transit", "Delivered")
                       and not n.invoices.exclude(status="Cancelled").exists())]

    @action(detail=True, methods=["post"], url_path="make-invoice")
    def make_invoice(self, request, pk=None):
        return made(self.act(flow.invoice_from_delivery))


class SalesInvoiceViewSet(Base):
    queryset = m.SalesInvoice.objects.select_related("customer", "company", "tax_template").prefetch_related("items")
    title = "Sales Invoice"
    write_roles = ACCOUNTS
    list_display = ["code", "customer", "posting_date", "status", "grand_total", "due_date"]
    search_fields = ["code", "customer__customer_name"]
    list_filters = ["status", "customer"]
    printer = staticmethod(printing.print_invoice)


class CreditNoteViewSet(Base):
    queryset = m.CreditNote.objects.select_related("customer", "sales_invoice").prefetch_related("items")
    title = "Credit Note"
    write_roles = ACCOUNTS
    list_display = ["code", "customer", "sales_invoice", "posting_date", "status", "grand_total"]
    search_fields = ["code", "customer__customer_name", "reason"]
    list_filters = ["status"]
    printer = staticmethod(printing.print_credit_note)


class PaymentEntryViewSet(Base):
    queryset = m.PaymentEntry.objects.select_related("customer", "bank_account").prefetch_related("allocations")
    title = "Payment Entry"
    write_roles = ACCOUNTS
    list_display = ["code", "payment_direction", "customer", "payment_date", "amount", "status", "unallocated_amount"]
    search_fields = ["code", "customer__customer_name", "reference_number"]
    list_filters = ["status", "payment_direction"]


class StockReservationViewSet(Base):
    queryset = m.StockReservation.objects.select_related("sales_order", "item", "warehouse")
    title = "Stock Reservation"
    list_display = ["code", "sales_order", "item", "warehouse", "reserved_qty"]
    search_fields = ["code", "sales_order__code", "item__item_code"]
    list_filters = ["sales_order", "item"]


ROUTES = {
    "enquiries": EnquiryViewSet,
    "quotations": QuotationViewSet,
    "sales-orders": SalesOrderViewSet,
    "delivery-notes": DeliveryNoteViewSet,
    "sales-invoices": SalesInvoiceViewSet,
    "credit-notes": CreditNoteViewSet,
    "payments": PaymentEntryViewSet,
    "stock-reservations": StockReservationViewSet,
}
ROUTE_OF = {viewset.queryset.model: route for route, viewset in ROUTES.items()}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

from accounts.models import SYSTEM_MANAGER
from core.api import RecordViewSet, serializer_for
from quality import models as q

from . import models as m


def viewset(model, title, list_display, search_fields, **extra):
    return type(
        f"{model.__name__}ViewSet",
        (RecordViewSet,),
        {"queryset": model.objects.all(), "title": title, "list_display": list_display, "search_fields": search_fields,
         "ordering_fields": "__all__", "write_roles": (SYSTEM_MANAGER,), **extra},
    )


STATUS = {"list_filters": ["status"]}

ROUTES = {
    "suppliers": viewset(m.Supplier, "Supplier", ["supplier_name", "supplier_group", "status", "contact_phone"],
                         ["supplier_name", "trade_name", "tax_registration_number"], **STATUS),
    "supplier-groups": viewset(m.SupplierGroup, "Supplier Group", ["supplier_group_name", "parent", "is_group"], ["supplier_group_name"]),
    "sourcing-projects": viewset(m.SourcingProject, "Sourcing Project", ["code", "title", "status"], ["code", "title"], **STATUS),
    "purchase-requisitions": viewset(m.PurchaseRequisition, "Purchase Requisition", ["code", "title", "required_by"], ["code", "title"]),
    "rfqs": viewset(m.RequestForQuotation, "Request for Quotation", ["code", "title", "status", "bid_closing_date"], ["code", "title"], **STATUS),
    "supplier-quotations": viewset(m.SupplierQuotation, "Supplier Quotation", ["code", "supplier", "status", "grand_total", "valid_till"],
                                   ["code", "supplier__supplier_name"], **STATUS),
    "purchase-orders": viewset(m.PurchaseOrder, "Purchase Order", ["code", "supplier", "status", "grand_total", "order_date"],
                               ["code", "supplier__supplier_name"], **STATUS),
    "goods-receipts": viewset(m.GoodsReceipt, "Goods Receipt", ["code", "supplier", "purchase_order", "status", "receipt_date"],
                              ["code", "supplier__supplier_name", "challan_number"], **STATUS),
    "putaway-tasks": viewset(m.PutawayTask, "Putaway Task", ["code", "goods_receipt", "item", "accepted_qty", "target_bin", "status"],
                             ["code", "item__item_code"], **STATUS),
    "supplier-invoices": viewset(m.SupplierInvoice, "Supplier Invoice", ["code", "supplier", "bill_no", "bill_date", "status", "grand_total"],
                                 ["code", "bill_no", "supplier__supplier_name"], **STATUS),
    "debit-notes": viewset(m.DebitNote, "Debit Note", ["code", "supplier", "supplier_invoice", "status", "grand_total"],
                           ["code", "supplier__supplier_name", "reason"], **STATUS),
    "supplier-scorecards": viewset(m.SupplierScorecard, "Supplier Scorecard", ["code", "supplier", "period_start", "period_end", "status", "acceptance_rate"],
                                   ["code", "supplier__supplier_name"], **STATUS),
    "quality-inspections": viewset(q.QualityInspection, "Quality Inspection", ["code", "inspection_type", "item", "goods_receipt", "status"],
                                   ["code", "item__item_code", "batch_no"], **STATUS),
    "inspection-templates": viewset(q.InspectionTemplate, "Inspection Template", ["template_name", "item"], ["template_name"]),
    "non-conformance-reports": viewset(q.NonConformanceReport, "Non Conformance Report", ["code", "title", "item", "quality_inspection"],
                                       ["code", "title"]),
}

for _viewset in ROUTES.values():
    serializer_for(_viewset.queryset.model)

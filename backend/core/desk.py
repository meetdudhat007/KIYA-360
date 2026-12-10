"""The Desk's workspaces: the module sidebar and each module's page.

Ported from the Frappe build's desk.py and dashboards.py (commit 142c5cc) so
the sidebar, shortcuts, link cards, number cards and charts are the same
(DEC-066). Which record types sit in a module comes from each old DocType's
module, carried in frappe_layout.json. Anyone signed in may open every list
(core.api.RolePermission); each list narrows its own rows.
"""

from collections import Counter, OrderedDict
from decimal import Decimal

from django.apps import apps
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .api import frappe_layouts

PREFIX = "KNIT 360 "

#: module -> (icon, sequence, shortcut doctypes, named cards), as in desk.py.
MODULES = {
    "Platform": ("organization", 10, ["Company", "Location"], {}),
    "CRM": ("crm", 20, ["Lead", "Opportunity", "Customer"], {}),
    "Sales": ("sell", 30, ["Enquiry", "Quotation", "Sales Order", "Delivery Note"], {}),
    "Finance": ("accounting", 40, ["Sales Invoice", "Payment Entry", "Journal Entry", "Account"], {
        "Ledger": ["Account", "GL Entry", "Journal Entry", "Cost Center", "Fiscal Year"],
        "Receivables": ["Sales Invoice", "Credit Note", "Payment Term", "Payment Terms Template"],
        "Payables": ["Supplier Invoice", "Debit Note", "Payment Entry", "Mode of Payment"],
    }),
    "Tax": ("income", 50, ["Tax Template"], {}),
    "Procurement": ("buying", 60, ["Purchase Requisition", "Request for Quotation", "Purchase Order", "Goods Receipt"], {}),
    "Supplier Management": ("users", 70, ["Supplier", "Supplier Scorecard"], {}),
    "Inventory": ("stock", 80, ["Item", "Product Build", "Stock Ledger Entry", "Item Price"], {
        "Stock": ["Item", "Item Price", "Stock Ledger Entry", "Stock Reservation"],
        "Movements": ["Product Build", "Goods Receipt", "Delivery Note"],
    }),
    "Warehouse": ("retail", 90, ["Warehouse", "Bin", "Putaway Task"], {}),
    "MRP": ("milestone", 100, ["Material Plan"], {}),
    "Manufacturing": ("tool", 110, ["BOM", "Work Order"], {}),
    "Quality": ("quality", 120, ["Quality Inspection", "Non Conformance Report"], {}),
    "Asset Management": ("assets", 130, ["Asset"], {}),
    "Maintenance": ("support", 140, ["Service Request", "Field Work Order", "Service Contract"], {}),
    "HR": ("users", 145, ["Employee", "Leave Application", "Leave Allocation", "Leave Type"], {
        "People": ["Employee", "Designation", "Department"],
        "Leave": ["Leave Type", "Leave Period", "Leave Allocation", "Leave Application", "Leave Ledger Entry"],
        "Calendar": ["Holiday List"],
    }),
    "Business Status": ("workflow", 150, ["Business Status Log"], {}),
}

HOME = {
    "label": "KNIT 360",
    "icon": "getting-started",
    "sequence": 1,
    "shortcuts": [("Lead", "Leads"), ("Sales Order", "Sales Orders"), ("Sales Invoice", "Sales Invoices")],
    "cards": {"Customer to Cash": ["Lead", "Opportunity", "Enquiry", "Quotation", "Sales Order", "Delivery Note", "Sales Invoice"]},
}

# Charts and number cards, as dashboards.py had them. The old "business
# status" field is the record's status here.
CHARTS = {
    "Leads by Status": {"doctype": "Lead", "kind": "group", "agg": "Count", "type": "donut", "color": "#1d4ed8"},
    "Opportunities by Status": {"doctype": "Opportunity", "kind": "group", "agg": "Count", "type": "bar", "color": "#0891b2"},
    "Opportunity Value by Status": {"doctype": "Opportunity", "kind": "group", "agg": "Sum", "field": "estimated_deal_value",
                                    "type": "bar", "color": "#7c3aed", "currency": "INR"},
    "Quotations by Status": {"doctype": "Quotation", "kind": "group", "agg": "Count", "type": "donut", "color": "#ea580c"},
    "Sales Orders by Status": {"doctype": "Sales Order", "kind": "group", "agg": "Count", "type": "bar", "color": "#16a34a"},
    "Invoiced Value by Month": {"doctype": "Sales Invoice", "kind": "time", "date": "posting_date", "field": "grand_total",
                                "type": "bar", "color": "#1d4ed8", "currency": "INR"},
    "Invoices by Status": {"doctype": "Sales Invoice", "kind": "group", "agg": "Count", "type": "pie", "color": "#b45309"},
    "Purchase Orders by Status": {"doctype": "Purchase Order", "kind": "group", "agg": "Count", "type": "bar", "color": "#0f766e"},
}
UNPAID = ["Posted / Unpaid", "Partly Paid", "Overdue"]
CARDS = {
    "Open Leads": {"doctype": "Lead", "exclude": ["Converted", "Not Qualified", "Lost"], "color": "#1d4ed8"},
    "Open Opportunities": {"doctype": "Opportunity", "exclude": ["Won", "Lost"], "color": "#0891b2"},
    "Pipeline Value": {"doctype": "Opportunity", "exclude": ["Won", "Lost"], "sum": "estimated_deal_value", "color": "#7c3aed"},
    "Quotations Awaiting Reply": {"doctype": "Quotation", "include": ["Issued / Sent"], "color": "#ea580c"},
    "Unpaid Invoices": {"doctype": "Sales Invoice", "include": UNPAID, "color": "#b91c1c"},
    "Amount Outstanding": {"doctype": "Sales Invoice", "include": UNPAID, "outstanding": True, "color": "#b91c1c"},
}
PLACEMENT = {
    "KNIT 360": {"cards": ["Open Leads", "Open Opportunities", "Quotations Awaiting Reply", "Amount Outstanding"],
                 "charts": ["Leads by Status", "Opportunities by Status", "Quotations by Status", "Invoiced Value by Month"]},
    "CRM": {"cards": ["Open Leads", "Open Opportunities", "Pipeline Value"],
            "charts": ["Leads by Status", "Opportunity Value by Status"]},
    "Sales": {"cards": ["Quotations Awaiting Reply"], "charts": ["Quotations by Status", "Sales Orders by Status"]},
    "Finance": {"cards": ["Unpaid Invoices", "Amount Outstanding"], "charts": ["Invoiced Value by Month", "Invoices by Status"]},
    "Procurement": {"cards": [], "charts": ["Purchase Orders by Status"]},
}


def _doctypes():
    """Old DocType name (without prefix) -> (model, route, module), for top-level record types."""
    from config.urls import route_of

    found = {}
    for label, layout in frappe_layouts().items():
        if layout.get("istable"):
            continue
        model = apps.get_model(label)
        route = route_of(model)
        if route:
            found[layout["doctype"].removeprefix(PREFIX)] = (model, route, layout.get("module", ""))
    return found


def _number(value):
    return float(value or 0) if isinstance(value, (Decimal, float, int)) else 0.0


def _card(name, model):
    spec = CARDS[name]
    rows = model.objects.all()
    if "include" in spec:
        rows = rows.filter(status__in=spec["include"])
    if "exclude" in spec:
        rows = rows.exclude(status__in=spec["exclude"])
    if spec.get("outstanding"):
        value = sum(_number(row.outstanding()) for row in rows)
    elif "sum" in spec:
        value = _number(rows.aggregate(total=Sum(spec["sum"]))["total"])
    else:
        value = rows.count()
    return {"name": name, "value": value, "color": spec["color"], "currency": "INR" if ("sum" in spec or spec.get("outstanding")) else None}


def _chart(name, model):
    spec = CHARTS[name]
    if spec["kind"] == "time":
        rows = (model.objects.exclude(status__in=["Draft", "Cancelled", "Pending Approval"])
                .annotate(month=TruncMonth(spec["date"])).values("month").annotate(total=Sum(spec["field"])).order_by("month"))
        labels = [row["month"].strftime("%b %Y") for row in rows if row["month"]]
        values = [_number(row["total"]) for row in rows if row["month"]]
    else:
        order = [choice for choice, _ in model._meta.get_field("status").choices]
        if spec["agg"] == "Sum":
            totals = {row["status"]: _number(row["total"]) for row in model.objects.values("status").annotate(total=Sum(spec["field"]))}
        else:
            totals = Counter({row["status"]: row["n"] for row in model.objects.values("status").annotate(n=Count("id"))})
        labels = [status for status in order if totals.get(status)]
        values = [totals[status] for status in labels]
    return {"name": name, "type": spec["type"], "color": spec["color"], "currency": spec.get("currency"),
            "labels": labels, "values": values}


class Desk(APIView):
    """GET /api/desk -- every workspace (sidebar); ?workspace=<label> adds that page's content."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        doctypes = _doctypes()

        def link(name, label=None):
            entry = doctypes.get(name)
            return {"label": label or name, "doctype": PREFIX + name, "route": entry[1]} if entry else None

        pages = [{"label": HOME["label"], "icon": HOME["icon"], "sequence": HOME["sequence"],
                  "shortcuts": [s for s in (link(name, label) for name, label in HOME["shortcuts"]) if s],
                  "cards": [{"label": label, "links": [l for l in map(link, names) if l]} for label, names in HOME["cards"].items()]}]
        for module, (icon, sequence, shortcut_names, named) in MODULES.items():
            in_module = sorted(name for name, entry in doctypes.items() if entry[2] == module)
            if not in_module:
                continue
            cards, placed = OrderedDict(), set()
            for label, wanted in named.items():
                rows = [name for name in wanted if name in doctypes]
                if rows:
                    cards[label] = rows
                    placed.update(rows)
            rest = [name for name in in_module if name not in placed]
            if rest:
                cards.setdefault(module, []).extend(rest)
            pages.append({"label": module, "icon": icon, "sequence": sequence,
                          "shortcuts": [s for s in map(link, shortcut_names) if s],
                          "cards": [{"label": label, "links": [link(name) for name in names]} for label, names in cards.items()]})

        wanted = request.query_params.get("workspace")
        for page in pages:
            if page["label"] != wanted:
                continue
            spec = PLACEMENT.get(wanted, {})
            page["number_cards"] = [_card(name, doctypes[CARDS[name]["doctype"]][0])
                                    for name in spec.get("cards", []) if CARDS[name]["doctype"] in doctypes]
            page["charts"] = [_chart(name, doctypes[CHARTS[name]["doctype"]][0])
                              for name in spec.get("charts", []) if CHARTS[name]["doctype"] in doctypes]
        return Response({"workspaces": pages})

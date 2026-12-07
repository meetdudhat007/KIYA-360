"""A unit's whole life on one page -- FR-AST-006.

Read from the documents every time, never kept as a copy, so it cannot drift:
delivery, status changes, contracts, requests, visits, jobs with the parts
used, and service invoices. Reliability measures (MTBF, MTTR) and cost of
ownership are PROPOSED and not built.
"""

from datetime import datetime, time
from decimal import Decimal

from django.utils import timezone

from core.models import StatusLog
from stock.models import num

from .models import DONE, PART, WARRANTY, Asset, ServiceDispatch


def _when(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return timezone.localtime(value).replace(tzinfo=None) if timezone.is_aware(value) else value
    return datetime.combine(value, time.min)


def history(asset):
    """(event lines newest first, totals lines)."""
    events = []

    def add(when, what, detail, code="", status=""):
        events.append((_when(when), f"{what}" + (f" {code}" if code else "") + (f" [{status}]" if status else "")
                       + (f": {detail}" if detail else "")))

    if asset.delivery_note_id:
        note = asset.delivery_note
        add(note.delivery_note_date, "Delivered on", "", note.code, note.status)
    for log in StatusLog.objects.filter(record_type=Asset._meta.label_lower, record_id=asset.pk).select_related("user"):
        add(log.at, f"Became {log.to_status}", f"by {log.user}" if log.user else "")
    for contract in asset.contracts.all():
        add(contract.start_date or contract.created_at, contract.contract_type,
            f"{contract.start_date or '?'} to {contract.end_date or '?'}", contract.code, contract.status)
    requests = list(asset.requests.all())
    for request in requests:
        add(request.request_timestamp, "Service request", f"{request.problem_description[:120]} ({request.warranty_status})",
            request.code, request.status)
    for visit in ServiceDispatch.objects.filter(service_request__in=requests).select_related("assigned_technician"):
        add(visit.scheduled_datetime or visit.created_at, "Visit", f"engineer {visit.assigned_technician or 'not assigned'}",
            visit.code, visit.status)
    hours = parts_cost = warranty_cost = billed = Decimal("0")
    kinds = {"Breakdown Repair": 0, "Preventive Maintenance": 0, "Installation": 0}
    for job in asset.jobs.select_related("sales_invoice").prefetch_related("items__item"):
        parts = [row for row in job.items.all() if row.line_type == PART]
        used = ", ".join(f"{num(row.qty)} x {row.item.item_code}" for row in parts)
        add(job.posting_date or job.created_at, job.work_type, "; ".join(x for x in (job.findings[:120], f"parts: {used}" if used else "") if x),
            job.code, job.status)
        if job.status not in DONE:
            continue
        kinds[job.work_type] += 1
        hours += job.actual_labor_hours or 0
        for row in parts:
            parts_cost += row.stock_value or 0
            if row.coverage == WARRANTY:
                warranty_cost += row.stock_value or 0
        bill = job.sales_invoice
        if bill is not None:
            add(bill.posting_date, "Service invoice", f"{bill.grand_total:,.2f}", bill.code, bill.status)
            if bill.status not in ("Draft", "Cancelled"):
                billed += bill.grand_total
    events.sort(key=lambda event: event[0] or datetime.min, reverse=True)
    lines = [f"{when:%d-%m-%Y} {text}" if when else text for when, text in events]
    totals = [
        f"Service requests: {len(requests)}",
        f"Breakdown repairs: {kinds['Breakdown Repair']}, preventive visits: {kinds['Preventive Maintenance']}, installations: {kinds['Installation']}",
        f"Labour hours: {num(hours)}",
        f"Parts cost: {parts_cost:,.2f} (under warranty {warranty_cost:,.2f})",
        f"Billed: {billed:,.2f}",
    ]
    return lines, totals

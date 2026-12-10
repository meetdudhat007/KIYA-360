"""The next service document from the last, each made as a draft.

A request makes a dispatch or a repair job; a schedule makes a planned
visit; a completed job makes its service invoice. The source's own status is
not moved here.

The service invoice is an ordinary sales invoice (DR-A2S-009). Only lines
billable to the customer go on it, at the default selling price list's rate;
labour and travel are credited to service income, spare parts to the
ordinary income account (DEC-041). It is left a draft for the office to
check, choose tax for, and post.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from finance import gl
from sales.models import SalesInvoice
from stock.models import PriceList
from stock.pricing import price_for

from .models import BILLABLE, DONE, PART, PREVENTIVE, REQUEST_FINISHED, FieldWorkOrder, ServiceDispatch


def _open(request):
    if request.status in REQUEST_FINISHED:
        raise ValidationError(f"{request.code} is {request.status}.")


def dispatch_from_request(request, user):
    _open(request)
    return ServiceDispatch.objects.create(service_request=request, company=request.company, created_by=user, updated_by=user)


def job_from_request(request, user):
    _open(request)
    job = FieldWorkOrder.objects.create(work_type="Breakdown Repair", service_request=request, asset=request.asset,
                                        company=request.company, posting_date=timezone.localdate(), created_by=user, updated_by=user)
    job.after_save()
    return job


def job_from_schedule(plan, user):
    job = FieldWorkOrder.objects.create(work_type=PREVENTIVE, maintenance_schedule=plan, asset=plan.asset, company=plan.company,
                                        posting_date=timezone.localdate(), sop=plan.tasks, created_by=user, updated_by=user)
    job.after_save()
    return job


@transaction.atomic
def invoice_from_job(job, user):
    if job.status not in DONE:
        raise ValidationError("Bill a job once the work is complete.")
    if job.sales_invoice_id and job.sales_invoice.status != "Cancelled":
        raise ValidationError(f"Already billed on {job.sales_invoice.code}.")
    if not job.customer_id:
        raise ValidationError("The unit has no customer to bill.")
    rows = [row for row in job.items.select_related("item") if row.coverage == BILLABLE]
    if not rows:
        raise ValidationError("Nothing on it is billable: every line is covered by warranty or contract.")
    price_list = PriceList.objects.filter(applies_to="Selling", is_default=True, disabled=False).first()
    if price_list is None:
        raise ValidationError("Mark a selling price list as the default first, so the billable lines have rates.")
    prices = {row.pk: price_for(row.item, price_list) for row in rows}
    unpriced = sorted({row.item.item_code for row in rows if prices[row.pk] is None})
    if unpriced:
        raise ValidationError(f"Give {', '.join(unpriced)} a selling price in {price_list} first, so every billable line has a rate.")
    service_income = gl.books(job.company).service_income
    invoice = SalesInvoice.objects.create(customer=job.customer, company=job.company, posting_date=timezone.localdate(),
                                          price_list=price_list, created_by=user, updated_by=user)
    for index, row in enumerate(rows):
        invoice.items.create(idx=index, item=row.item, description=row.description, qty=row.qty, rate=prices[row.pk].rate,
                             price_list_rate=prices[row.pk].rate, income_account=None if row.line_type == PART else service_income)
    invoice.after_save()
    FieldWorkOrder.objects.filter(pk=job.pk).update(sales_invoice=invoice)
    return invoice

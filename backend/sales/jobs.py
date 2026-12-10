"""Every-minute jobs for sales (core.scheduler)."""

from django.utils import timezone

from core.lifecycle import transition

from .models import SalesInvoice


def mark_overdue():
    """An invoice past its due date with money still owed is Overdue."""
    moved = 0
    for invoice in SalesInvoice.objects.filter(status__in=("Posted / Unpaid", "Partly Paid"), due_date__lt=timezone.localdate()):
        if invoice.outstanding() > 0:
            transition(invoice, "Overdue", None)
            moved += 1
    return moved

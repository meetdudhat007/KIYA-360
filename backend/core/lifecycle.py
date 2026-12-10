"""A record's business status and the moves allowed between statuses.

Ported from the Frappe build's business_status engine (C. Lifecycle in
docs/rebuild/02-proven-behaviour.md): the status cannot be typed into a form;
it changes only by a legal move, and every move is logged with who made it.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models, transaction


class Lifecycle:
    def __init__(self, initial, transitions):
        self.initial = initial
        self.transitions = transitions

    @property
    def states(self):
        return list(self.transitions)

    def choices(self):
        return [(state, state) for state in self.states]

    def allowed_next(self, current):
        return list(self.transitions.get(current, ()))


class StatusRecord(models.Model):
    """A model with `lifecycle` and a `status` field it governs."""

    lifecycle: Lifecycle = None

    class Meta:
        abstract = True

    def allowed_next(self):
        return self.lifecycle.allowed_next(self.status)

    def on_status_change(self, old, new):
        """Hook for what a move does besides changing the status."""


def transition(record, target, user, reason=""):
    from .models import StatusLog

    if target not in record.lifecycle.states:
        raise ValidationError({"status": f"'{target}' is not a status of this record."})
    old = record.status
    # A person may make only the moves the record offers; the system (user
    # None) may make any move the lifecycle allows, such as Paid.
    allowed = record.allowed_next() if user is not None else record.lifecycle.allowed_next(old)
    if target not in allowed:
        raise ValidationError({"status": f"A record at '{old}' cannot move to '{target}'."})
    if user is not None and hasattr(record, "user_can_write") and not record.user_can_write(user):
        raise PermissionDenied("You may read this record but not change it.")
    with transaction.atomic():
        record.status = target
        record.on_status_change(old, target)
        record.updated_by = user
        record.save()
        StatusLog.objects.create(
            record_type=record._meta.label_lower, record_id=record.pk, from_status=old, to_status=target, user=user,
            reason=reason or "",
        )
    return record

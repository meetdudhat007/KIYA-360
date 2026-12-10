"""The bell reminds a task's creator once, when it falls due, and never for
a done one (Y. Lead tasks; DEC-055). Run every minute by core.scheduler."""

from django.db.models import Q
from django.utils import timezone

from core.models import Notification

from .models import Task


def send_reminders(now=None):
    now = timezone.localtime(now)
    due = Task.objects.filter(done=False, reminder_sent=False).filter(
        Q(due_date__lt=now.date()) | Q(due_date=now.date(), due_time__lte=now.time())
    ).select_related("lead", "created_by")
    sent = 0
    for task in due:
        if task.created_by_id:
            Notification.objects.create(
                user=task.created_by,
                text=f"{task.task_type} at {task.due_time:%H:%M}: {task.lead.organization_name} ({task.lead.code}) - {task.description[:80]}",
                link=f"/leads/{task.lead_id}",
            )
            sent += 1
        task.reminder_sent = True
        task.save(update_fields=["reminder_sent"])
    return sent

"""Who may open a lead, and how -- DEC-048, FR-PADM-1.3.6 / FR-PADM-1.2.3.

Leads are private. Access to one comes from, as in the CRMs the owner
pointed to (Salesforce, Zoho):

- whoever created it, and the employee it is assigned to: read and change;
- everyone above that employee through Reports To: read;
- the people listed under Others With Access: at the level given there.

A System Manager sees every lead. An employee reaches leads through their
login, so one with no login, marked inactive, or past their leaving date
reaches none. Access is worked out when it is asked for, so reassigning a
lead or changing a manager moves it at once.
"""

from django.db.models import Q
from django.utils import timezone

from accounts.models import SYSTEM_MANAGER
from masters.models import Employee

READ, WRITE = "read", "write"


def employee_of(user):
    if not user or not user.is_authenticated:
        return None
    employee = Employee.objects.filter(user=user, is_active=True).first()
    if employee and employee.date_of_leaving and employee.date_of_leaving <= timezone.localdate():
        return None
    return employee


def managers(employee_id):
    """The ids above an employee through Reports To, nearest first."""
    chain, seen = [], {employee_id}
    current = Employee.objects.filter(pk=employee_id).values_list("reports_to_id", flat=True).first()
    while current and current not in seen:
        chain.append(current)
        seen.add(current)
        current = Employee.objects.filter(pk=current).values_list("reports_to_id", flat=True).first()
    return chain


def below(employee_id):
    """The ids of everyone under an employee through Reports To."""
    found, frontier = set(), {employee_id}
    while frontier:
        frontier = set(Employee.objects.filter(reports_to_id__in=frontier).values_list("pk", flat=True)) - found - {employee_id}
        found |= frontier
    return found


def sees_everything(user):
    return user.is_superuser or user.has_role(SYSTEM_MANAGER)


def level(lead, user):
    """WRITE, READ or None for this person and this lead."""
    if sees_everything(user) or lead.pk is None or lead.created_by_id == user.pk:
        return WRITE
    me = employee_of(user)
    if me is None:
        return None
    if lead.assigned_to_id == me.pk:
        return WRITE
    shared = lead.access.filter(employee=me).values_list("access", flat=True).first()
    if shared == "Read & Write":
        return WRITE
    if shared == "Read Only" or (lead.assigned_to_id and me.pk in managers(lead.assigned_to_id)):
        return READ
    return None


def visible(leads, user):
    if sees_everything(user):
        return leads
    rule = Q(created_by=user)
    me = employee_of(user)
    if me is not None:
        rule |= Q(assigned_to=me) | Q(assigned_to__in=below(me.pk)) | Q(access__employee=me)
    return leads.filter(rule).distinct()

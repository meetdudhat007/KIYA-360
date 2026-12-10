"""A Qualified lead becomes a customer and an opportunity -- DR-C2C-001.

The customer is the one named, or the one already on file under the lead's
organization name, or a new one; the lead's people become that customer's
contacts, the first one primary unless the customer already has a primary;
an opportunity is opened; and the lead moves to Converted through its
lifecycle, so the move is logged like any other.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from core.lifecycle import transition

from . import access, contacts
from .models import Contact, Customer, Opportunity


@transaction.atomic
def convert(lead, user, customer=None):
    if access.level(lead, user) != access.WRITE:
        raise PermissionDenied("You may read this lead but not convert it.")
    if lead.converted_opportunity_id:
        raise ValidationError(f"{lead.code} is already converted (opportunity {lead.converted_opportunity.code}).")
    if lead.status != "Qualified":
        raise ValidationError(f"{lead.code} must be Qualified before it is converted; it is {lead.status}.")

    first = lead.persons.first()
    if customer is None:
        customer = Customer.objects.filter(customer_name=lead.organization_name).first()
    if customer is None:
        customer = Customer.objects.create(
            customer_name=lead.organization_name,
            company=lead.company,
            territory=lead.territory,
            email=first.email if first else "",
            phone=first.phone if first else "",
            address=lead.address,
            created_by=user,
            updated_by=user,
        )

    contacts.sync(lead)
    has_primary = customer.contacts.filter(is_primary=True).exists()
    for person in lead.persons.select_related("contact"):
        existing = customer.contacts.filter(contact_name=person.person_name).first()
        if existing:
            if person.contact_id != existing.pk:
                Contact.objects.filter(pk=person.contact_id).delete()
                person.contact = existing
                person.save(update_fields=["contact"])
            continue
        Contact.objects.filter(pk=person.contact_id).update(
            customer=customer, organization_name=customer.customer_name, is_primary=not has_primary
        )
        has_primary = True

    opportunity = Opportunity.objects.create(
        title=customer.customer_name,
        customer=customer,
        company=lead.company,
        source_lead=lead,
        currency=customer.default_currency,
        created_by=user,
        updated_by=user,
    )
    lead.converted_customer = customer
    lead.converted_opportunity = opportunity
    transition(lead, "Converted", user)
    return opportunity

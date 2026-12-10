"""Every person on a lead is a Contact from the lead's first save -- DEC-049.

A person's contact follows their details on the lead. A person taken off the
lead takes their contact with them, unless conversion has already handed it
to a customer, where it now belongs.
"""

from .models import Contact


def sync(lead):
    kept = []
    for person in lead.persons.all():
        details = {
            "contact_name": person.person_name,
            "organization_name": lead.organization_name,
            "email": person.email,
            "phone": person.phone,
            "designation": person.designation,
            "department": person.department,
        }
        contact = person.contact
        if contact is None:
            contact = Contact.objects.create(lead=lead, created_by=lead.updated_by, **details)
            person.contact = contact
            person.save(update_fields=["contact"])
        elif contact.customer_id is None:
            for key, value in details.items():
                setattr(contact, key, value)
            contact.save()
        kept.append(contact.pk)
    Contact.objects.filter(lead=lead, customer__isnull=True).exclude(pk__in=kept).delete()

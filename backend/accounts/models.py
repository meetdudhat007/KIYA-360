"""People who sign in, and the roles that decide what they may do."""

from django.contrib.auth.models import AbstractUser
from django.db import models

# The roles the Frappe build gave permissions to (docs/rebuild/01-frappe-inventory.md).
# They are Django groups, created by migration 0002, so a role is granted by
# adding a person to its group.
SYSTEM_MANAGER = "System Manager"
SALES_MANAGER = "Sales Manager"
SALES_USER = "Sales User"
ROLES = (SYSTEM_MANAGER, SALES_MANAGER, SALES_USER)


class User(AbstractUser):
    """Signs in with an email address. The mobile number is printed under the
    signature of the documents this person issues, as on the client's
    quotation (DEC-062)."""

    email = models.EmailField("email address", unique=True)
    mobile_no = models.CharField("mobile number", max_length=20, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    @property
    def full_name(self):
        return self.get_full_name() or self.email

    def roles(self):
        return sorted(self.groups.values_list("name", flat=True))

    def has_role(self, *roles):
        return self.is_superuser or self.groups.filter(name__in=roles).exists()

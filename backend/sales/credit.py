"""Credit control -- Q. Credit Control, FR-FIN-003.

What a customer owes is read from the ledger, advances included, so a
payment gives the headroom back at once. A customer on hold is refused
whatever they owe; a blank limit is no limit, not a limit of nothing.
"""

from django.core.exceptions import ValidationError

from finance import gl


def check(customer, amount, what):
    if customer.credit_hold:
        raise ValidationError(f"{customer} is on credit hold, so no {what} can go through until the hold is lifted.")
    if customer.credit_limit is None:
        return
    owed = gl.party_balance("Customer", customer.pk, "Receivable")
    if owed + amount > customer.credit_limit:
        raise ValidationError(
            f"This {what} of {amount} would take {customer} to {owed + amount}, over their credit limit of {customer.credit_limit} "
            f"(they owe {owed} now)."
        )

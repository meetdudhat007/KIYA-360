"""Warranty and contract cover -- FR-MFS-006.

On a given day, what did a unit's agreements cover? Judged from each
contract's own dates, not its status label, which can lag the calendar. A
Draft has not been agreed and a Voided / Terminated one was withdrawn, so
neither covers anything; an Expired contract still covered the days inside
its dates. Where two cover the same thing, a warranty wins over a paid
contract. Which repairs a warranty excludes is the business's policy (OQ-011)
and is not built; the service invoice is a draft so a line can be corrected.
"""

from django.utils import timezone

from core.lifecycle import transition

from .models import (ACTIVE, BILLABLE, CONTRACT_COVERED, EXPIRED, EXPIRING, LABOUR, PART, TRAVEL, WARRANTY,
                     WARRANTY_TYPES, ServiceContract)

IN_FORCE = (ACTIVE, EXPIRING, EXPIRED)
#: Which tick box on the contract decides each kind of line.
BOX = {PART: "parts_covered", LABOUR: "labor_covered", TRAVEL: "travel_covered"}


def contracts_on(asset, day):
    """The agreements that covered `asset` on `day`, latest-ending first."""
    return list(ServiceContract.objects.filter(asset=asset, status__in=IN_FORCE, start_date__lte=day, end_date__gte=day)
                .order_by("-end_date", "-pk"))


def cover_for(line_type, contracts):
    box = BOX.get(line_type)
    if box and any(c.contract_type in WARRANTY_TYPES and getattr(c, box) for c in contracts):
        return WARRANTY
    if box and any(c.contract_type not in WARRANTY_TYPES and getattr(c, box) for c in contracts):
        return CONTRACT_COVERED
    return BILLABLE


def summary(asset, day):
    """A one-line description of the cover on `day`, and the contract giving it."""
    contracts = contracts_on(asset, day)
    if not contracts:
        return "Not covered", None
    first = contracts[0]
    covers = [label for label, box in (("parts", "parts_covered"), ("labour", "labor_covered"), ("travel", "travel_covered"))
              if getattr(first, box)]
    return f"{first.contract_type} to {first.end_date:%d-%m-%Y}: {', '.join(covers) or 'nothing ticked'}"[:140], first


def expire_contracts():
    """Contracts past their end date become Expired. Run by the scheduler;
    safe to repeat. Cover does not depend on it, but a list showing a lapsed
    warranty as in force misleads whoever reads it."""
    done = []
    for contract in ServiceContract.objects.filter(status__in=(ACTIVE, EXPIRING), end_date__lt=timezone.localdate()):
        transition(contract, EXPIRED, None)
        done.append(contract.code)
    return done

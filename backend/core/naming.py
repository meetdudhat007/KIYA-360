"""Document numbers such as EMP-0001 or QTN-2026-0001.

A pattern is dot-separated parts: literal text, YYYY / YY / MM for the
date, and a run of # for the counter and its width, the same notation the
Frappe build used ("QTN-.YYYY.-.####"). The counter belongs to the rendered
prefix, so each document type numbers on its own and a new year starts again
from 1 (K. Numbering in docs/rebuild/02-proven-behaviour.md).
"""

from django.db import IntegrityError, transaction
from django.utils import timezone


def render(pattern, when):
    prefix, width = [], 0
    for part in pattern.split("."):
        if part and set(part) == {"#"}:
            width = len(part)
        elif part == "YYYY":
            prefix.append(f"{when:%Y}")
        elif part == "YY":
            prefix.append(f"{when:%y}")
        elif part == "MM":
            prefix.append(f"{when:%m}")
        else:
            prefix.append(part)
    if not width:
        raise ValueError(f"naming pattern {pattern!r} has no # counter")
    return "".join(prefix), width


def next_name(pattern, when=None):
    from .models import NamingSeries

    prefix, width = render(pattern, when or timezone.localdate())
    for _ in range(3):
        try:
            with transaction.atomic():
                series, _ = NamingSeries.objects.select_for_update().get_or_create(prefix=prefix)
                series.current += 1
                series.save(update_fields=["current"])
                return f"{prefix}{series.current:0{width}d}"
        except IntegrityError:
            # Two first numbers for a new prefix at once: the loser retries
            # and finds the row the winner made.
            continue
    raise RuntimeError(f"could not number from {pattern!r}")

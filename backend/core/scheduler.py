"""Jobs that run on their own every minute, such as task reminders.

`manage.py run_scheduler` runs them in a loop; on a server it is its own
process beside the web server (infrastructure/production). Each job must be
safe to run again, because a minute can be missed or repeated.
"""

from importlib import import_module

#: "module.function" names, each called with no arguments every minute.
EVERY_MINUTE = [
    "crm.reminders.send_reminders",
    "sales.jobs.mark_overdue",
    "service.entitlement.expire_contracts",
]


def run_once():
    done = {}
    for path in EVERY_MINUTE:
        module, function = path.rsplit(".", 1)
        done[path] = getattr(import_module(module), function)()
    return done

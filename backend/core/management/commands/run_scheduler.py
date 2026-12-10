import signal
import time

from django.core.management.base import BaseCommand
from django.db import connection

from core.scheduler import run_once


def scheduler_lock_name():
    db_name = str(connection.settings_dict.get("NAME") or "default")
    return f"knit360_scheduler:{db_name}"[:64]


def acquire_scheduler_lock():
    """Ensure only one scheduler process runs at a time per database."""
    if connection.vendor != "mysql":
        return True
    with connection.cursor() as cursor:
        cursor.execute("SELECT GET_LOCK(%s, 0)", [scheduler_lock_name()])
        row = cursor.fetchone()
    return bool(row and row[0] == 1)


def ensure_scheduler_lock():
    """Verify this session still holds the lock, re-acquiring if the connection reset."""
    if connection.vendor != "mysql":
        return True
    with connection.cursor() as cursor:
        cursor.execute("SELECT IS_USED_LOCK(%s) = CONNECTION_ID()", [scheduler_lock_name()])
        row = cursor.fetchone()
    if row and row[0] == 1:
        return True
    return acquire_scheduler_lock()


def release_scheduler_lock():
    if connection.vendor != "mysql":
        return
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT RELEASE_LOCK(%s)", [scheduler_lock_name()])
    except Exception:
        pass


class Command(BaseCommand):
    help = "Run the every-minute jobs (task reminders and the like) until stopped."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run the jobs once and stop.")
        parser.add_argument("--no-lock", action="store_true", help="Skip the single-instance DB lock.")

    def handle(self, *args, once=False, no_lock=False, **options):
        if not no_lock and not acquire_scheduler_lock():
            self.stderr.write("Another scheduler instance already holds the lock; exiting.")
            return

        stopping = False

        def _stop(signum, frame):
            nonlocal stopping
            stopping = True

        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)

        try:
            while not stopping:
                if not no_lock and not ensure_scheduler_lock():
                    self.stderr.write("Lost scheduler lock to another instance; exiting.")
                    return
                started = time.monotonic()
                try:
                    self.stdout.write(f"{time.strftime('%H:%M:%S')} {run_once()}")
                except Exception as error:  # one bad minute must not stop the loop
                    self.stderr.write(f"{time.strftime('%H:%M:%S')} failed: {error!r}")
                if once or stopping:
                    return
                remaining = max(1, 60 - (time.monotonic() - started))
                deadline = time.monotonic() + remaining
                while not stopping and time.monotonic() < deadline:
                    time.sleep(min(1.0, max(0.1, deadline - time.monotonic())))
        finally:
            if not no_lock:
                release_scheduler_lock()

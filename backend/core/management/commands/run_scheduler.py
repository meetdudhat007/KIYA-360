import time

from django.core.management.base import BaseCommand

from core.scheduler import run_once


class Command(BaseCommand):
    help = "Run the every-minute jobs (task reminders and the like) until stopped."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Run the jobs once and stop.")

    def handle(self, *args, once=False, **options):
        while True:
            started = time.monotonic()
            try:
                self.stdout.write(f"{time.strftime('%H:%M:%S')} {run_once()}")
            except Exception as error:  # one bad minute must not stop the loop
                self.stderr.write(f"{time.strftime('%H:%M:%S')} failed: {error!r}")
            if once:
                return
            time.sleep(max(1, 60 - (time.monotonic() - started)))

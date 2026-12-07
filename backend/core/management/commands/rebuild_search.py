from django.core.management.base import BaseCommand

from core import search


class Command(BaseCommand):
    help = "Index every document again; run after an import or a restore."

    def handle(self, *args, **options):
        self.stdout.write(f"Indexed {search.rebuild()} documents.")

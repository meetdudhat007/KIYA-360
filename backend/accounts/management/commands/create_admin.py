"""Make the first System Manager login on a new server. The password is
typed at the prompt, never passed on the command line."""

from getpass import getpass

from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from accounts.models import SYSTEM_MANAGER, User


class Command(BaseCommand):
    help = "Create a System Manager login: manage.py create_admin you@example.com"

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, email, **options):
        if User.objects.filter(email__iexact=email).exists():
            raise CommandError(f"{email} already has a login.")
        password = getpass("Password: ")
        if password != getpass("Password again: "):
            raise CommandError("The two passwords differ.")
        user = User(username=email, email=email, is_staff=True, is_superuser=True)
        try:
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages))
        user.set_password(password)
        user.save()
        user.groups.add(Group.objects.get(name=SYSTEM_MANAGER))
        self.stdout.write(f"{email} can now sign in as a System Manager.")

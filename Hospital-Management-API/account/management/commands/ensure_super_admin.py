"""Create or refresh a Super Admin account for staff OTP login and Django Admin."""

from django.core.management.base import BaseCommand, CommandError

from account.services.super_admin_service import SuperAdminAccountError, ensure_super_admin


class Command(BaseCommand):
    help = (
        "Create or update a Super Admin user for the shared staff OTP login. "
        "The account can open Django Admin and is not a doctor, lab, or helpdesk user."
    )

    def add_arguments(self, parser):
        parser.add_argument("--phone", required=True, help="Mobile number used as username.")
        parser.add_argument("--first-name", required=True)
        parser.add_argument("--last-name", required=True)
        parser.add_argument("--email", default="", help="Optional email address.")

    def handle(self, *args, **options):
        try:
            user, created = ensure_super_admin(
                phone=options["phone"],
                first_name=options["first_name"],
                last_name=options["last_name"],
                email=options["email"] or None,
            )
        except SuperAdminAccountError as exc:
            raise CommandError(str(exc)) from exc

        action = "Created" if created else "Updated"
        self.stdout.write(
            self.style.SUCCESS(
                f"{action} Super Admin {user.username} "
                f"(staff={user.is_staff}, superuser={user.is_superuser})."
            )
        )

import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Создает или обновляет SocialApp для Google из переменных окружения."

    def handle(self, *args, **options):
        if not getattr(settings, "ENABLE_ALLAUTH", False):
            raise CommandError("ENABLE_ALLAUTH не включен в settings.py")

        try:
            from allauth.socialaccount.models import SocialApp
        except Exception as exc:
            raise CommandError(f"Не удалось импортировать allauth: {exc}")

        client_id = os.environ.get("GOOGLE_CLIENT_ID")
        client_secret = os.environ.get("GOOGLE_CLIENT_SECRET")
        callback_url = os.environ.get("GOOGLE_REDIRECT_URI")

        if not client_id or not client_secret:
            raise CommandError("Нужны GOOGLE_CLIENT_ID и GOOGLE_CLIENT_SECRET в окружении")

        site_id = getattr(settings, "SITE_ID", None)
        if not site_id:
            raise CommandError("SITE_ID не задан в settings.py")

        app, _ = SocialApp.objects.update_or_create(
            provider="google",
            defaults={
                "name": "Google",
                "client_id": client_id,
                "secret": client_secret,
                "key": "",
            },
        )
        app.sites.set([site_id])

        if callback_url:
            self.stdout.write(self.style.WARNING(f"Redirect URI: {callback_url}"))

        self.stdout.write(self.style.SUCCESS("SocialApp для Google настроен."))

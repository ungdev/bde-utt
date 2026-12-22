from django.apps import AppConfig


class MembresConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "members"

    def ready(self):
        from . import signals

        signals.connect_signals(self)

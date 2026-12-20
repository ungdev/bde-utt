import re
import unicodedata

from django.db.models.signals import post_migrate

from members.initial_bios import BOARD_BIOS
from members.models import UserProfile


def _normalize_name(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", ascii_name.casefold())


def seed_missing_board_bios(sender, **kwargs):
    bios_by_name = {
        (_normalize_name(first_name), _normalize_name(last_name)): bio
        for (first_name, last_name), bio in BOARD_BIOS.items()
    }

    profiles = UserProfile.objects.filter(description="").select_related("user")
    for profile in profiles:
        name = (
            _normalize_name(profile.user.first_name),
            _normalize_name(profile.user.last_name),
        )
        bio = bios_by_name.get(name)
        if bio:
            UserProfile.objects.filter(pk=profile.pk, description="").update(
                description=bio
            )


def connect_signals(app_config):
    post_migrate.connect(
        seed_missing_board_bios,
        sender=app_config,
        dispatch_uid="members.seed_missing_board_bios",
    )

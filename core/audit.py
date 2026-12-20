from contextvars import ContextVar

from django.apps import apps
from django.db.models.signals import post_save, pre_delete, pre_save

from core.models import TextEditLog


AUDITED_TEXT_FIELDS = {
    "auth.user": ("username", "first_name", "last_name", "email"),
    "core.page": (
        "title",
        "description",
        "seo_title",
        "seo_description",
        "seo_canonical_url",
        "seo_og_title",
        "seo_og_description",
        "seo_og_type",
        "seo_og_image",
    ),
    "core.setting": ("key", "value"),
    "core.textarea": ("content",),
    "members.team": ("name", "description"),
    "members.userprofile": ("description",),
    "members.userteam": ("role",),
    "showcase.bdeemail": ("name", "email"),
    "showcase.bdephone": ("name", "phone_number"),
    "showcase.partner": ("name", "description", "url"),
    "showcase.usefulcontact": ("name", "email"),
}

_audit_actor = ContextVar("editor_audit_actor", default=None)
_AUDIT_STATE_ATTRIBUTE = "_text_edit_audit_state"


def set_audit_actor(actor):
    if not (
        actor
        and actor.is_authenticated
        and actor.is_active
        and actor.is_staff
    ):
        actor = None
    return _audit_actor.set(actor)


def reset_audit_actor(token):
    _audit_actor.reset(token)


def _current_actor():
    return _audit_actor.get()


def record_text_change(
    actor,
    instance,
    field_name,
    old_value,
    new_value,
    operation=TextEditLog.Operation.UPDATED,
    target_label=None,
):
    if operation == TextEditLog.Operation.UPDATED and old_value == new_value:
        return None

    return TextEditLog.objects.create(
        changed_by=actor,
        operation=operation,
        target_model=instance._meta.label_lower,
        target_id=str(instance.pk),
        target_label=(target_label or str(instance))[:255],
        field_name=field_name,
        old_value="" if old_value is None else str(old_value),
        new_value="" if new_value is None else str(new_value),
    )


def _capture_before_save(sender, instance, raw=False, **kwargs):
    actor = _current_actor()
    if raw or actor is None:
        return

    fields = AUDITED_TEXT_FIELDS.get(sender._meta.label_lower)
    if not fields:
        return

    old_values = None
    if not instance._state.adding:
        old_values = (
            sender._default_manager.filter(pk=instance.pk)
            .values(*fields)
            .first()
        )

    setattr(
        instance,
        _AUDIT_STATE_ATTRIBUTE,
        {
            "actor": actor,
            "fields": fields,
            "old_values": old_values,
        },
    )


def _record_after_save(sender, instance, created, **kwargs):
    state = getattr(instance, _AUDIT_STATE_ATTRIBUTE, None)
    if state is None:
        return

    delattr(instance, _AUDIT_STATE_ATTRIBUTE)
    actor = state["actor"]
    old_values = state["old_values"] or {}
    operation = (
        TextEditLog.Operation.CREATED
        if created
        else TextEditLog.Operation.UPDATED
    )
    for field_name in state["fields"]:
        old_value = old_values.get(field_name)
        new_value = getattr(instance, field_name)
        if created and new_value in (None, ""):
            continue
        if not created and old_value == new_value:
            continue
        record_text_change(
            actor,
            instance,
            field_name,
            old_value,
            new_value,
            operation=operation,
        )


def _record_before_delete(sender, instance, **kwargs):
    actor = _current_actor()
    fields = AUDITED_TEXT_FIELDS.get(sender._meta.label_lower)
    if actor is None or not fields:
        return

    for field_name in fields:
        old_value = getattr(instance, field_name)
        if old_value in (None, ""):
            continue
        record_text_change(
            actor,
            instance,
            field_name,
            old_value,
            "",
            operation=TextEditLog.Operation.DELETED,
        )


def connect_signals():
    for model_label in AUDITED_TEXT_FIELDS:
        model = apps.get_model(model_label)
        pre_save.connect(
            _capture_before_save,
            sender=model,
            dispatch_uid=f"core.audit_text_pre_save.{model_label}",
            weak=False,
        )
        post_save.connect(
            _record_after_save,
            sender=model,
            dispatch_uid=f"core.audit_text_post_save.{model_label}",
            weak=False,
        )
        pre_delete.connect(
            _record_before_delete,
            sender=model,
            dispatch_uid=f"core.audit_text_pre_delete.{model_label}",
            weak=False,
        )

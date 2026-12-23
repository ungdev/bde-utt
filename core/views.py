import json

from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.audit import record_text_change
from core.initial_textareas import PAGE_TEXTAREA_KEYS
from core.models import Page, TextArea, TextEditLog
from core.sanitization import sanitize_rich_text

from typing import Any, TypeAlias

AuditEntry: TypeAlias = tuple[
    Page | TextArea,
    str,
    Any,
    str,
    str,
]

MAX_TEXT_LENGTH = 100_000
MAX_EDIT_ITEMS = 500


def _can_edit_inline_content(user):
    return (
        user.is_authenticated
        and user.is_active
        and user.is_staff
        and (
            user.has_perm("core.change_textarea")
            or user.has_perm("core.change_page")
        )
    )


@require_POST
def save_inline_text(request):
    if not _can_edit_inline_content(request.user):
        return JsonResponse({"error": "Accès refusé."}, status=403)
    if request.content_type != "application/json":
        return JsonResponse(
            {"error": "Le corps doit être au format JSON."},
            status=415,
        )

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "JSON invalide."}, status=400)

    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list) or not items or len(items) > MAX_EDIT_ITEMS:
        return JsonResponse(
            {"error": "La liste de modifications est invalide."},
            status=400,
        )

    validated_items = []
    seen_items = set()
    for item in items:
        if not isinstance(item, dict):
            return JsonResponse({"error": "Modification invalide."}, status=400)

        kind = item.get("kind")
        page_path = item.get("path")
        key = item.get("key")
        value = item.get("value")
        if (
            not isinstance(page_path, str)
            or page_path not in PAGE_TEXTAREA_KEYS
            or not isinstance(key, str)
            or not isinstance(value, str)
            or len(value) > MAX_TEXT_LENGTH
        ):
            return JsonResponse({"error": "Valeur de modification invalide."}, status=400)

        if kind == "textarea":
            if key not in PAGE_TEXTAREA_KEYS[page_path]:
                return JsonResponse({"error": "Clé de texte inconnue."}, status=400)
        elif kind == "page":
            if key not in {"title", "description"}:
                return JsonResponse(
                    {"error": "Champ de page inconnu."},
                    status=400,
                )
        else:
            return JsonResponse({"error": "Type de texte inconnu."}, status=400)

        if not request.user.has_perm(f"core.change_{kind}"):
            return JsonResponse({"error": "Accès refusé."}, status=403)
        if kind == "textarea":
            value = sanitize_rich_text(value)

        identity = kind, page_path, key
        if identity in seen_items:
            return JsonResponse(
                {"error": "Une même valeur ne peut être modifiée qu’une fois."},
                status=400,
            )
        seen_items.add(identity)
        validated_items.append((kind, page_path, key, value))

    page_paths = {page_path for _, page_path, _, _ in validated_items}
    textarea_items = [
        item for item in validated_items if item[0] == "textarea"
    ]

    with transaction.atomic():
        pages = {
            page.path: page
            for page in Page.objects.select_for_update().filter(path__in=page_paths)
        }
        missing_pages = page_paths - pages.keys()
        if missing_pages:
            return JsonResponse({"error": "Page inconnue."}, status=404)

        textareas = {
            (textarea.page.path, textarea.key): textarea
            for textarea in TextArea.objects.select_for_update()
            .filter(page__path__in=page_paths)
            .select_related("page")
        }
        missing_textareas = {
            (page_path, key)
            for kind, page_path, key, _ in textarea_items
            if (page_path, key) not in textareas
        }
        if missing_textareas:
            return JsonResponse({"error": "Zone de texte introuvable."}, status=404)

        changed_textareas = []
        changed_pages = {}
        audit_entries: list[AuditEntry] = []
        for kind, page_path, key, value in validated_items:
            if kind == "textarea":
                textarea = textareas[(page_path, key)]
                if textarea.content != value:
                    audit_entries.append(
                        (
                            textarea,
                            key,
                            textarea.content,
                            value,
                            f"TextArea — {page_path}",
                        )
                    )
                textarea.content = value
                changed_textareas.append(textarea)
            else:
                page = pages[page_path]
                old_value = getattr(page, key)
                if old_value != value:
                    audit_entries.append(
                        (
                            page,
                            key,
                            old_value,
                            value,
                            f"Page — {page_path}",
                        )
                    )
                setattr(page, key, value)
                changed_pages[page_path] = page

        if changed_textareas:
            TextArea.objects.bulk_update(
                changed_textareas,
                ["content"],
                batch_size=200,
            )
        if changed_pages:
            Page.objects.bulk_update(
                changed_pages.values(),
                ["title", "description"],
                batch_size=200,
            )
        for instance, field_name, old_value, new_value, target_label in audit_entries:
            record_text_change(
                request.user,
                instance,
                field_name,
                old_value,
                new_value,
                operation=TextEditLog.Operation.UPDATED,
                target_label=target_label,
            )

    return JsonResponse({"saved": len(validated_items)})

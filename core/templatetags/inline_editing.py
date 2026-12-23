from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from core.initial_textareas import PAGE_TEXTAREA_KEYS
from core.sanitization import sanitize_rich_text

register = template.Library()


@register.filter
def editable_textarea(value, edit_target):
    safe_value = mark_safe(sanitize_rich_text(str(value)))
    if not isinstance(edit_target, dict) or not edit_target.get("enabled"):
        return safe_value

    page_path = edit_target.get("path")
    key = edit_target.get("key")
    if (
        not isinstance(page_path, str)
        or page_path not in PAGE_TEXTAREA_KEYS
        or not isinstance(key, str)
        or key not in PAGE_TEXTAREA_KEYS[page_path]
    ):
        return safe_value

    return format_html(
        '<span class="db-editable-text" data-db-kind="textarea" '
        'data-db-path="{}" data-db-key="{}">{}</span>',
        page_path,
        key,
        safe_value,
    )

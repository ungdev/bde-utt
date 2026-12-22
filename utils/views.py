from showcase.models import Partner
from datetime import datetime
import json
from typing import Any
from django.http import HttpRequest
from django.urls import reverse
from django.utils.html import format_html
from bde.settings import DEFAULT_SEO_TITLE, DEFAULT_SEO_DESCRIPTION, DEFAULT_SEO_IMAGE
from core.initial_textareas import PAGE_TEXTAREA_KEYS
from .page import get_page_infos, get_pages_infos
from .textareas import get_textareas


def _editable_database_text(value: str, kind: str, page_path: str, key: str):
    return format_html(
        '<span class="db-editable-text" data-db-kind="{}" '
        'data-db-path="{}" data-db-key="{}">{}</span>',
        kind,
        page_path,
        key,
        value,
    )


def _absolute_url(request: HttpRequest | None, path: str) -> str:
    if request is None:
        return path
    return request.build_absolute_uri(path)


def build_page_data(
    request: HttpRequest | None = None,
    seo: dict[str, Any] | None = None,
) -> dict[str, str]:
    seo = seo or {}

    title = str(seo.get("seo_title") or DEFAULT_SEO_TITLE)
    description = str(seo.get("seo_description") or DEFAULT_SEO_DESCRIPTION)
    canonical_url = str(seo.get("seo_canonical_url") or _absolute_url(request, ""))
    og_title = str(seo.get("seo_og_title") or title)
    og_description = str(seo.get("seo_og_description") or description)
    og_type = str(seo.get("seo_og_type") or "website")
    og_image = str(seo.get("seo_og_image") or _absolute_url(request, DEFAULT_SEO_IMAGE))

    return {
        "seo_title": title,
        "seo_description": description,
        "seo_canonical_url": canonical_url,
        "seo_og_title": og_title,
        "seo_og_description": og_description,
        "seo_og_type": og_type,
        "seo_og_url": canonical_url,
        "seo_og_image": og_image,
        "under_construction": seo.get("under_construction", False),
        "page": seo.get("page", None),
    }


def common_data(
    request: HttpRequest | None = None,
    seo: dict[str, Any] | None = None,
):

    page_path = (
        "home"
        if request and request.path == "/"
        else request.path.strip("/")
        if request
        else ""
    )
    page_seo: dict[str, Any] = dict(get_page_infos(page_path) or {})
    page_seo.update(seo or {})
    page_textareas = get_textareas(page_path) if request else {}
    user = getattr(request, "user", None)
    is_editor = bool(
        user
        and user.is_authenticated
        and user.is_active
        and user.is_staff
        and page_path in PAGE_TEXTAREA_KEYS
    )
    can_edit_textareas = bool(
        user is not None
        and is_editor
        and user.has_perm("core.change_textarea")
    )
    can_edit_page_fields = bool(
        user is not None
        and is_editor
        and user.has_perm("core.change_page")
    )
    can_edit_content = can_edit_textareas or can_edit_page_fields
    page = page_seo.get("page")
    if (
        can_edit_page_fields
        and page_path in PAGE_TEXTAREA_KEYS
        and isinstance(page, dict)
    ):
        page["title"] = _editable_database_text(
            page["title"], "page", page_path, "title"
        )
        page["description"] = _editable_database_text(
            page["description"], "page", page_path, "description"
        )

    pages = get_pages_infos()
    if can_edit_page_fields:
        for page_content in pages.values():
            path = page_content["path"]
            if path not in PAGE_TEXTAREA_KEYS:
                continue
            page_content["title"] = _editable_database_text(
                page_content["title"], "page", path, "title"
            )
            page_content["description"] = _editable_database_text(
                page_content["description"], "page", path, "description"
            )

    editable_textareas = {
        key: {"path": page_path, "key": key, "enabled": can_edit_textareas}
        for key in PAGE_TEXTAREA_KEYS.get(page_path, ())
    }
    admin_app_label = {
        "contacts": "showcase",
        "partners": "showcase",
        "members": "members",
        "members/board": "members",
    }.get(page_path)
    admin_edit_url = None
    if (
        admin_app_label
        and user
        and user.is_authenticated
        and user.is_active
        and user.is_staff
        and user.has_module_perms(admin_app_label)
    ):
        admin_edit_url = reverse(
            "admin:app_list",
            kwargs={"app_label": admin_app_label},
        )

    partners_qs = Partner.objects.filter(enable=True).order_by("order")
    partners_list = [
        {
            "name": p.name,
            "description": p.description,
            "icon_url": p.icon_url,
            "url": p.url,
        }
        for p in partners_qs
    ]

    return {
        "partners_qs": partners_qs,
        "partners_json": json.dumps(partners_list),
        "current_year": datetime.now().year,
        **build_page_data(request, page_seo),
        "content": page_textareas,
        "pages": pages,
        "page_path": page_path,
        "can_edit_textareas": can_edit_textareas,
        "can_edit_content": can_edit_content,
        "editable_textareas": editable_textareas,
        "admin_edit_url": admin_edit_url,
    }

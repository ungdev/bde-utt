from django.db import transaction
from django.db.models.signals import post_migrate

from core.initial_pages import DEFAULT_PAGE_CONTENTS
from core.initial_textareas import DEFAULT_TEXTAREA_CONTENTS, PAGE_TEXTAREA_KEYS
from core.models import Page, TextArea


def create_missing_textareas(sender, **kwargs):
    page_paths = tuple(PAGE_TEXTAREA_KEYS)

    with transaction.atomic():
        Page.objects.bulk_create(
            [Page(path=path) for path in page_paths],
            ignore_conflicts=True,
        )

        pages = {
            page.path: page
            for page in Page.objects.filter(path__in=page_paths)
        }
        pages_with_defaults = []
        for page_path, (title, description) in DEFAULT_PAGE_CONTENTS.items():
            page = pages[page_path]
            changed = False
            if not page.title and title:
                page.title = title
                changed = True
            if not page.description and description:
                page.description = description
                changed = True
            if changed:
                pages_with_defaults.append(page)
        Page.objects.bulk_update(
            pages_with_defaults,
            ["title", "description"],
            batch_size=200,
        )

        existing_textareas = list(
            TextArea.objects.filter(page__path__in=page_paths).select_related("page")
        )
        existing_keys = {
            (textarea.page.path, textarea.key) for textarea in existing_textareas
        }
        missing_textareas = [
            TextArea(
                page=pages[page_path],
                key=key,
                content=DEFAULT_TEXTAREA_CONTENTS.get((page_path, key), ""),
            )
            for page_path, keys in PAGE_TEXTAREA_KEYS.items()
            for key in keys
            if (page_path, key) not in existing_keys
        ]
        TextArea.objects.bulk_create(
            missing_textareas,
            ignore_conflicts=True,
            batch_size=200,
        )
        empty_textareas_with_defaults = []
        for textarea in existing_textareas:
            default_content = DEFAULT_TEXTAREA_CONTENTS.get(
                (textarea.page.path, textarea.key)
            )
            if not textarea.content and default_content:
                textarea.content = default_content
                empty_textareas_with_defaults.append(textarea)
        TextArea.objects.bulk_update(
            empty_textareas_with_defaults,
            ["content"],
            batch_size=200,
        )


def connect_signals(app_config):
    post_migrate.connect(
        create_missing_textareas,
        sender=app_config,
        dispatch_uid="core.create_missing_textareas",
    )

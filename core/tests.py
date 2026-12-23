import json

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from core.models import Page, TextArea, TextEditLog


class InlineTextEditorTests(TestCase):
    def setUp(self):
        self.editor = get_user_model().objects.create_user(
            username="editor",
            password="test-password",
            is_staff=True,
        )
        self.editor.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="core",
                codename="change_textarea",
            ),
            Permission.objects.get(
                content_type__app_label="core",
                codename="change_page",
            ),
        )

    def test_edit_controls_are_only_rendered_for_staff(self):
        response = self.client.get("/contacts/")
        self.assertNotContains(response, 'id="db-text-editor"')
        self.assertNotContains(response, 'data-db-kind="textarea"')

        self.client.force_login(self.editor)
        response = self.client.get("/contacts/")
        self.assertContains(response, 'id="db-text-editor"')
        self.assertContains(response, 'data-db-kind="textarea"')
        self.assertContains(response, 'data-db-key="channels_title"')
        self.assertLess(
            response.content.index(b'id="db-text-editor"'),
            response.content.index(b'class="container py-5"'),
        )

        response = self.client.get("/")
        self.assertContains(response, 'data-db-kind="page"')
        self.assertContains(response, 'data-db-path="home"')
        self.assertContains(response, 'data-db-key="title"')
        self.assertContains(response, 'data-db-path="services/foyer"')
        self.assertContains(response, 'data-db-key="description"')

    def test_admin_shortcuts_require_access_to_the_relevant_app(self):
        self.client.force_login(self.editor)
        self.assertNotContains(self.client.get("/contacts/"), "Éditer")

        self.editor.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="showcase",
                codename="view_bdeemail",
            ),
            Permission.objects.get(
                content_type__app_label="members",
                codename="view_team",
            ),
        )

        contacts_response = self.client.get("/contacts/")
        self.assertContains(contacts_response, "Éditer")
        self.assertContains(
            contacts_response,
            reverse("admin:app_list", kwargs={"app_label": "showcase"}),
        )

        partners_response = self.client.get("/partners/")
        self.assertContains(partners_response, "Éditer")
        self.assertContains(
            partners_response,
            reverse("admin:app_list", kwargs={"app_label": "showcase"}),
        )

        for path in ("/members/board/", "/members/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, "Éditer")
                self.assertContains(
                    response,
                    reverse("admin:app_list", kwargs={"app_label": "members"}),
                )

    def test_staff_can_save_textarea_and_page_content(self):
        old_textarea_content = TextArea.objects.get(
            page__path="contacts",
            key="channels_title",
        ).content
        old_page_description = Page.objects.get(
            path="services/foyer",
        ).description
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "channels_title",
                            "value": "Nouveaux moyens de contact",
                        },
                        {
                            "kind": "page",
                            "path": "services/foyer",
                            "key": "description",
                            "value": "Nouvel aperçu du foyer",
                        },
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"saved": 2})
        self.assertEqual(
            TextArea.objects.get(
                page__path="contacts",
                key="channels_title",
            ).content,
            "Nouveaux moyens de contact",
        )
        self.assertEqual(
            Page.objects.get(path="services/foyer").description,
            "Nouvel aperçu du foyer",
        )
        textarea_log = TextEditLog.objects.get(
            changed_by=self.editor,
            target_model="core.textarea",
        )
        self.assertEqual(textarea_log.field_name, "channels_title")
        self.assertEqual(textarea_log.old_value, old_textarea_content)
        self.assertEqual(textarea_log.new_value, "Nouveaux moyens de contact")
        page_log = TextEditLog.objects.get(
            changed_by=self.editor,
            target_model="core.page",
        )
        self.assertEqual(page_log.field_name, "description")
        self.assertEqual(page_log.old_value, old_page_description)
        self.assertEqual(page_log.new_value, "Nouvel aperçu du foyer")

    def test_saving_unchanged_text_does_not_create_an_audit_entry(self):
        textarea = TextArea.objects.get(
            page__path="contacts",
            key="channels_title",
        )
        textarea.save()
        textarea.refresh_from_db()
        self.client.force_login(self.editor)

        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "channels_title",
                            "value": textarea.content,
                        }
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            TextEditLog.objects.filter(changed_by=self.editor).exists()
        )

    def test_staff_without_the_matching_model_permission_is_denied(self):
        page_editor = get_user_model().objects.create_user(
            username="page-editor",
            is_staff=True,
        )
        page_editor.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="core",
                codename="change_page",
            )
        )
        self.client.force_login(page_editor)

        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "channels_title",
                            "value": "Texte non autorisé",
                        }
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(
            TextArea.objects.get(
                page__path="contacts",
                key="channels_title",
            ).content,
            "Texte non autorisé",
        )

    def test_inline_textarea_rejects_unsafe_html(self):
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "channels_title",
                            "value": (
                                '<script>alert(1)</script><strong>Texte sûr</strong>'
                                '<a href="javascript:alert(1)">lien</a>'
                            ),
                        }
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        saved = TextArea.objects.get(
            page__path="contacts",
            key="channels_title",
        ).content
        self.assertNotIn("<script", saved)
        self.assertNotIn("javascript:", saved)
        self.assertIn("<strong>Texte sûr</strong>", saved)

    def test_textarea_model_sanitizes_admin_saves(self):
        textarea = TextArea.objects.get(
            page__path="contacts",
            key="channels_title",
        )
        textarea.content = (
            '<script>alert(1)</script><strong>Texte sûr</strong>'
            '<a href="javascript:alert(1)">lien</a>'
        )

        textarea.save()

        textarea.refresh_from_db()
        self.assertNotIn("<script", textarea.content)
        self.assertNotIn("javascript:", textarea.content)
        self.assertIn("<strong>Texte sûr</strong>", textarea.content)

    def test_legacy_unsafe_html_is_sanitized_when_rendered(self):
        TextArea.objects.filter(
            page__path="contacts",
            key="channels_title",
        ).update(content='<img src=x onerror=alert(1)>Canal sûr')

        response = self.client.get("/contacts/")

        self.assertContains(response, "Canal sûr")
        self.assertNotContains(response, "src=x")
        self.assertNotContains(response, "onerror")

    def test_non_staff_cannot_save_text(self):
        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "channels_title",
                            "value": "Texte non autorisé",
                        }
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertNotEqual(
            TextArea.objects.get(
                page__path="contacts",
                key="channels_title",
            ).content,
            "Texte non autorisé",
        )

    def test_unknown_textarea_key_is_rejected(self):
        self.client.force_login(self.editor)
        response = self.client.post(
            reverse("save-inline-text"),
            data=json.dumps(
                {
                    "items": [
                        {
                            "kind": "textarea",
                            "path": "contacts",
                            "key": "not-a-real-key",
                            "value": "Invalid",
                        }
                    ]
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)


class ContentAdminWorkflowTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username="content-admin",
            email="content-admin@example.com",
            password="test-password",
        )
        self.client.force_login(self.admin_user)

    def test_page_admin_edits_textareas_inline(self):
        page = Page.objects.get(path="contacts")
        response = self.client.get(
            reverse("admin:core_page_change", args=[page.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="textareas-0-content"')
        self.assertContains(response, "channels_title")

    def test_admin_textarea_changes_are_logged(self):
        textarea = TextArea.objects.get(
            page__path="contacts",
            key="channels_title",
        )
        old_content = textarea.content

        response = self.client.post(
            reverse("admin:core_textarea_change", args=[textarea.pk]),
            data={"content": "Texte modifié depuis l’admin", "_save": "Enregistrer"},
        )

        self.assertEqual(response.status_code, 302)
        log_entry = TextEditLog.objects.get(
            changed_by=self.admin_user,
            target_model="core.textarea",
            target_id=str(textarea.pk),
            field_name="content",
        )
        self.assertEqual(log_entry.old_value, old_content)
        self.assertEqual(log_entry.new_value, "Texte modifié depuis l’admin")

    def test_editors_can_view_but_cannot_change_audit_entries(self):
        editor = get_user_model().objects.create_user(
            username="audit-viewer",
            is_staff=True,
        )
        editor.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="core",
                codename="view_texteditlog",
            )
        )
        log_entry = TextEditLog.objects.create(
            changed_by=self.admin_user,
            operation=TextEditLog.Operation.UPDATED,
            target_model="core.page",
            target_id="1",
            target_label="contacts",
            field_name="title",
            old_value="Avant",
            new_value="Après",
        )
        self.client.force_login(editor)

        list_response = self.client.get(
            reverse("admin:core_texteditlog_changelist")
        )
        detail_response = self.client.get(
            reverse("admin:core_texteditlog_change", args=[log_entry.pk])
        )
        update_response = self.client.post(
            reverse("admin:core_texteditlog_change", args=[log_entry.pk]),
            data={"new_value": "Valeur altérée"},
        )
        add_response = self.client.get(
            reverse("admin:core_texteditlog_add")
        )
        delete_response = self.client.get(
            reverse("admin:core_texteditlog_delete", args=[log_entry.pk])
        )

        self.assertEqual(list_response.status_code, 200)
        self.assertContains(list_response, "Après")
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(add_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        log_entry.refresh_from_db()
        self.assertEqual(log_entry.new_value, "Après")

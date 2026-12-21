from django.contrib.auth.models import Group, User
from django.test import SimpleTestCase, TestCase, override_settings

from auth.auth_backends import CustomOIDCBackend


class OIDCClaimsTests(SimpleTestCase):
    def test_extract_groups_accepts_string_and_list(self):
        self.assertEqual(
            CustomOIDCBackend._extract_groups({"groups": "bde-admin"}),
            ["bde-admin"],
        )
        self.assertEqual(
            CustomOIDCBackend._extract_groups({"groups": ["editor", "member"]}),
            ["editor", "member"],
        )

    def test_extract_groups_rejects_unknown_type(self):
        self.assertEqual(
            CustomOIDCBackend._extract_groups({"groups": {"name": "editor"}}),
            [],
        )


class OIDCAccessSyncTests(TestCase):
    def setUp(self):
        self.backend = CustomOIDCBackend()
        self.user = User.objects.create(username="oidc-user")
        self.editor_group = Group.objects.create(name="Editeur OIDC")

    @override_settings(
        OIDC_SUPERUSER_GROUP="bde-admin",
        OIDC_EDITOR_GROUP="bde-editor",
        OIDC_EDITOR_DJANGO_GROUP="Editeur OIDC",
    )
    def test_sync_grants_privileges_and_editor_group(self):
        self.backend._sync_oidc_access(
            self.user,
            {"groups": ["bde-admin", "bde-editor"]},
        )

        self.assertTrue(self.user.is_superuser)
        self.assertTrue(self.user.is_staff)
        self.assertTrue(self.user.groups.filter(pk=self.editor_group.pk).exists())

    @override_settings(
        OIDC_SUPERUSER_GROUP="bde-admin",
        OIDC_EDITOR_GROUP="bde-editor",
        OIDC_EDITOR_DJANGO_GROUP="Editeur OIDC",
    )
    def test_sync_removes_stale_privileges_and_group(self):
        self.user.is_superuser = True
        self.user.is_staff = True
        self.user.save()
        self.user.groups.add(self.editor_group)

        self.backend._sync_oidc_access(self.user, {"groups": ["member"]})

        self.assertFalse(self.user.is_superuser)
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.groups.filter(pk=self.editor_group.pk).exists())

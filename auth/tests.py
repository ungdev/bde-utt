from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings

from auth.auth_backends import CustomOIDCBackend
from auth.oidc_discovery import load_oidc_discovery_document
from auth.oidc_views import DiscoveryOIDCAuthenticationRequestView


@override_settings(
    OIDC_SUPERUSER_GROUP="BDE-Superusers",
    OIDC_EDITOR_GROUP="BDE-Editors",
    OIDC_EDITOR_DJANGO_GROUP="BDE Editors",
)
class OIDCEditorPermissionsTests(TestCase):
    def test_oidc_editor_group_gets_inline_edit_permissions(self):
        editor_group = Group.objects.create(name="BDE Editors")
        user = get_user_model().objects.create_user(username="editor")

        CustomOIDCBackend()._sync_oidc_access(
            user,
            {"groups": ["BDE-Editors"]},
        )
        user.save()

        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertIn(editor_group, user.groups.all())
        self.assertTrue(user.has_perm("core.change_textarea"))
        self.assertTrue(user.has_perm("core.change_page"))
        self.assertTrue(user.has_perm("core.view_texteditlog"))
        self.assertFalse(user.has_perm("core.change_texteditlog"))


class OIDCDiscoveryTests(TestCase):
    discovery_endpoint = (
        "https://idp.example/.well-known/openid-configuration"
    )
    metadata = {
        "issuer": "https://idp.example",
        "authorization_endpoint": "https://idp.example/authorize",
        "token_endpoint": "https://idp.example/token",
        "userinfo_endpoint": "https://idp.example/userinfo",
        "jwks_uri": "https://idp.example/keys",
    }

    def tearDown(self):
        load_oidc_discovery_document.cache_clear()

    @override_settings(
        OIDC_OP_DISCOVERY_ENDPOINT=discovery_endpoint,
        OIDC_OP_AUTHORIZATION_ENDPOINT="",
        OIDC_OP_TOKEN_ENDPOINT="",
        OIDC_OP_USER_ENDPOINT="",
        OIDC_OP_JWKS_ENDPOINT="",
        OIDC_RP_CLIENT_ID="client-id",
        OIDC_RP_CLIENT_SECRET="client-secret",
        OIDC_RP_SIGN_ALGO="RS256",
        DEBUG=False,
    )
    @patch("auth.oidc_discovery.requests.get")
    def test_backend_and_login_view_use_discovered_endpoints(self, get):
        response = Mock()
        response.json.return_value = self.metadata
        get.return_value = response

        backend = CustomOIDCBackend()
        login_view = DiscoveryOIDCAuthenticationRequestView()

        self.assertEqual(
            backend.OIDC_OP_TOKEN_ENDPOINT,
            self.metadata["token_endpoint"],
        )
        self.assertEqual(
            backend.OIDC_OP_USER_ENDPOINT,
            self.metadata["userinfo_endpoint"],
        )
        self.assertEqual(
            backend.OIDC_OP_JWKS_ENDPOINT,
            self.metadata["jwks_uri"],
        )
        self.assertEqual(
            login_view.OIDC_OP_AUTH_ENDPOINT,
            self.metadata["authorization_endpoint"],
        )
        get.assert_called_once_with(
            self.discovery_endpoint,
            verify=True,
            timeout=10,
            proxies=None,
        )

    @override_settings(
        OIDC_OP_DISCOVERY_ENDPOINT=discovery_endpoint,
        OIDC_RP_SIGN_ALGO="RS256",
        DEBUG=False,
    )
    @patch("auth.oidc_discovery.requests.get")
    def test_incomplete_discovery_document_is_rejected(self, get):
        response = Mock()
        response.json.return_value = {"issuer": "https://idp.example"}
        get.return_value = response

        with self.assertRaises(ImproperlyConfigured):
            CustomOIDCBackend()

    @override_settings(
        OIDC_OP_DISCOVERY_ENDPOINT=discovery_endpoint,
        OIDC_OP_AUTHORIZATION_ENDPOINT="",
        OIDC_OP_TOKEN_ENDPOINT="",
        OIDC_OP_USER_ENDPOINT="",
        OIDC_OP_JWKS_ENDPOINT="",
        OIDC_RP_CLIENT_ID="client-id",
        OIDC_RP_CLIENT_SECRET="client-secret",
        OIDC_RP_SIGN_ALGO="RS256",
        OIDC_RP_SCOPES="openid email",
        DEBUG=False,
    )
    @patch("auth.oidc_discovery.requests.get")
    def test_authentication_route_redirects_to_discovered_endpoint(self, get):
        response = Mock()
        response.json.return_value = self.metadata
        get.return_value = response

        login_response = self.client.get("/sso/authenticate/")

        self.assertEqual(login_response.status_code, 302)
        self.assertTrue(
            login_response["Location"].startswith(
                self.metadata["authorization_endpoint"]
            )
        )

    @override_settings(
        OIDC_OP_DISCOVERY_ENDPOINT="",
        OIDC_OP_AUTHORIZATION_ENDPOINT="https://idp.example/authorize",
    )
    def test_manual_endpoint_remains_supported(self):
        from auth.oidc_discovery import get_oidc_setting

        self.assertEqual(
            get_oidc_setting("OIDC_OP_AUTHORIZATION_ENDPOINT"),
            "https://idp.example/authorize",
        )

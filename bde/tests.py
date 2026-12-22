from django.test import SimpleTestCase
from unittest.mock import patch

from bde.generate_robots import get_robots_content
from django.contrib.auth.models import User
from django.test import TestCase

from core.models import Setting


class SEOInfrastructureTests(SimpleTestCase):
    def test_sitemap_is_available(self):
        response = self.client.get("/sitemap.xml")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/members/")
        self.assertContains(response, "/events/")

    @patch.dict("os.environ", {"DEV_MODE": "False"}, clear=False)
    def test_robots_declares_sitemap(self):
        robots = get_robots_content()

        self.assertIn("Sitemap: /sitemap.xml", robots)


class LogoutRedirectTests(SimpleTestCase):
    def test_external_next_url_falls_back_to_home(self):
        response = self.client.get("/logout?next=https://attacker.example")

        self.assertRedirects(response, "/", fetch_redirect_response=False)

    def test_local_next_url_is_allowed(self):
        response = self.client.get("/logout?next=/contacts/")

        self.assertRedirects(
            response,
            "/contacts/",
            fetch_redirect_response=False,
        )

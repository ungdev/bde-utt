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

    @patch.dict("os.environ", {"DEV_MODE": "True"}, clear=False)
    def test_robots_disallows_indexing_in_dev_mode(self):
        robots = get_robots_content()

        self.assertIn("Disallow: /", robots)
        self.assertIn("Sitemap: /sitemap.xml", robots)


class PublicPagesTests(TestCase):
    def test_legals_page(self):
        response = self.client.get("/legals")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "legals.html")
        self.assertEqual(response.context["seo_title"], "BDE UTT | Mentions legales")

    def test_privacy_page(self):
        response = self.client.get("/privacy")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "privacy.html")
        self.assertEqual(
            response.context["seo_title"],
            "BDE UTT | Politique de confidentialite",
        )

    def test_admin_redirect(self):
        response = self.client.get("/redirect/admin/")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("/"))

    def test_logout_redirects_anonymous_user(self):
        response = self.client.get("/logout?next=/members/")

        self.assertRedirects(
            response,
            "/members/",
            fetch_redirect_response=False,
        )

    def test_logout_logs_in_user_out(self):
        user = User.objects.create_user(username="logout-user", password="password")
        self.client.force_login(user)

        response = self.client.get("/logout?next=/")

        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)


class CoreModelTests(TestCase):
    def test_setting_string_representation(self):
        setting = Setting.objects.create(
            key="google_calendar_src",
            value="https://calendar.example.com",
        )

        self.assertEqual(
            str(setting),
            "google_calendar_src - https://calendar.example.com",
        )

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from core.initial_pages import DEFAULT_PAGE_CONTENTS
from core.models import Page, TextArea
from core.initial_textareas import DEFAULT_TEXTAREA_CONTENTS, PAGE_TEXTAREA_KEYS
from core.signals import create_missing_textareas
from core.models import Setting
from showcase.models import BDEEmail, BDEPhone, Partner, UsefulContact


class PartnerModelTest(TestCase):
    def setUp(self):
        self.partner_first = Partner.objects.create(
            name="Partner A",
            description="Description A",
            icon="partners/icon_a.png",
            url="https://a.example.com",
            enable=True,
            order=1,
        )
        self.partner_second = Partner.objects.create(
            name="Partner B",
            description="Description B",
            icon="partners/icon_b.png",
            enable=True,
            order=2,
        )
        self.partner_disabled = Partner.objects.create(
            name="Partner C",
            description="Description C",
            icon="partners/icon_c.png",
            enable=False,
            order=0,
        )

    def tearDown(self):
        Partner.objects.all().delete()

    def test_str_returns_partner_name(self):
        self.assertEqual(str(self.partner_first), self.partner_first.name)

    def test_icon_url_property(self):
        self.assertEqual(self.partner_first.icon_url, "/uploads/partners/icon_a.png")

    def test_default_values(self):
        partner = Partner.objects.create(
            name="Partner Default",
            icon="partners/icon_default.png",
        )

        self.assertFalse(partner.enable)
        self.assertEqual(partner.order, 0)
        self.assertIsNone(partner.url)
        self.assertEqual(partner.description, "")

    def test_model_ordering(self):
        ordered_partners = list(Partner.objects.all())
        self.assertEqual(
            ordered_partners,
            [self.partner_disabled, self.partner_first, self.partner_second],
        )


class ShowcaseAdminWorkflowTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username="showcase-admin",
            email="showcase-admin@example.com",
            password="test-password",
        )
        self.client.force_login(self.admin_user)

    def test_contact_and_partner_lists_allow_quick_edits(self):
        BDEEmail.objects.create(name="Bureau", email="bureau@example.com")
        Partner.objects.create(
            name="Partenaire",
            description="Description",
            icon="partners/logo.png",
            enable=False,
            order=0,
        )

        emails = self.client.get(reverse("admin:showcase_bdeemail_changelist"))
        self.assertEqual(emails.status_code, 200)
        self.assertContains(emails, 'name="form-0-email"')

        partners = self.client.get(reverse("admin:showcase_partner_changelist"))
        self.assertEqual(partners.status_code, 200)
        self.assertContains(partners, 'name="form-0-order"')
        self.assertContains(partners, 'name="form-0-enable"')


class ShowcaseViewsTest(TestCase):
    def setUp(self):
        self.partner_enabled_1 = Partner.objects.create(
            name="Enabled A",
            description="Description A",
            icon="partners/enabled_a.png",
            url="https://enabled-a.example.com",
            enable=True,
            order=2,
        )
        self.partner_enabled_2 = Partner.objects.create(
            name="Enabled B",
            description="Description B",
            icon="partners/enabled_b.png",
            url="https://enabled-b.example.com",
            enable=True,
            order=1,
        )
        self.partner_disabled = Partner.objects.create(
            name="Disabled",
            description="Description C",
            icon="partners/disabled.png",
            enable=False,
            order=0,
        )

    def tearDown(self):
        Partner.objects.all().delete()

    def _assert_common_data(self, response):
        self.assertIn("partners_qs", response.context)
        self.assertIn("partners_json", response.context)
        self.assertIn("current_year", response.context)
        self.assertIn("seo_title", response.context)
        self.assertIn("seo_description", response.context)
        self.assertIn("seo_canonical_url", response.context)
        self.assertIn("seo_og_title", response.context)
        self.assertIn("seo_og_description", response.context)
        self.assertIn("seo_og_type", response.context)
        self.assertIn("seo_og_url", response.context)
        self.assertIn("seo_og_image", response.context)

        partners_qs = response.context["partners_qs"]
        self.assertEqual(
            list(partners_qs), [self.partner_enabled_2, self.partner_enabled_1]
        )

        partners_json = response.context["partners_json"]
        self.assertIn("Enabled A", partners_json)
        self.assertIn("Enabled B", partners_json)
        self.assertNotIn("Disabled", partners_json)

        self.assertTrue(response.context["seo_title"])
        self.assertTrue(response.context["seo_description"])

    def test_static_showcase_views_status_template_and_common_data(self):
        routes = [
            ("/", "home/main.html"),
            ("/contacts/", "contacts/main.html"),
            ("/membership/", "membership/main.html"),
            ("/partners/", "partners/main.html"),
            ("/events/", "events/main.html"),
            ("/services/", "services/main.html"),
        ]

        for url, template_name in routes:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template_name)
                self._assert_common_data(response)

    def test_contact_textareas_override_fallback_copy(self):
        response = self.client.get("/contacts/")
        self.assertContains(response, "Téléphone &amp; Emails")
        self.assertContains(response, "Téléphones")

        page = Page.objects.get(path="contacts")
        TextArea.objects.filter(page=page, key="channels_title").update(
            content="Moyens de contact"
        )

        response = self.client.get("/contacts/")
        self.assertContains(response, "Moyens de contact")
        self.assertNotContains(response, "Téléphone & Emails")

    def test_textarea_keys_are_seeded_and_existing_content_is_preserved(self):
        for page_path, keys in PAGE_TEXTAREA_KEYS.items():
            with self.subTest(page_path=page_path):
                self.assertEqual(
                    set(
                        TextArea.objects.filter(page__path=page_path).values_list(
                            "key", flat=True
                        )
                    ),
                    set(keys),
                )

        for (page_path, key), content in DEFAULT_TEXTAREA_CONTENTS.items():
            with self.subTest(page_path=page_path, key=key):
                self.assertEqual(
                    TextArea.objects.get(page__path=page_path, key=key).content,
                    content,
                )

        seeded_content = DEFAULT_TEXTAREA_CONTENTS[
            ("services/clubs", "commission_contacts")
        ]
        self.assertEqual(
            TextArea.objects.get(
                page__path="services/clubs",
                key="commission_contacts",
            ).content,
            seeded_content,
        )

        TextArea.objects.filter(
            page__path="contacts",
            key="channels_title",
        ).update(content="Titre personnalisé")
        TextArea.objects.filter(
            page__path="contacts",
            key="channels_phones_label",
        ).update(content="")
        create_missing_textareas(sender=None)
        self.assertEqual(
            TextArea.objects.get(
                page__path="contacts",
                key="channels_title",
            ).content,
            "Titre personnalisé",
        )
        self.assertEqual(
            TextArea.objects.get(
                page__path="contacts",
                key="channels_phones_label",
            ).content,
            "Téléphones",
        )

    def test_page_previews_are_seeded_and_custom_metadata_is_preserved(self):
        for page_path, (title, description) in DEFAULT_PAGE_CONTENTS.items():
            with self.subTest(page_path=page_path):
                page = Page.objects.get(path=page_path)
                self.assertEqual(page.title, title)
                self.assertEqual(page.description, description)

        services_response = self.client.get("/services/")
        self.assertContains(services_response, "Le Foyer")
        self.assertContains(services_response, "Lieu convivial animé par des bénévoles")
        self.assertContains(services_response, "La commission Logistique gère le prêt")
        self.assertContains(services_response, "Découvrez les partenaires du BDE")

        events_response = self.client.get("/events/")
        self.assertContains(events_response, "L’Intégration, c’est deux semaines")
        self.assertContains(events_response, "Les SDF sont des soirées de fin de semestre")

        home_response = self.client.get("/")
        self.assertContains(home_response, "Calendrier Associatif")
        self.assertContains(home_response, "Découvrir le calendrier")
        self.assertContains(home_response, "Voir tous les événements")

        partners_response = self.client.get("/partners/")
        self.assertContains(partners_response, "Des avantages pour les adhérents")
        self.assertContains(partners_response, "Boucherie Moderne")

        tickets_response = self.client.get("/services/tickets/")
        self.assertContains(
            tickets_response,
            "La plateforme de tickets centralise les demandes adressées aux services du BDE",
        )
        self.assertContains(tickets_response, "Organisation d’un événement")
        self.assertContains(
            tickets_response,
            "À confirmer avec la commission Logistique.",
        )

        foyer_page = Page.objects.get(path="services/foyer")
        foyer_page.title = "Foyer personnalisé"
        foyer_page.description = ""
        foyer_page.save(update_fields=["title", "description"])
        create_missing_textareas(sender=None)
        foyer_page.refresh_from_db()
        self.assertEqual(foyer_page.title, "Foyer personnalisé")
        self.assertEqual(
            foyer_page.description,
            DEFAULT_PAGE_CONTENTS["services/foyer"][1],
        )

    def test_dynamic_showcase_views_status_template_and_common_data(self):
        routes = [
            ("/events/integration/", "events/integration/main.html"),
            ("/events/r2d/", "events/r2d/main.html"),
            ("/events/sdf/", "events/sdf/main.html"),
            ("/services/campus/", "services/campus/main.html"),
            ("/services/clubs/", "services/clubs/main.html"),
            ("/services/communication/", "services/communication/main.html"),
            ("/services/foyer/", "services/foyer/main.html"),
            ("/services/loan/", "services/loan/main.html"),
            ("/services/tickets/", "services/tickets/main.html"),
            ("/services/treasury/", "services/treasury/main.html"),
            ("/services/zeshop/", "services/zeshop/main.html"),
        ]

        for url, template_name in routes:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, template_name)
                self._assert_common_data(response)

    def test_dynamic_showcase_views_use_specific_seo_metadata(self):
        cases = [
            (
                "/events/integration/",
                "BDE UTT | Week-end Integration",
                "Programme, infos pratiques et conseils pour le week-end d'integration organise par le BDE UTT.",
            ),
            (
                "/events/r2d/",
                "BDE UTT | R2D",
                "Decouvrez la R2D, un evenement phare du BDE UTT et de la vie etudiante.",
            ),
            (
                "/services/tickets/",
                "BDE UTT | Plateforme Tickets",
                "Utilisez la plateforme tickets de l'UNG pour demander un support rapide.",
            ),
            (
                "/services/clubs/",
                "BDE UTT | Clubs et Assos",
                "Retrouvez les informations sur la gestion des clubs et associations de l'UTT ainsi que les contacts utiles proposes par le BDE.",
            ),
        ]

        for url, expected_title, expected_description in cases:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["seo_title"], expected_title)
                self.assertEqual(
                    response.context["seo_description"],
                    expected_description,
                )

    def test_contacts_view_displays_email_and_phone(self):
        BDEEmail.objects.create(name="President", email="president@example.com")
        BDEPhone.objects.create(name="Bureau", phone_number="0123456789")

        response = self.client.get("/contacts/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "contacts/main.html")
        self.assertContains(response, "president@example.com")
        self.assertContains(response, "0123456789")

    def test_clubs_view_displays_useful_contacts(self):
        UsefulContact.objects.create(
            name="Sport",
            email="sport@example.com",
        )

        response = self.client.get("/services/clubs/")

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "services/clubs/main.html")
        self.assertContains(response, "sport@example.com")

    def test_treasury_view_offers_expense_form(self):
        response = self.client.get("/services/treasury/")

        self.assertContains(response, 'id="remboursement"')
        self.assertContains(response, 'href="/static/docs/note-de-frais-bde-utt.pdf"')
        self.assertIsNotNone(finders.find("docs/note-de-frais-bde-utt.pdf"))

    def test_tickets_view_links_to_expense_form(self):
        response = self.client.get("/services/tickets/")

        self.assertContains(response, 'href="/services/treasury/#remboursement"')

    def test_events_calendar_settings(self):
        Setting.objects.create(key="google_calendar_src", value="calendar-src")
        Setting.objects.create(key="google_calendar_mode", value="MONTH")

        response = self.client.get("/events/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["google_calendar_src"], "calendar-src")
        self.assertEqual(response.context["google_calendar_mode"], "MONTH")

    def test_events_calendar_defaults_when_settings_are_missing(self):
        response = self.client.get("/events/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["google_calendar_src"], "")
        self.assertEqual(response.context["google_calendar_mode"], "WEEK")


class ShowcaseContactModelTest(TestCase):
    def test_contact_model_string_representations(self):
        email = BDEEmail.objects.create(
            name="Tresorerie",
            email="tresorerie@example.com",
        )
        phone = BDEPhone.objects.create(
            name="Accueil",
            phone_number="0987654321",
        )
        useful = UsefulContact.objects.create(
            name="Communication",
            email="communication@example.com",
        )

        self.assertEqual(str(email), "Tresorerie - tresorerie@example.com")
        self.assertEqual(str(phone), "Accueil - 0987654321")
        self.assertEqual(str(useful), "Communication")

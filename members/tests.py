from django.test import TestCase
from django.contrib.auth.models import Permission, User
from django.urls import reverse
from .models import Team, UserTeam
from members.models import UserProfile
from members.signals import seed_missing_board_bios


class MembersBoardViewsTest(TestCase):
    def setUp(self):
        self.board = Team.objects.create(name="Bureau")
        self.team = Team.objects.create(name="TestTeam")
        self.user = User.objects.create(
            username="testuser",
            first_name="testfirstname",
            last_name="testlastname",
        )
        self.ut_board = UserTeam.objects.create(
            user=self.user,
            team=self.board,
            role="PRESIDENT",
        )
        self.ut_testteam = UserTeam.objects.create(
            user=self.user,
            team=self.team,
            role="MEMBER",
        )
        self.up = UserProfile.objects.create(
            user=self.user,
            picture="fake_picture.jpg",
            description="test_description",
        )

    def tearDown(self):
        UserProfile.objects.all().delete()
        UserTeam.objects.all().delete()
        Team.objects.all().delete()
        User.objects.all().delete()

    def test_status_and_template(self):
        response = self.client.get("/members/board/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "board/main.html")

    def test_common_data(self):
        response = self.client.get("/members/board/")
        self.assertIn("partners_qs", response.context)
        self.assertIn("partners_json", response.context)
        self.assertIn("seo_title", response.context)
        self.assertIn("seo_description", response.context)
        self.assertIn("seo_canonical_url", response.context)
        self.assertIn("seo_og_image", response.context)

    def test_members_context(self):
        response = self.client.get("/members/board/")

        self.assertIn("members", response.context)

        members = response.context["members"]
        self.assertIsInstance(members, list)
        self.assertTrue(
            any(
                m["first_name"] == self.ut_board.user.first_name
                and m["last_name"] == self.ut_board.user.last_name
                for m in members
            )
        )

        member = next(
            m
            for m in members
            if m["first_name"] == self.ut_board.user.first_name
            and m["last_name"] == self.ut_board.user.last_name
        )

        self.assertIsInstance(member["role_display"], str)
        self.assertTrue(member["role_display"] == self.ut_board.role_display)

        self.assertIsInstance(member["profile"], UserProfile)

        self.assertIsInstance(member["first_name"], str)
        self.assertIsInstance(member["last_name"], str)

        self.assertTrue(member["first_name"] == self.user.first_name)
        self.assertTrue(member["last_name"] == self.user.last_name)

        self.assertIsInstance(member["other_teams"], list)
        self.assertIn(self.ut_testteam, member["other_teams"])

    def test_member_without_profile_has_an_initials_avatar(self):
        member = User.objects.create(
            username="no-profile",
            first_name="No",
            last_name="Profile",
        )
        UserTeam.objects.create(user=member, team=self.board, role="MEMBER")

        response = self.client.get("/members/board/")

        self.assertContains(response, 'aria-label="Photo non renseignée pour No Profile"')
        self.assertContains(response, "NP")
        self.assertNotContains(response, 'src="/uploads/"')
        self.assertNotContains(response, "Créer le profil")

    def test_profile_description_is_sanitized_before_rendering(self):
        self.up.description = (
            "<script>alert(1)</script><strong>Biographie sûre</strong>"
        )
        self.up.save()

        response = self.client.get("/members/board/")

        self.assertContains(response, "<strong>Biographie sûre</strong>")
        self.assertNotContains(response, "alert(1)")

    def test_editor_can_open_prefilled_profile_creation_form(self):
        member = User.objects.create(
            username="profile-editor-target",
            first_name="Profile",
            last_name="Missing",
        )
        UserTeam.objects.create(user=member, team=self.board, role="MEMBER")
        editor = User.objects.create_user(
            username="profile-editor",
            is_staff=True,
        )
        editor.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="members",
                codename="add_userprofile",
            )
        )
        self.client.force_login(editor)

        response = self.client.get("/members/board/")
        profile_url = reverse("admin:members_userprofile_add")
        self.assertContains(response, "Créer le profil")
        self.assertContains(response, f'href="{profile_url}?user={member.pk}"')

        form_response = self.client.get(f"{profile_url}?user={member.pk}")
        self.assertEqual(form_response.status_code, 200)
        self.assertContains(
            form_response,
            f'<option value="{member.pk}" selected>{member.username}</option>',
        )


class MembersMembersViewTest(TestCase):
    def setUp(self):
        self.board = Team.objects.create(name="Bureau")
        self.team = Team.objects.create(name="TestTeam")
        self.user = User.objects.create(
            username="testuser",
            first_name="testfirstname",
            last_name="testlastname",
        )
        self.ut_testteam = UserTeam.objects.create(
            user=self.user,
            team=self.team,
            role="MEMBER",
        )
        self.up = UserProfile.objects.create(
            user=self.user,
            picture="fake_picture.jpg",
            description="test_description",
        )

    def tearDown(self):
        UserProfile.objects.all().delete()
        UserTeam.objects.all().delete()
        Team.objects.all().delete()
        User.objects.all().delete()

    def test_status_and_template(self):
        response = self.client.get("/members/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "members/main.html")

    def test_common_data(self):
        response = self.client.get("/members/")
        self.assertIn("partners_qs", response.context)
        self.assertIn("partners_json", response.context)
        self.assertIn("seo_title", response.context)
        self.assertIn("seo_description", response.context)
        self.assertIn("seo_canonical_url", response.context)
        self.assertIn("seo_og_image", response.context)

    def test_teams_context(self):
        response = self.client.get("/members/")

        self.assertIn("teams", response.context)

        teams = response.context["teams"]
        self.assertIsInstance(teams, list)
        self.assertTrue(any(t["name"] == self.ut_testteam.team.name for t in teams))

        test_team = next(t for t in teams if t["name"] == self.ut_testteam.team.name)

        self.assertIsInstance(test_team["members"], list)
        for m in test_team["members"]:
            self.assertIsInstance(m["role_display"], str)
            self.assertTrue(m["role_display"] == self.ut_testteam.role_display)

            self.assertIsInstance(m["profile"], UserProfile)

            self.assertIsInstance(m["first_name"], str)
            self.assertIsInstance(m["last_name"], str)

            self.assertTrue(m["first_name"] == self.user.first_name)
            self.assertTrue(m["last_name"] == self.user.last_name)

    def test_member_profile_without_picture_has_an_initials_avatar(self):
        member = User.objects.create(
            username="no-picture",
            first_name="No",
            last_name="Picture",
        )
        UserProfile.objects.create(user=member, description="Biographie")
        UserTeam.objects.create(user=member, team=self.team, role="MEMBER")

        response = self.client.get("/members/")

        self.assertContains(
            response,
            'aria-label="Photo non renseignée pour No Picture"',
        )
        self.assertContains(response, "NP")
        self.assertNotContains(response, 'src="/uploads/"')


class DefaultBoardBiosTest(TestCase):
    def test_seed_only_fills_empty_matching_profiles(self):
        user_with_empty_bio = User.objects.create(
            username="tom-laurens",
            first_name="Tom",
            last_name="Laurens",
        )
        empty_profile = UserProfile.objects.create(user=user_with_empty_bio)

        user_with_existing_bio = User.objects.create(
            username="daria-ezhova",
            first_name="Daria",
            last_name="Ezhova",
        )
        existing_profile = UserProfile.objects.create(
            user=user_with_existing_bio,
            description="Bio déjà renseignée",
        )

        seed_missing_board_bios(sender=None)

        empty_profile.refresh_from_db()
        existing_profile.refresh_from_db()
        self.assertIn("SkiUTT", empty_profile.description)
        self.assertEqual(existing_profile.description, "Bio déjà renseignée")


class MemberAdminWorkflowTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(self.admin_user)

    def test_team_admin_can_manage_members_inline(self):
        team = Team.objects.create(name="Commission test")
        response = self.client.get(
            reverse("admin:members_team_change", args=[team.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="userteam_set-0-user"')
        self.assertContains(response, 'name="userteam_set-0-role"')

    def test_user_admin_can_manage_member_profile_inline(self):
        user = User.objects.create(
            username="member",
            first_name="Membre",
            last_name="Test",
        )
        response = self.client.get(
            reverse("admin:auth_user_change", args=[user.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="userprofile-0-picture"')
        self.assertContains(response, 'name="userprofile-0-description"')
        self.assertContains(response, 'name="userteam_set-0-team"')
        self.assertContains(response, 'name="userteam_set-0-role"')

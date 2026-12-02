from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Membership, Role, Tag, User
from apps.audit.models import AuditEvent
from apps.core.testing import (
    TEST_PASSWORD,
    complete_setup,
    first_church,
    make_administrator,
    make_user,
)


def edit_data(user, **overrides):
    data = {
        "username": user.username,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "is_active": "on" if user.is_active else "",
        "role": getattr(user.role_in(first_church()), "pk", ""),
        "tags": [tag.pk for tag in user.tags_in(first_church())],
    }
    data.update(overrides)
    return {key: value for key, value in data.items() if value != ""}


class UserPagesPermissionTests(TestCase):
    def test_plain_user_is_refused(self):
        self.client.force_login(make_user())
        target = make_user()
        for url in (
            reverse("accounts:user_list"),
            reverse("accounts:user_create"),
            reverse("accounts:user_update", kwargs={"pk": target.pk}),
            reverse("accounts:user_password", kwargs={"pk": target.pk}),
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_view_permission_alone_shows_the_list_without_edit_buttons(self):
        self.client.force_login(make_user(perms=["accounts.view_user"]))
        response = self.client.get(reverse("accounts:user_list"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Add user")


class UserListTests(TestCase):
    def setUp(self):
        self.admin = make_administrator(username="boss")
        self.client.force_login(self.admin)
        make_user(username="ana", first_name="Ana")
        make_user(username="ben", is_active=False)

    def usernames(self, **params):
        response = self.client.get(reverse("accounts:user_list"), params)
        return [u.username for u in response.context["object_list"]]

    def test_status_filter(self):
        self.assertEqual(self.usernames(), ["ana", "boss"])
        self.assertEqual(self.usernames(status="inactive"), ["ben"])
        self.assertEqual(self.usernames(status="all"), ["ana", "ben", "boss"])

    def test_search(self):
        self.assertEqual(self.usernames(q="Ana"), ["ana"])


class UserCreateTests(TestCase):
    def test_creates_user_with_a_role_and_tags_and_audits(self):
        admin = make_administrator()
        self.client.force_login(admin)
        team = Role.objects.get(church=first_church(), key="viewer")
        vocals = Tag.objects.get(church=first_church(), name="Vocals")
        response = self.client.post(
            reverse("accounts:user_create"),
            {
                "username": "treasurer",
                "first_name": "Tess",
                "last_name": "Cruz",
                "email": "tess@example.com",
                "password1": TEST_PASSWORD,
                "password2": TEST_PASSWORD,
                "role": team.pk,
                "tags": [vocals.pk],
            },
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        user = User.objects.get(username="treasurer")
        self.assertEqual(user.role_in(first_church()), team)
        self.assertEqual(list(user.tags_in(first_church())), [vocals])
        self.assertTrue(user.check_password(TEST_PASSWORD))
        event = AuditEvent.objects.get(action=AuditEvent.Action.CREATED)
        self.assertEqual(event.changes["System Role"], ["", "Viewer"])
        self.assertEqual(event.changes["Ministries"], ["", "Vocals"])
        self.assertNotIn("Password", event.changes)


class UserUpdateTests(TestCase):
    def setUp(self):
        self.admin = make_administrator()
        self.client.force_login(self.admin)

    def url(self, user):
        return reverse("accounts:user_update", kwargs={"pk": user.pk})

    def test_changes_the_role_and_keeps_plain_groups(self):
        other_group = Group.objects.create(name="Legacy group")
        user = make_user(role="viewer")
        user.groups.add(other_group)
        office = Role.objects.get(church=first_church(), key="schedule_viewer")
        response = self.client.post(self.url(user), edit_data(user, role=office.pk))
        self.assertRedirects(response, reverse("accounts:user_list"))
        self.assertEqual(user.role_in(first_church()), office)
        self.assertIn(other_group, user.groups.all())
        event = AuditEvent.objects.get()
        self.assertEqual(event.changes["System Role"], ["Viewer", "Schedule Viewer"])

    def test_no_role_makes_a_church_member(self):
        user = make_user(role="viewer")
        self.client.post(self.url(user), edit_data(user, role=""))
        self.assertIsNone(user.role_in(first_church()))
        self.assertTrue(Membership.objects.filter(user=user, is_active=True).exists())

    def test_the_administrator_gives_label_tags(self):
        user = make_user(role="editor")
        pastor = Tag.objects.get(church=first_church(), name="Pastor")
        page = self.client.get(self.url(user))
        self.assertContains(page, "Pastor")
        self.client.post(self.url(user), edit_data(user, tags=[pastor.pk]))
        self.assertEqual(list(user.tags_in(first_church())), [pastor])
        event = AuditEvent.objects.get()
        self.assertEqual(event.changes["Ministries"], ["", "Pastor"])

    def test_the_role_field_offers_the_levels_and_no_role(self):
        page = self.client.get(self.url(make_user()))
        field = page.context["form"].fields["role"]
        self.assertEqual(
            [role.key for role in field.queryset],
            [
                "administrator",
                "scheduler_editor",
                "scheduler",
                "editor",
                "schedule_viewer",
                "viewer",
            ],
        )
        self.assertContains(page, "No role: a church member")

    def test_deactivates_another_user(self):
        user = make_user()
        self.client.post(self.url(user), edit_data(user, is_active=""))
        user.refresh_from_db()
        self.assertFalse(user.is_active)

    def test_cannot_deactivate_self(self):
        make_administrator()  # so the last-administrator rule isn't the reason
        response = self.client.post(
            self.url(self.admin), edit_data(self.admin, is_active="")
        )
        self.assertContains(response, "deactivate your own account")
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_last_administrator_keeps_the_role(self):
        response = self.client.post(
            self.url(self.admin), edit_data(self.admin, role="")
        )
        self.assertContains(response, "only active administrator")
        self.assertEqual(self.admin.role_in(first_church()).key, "administrator")

    def test_administrator_role_can_move_when_another_exists(self):
        make_administrator()
        response = self.client.post(
            self.url(self.admin), edit_data(self.admin, role="")
        )
        # The editor just gave up their own access, so don't follow the redirect.
        self.assertRedirects(
            response, reverse("accounts:user_list"), fetch_redirect_response=False
        )
        self.assertIsNone(self.admin.role_in(first_church()))


class EditingSomeoneElseTests(TestCase):
    """The page about someone else is still the signed-in person's page."""

    def setUp(self):
        complete_setup()
        self.admin = make_administrator(
            first_name="Uma", last_name="Admin", theme="dark"
        )
        self.person = make_user(
            role="viewer", first_name="Ben", last_name="Cruz", theme="light"
        )
        self.client.force_login(self.admin)

    def page(self, person):
        return self.client.get(
            reverse("accounts:user_update", kwargs={"pk": person.pk})
        )

    def test_the_header_names_the_person_signed_in(self):
        page = self.page(self.person)
        self.assertEqual(page.context["user"], self.admin)
        self.assertEqual(page.context["object"], self.person)
        self.assertContains(page, "data-account-name>Uma Admin<")
        self.assertNotContains(page, "data-account-name>Ben Cruz<")

    def test_edit_profile_holds_their_own_name(self):
        """It saves to the account signed in, so anyone else's name in it
        would rename them."""
        page = self.page(self.person)
        self.assertContains(page, 'id="acct-first" name="first_name" value="Uma"')
        self.assertContains(page, 'id="acct-last" name="last_name" value="Admin"')

    def test_light_or_dark_is_their_own(self):
        self.assertContains(self.page(self.person), 'var choice = "dark"')

    def test_the_form_is_still_about_the_other_person(self):
        form = self.page(self.person).context["form"]
        self.assertEqual(form["first_name"].value(), "Ben")

    def test_a_form_sent_back_keeps_the_signed_in_person(self):
        url = reverse("accounts:user_update", kwargs={"pk": self.person.pk})
        page = self.client.post(url, edit_data(self.person, username="bad name!"))
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.context["user"], self.admin)

    def test_others_can_be_removed_from_the_church_but_not_oneself(self):
        remove = reverse("accounts:user_remove", kwargs={"pk": self.person.pk})
        page = self.page(self.person)
        self.assertContains(page, f'action="{remove}" data-confirm="Ben Cruz loses')
        own = reverse("accounts:user_remove", kwargs={"pk": self.admin.pk})
        self.assertNotContains(self.page(self.admin), f'action="{own}"')


class UserSetPasswordTests(TestCase):
    def test_sets_password_without_logging_it(self):
        admin = make_administrator()
        self.client.force_login(admin)
        user = make_user()
        response = self.client.post(
            reverse("accounts:user_password", kwargs={"pk": user.pk}),
            {
                "new_password1": "Another-pass-9911",
                "new_password2": "Another-pass-9911",
            },
        )
        self.assertRedirects(response, reverse("accounts:user_list"))
        user.refresh_from_db()
        self.assertTrue(user.check_password("Another-pass-9911"))
        event = AuditEvent.objects.get()
        self.assertNotIn("Another-pass-9911", str(event.changes))

"""Temporary Admin Access (decision 0020): an Administrator lends most of
their access to one Editor, until they turn it off."""

import datetime

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import admin_access, roles
from apps.accounts.memberships import is_last_administrator
from apps.accounts.models import Membership, Role
from apps.audit.models import AuditEvent
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_church,
    make_user,
)

ON_BUTTON = "Turn on Admin access"
OFF_BUTTON = "Turn off Admin access"
BANNER = "You have Admin access."


def toggle_url(user):
    return reverse("accounts:user_admin_access", kwargs={"pk": user.pk})


def edit_url(user):
    return reverse("accounts:user_update", kwargs={"pk": user.pk})


def membership_of(user, church=None):
    return Membership.objects.get(user=user, church=church or first_church())


def again(user, church=None):
    """``user`` as their next request in ``church`` would see them."""
    user = get_user_model().objects.get(pk=user.pk)
    user.current_church = church or first_church()
    return user


class AdminAccessTestCase(TestCase):
    def setUp(self):
        complete_setup()
        self.admin = make_administrator()
        self.editor = make_user(role="editor", first_name="Ana", last_name="Cruz")

    def lend(self, user=None):
        admin_access.lend(membership_of(user or self.editor), self.admin)

    def end(self, user=None):
        admin_access.end(membership_of(user or self.editor), self.admin)

    def save_user(self, user, **overrides):
        data = {
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "is_active": "on",
            "role": user.role_in(first_church()).pk,
            **overrides,
        }
        self.client.force_login(self.admin)
        return self.client.post(
            edit_url(user), {k: v for k, v in data.items() if v is not None}
        )


class WhoTests(AdminAccessTestCase):
    """1. Editors, and people with Scheduler and Editor."""

    def test_only_roles_with_the_permission_may_be_lent_it(self):
        allowed = {"editor", "scheduler_editor"}
        for key in roles.LEVEL_KEYS:
            with self.subTest(key):
                self.assertEqual(
                    admin_access.may_be_lent(membership_of(make_user(role=key))),
                    key in allowed,
                )
        self.assertFalse(admin_access.may_be_lent(membership_of(make_user())))

    def test_inactive_people_and_superusers_are_not_lent_it(self):
        inactive = make_user(role="editor", is_active=False)
        superuser = make_user(role="editor", is_superuser=True)
        left = make_user(role="editor")
        Membership.objects.filter(user=left).update(is_active=False)
        for user in (inactive, superuser, left):
            self.assertFalse(admin_access.may_be_lent(membership_of(user)))

    def test_lending_it_to_anyone_else_is_refused(self):
        for key in ("scheduler", "viewer", "administrator"):
            with self.subTest(key):
                with self.assertRaises(admin_access.AdminAccessRefused):
                    self.lend(make_user(role=key))

    def test_the_card_shows_only_for_people_who_may_be_lent_it(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(edit_url(self.editor)), ON_BUTTON)
        both = make_user(role="scheduler_editor")
        self.assertContains(self.client.get(edit_url(both)), ON_BUTTON)
        for other in (make_user(role="scheduler"), make_user(), self.admin):
            page = self.client.get(edit_url(other))
            self.assertNotContains(page, "Temporary Admin access")


class TurningOnAndOffTests(AdminAccessTestCase):
    """2, 6 and 7. An Administrator turns it on at once on the Editor's page,
    and it stays on until they turn it off."""

    def test_on_then_off(self):
        self.client.force_login(self.admin)
        page = self.client.post(toggle_url(self.editor), {"turn": "on"}, follow=True)
        self.assertRedirects(page, edit_url(self.editor))
        self.assertContains(page, "Ana Cruz has Admin access until you turn it off.")
        self.assertContains(page, OFF_BUTTON)
        self.assertNotContains(page, ON_BUTTON)
        self.assertTrue(again(self.editor).has_perm("occasions.approve_occasion"))

        page = self.client.post(toggle_url(self.editor), {"turn": "off"}, follow=True)
        self.assertContains(page, "Admin access is off for Ana Cruz.")
        self.assertContains(page, ON_BUTTON)
        self.assertFalse(again(self.editor).has_perm("occasions.approve_occasion"))

    def test_it_has_no_end_date(self):
        self.lend()
        years_ago = timezone.now() - datetime.timedelta(days=2000)
        Membership.objects.filter(user=self.editor).update(admin_access_since=years_ago)
        self.assertTrue(again(self.editor).has_perm("occasions.approve_occasion"))

    def test_turning_it_off_takes_effect_on_the_next_page(self):
        self.lend()
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(reverse("audit:log")).status_code, 200)
        self.end()
        self.assertEqual(self.client.get(reverse("audit:log")).status_code, 403)

    def test_they_are_an_editor_again_with_exactly_what_they_had(self):
        before = again(self.editor).get_all_permissions()
        self.lend()
        self.assertGreater(again(self.editor).get_all_permissions(), before)
        self.end()
        self.assertEqual(again(self.editor).get_all_permissions(), before)
        self.assertEqual(self.editor.role_in(first_church()).key, "editor")

    def test_a_get_changes_nothing(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(toggle_url(self.editor)).status_code, 405)
        self.assertIsNone(admin_access.holder(first_church()))

    def test_only_people_who_manage_users_turn_it_on_or_off(self):
        for key in ("scheduler_editor", "scheduler", "editor", "viewer"):
            with self.subTest(key):
                self.client.force_login(make_user(role=key))
                answer = self.client.post(toggle_url(self.editor), {"turn": "on"})
                self.assertEqual(answer.status_code, 403)
        self.client.logout()
        self.client.post(toggle_url(self.editor), {"turn": "on"})
        self.assertIsNone(admin_access.holder(first_church()))

    def test_a_superuser_can_turn_it_on(self):
        self.client.force_login(make_user(is_superuser=True))
        self.client.post(toggle_url(self.editor), {"turn": "on"})
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)

    def test_every_on_and_off_is_in_the_audit_trail_and_their_history(self):
        self.client.force_login(self.admin)
        self.client.post(toggle_url(self.editor), {"turn": "on"})
        self.client.post(toggle_url(self.editor), {"turn": "off"})
        # Turning off what is already off records nothing.
        self.client.post(toggle_url(self.editor), {"turn": "off"})
        events = AuditEvent.objects.filter(
            object_id=str(self.editor.pk), changes__has_key=admin_access.AUDIT_LABEL
        ).order_by("pk")
        self.assertEqual(
            [event.changes[admin_access.AUDIT_LABEL] for event in events],
            [["", "On"], ["On", ""]],
        )
        for event in events:
            self.assertEqual(event.actor, self.admin)
            self.assertEqual(event.church, first_church())
        page = self.client.get(edit_url(self.editor))
        self.assertContains(page, "Temporary Admin access: none → On")
        self.assertContains(page, "Temporary Admin access: On → none")


class WhatTheyCanDoTests(AdminAccessTestCase):
    """3 and 4. Everything the Administrator can, except users and roles, and
    the church's settings and Modules. They may see the Audit Trail."""

    NEVER = {
        "accounts.view_user",
        "accounts.add_user",
        "accounts.change_user",
        "accounts.view_role",
        "church.change_churchprofile",
    }

    def setUp(self):
        super().setUp()
        self.lend()

    def test_exactly_the_administrators_permissions_but_those(self):
        self.assertEqual(
            again(self.editor).get_all_permissions(),
            again(self.admin).get_all_permissions() - self.NEVER,
        )

    def test_a_new_permission_about_people_is_never_lent_by_accident(self):
        """If this fails, a permission was added to accounts or church.
        Decide whether to lend it, and add it here or to NEVER_LENT."""
        lent = {
            name
            for name in roles.lent_permission_names()
            if name.split(".")[0] in ("accounts", "church", "audit")
        }
        self.assertEqual(
            lent,
            {
                "accounts.hold_admin_access",
                "accounts.set_team_tags",
                "accounts.view_tag",
                "accounts.add_tag",
                "accounts.change_tag",
                "audit.view_auditevent",
                "church.change_church_page",
            },
        )

    def test_pages_they_open(self):
        self.client.force_login(self.editor)
        for name in (
            "occasions:list",
            "occasions:create",
            "occasions:requests",
            "worship:service_create",
            "announcements:create",
            "audit:log",
        ):
            with self.subTest(name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_pages_they_do_not_open(self):
        self.client.force_login(self.editor)
        church = reverse("church:settings", kwargs={"section": "details"})
        modules = reverse("church:settings", kwargs={"section": "modules"})
        homepage = reverse("church:settings", kwargs={"section": "homepage"})
        for url in (
            reverse("accounts:user_list"),
            reverse("accounts:user_create"),
            reverse("accounts:user_batch"),
            reverse("accounts:user_add_existing"),
            reverse("accounts:role_list"),
            reverse("accounts:permission_matrix"),
            edit_url(self.admin),
            edit_url(self.editor),
            reverse("accounts:user_password", kwargs={"pk": self.admin.pk}),
            church,
            modules,
            homepage,
            reverse("songs:church_spotify"),
        ):
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_they_cannot_get_around_the_limits(self):
        """Not an Administrator, not for others, not against the Admin."""
        self.client.force_login(self.editor)
        administrator = Role.objects.get(church=first_church(), key="administrator")
        other = make_user(role="editor")
        for url, data in (
            (edit_url(self.editor), {"role": administrator.pk}),
            (edit_url(self.admin), {"is_active": ""}),
            (toggle_url(self.editor), {"turn": "off"}),
            (toggle_url(other), {"turn": "on"}),
            (reverse("accounts:user_remove", kwargs={"pk": self.admin.pk}), {}),
            (reverse("accounts:user_welcome", kwargs={"pk": self.admin.pk}), {}),
            (
                reverse("accounts:user_password", kwargs={"pk": self.admin.pk}),
                {"new_password1": "x8-Grace-99", "new_password2": "x8-Grace-99"},
            ),
            (
                reverse("church:settings", kwargs={"section": "modules"}),
                {"disabled_modules": []},
            ),
        ):
            with self.subTest(url):
                self.assertEqual(self.client.post(url, data).status_code, 403)
        self.assertEqual(self.editor.role_in(first_church()).key, "editor")
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)
        self.assertEqual(self.admin.role_in(first_church()).key, "administrator")

    def test_they_edit_the_church_page(self):
        church = first_church()
        page_url = reverse("churches:home", kwargs={"slug": church.slug})
        self.client.force_login(self.editor)
        page = self.client.get(page_url)
        self.assertTrue(page.context["can_edit"])
        answer = self.client.post(
            reverse("church:profile_edit"),
            {
                "part": "all",
                "details-name": "Grace Fellowship",
                "details-address": "12 Example Street",
                "details-phone": "+63 900 000 0000",
                "details-email": "office@example.org",
                "homepage-about": "Saved by the person standing in.",
            },
        )
        self.assertEqual(answer.status_code, 302)
        church.refresh_from_db()
        self.assertEqual(church.about, "Saved by the person standing in.")
        # What they do is under their own name.
        self.assertTrue(AuditEvent.objects.filter(actor=self.editor).exists())

    def test_the_sidebar_has_the_church_page_but_not_add_church(self):
        self.client.force_login(self.editor)
        page = self.client.get(reverse("home"))
        self.assertContains(page, "Edit church page")
        self.assertNotContains(page, "Add church")
        self.assertContains(page, "All Bookings")
        self.assertNotContains(page, "System Roles")

    def test_an_editor_without_it_edits_no_church_page(self):
        self.end()
        self.client.force_login(self.editor)
        self.assertEqual(
            self.client.post(reverse("church:profile_edit"), {}).status_code, 403
        )
        self.assertNotContains(self.client.get(reverse("home")), "Edit church page")

    def test_they_hear_of_new_booking_requests(self):
        approvers = roles.users_with_perm(first_church(), "occasions.approve_occasion")
        self.assertIn(self.editor, approvers)
        self.end()
        self.assertNotIn(self.editor, approvers.all())
        self.assertIn(self.admin, approvers.all())

    def test_code_without_a_request_never_lends_the_rest(self):
        for name in self.NEVER:
            with self.subTest(name):
                self.assertNotIn(
                    self.editor, roles.users_with_perm(first_church(), name)
                )

    def test_they_are_not_an_administrator(self):
        self.assertFalse(roles.is_administrator(self.editor, first_church()))
        self.assertTrue(is_last_administrator(self.admin, first_church()))

    def test_the_administrator_keeps_everything(self):
        self.assertTrue(again(self.admin).has_perm("accounts.change_user"))
        self.assertTrue(again(self.admin).has_perm("occasions.approve_occasion"))

    def test_only_in_this_church(self):
        other = make_church("Hope Chapel")
        role = Role.objects.get(church=other, key="editor")
        Membership.objects.create(user=self.editor, church=other, role=role)
        self.assertFalse(
            again(self.editor, other).has_perm("occasions.approve_occasion")
        )
        self.assertNotIn(
            self.editor, roles.users_with_perm(other, "occasions.approve_occasion")
        )
        self.assertIsNone(admin_access.holder(other))

    def test_an_administrator_elsewhere_cannot_turn_it_off(self):
        other = make_church("Hope Chapel")
        self.client.force_login(make_user(role="administrator", church=other))
        answer = self.client.post(toggle_url(self.editor), {"turn": "off"})
        self.assertEqual(answer.status_code, 404)
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)


class OneAtATimeTests(AdminAccessTestCase):
    """5. One person per church."""

    def setUp(self):
        super().setUp()
        self.lend()
        self.second = make_user(role="scheduler_editor", first_name="Ben")

    def test_a_second_person_is_refused_until_the_first_is_off(self):
        self.client.force_login(self.admin)
        page = self.client.get(edit_url(self.second))
        self.assertContains(page, "Ana Cruz has Admin access now.")
        self.assertContains(page, edit_url(self.editor))
        self.assertNotContains(page, ON_BUTTON)
        page = self.client.post(toggle_url(self.second), {"turn": "on"}, follow=True)
        self.assertContains(page, "Turn theirs off first.")
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)
        self.end()
        self.client.post(toggle_url(self.second), {"turn": "on"})
        self.assertEqual(admin_access.holder(first_church()).user, self.second)

    def test_turning_it_on_again_for_the_same_person_changes_nothing(self):
        since = membership_of(self.editor).admin_access_since
        self.lend()
        self.assertEqual(membership_of(self.editor).admin_access_since, since)

    def test_the_database_allows_one_too(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Membership.objects.filter(user=self.second).update(
                admin_access_since=timezone.now()
            )

    def test_each_church_has_its_own(self):
        other = make_church("Hope Chapel")
        theirs = make_user(role="editor", church=other)
        admin_access.lend(membership_of(theirs, other), self.admin)
        self.assertEqual(admin_access.holder(other).user, theirs)
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)


class RoleChangeTests(AdminAccessTestCase):
    """Losing the role, the account or the place in the church ends it, so it
    never comes back by itself and never blocks the next person."""

    def setUp(self):
        super().setUp()
        self.lend()

    def role(self, key):
        return Role.objects.get(church=first_church(), key=key).pk

    def test_a_role_that_cannot_hold_it_ends_it_for_good(self):
        self.save_user(self.editor, role=self.role("viewer"))
        self.assertFalse(admin_access.is_on(self.editor, first_church()))
        event = AuditEvent.objects.filter(object_id=str(self.editor.pk)).first()
        self.assertEqual(event.changes[admin_access.AUDIT_LABEL], ["On", ""])
        self.save_user(self.editor, role=self.role("editor"))
        self.assertFalse(again(self.editor).has_perm("occasions.approve_occasion"))

    def test_becoming_an_administrator_ends_it(self):
        self.save_user(self.editor, role=self.role("administrator"))
        self.assertFalse(admin_access.is_on(self.editor, first_church()))
        self.assertTrue(again(self.editor).has_perm("accounts.change_user"))

    def test_moving_to_scheduler_and_editor_keeps_it(self):
        self.save_user(self.editor, role=self.role("scheduler_editor"))
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)

    def test_saving_other_details_keeps_it(self):
        self.save_user(self.editor, first_name="Anna")
        self.assertEqual(admin_access.holder(first_church()).user, self.editor)

    def test_deactivating_the_account_ends_it(self):
        self.save_user(self.editor, is_active=None)
        self.assertFalse(admin_access.is_on(self.editor, first_church()))
        self.lend(make_user(role="editor"))

    def test_removing_them_from_the_church_ends_it_and_records_it(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("accounts:user_remove", kwargs={"pk": self.editor.pk}))
        event = AuditEvent.objects.filter(object_id=str(self.editor.pk)).first()
        self.assertEqual(event.changes[admin_access.AUDIT_LABEL], ["On", ""])
        self.lend(make_user(role="editor"))

    def test_a_role_changed_any_other_way_gives_no_access_and_blocks_nobody(self):
        Membership.objects.filter(user=self.editor).update(role=self.role("viewer"))
        self.assertFalse(again(self.editor).has_perm("occasions.approve_occasion"))
        self.assertNotIn(
            self.editor,
            roles.users_with_perm(first_church(), "occasions.approve_occasion"),
        )
        self.assertIsNone(admin_access.holder(first_church()))
        second = make_user(role="editor")
        self.lend(second)
        self.assertEqual(admin_access.holder(first_church()).user, second)


class SeeingItTests(AdminAccessTestCase):
    """8. A banner without a date, and a label on the Users list."""

    def test_the_banner_shows_to_them_only_while_it_is_on(self):
        self.client.force_login(self.editor)
        self.assertNotContains(self.client.get(reverse("home")), BANNER)
        self.lend()
        for name in ("home", "songs:list", "occasions:list"):
            with self.subTest(name):
                page = self.client.get(reverse(name))
                self.assertContains(page, BANNER)
                self.assertNotContains(page, "Admin access until")
        self.end()
        self.assertNotContains(self.client.get(reverse("home")), BANNER)

    def test_nobody_else_sees_the_banner(self):
        self.lend()
        for user in (self.admin, make_user(role="editor"), make_user()):
            self.client.force_login(user)
            self.assertNotContains(self.client.get(reverse("home")), BANNER)

    def test_the_label_on_the_users_list(self):
        self.client.force_login(self.admin)
        url = reverse("accounts:user_list")
        self.assertNotContains(self.client.get(url), "Admin access")
        self.lend()
        self.assertContains(self.client.get(url), ">Admin access</span>", count=1)

    def test_the_roles_page_says_who_has_it(self):
        self.client.force_login(self.admin)
        url = reverse("accounts:role_list")
        self.assertNotContains(self.client.get(url), "On: Ana Cruz")
        self.lend()
        self.assertContains(self.client.get(url), "On: Ana Cruz")

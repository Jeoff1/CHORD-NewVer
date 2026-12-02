"""System Roles (decision 0016): five fixed levels, each holding every
permission of the levels below it; church members hold their own
permissions with no role."""

import html
import re

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from apps.accounts import roles
from apps.accounts.models import Membership, Role
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_church,
    make_user,
)


def held(key, church=None):
    role = Role.objects.get(church=church or first_church(), key=key)
    return {f"{p.content_type.app_label}.{p.codename}" for p in role.permissions.all()}


class LevelsTests(TestCase):
    def test_every_church_has_the_five_levels_in_order(self):
        for church in (first_church(), make_church("Hope Chapel")):
            self.assertEqual(
                list(
                    Role.objects.filter(church=church)
                    .order_by("rank")
                    .values_list("key", "title")
                ),
                [
                    ("administrator", "Administrator"),
                    ("editor", "Editor"),
                    ("scheduler", "Scheduler"),
                    ("schedule_viewer", "Schedule Viewer"),
                    ("viewer", "Viewer"),
                ],
            )

    def test_each_level_holds_everything_below_it(self):
        ladder = [key for key, _, _ in roles.LEVELS]
        for higher, lower in zip(ladder, ladder[1:], strict=False):
            with self.subTest(higher=higher, lower=lower):
                self.assertLessEqual(held(lower), held(higher))
                self.assertNotEqual(held(lower), held(higher))

    def test_the_administrator_has_every_managed_permission(self):
        self.assertEqual(
            held("administrator"),
            {
                f"{p.content_type.app_label}.{p.codename}"
                for p in roles.managed_permissions()
            },
        )

    def test_each_level_holds_exactly_what_the_code_says(self):
        for key in ("editor", "scheduler", "schedule_viewer", "viewer"):
            with self.subTest(key=key):
                self.assertEqual(held(key), set(roles.level_permission_names(key)))

    def test_the_brief_of_each_level(self):
        editor, scheduler = held("editor"), held("scheduler")
        # The Editor plans, confirms with the final say, handles occasions
        # and keeps the Tags.
        for name in (
            "worship.add_worshipservice",
            "worship.change_theme",
            "worship.finalize_lineup",
            "songs.change_song",
            "occasions.approve_occasion",
            "accounts.add_tag",
        ):
            self.assertIn(name, editor)
            self.assertNotIn(name, scheduler)
        # The Scheduler rosters, posts announcements, records attendance and
        # adds chord sheets that are approved at once.
        for name in (
            "teams.add_assignment",
            "accounts.set_team_tags",
            "announcements.add_announcement",
            "songs.add_chordsheet",
            "songs.approve_chordsheet",
            "worship.view_all_lineups",
        ):
            self.assertIn(name, scheduler)
            self.assertNotIn(name, held("schedule_viewer"))
        self.assertIn("worship.record_attendance", held("schedule_viewer"))
        self.assertNotIn("worship.record_attendance", held("viewer"))
        # Users, settings and Modules stay with the Administrator.
        for name in ("accounts.change_user", "church.change_churchprofile"):
            self.assertNotIn(name, editor)

    def test_managed_permissions_are_only_declared_chord_permissions(self):
        names = {
            f"{p.content_type.app_label}.{p.codename}"
            for p in roles.managed_permissions()
        }
        self.assertIn("church.change_churchprofile", names)
        self.assertIn("audit.view_auditevent", names)
        self.assertIn("accounts.add_user", names)
        self.assertIn("accounts.view_role", names)
        # Fixed levels: nobody adds, changes or deletes a role.
        self.assertNotIn("accounts.add_role", names)
        self.assertNotIn("accounts.change_role", names)
        self.assertNotIn("accounts.delete_role", names)
        # Users are deactivated, never deleted; framework tables aren't shown.
        self.assertNotIn("accounts.delete_user", names)
        self.assertNotIn("sessions.view_session", names)
        self.assertNotIn("church.add_churchprofile", names)


class SyncLevelsTests(TestCase):
    def test_a_level_changed_in_the_database_is_set_back(self):
        viewer = Role.objects.get(church=first_church(), key="viewer")
        audit = Permission.objects.get(codename="view_auditevent")
        viewer.permissions.add(audit)
        viewer.permissions.remove(Permission.objects.get(codename="view_lineup"))
        viewer.title = "Musician"
        viewer.save()
        roles.sync_levels()
        viewer.refresh_from_db()
        self.assertEqual(viewer.title, "Viewer")
        self.assertEqual(held("viewer"), set(roles.level_permission_names("viewer")))

    def test_the_administrator_regains_any_removed_permission(self):
        administrator = Role.objects.get(church=first_church(), key="administrator")
        administrator.permissions.clear()
        roles.sync_levels()
        self.assertEqual(
            administrator.permissions.count(), roles.managed_permissions().count()
        )


class BookingWordingTests(TestCase):
    """People see Occasions as bookings (owner, 29 Nov and 2 Dec 2026)."""

    def test_the_pages_about_roles_say_bookings(self):
        complete_setup()
        self.client.force_login(make_administrator())
        for name in (
            "user_create",
            "user_add_existing",
            "user_batch",
            "role_list",
            "permission_matrix",
        ):
            with self.subTest(page=name):
                page = self.client.get(reverse(f"accounts:{name}")).content.decode()
                notes = " ".join(re.findall(r'data-note="([^"]*)"', page))
                body = re.sub(r"(?s)<(script|style).*?</>", " ", page)
                words = html.unescape(notes + re.sub(r"<[^>]+>", " ", body)).lower()
                self.assertNotIn("occasion", words)
                self.assertIn("booking", words)

    def test_the_stored_notes_say_bookings(self):
        editor = Role.objects.get(church=first_church(), key="editor")
        self.assertIn("handles bookings", editor.description)


class ChurchMemberTests(TestCase):
    """Everyone with an active Membership is a church member: no role, and
    nobody assigns it."""

    def test_a_church_member_holds_only_the_member_permissions(self):
        member = make_user()
        self.assertEqual(member.role_in(first_church()), None)
        self.assertEqual(member.get_all_permissions(), set(roles.MEMBER_PERMISSIONS))
        self.assertTrue(member.has_perm("worship.view_worshipservice"))
        self.assertTrue(member.has_perm("occasions.request_occasion"))
        self.assertFalse(member.has_perm("worship.view_lineup"))

    def test_every_level_holds_the_member_permissions_too(self):
        for key, _, _ in roles.LEVELS:
            user = make_user(role=key)
            for name in roles.MEMBER_PERMISSIONS:
                self.assertTrue(user.has_perm(name), (key, name))

    def test_no_active_membership_no_permissions(self):
        user = make_user()
        Membership.objects.filter(user=user).update(is_active=False)
        user = type(user).objects.get(pk=user.pk)
        user.current_church = first_church()
        self.assertEqual(user.get_all_permissions(), set())
        outsider = make_user(church=False)
        outsider.current_church = first_church()
        self.assertFalse(outsider.has_perm("worship.view_worshipservice"))

    def test_users_with_a_member_permission_are_every_active_member(self):
        member = make_user()
        viewer = make_user(role="viewer")
        make_user(church=make_church("Elsewhere"))
        found = set(roles.users_with_perm(first_church(), "occasions.request_occasion"))
        self.assertEqual(found, {member, viewer})
        lineup = set(roles.users_with_perm(first_church(), "worship.view_lineup"))
        self.assertEqual(lineup, {viewer})


class AdministratorTests(TestCase):
    def test_who_counts_as_administrator(self):
        holder = make_user(role="administrator")
        superuser = make_user(is_superuser=True)
        inactive = make_user(role="administrator", is_active=False)
        plain = make_user(role="viewer")
        self.assertTrue(roles.is_administrator(holder, first_church()))
        self.assertTrue(roles.is_administrator(superuser, first_church()))
        self.assertFalse(roles.is_administrator(inactive, first_church()))
        self.assertFalse(roles.is_administrator(plain, first_church()))

    def test_role_permissions_reach_the_user(self):
        user = make_user(role="administrator")
        self.assertTrue(user.has_perm("church.change_churchprofile"))
        self.assertFalse(make_user(role="viewer").has_perm("accounts.view_user"))

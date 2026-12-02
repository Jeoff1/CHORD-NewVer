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
    def test_every_church_has_the_six_levels_in_order(self):
        for church in (first_church(), make_church("Hope Chapel")):
            self.assertEqual(
                list(
                    Role.objects.filter(church=church)
                    .order_by("rank")
                    .values_list("key", "title")
                ),
                [
                    ("administrator", "Administrator"),
                    ("scheduler_editor", "Scheduler and Editor"),
                    ("scheduler", "Scheduler"),
                    ("editor", "Editor"),
                    ("schedule_viewer", "Schedule Viewer"),
                    ("viewer", "Viewer"),
                ],
            )

    def test_scheduler_and_editor_are_separate_jobs(self):
        scheduler, editor = held("scheduler"), held("editor")
        self.assertTrue(scheduler - editor)
        self.assertTrue(editor - scheduler)

    def test_scheduler_and_editor_together_is_exactly_both(self):
        self.assertEqual(held("scheduler_editor"), held("scheduler") | held("editor"))

    def test_both_jobs_include_serving_on_the_team(self):
        for key in ("scheduler", "editor", "schedule_viewer"):
            self.assertLessEqual(held("viewer"), held(key), key)

    def test_the_administrator_has_every_managed_permission(self):
        self.assertEqual(
            held("administrator"),
            {
                f"{p.content_type.app_label}.{p.codename}"
                for p in roles.managed_permissions()
            },
        )

    def test_each_level_holds_exactly_what_the_code_says(self):
        for key in roles.LEVEL_PERMISSIONS:
            with self.subTest(key=key):
                self.assertEqual(held(key), set(roles.level_permission_names(key)))

    def test_who_does_what(self):
        """The table the owner approved (decision 0019)."""
        scheduler, editor = {"scheduler"}, {"editor"}
        both, nobody = scheduler | editor, set()
        table = {
            # Worship services are the Scheduler's.
            "worship.add_worshipservice": scheduler,
            "worship.change_worshipservice": scheduler,
            "worship.change_theme": scheduler,
            "worship.add_servicetemplate": scheduler,
            "worship.record_attendance": scheduler,
            "announcements.add_announcement": scheduler,
            "accounts.add_tag": scheduler,
            "accounts.change_tag": scheduler,
            # Lineups, the team, new songs and chord sheets are both's.
            "worship.add_lineup": both,
            "worship.change_lineup": both,
            "worship.finalize_lineup": both,
            "worship.suggest_songs": both,
            "teams.add_assignment": both,
            "accounts.set_team_tags": both,
            "songs.add_song": both,
            "songs.add_chordsheet": both,
            "songs.approve_chordsheet": both,
            # Correcting songs and their settings are the Editor's.
            "songs.change_song": editor,
            "songs.change_themetag": editor,
            "worship.change_suggestionsettings": editor,
            "worship.add_season": editor,
            # The Administrator's alone.
            "occasions.view_occasion": nobody,
            "occasions.add_occasion": nobody,
            "occasions.change_occasion": nobody,
            "occasions.approve_occasion": nobody,
            "occasions.change_occasiontype": nobody,
            "church.change_churchprofile": nobody,
            "accounts.change_user": nobody,
            "accounts.view_role": nobody,
            "audit.view_auditevent": nobody,
        }
        for name, holders in table.items():
            with self.subTest(name):
                self.assertIn(name, held("administrator"))
                for key in ("scheduler", "editor"):
                    self.assertEqual(name in held(key), key in holders, key)
                self.assertEqual(name in held("scheduler_editor"), bool(holders))
                for key in ("schedule_viewer", "viewer"):
                    self.assertNotIn(name, held(key), key)

    def test_a_schedule_viewer_no_longer_records_attendance(self):
        self.assertEqual(held("schedule_viewer"), held("viewer"))

    def test_many_people_may_hold_the_same_role(self):
        for key in ("scheduler", "editor"):
            people = [make_user(role=key) for _ in range(3)]
            role = Role.objects.get(church=first_church(), key=key)
            self.assertEqual(role.memberships.count(), len(people))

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
        self.assertNotIn("booking", editor.description)
        administrator = Role.objects.get(church=first_church(), key="administrator")
        self.assertIn("bookings", administrator.description)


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

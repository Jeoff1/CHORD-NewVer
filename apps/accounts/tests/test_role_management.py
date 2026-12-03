"""The System Roles page and the permission matrix are read-only, and the
church's Tags are its own list (decision 0016)."""

import importlib
import re

from django.apps import apps
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import NoReverseMatch, reverse
from django.utils.html import strip_tags

from apps.accounts.models import Membership, Role, Tag
from apps.core.testing import first_church, make_administrator, make_user

ROLES = reverse("accounts:role_list")
MATRIX = reverse("accounts:permission_matrix")
TAGS = reverse("accounts:tags_list")


def visible_words(response):
    """The page's text, without its markup, scripts and styles."""
    html = response.content.decode()
    html = re.sub(r"(?s)<(script|style|svg)\b.*?</\1>|<!--.*?-->", " ", html)
    return strip_tags(html)


class RolesPageTests(TestCase):
    def setUp(self):
        self.client.force_login(make_administrator())

    def test_the_page_shows_every_role_with_counts(self):
        make_user(role="viewer")
        make_user()
        response = self.client.get(ROLES)
        levels = list(response.context["levels"])
        self.assertEqual(
            [level.title for level in levels],
            [
                "Administrator",
                "Scheduler and Editor",
                "Scheduler",
                "Editor",
                "Viewer",
            ],
        )
        viewer = next(level for level in levels if level.key == "viewer")
        self.assertEqual(viewer.user_count, 1)
        self.assertEqual(response.context["member_count"], 1)
        self.assertContains(response, "Everyone in this church is a church member")
        self.assertNotContains(response, "levels below")

    def test_an_inactive_membership_isnt_counted(self):
        user = make_user(role="viewer")
        Membership.objects.filter(user=user).update(is_active=False)
        levels = self.client.get(ROLES).context["levels"]
        self.assertEqual(next(lv for lv in levels if lv.key == "viewer").user_count, 0)

    def test_nothing_on_the_page_edits_a_role(self):
        response = self.client.get(ROLES)
        self.assertNotContains(response, "Add role")
        self.assertNotContains(response, ">Edit</a>")
        self.assertNotContains(response, ">Delete</a>")
        for name in ("role_create", "role_update", "role_delete"):
            with self.assertRaises(NoReverseMatch):
                reverse(f"accounts:{name}", kwargs={"pk": 1})

    def test_only_administrators_see_the_page(self):
        for key in ("scheduler_editor", "editor", "scheduler", "viewer", None):
            self.client.force_login(make_user(role=key))
            self.assertEqual(self.client.get(ROLES).status_code, 403, key)
            self.assertEqual(self.client.get(MATRIX).status_code, 403, key)

    def test_nobody_else_sees_a_link_to_it(self):
        # In Settings, for administrators only (3 Dec 2026): never in the
        # sidebar too, so each page links to it once, in the Settings modal.
        home, profile = reverse("home"), reverse("accounts:profile")
        content = self.client.get(home).content.decode()
        sidebar, settings = content.split("data-settings-modal", 1)
        self.assertNotIn(f'href="{ROLES}"', sidebar)
        self.assertNotIn("System Roles", sidebar)
        self.assertEqual(settings.count(f'href="{ROLES}"'), 1)
        for key in ("scheduler_editor", "editor", "scheduler", "viewer", None):
            self.client.force_login(make_user(role=key))
            for url in (home, profile):
                with self.subTest(role=key, url=url):
                    page = self.client.get(url)
                    self.assertNotContains(page, f'href="{ROLES}"')
                    self.assertNotContains(page, f'href="{MATRIX}"')
                    self.assertNotContains(page, "System Roles")

    def test_both_pages_are_in_the_settings_hub(self):
        for url in (ROLES, MATRIX):
            with self.subTest(url):
                page = self.client.get(url)
                current = page.context["settings_menu"].current
                self.assertEqual(current.label, "System Roles")
                self.assertEqual(current.category_title, "Members")
                self.assertContains(page, "data-settings-content")
                self.assertContains(page, "chord-settings-menu")
                self.assertContains(page, '<h1 class="h3 mb-3">Settings</h1>')

    def test_a_visitor_signs_in_first(self):
        self.client.logout()
        for url in (ROLES, MATRIX):
            self.assertRedirects(
                self.client.get(url),
                f"{reverse('accounts:login')}?next={url}",
                fetch_redirect_response=False,
            )


class PermissionMatrixTests(TestCase):
    def setUp(self):
        self.client.force_login(make_administrator())

    def test_the_matrix_is_read_only_with_a_church_member_column(self):
        response = self.client.get(MATRIX)
        self.assertContains(response, "Church member")
        self.assertNotContains(response, "Save permissions")
        self.assertNotContains(response, 'class="form-check-input"')
        roles = [role.title for role in response.context["roles"]]
        self.assertEqual(roles[0], "Administrator")
        self.assertEqual(roles[-1], "Viewer")

    def test_posting_changes_nothing(self):
        viewer = Role.objects.get(church=first_church(), key="viewer")
        before = set(viewer.permissions.all())
        response = self.client.post(MATRIX, {f"role-{viewer.pk}": []})
        self.assertEqual(response.status_code, 405)
        self.assertEqual(set(viewer.permissions.all()), before)

    def test_a_member_permission_is_ticked_for_every_column(self):
        response = self.client.get(MATRIX)
        rows = [row for _, section in response.context["sections"] for row in section]
        request = next(row for row in rows if row[0].codename == "request_occasion")
        perm, member, cells = request
        self.assertTrue(member)
        self.assertTrue(all(cells))


class TagsListTests(TestCase):
    def test_a_new_church_starts_with_neutral_tags(self):
        tags = Tag.objects.for_church(first_church())
        self.assertEqual(
            list(tags.filter(is_team_slot=True).values_list("name", flat=True)),
            ["Vocals", "Acoustic guitar", "Electric guitar", "Bass", "Keys", "Drums"],
        )
        self.assertEqual(
            list(tags.filter(is_team_slot=False).values_list("name", flat=True)),
            ["Pastor", "Worship Leader"],
        )

    def test_administrators_and_schedulers_keep_the_list(self):
        for user in (make_administrator(), make_user(role="scheduler")):
            self.client.force_login(user)
            page = self.client.get(TAGS)
            self.assertContains(page, "Praise Team ministry")
            self.assertContains(page, "Add ministry")
            response = self.client.post(
                reverse("accounts:tags_create"),
                {
                    "name": f"Elder {user.pk}",
                    "description": "",
                    "sort_order": 200,
                    "is_active": "on",
                },
            )
            self.assertRedirects(response, TAGS)
        self.assertEqual(Tag.objects.filter(name__startswith="Elder").count(), 2)

    def test_people_see_the_word_ministry_never_tag(self):
        """The owner's word for what the code calls a Tag (2 Dec 2026)."""
        admin = make_administrator()
        self.client.force_login(admin)
        pastor = Tag.objects.get(church=first_church(), name="Pastor")
        for url in (
            TAGS,
            ROLES,
            MATRIX,
            reverse("accounts:tags_create"),
            reverse("accounts:tags_update", kwargs={"pk": pastor.pk}),
            reverse("accounts:user_list"),
            reverse("accounts:user_create"),
            reverse("accounts:user_update", kwargs={"pk": admin.pk}),
            reverse("teams:roster"),
            reverse("teams:my_schedule"),
            reverse("teams:my_tags"),
            reverse("teams:person_tags", kwargs={"pk": admin.pk}),
        ):
            with self.subTest(url):
                words = visible_words(self.client.get(url))
                self.assertRegex(words, r"(?i)\bministr(y|ies)\b")
                # Songs keep their theme tags.
                words = re.sub(r"(?i)\btheme tags?\b", "", words)
                self.assertNotRegex(words, r"(?i)\btags?\b")

    def test_others_cant_see_or_change_the_list(self):
        for key in ("editor", "viewer", None):
            self.client.force_login(make_user(role=key))
            self.assertEqual(self.client.get(TAGS).status_code, 403, key)


class MinistryWordMigrationTests(TestCase):
    def test_permissions_made_before_the_word_are_renamed_and_back(self):
        migration = importlib.import_module(
            "apps.accounts.migrations.0017_tags_are_ministries"
        )
        named = Permission.objects.filter(
            content_type__app_label="accounts", content_type__model="tag"
        )
        now = dict(named.values_list("codename", "name"))
        self.assertEqual(now, {key: new for key, (_, new) in migration.NAMES.items()})
        migration.backwards(apps, None)
        self.assertEqual(named.get(codename="add_tag").name, "Can add tag")
        theme_tags = Permission.objects.filter(content_type__model="themetag")
        before = set(theme_tags.values_list("name", flat=True))
        migration.forwards(apps, None)
        self.assertEqual(dict(named.values_list("codename", "name")), now)
        # Songs keep their theme tags.
        self.assertEqual(set(theme_tags.values_list("name", flat=True)), before)
        self.assertIn("Can add theme tag", before)


class TagKindTests(TestCase):
    """A tag's kind (label or Praise Team tag) is chosen when it is added;
    after that only people who give labels (Administrators) change it."""

    def setUp(self):
        self.pastor = Tag.objects.get(church=first_church(), name="Pastor")
        self.vocals = Tag.objects.get(church=first_church(), name="Vocals")

    def edit(self, tag, *, team, **fields):
        data = {
            "name": tag.name,
            "description": "",
            "sort_order": tag.sort_order,
            "is_active": "on",
            **fields,
        }
        if team:
            data["is_team_slot"] = "on"
        url = reverse("accounts:tags_update", kwargs={"pk": tag.pk})
        self.assertRedirects(self.client.post(url, data), TAGS)
        tag.refresh_from_db()

    def test_a_scheduler_cant_change_an_existing_tags_kind(self):
        self.client.force_login(make_user(role="scheduler"))
        self.edit(self.pastor, team=True)
        self.assertFalse(self.pastor.is_team_slot)
        self.edit(self.vocals, team=False)
        self.assertTrue(self.vocals.is_team_slot)

    def test_a_scheduler_still_edits_everything_else(self):
        self.client.force_login(make_user(role="scheduler"))
        data = {"name": "Elder", "description": "Leads us", "sort_order": 5}
        self.edit(self.pastor, team=False, **data, is_active="")
        for field, value in data.items():
            self.assertEqual(getattr(self.pastor, field), value)
        self.assertFalse(self.pastor.is_active)

    def test_a_scheduler_chooses_the_kind_of_a_new_tag(self):
        self.client.force_login(make_user(role="scheduler"))
        for name, team in (("Violin", True), ("Elder", False)):
            data = {"name": name, "description": "", "sort_order": 1, "is_active": "on"}
            if team:
                data["is_team_slot"] = "on"
            self.client.post(reverse("accounts:tags_create"), data)
            tag = Tag.objects.get(church=first_church(), name=name)
            self.assertEqual(tag.is_team_slot, team)

    def test_an_administrator_changes_the_kind(self):
        self.client.force_login(make_administrator())
        self.edit(self.pastor, team=True)
        self.assertTrue(self.pastor.is_team_slot)
        self.edit(self.pastor, team=False)
        self.assertFalse(self.pastor.is_team_slot)

    def test_the_page_shows_the_locked_choice_and_why(self):
        url = reverse("accounts:tags_update", kwargs={"pk": self.pastor.pk})
        reason = "Only an Administrator can change this after it is added."
        self.client.force_login(make_user(role="scheduler"))
        page = self.client.get(url)
        self.assertTrue(page.context["form"].fields["is_team_slot"].disabled)
        self.assertContains(page, reason)
        self.client.force_login(make_administrator())
        page = self.client.get(url)
        self.assertFalse(page.context["form"].fields["is_team_slot"].disabled)
        self.assertNotContains(page, reason)

    def test_the_lists_switch_never_changes_the_kind(self):
        url = reverse("accounts:tags_switch", kwargs={"pk": self.pastor.pk})
        for user in (make_user(role="scheduler"), make_administrator()):
            self.client.force_login(user)
            self.client.post(url, {"field": "is_team_slot", "is_team_slot": "on"})
            self.pastor.refresh_from_db()
            self.assertFalse(self.pastor.is_team_slot)

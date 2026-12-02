"""The System Roles page and the permission matrix are read-only, and the
church's Tags are its own list (decision 0016)."""

from django.test import TestCase
from django.urls import NoReverseMatch, reverse

from apps.accounts.models import Membership, Role, Tag
from apps.core.testing import first_church, make_administrator, make_user

ROLES = reverse("accounts:role_list")
MATRIX = reverse("accounts:permission_matrix")
TAGS = reverse("accounts:tags_list")


class RolesPageTests(TestCase):
    def setUp(self):
        self.client.force_login(make_administrator())

    def test_the_ladder_shows_the_levels_highest_first_with_counts(self):
        make_user(role="viewer")
        make_user()
        response = self.client.get(ROLES)
        levels = list(response.context["levels"])
        self.assertEqual(
            [level.title for level in levels],
            ["Administrator", "Editor", "Scheduler", "Schedule Viewer", "Viewer"],
        )
        viewer = next(level for level in levels if level.key == "viewer")
        self.assertEqual(viewer.user_count, 1)
        self.assertEqual(response.context["member_count"], 1)
        self.assertContains(response, "Everyone in this church is a church member")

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
        for key in ("editor", "scheduler", "viewer", None):
            self.client.force_login(make_user(role=key))
            self.assertEqual(self.client.get(ROLES).status_code, 403, key)
            self.assertEqual(self.client.get(MATRIX).status_code, 403, key)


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

    def test_administrators_and_editors_keep_the_list(self):
        for user in (make_administrator(), make_user(role="editor")):
            self.client.force_login(user)
            self.assertContains(self.client.get(TAGS), "Praise Team tag")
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

    def test_others_cant_see_or_change_the_list(self):
        for key in ("scheduler", "schedule_viewer", "viewer", None):
            self.client.force_login(make_user(role=key))
            self.assertEqual(self.client.get(TAGS).status_code, 403, key)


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

    def test_an_editor_cant_change_an_existing_tags_kind(self):
        self.client.force_login(make_user(role="editor"))
        self.edit(self.pastor, team=True)
        self.assertFalse(self.pastor.is_team_slot)
        self.edit(self.vocals, team=False)
        self.assertTrue(self.vocals.is_team_slot)

    def test_an_editor_still_edits_everything_else(self):
        self.client.force_login(make_user(role="editor"))
        data = {"name": "Elder", "description": "Leads us", "sort_order": 5}
        self.edit(self.pastor, team=False, **data, is_active="")
        for field, value in data.items():
            self.assertEqual(getattr(self.pastor, field), value)
        self.assertFalse(self.pastor.is_active)

    def test_an_editor_chooses_the_kind_of_a_new_tag(self):
        self.client.force_login(make_user(role="editor"))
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
        self.client.force_login(make_user(role="editor"))
        page = self.client.get(url)
        self.assertTrue(page.context["form"].fields["is_team_slot"].disabled)
        self.assertContains(page, reason)
        self.client.force_login(make_administrator())
        page = self.client.get(url)
        self.assertFalse(page.context["form"].fields["is_team_slot"].disabled)
        self.assertNotContains(page, reason)

    def test_the_lists_switch_never_changes_the_kind(self):
        url = reverse("accounts:tags_switch", kwargs={"pk": self.pastor.pk})
        for user in (make_user(role="editor"), make_administrator()):
            self.client.force_login(user)
            self.client.post(url, {"field": "is_team_slot", "is_team_slot": "on"})
            self.pastor.refresh_from_db()
            self.assertFalse(self.pastor.is_team_slot)

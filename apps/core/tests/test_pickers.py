"""Searchable dropdowns for long lists (owner, 2 Dec 2026): ministries,
parts and people are picked from a dropdown with a search box, a System
Role from an ordinary one that says what each level can do."""

import re

from django import forms
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.accounts.models import Tag
from apps.core.testing import (
    complete_setup,
    first_church,
    give_team_tags,
    make_administrator,
    make_service,
    make_tag,
    make_team_tag,
    make_user,
)
from apps.core.widgets import PickMany, PickOne


class WidgetTests(SimpleTestCase):
    class Form(forms.Form):
        many = forms.MultipleChoiceField(
            choices=[
                ("Band", [("a", "Alpha"), ("b", "Beta")]),
                ("Other", [("c", "C")]),
            ],
            required=False,
            widget=PickMany("Choose letters", "Search letters"),
        )
        one = forms.ChoiceField(
            choices=[("x", "Ex"), ("y", "Why")],
            widget=PickOne("Choose one", "Search"),
        )

    def test_many_keeps_checkboxes_inside_a_closed_dropdown(self):
        html = str(self.Form(initial={"many": ["b"]})["many"])
        self.assertEqual(html.count('type="checkbox"'), 3)
        self.assertEqual(html.count(" checked"), 1)
        self.assertIn("<details", html)
        self.assertNotIn("<details open", html)
        self.assertIn('placeholder="Search letters"', html)
        # The groups are named, and the chosen one shows without opening.
        self.assertIn('role="group" aria-label="Band"', html)
        self.assertRegex(html, r"(?s)</details>.*?data-pick-chosen.*?Beta")

    def test_the_posted_data_is_that_of_plain_checkboxes(self):
        form = self.Form({"many": ["a", "c"], "one": "y"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data, {"many": ["a", "c"], "one": "y"})

    def test_one_is_radio_buttons_and_never_blocks_the_form_from_inside(self):
        html = str(self.Form()["one"])
        self.assertEqual(html.count('type="radio"'), 2)
        # The browser can't point at a required box in a closed dropdown; the
        # server still asks for it.
        self.assertNotIn(" required", html)
        self.assertIn("Choose one", html)
        self.assertIn("one", self.Form({}).errors)

    def test_labels_are_escaped(self):
        class Form(forms.Form):
            many = forms.MultipleChoiceField(
                choices=[("a", "<b>Choir</b>")], widget=PickMany("Choose", "Search")
            )

        html = str(Form(initial={"many": ["a"]})["many"])
        self.assertNotIn("<b>", html)
        self.assertIn("&lt;b&gt;Choir", html)


class PickerPagesTests(TestCase):
    def setUp(self):
        complete_setup()
        self.admin = make_administrator()
        self.client.force_login(self.admin)
        self.church = first_church()
        self.vocals = Tag.objects.get(church=self.church, name="Vocals")
        self.pastor = Tag.objects.get(church=self.church, name="Pastor")

    def field(self, page, name):
        return str(page.context["form"][name])

    def test_the_user_pages_pick_a_role_and_grouped_ministries(self):
        person = make_user(role="scheduler", tags=[self.pastor])
        edit = reverse("accounts:user_update", kwargs={"pk": person.pk})
        for url in (reverse("accounts:user_create"), edit):
            with self.subTest(url):
                page = self.client.get(url)
                role = self.field(page, "role")
                self.assertIn("<select", role)
                self.assertNotIn('type="radio"', role)
                tags = self.field(page, "tags")
                self.assertIn("data-pick-many", tags)
                self.assertIn('aria-label="Praise Team"', tags)
                self.assertIn('aria-label="Other"', tags)
                self.assertLess(tags.index("Vocals"), tags.index("Other"))
                self.assertLess(tags.index('aria-label="Other"'), tags.rindex("Pastor"))

    def test_a_group_shows_only_when_there_are_two_kinds(self):
        Tag.objects.filter(church=self.church, is_team_slot=False).delete()
        page = self.client.get(reverse("accounts:user_create"))
        self.assertNotIn('role="group"', self.field(page, "tags"))

    def test_the_role_dropdown_says_what_each_level_can_do(self):
        person = make_user(role="schedule_viewer")
        page = self.client.get(
            reverse("accounts:user_update", kwargs={"pk": person.pk})
        )
        role = self.field(page, "role")
        self.assertEqual(role.count("data-note="), 7)
        self.assertIn('data-note="Sees the schedule and announcements', role)
        note = re.search(r"data-select-note[^>]*>([^<]*)<", role)[1]
        self.assertIn(
            "Sees the schedule, and the confirmed lineups", note
        )  # the chosen one's, at once

    def test_every_page_that_gives_a_role_uses_the_dropdown(self):
        for name in ("user_create", "user_add_existing", "user_batch"):
            with self.subTest(name):
                page = self.client.get(reverse(f"accounts:{name}"))
                role = self.field(page, "role")
                self.assertIn("<select", role)
                self.assertIn("No role: a church member", role)

    def test_people_and_schedulers_pick_team_ministries_only(self):
        person = make_user(role="viewer")
        for url in (
            reverse("teams:my_tags"),
            reverse("teams:person_tags", kwargs={"pk": person.pk}),
        ):
            with self.subTest(url):
                parts = self.field(self.client.get(url), "parts")
                self.assertIn("data-pick-many", parts)
                self.assertIn("Vocals", parts)
                self.assertNotIn("Pastor", parts)
                self.assertNotIn('role="group"', parts)

    def test_the_users_filter_is_one_dropdown_that_keeps_the_other_filters(self):
        make_user(username="ana", tags=[self.vocals], is_active=False)
        url = reverse("accounts:user_list")
        page = self.client.get(url, {"status": "all", "q": "a"})
        html = page.content.decode()
        picker = html[html.index("data-pick") :]
        picker = picker[: picker.index("</details>")]
        self.assertIn("Any ministry", picker)
        self.assertIn('aria-label="Praise Team"', picker)
        link = re.search(rf'href="([^"]*tag={self.vocals.pk}[^"]*)"', picker)[1]
        self.assertIn("status=all", link)
        self.assertIn("q=a", link)
        chosen = self.client.get(url, {"status": "all", "tag": self.vocals.pk})
        self.assertEqual([u.username for u in chosen.context["object_list"]], ["ana"])
        self.assertRegex(chosen.content.decode(), r"data-pick-label>\s*Vocals\s*<")

    def test_assigning_picks_the_part_and_the_person_from_dropdowns(self):
        singer = make_user(role="viewer", first_name="Kim", last_name="Cruz")
        give_team_tags(singer, [self.vocals])
        url = reverse("teams:assign", kwargs={"public_id": make_service().public_id})
        page = self.client.get(url)
        self.assertContains(page, "Choose a part")
        self.assertContains(page, f'href="?part={self.vocals.pk}"')
        self.assertNotContains(page, '<ul class="chord-seg">')
        page = self.client.get(url, {"part": self.vocals.pk})
        self.assertRegex(page.content.decode(), r"data-pick-label>\s*Vocals\s*<")
        person = self.field(page, "person")
        self.assertIn("data-pick", person)
        self.assertNotIn("data-pick-many", person)
        self.assertIn("Kim Cruz", person)
        response = self.client.post(url, {"part": self.vocals.pk, "person": singer.pk})
        self.assertRedirects(response, url)
        self.assertTrue(singer.assignments.filter(part=self.vocals).exists())

    def test_choosing_nobody_says_so(self):
        singer = make_user(role="viewer")
        give_team_tags(singer, [self.vocals])
        url = reverse("teams:assign", kwargs={"public_id": make_service().public_id})
        page = self.client.post(url, {"part": self.vocals.pk})
        self.assertContains(page, "This field is required.")


class MinistriesListTests(TestCase):
    URL = reverse("accounts:tags_list")

    def setUp(self):
        complete_setup()
        self.client.force_login(make_administrator())

    def names(self, **params):
        page = self.client.get(self.URL, params)
        return [tag.name for tag in page.context["object_list"]]

    def test_it_is_searched_by_name_and_description(self):
        make_tag("Ushering", description="Welcomes people")
        self.assertEqual(self.names(q="usher"), ["Ushering"])
        self.assertEqual(self.names(q="welcomes"), ["Ushering"])
        self.assertEqual(self.names(q="nothing like it"), [])
        self.assertContains(
            self.client.get(self.URL, {"q": "nothing like it"}), "Nothing matches"
        )

    def test_it_shows_25_a_page_and_search_keeps_to_the_church(self):
        from apps.core.testing import make_church

        for n in range(30):
            make_team_tag(f"Choir {n:02}", sort_order=500 + n)
        make_tag("Choir elsewhere", church=make_church("Hope Chapel"))
        first = self.names(q="choir")
        second = self.names(q="choir", page=2)
        self.assertEqual((len(first), len(second)), (25, 5))
        self.assertNotIn("Choir elsewhere", first + second)

    def test_other_lists_stay_whole_without_a_search(self):
        page = self.client.get(reverse("songs:theme_tags_list"), {"q": "zzz"})
        self.assertEqual(len(page.context["object_list"]), 30)
        self.assertNotContains(page, 'role="search"')

"""UI/UX v5 (2 Dec 2026, after the SE consultation): Add and Edit forms in a
pop-up, the church page's Back for people coming from their dashboard and its
Edit page button, the calendar's time-ordered days, the registration
wizard's first progress, and labels without a trailing colon. Only the
presentation changed: every form still posts to its own page, which still
checks everything (Design-Decisions.md, "UI/UX v5")."""

from pathlib import Path

from django import forms
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Tag
from apps.core.testing import (
    complete_setup,
    make_administrator,
    make_service,
    make_team_tag,
    make_user,
)


def church_page(church, **query):
    url = reverse("churches:home", kwargs={"slug": church.slug})
    return url + ("?from=dashboard" if query.get("from_dashboard") else "")


class FormModalTests(TestCase):
    def setUp(self):
        complete_setup()
        self.admin = make_administrator()
        self.client.force_login(self.admin)

    def test_every_page_loads_the_pop_up_script(self):
        self.assertContains(self.client.get(reverse("home")), "js/form_modal.js")

    def test_form_pages_mark_their_form_title_and_intro(self):
        page = self.client.get(reverse("accounts:user_create"))
        self.assertContains(page, "novalidate data-modal-form>")
        self.assertContains(page, '<h1 class="h3 mb-3" data-modal-title>Add user</h1>')
        self.assertContains(page, "data-modal-intro>")

    def test_add_links_open_in_a_pop_up_and_keep_their_page(self):
        for list_url, target in (
            (reverse("worship:home"), reverse("worship:service_create")),
            (reverse("announcements:list"), reverse("announcements:create")),
            (reverse("accounts:user_list"), reverse("accounts:user_create")),
            (reverse("accounts:user_list"), reverse("accounts:user_add_existing")),
        ):
            with self.subTest(target=target):
                page = self.client.get(list_url).content.decode()
                link = page.split(f'href="{target}"', 1)[1].split(">", 1)[0]
                self.assertIn("data-form-modal", link)
                # The page itself still opens, for browsers without JavaScript.
                self.assertEqual(self.client.get(target).status_code, 200)

    def test_edit_service_opens_in_a_pop_up(self):
        service = make_service()
        page = self.client.get(
            reverse("worship:service", kwargs={"public_id": service.public_id})
        )
        self.assertContains(page, "data-form-modal>Edit")

    def test_a_form_with_errors_comes_back_on_its_own_page(self):
        # What the pop-up shows: the same page, the same errors, no redirect.
        response = self.client.post(
            reverse("announcements:create"), {"title": "", "body": ""}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-modal-form")
        self.assertContains(response, "invalid-feedback")


class ChurchPageBackTests(TestCase):
    def setUp(self):
        self.church = complete_setup(show_in_directory=True)

    def test_from_the_dashboard_back_goes_to_the_dashboard(self):
        self.client.force_login(make_administrator())
        page = self.client.get(church_page(self.church, from_dashboard=True))
        self.assertContains(
            page,
            f'class="pf-back" href="{reverse("home")}" aria-label="Back to Dashboard"',
        )

    def test_otherwise_back_goes_to_the_churches_directory(self):
        self.client.force_login(make_administrator())
        page = self.client.get(church_page(self.church))
        self.assertContains(page, 'aria-label="Back to Churches"')
        self.assertNotContains(page, "Back to Dashboard")

    def test_guests_never_go_to_a_signed_in_page(self):
        page = self.client.get(church_page(self.church, from_dashboard=True))
        self.assertContains(
            page, f'class="pf-back" href="{reverse("churches:directory")}"'
        )
        self.assertNotContains(page, "Back to Dashboard")

    def test_managers_see_edit_page_others_do_not(self):
        self.client.force_login(make_administrator())
        page = self.client.get(church_page(self.church))
        self.assertContains(page, 'class="pf-edit-btn"')
        self.assertContains(page, 'data-bs-target="#pf-editor"')
        # The ••• menu keeps both of its actions.
        self.assertContains(page, "View as Visitor")
        self.client.force_login(make_user(role="viewer"))
        self.assertNotContains(self.client.get(church_page(self.church)), "pf-edit-btn")


class CalendarTests(TestCase):
    def setUp(self):
        complete_setup()
        self.client.force_login(make_administrator())

    def test_events_carry_their_time_for_ordering(self):
        service = make_service()
        page = self.client.get(
            reverse("worship:calendar"), {"month": service.starts_at.strftime("%Y-%m")}
        )
        self.assertContains(page, "data-cal-events")
        self.assertContains(page, 'class="chord-cal__time"')
        self.assertContains(page, 'style="order: ')


class RegisterProgressTests(TestCase):
    def test_signed_in_starts_at_one_of_three(self):
        complete_setup()
        self.client.force_login(make_administrator())
        page = self.client.get(reverse("churches:register"))
        self.assertContains(page, "<span data-au-prog-pct>33%</span>")
        self.assertContains(page, 'style="width: 33%"')

    def test_a_visitor_starts_at_one_of_four(self):
        page = self.client.get(reverse("churches:register"))
        self.assertContains(page, "<span data-au-prog-pct>25%</span>")


class LabelTests(TestCase):
    def test_labels_have_no_trailing_colon(self):
        class Sample(forms.Form):
            title = forms.CharField(label="Title")

        html = str(Sample())
        self.assertIn(">Title</label>", html)
        self.assertNotIn("Title:", html)

    def test_the_searchable_dropdowns_labels_have_none_either(self):
        self.client.force_login(make_administrator(church=complete_setup()))
        page = self.client.get(reverse("accounts:user_create"))
        self.assertContains(page, ">Ministries</legend>")
        self.assertNotContains(page, "Ministries:</legend>")


class SoftNavTests(TestCase):
    """Tabs and steps change one marked part of the page (static/js/soft_nav.js)."""

    def setUp(self):
        complete_setup()
        self.client.force_login(make_administrator())

    def test_the_bookings_tabs_share_one_region_and_one_address(self):
        for name in ("occasions:list", "occasions:requests", "occasions:my_requests"):
            with self.subTest(name=name):
                page = self.client.get(reverse(name))
                self.assertContains(page, 'data-soft-region="bookings"', count=1)
                self.assertContains(page, 'data-soft-history="keep"')
                self.assertContains(page, reverse("occasions:requests"))

    def test_lists_mark_the_part_their_filters_change(self):
        for name in (
            "worship:home",
            "worship:calendar",
            "accounts:user_list",
            "songs:list",
            "notifications:list",
            "announcements:list",
        ):
            with self.subTest(name=name):
                page = self.client.get(reverse(name))
                self.assertContains(page, 'data-soft-region="list"', count=1)
                self.assertContains(page, "js/soft_nav.js")

    def test_planning_steps_share_one_region_naming_their_pages(self):
        service = make_service()
        ids = {"public_id": service.public_id}
        for name in ("worship:theme", "teams:assign", "worship:lineup"):
            with self.subTest(name=name):
                html = self.client.get(reverse(name, kwargs=ids)).content.decode()
                paths = html.split('data-soft-paths="', 1)[1].split('"', 1)[0].split()
                self.assertIn(reverse("worship:theme", kwargs=ids), paths)
                self.assertIn(reverse("teams:assign", kwargs=ids), paths)


class RemainingPopUpTests(TestCase):
    """Pages that became pop-ups, and planning steps that save in place."""

    def setUp(self):
        self.church = complete_setup(show_in_directory=True)
        self.admin = make_administrator()
        self.client.force_login(self.admin)

    def test_links_open_in_a_pop_up(self):
        member = make_user()
        singer = make_user(role="viewer", tags=[make_team_tag("Alto")])
        for page, target in (
            ("accounts:user_list", reverse("accounts:user_batch")),
            (
                "accounts:user_list",
                reverse("accounts:user_update", kwargs={"pk": member.pk}),
            ),
            ("teams:my_schedule", reverse("teams:my_tags")),
            (
                "teams:roster",
                reverse("teams:person_tags", kwargs={"pk": singer.pk}),
            ),
        ):
            with self.subTest(target=target):
                html = self.client.get(reverse(page)).content.decode()
                before, after = html.split(f' href="{target}"', 1)
                link = before.rsplit("<", 1)[1] + after.split(">", 1)[0]
                self.assertIn("data-form-modal", link)

    def test_a_pop_up_sets_up_searchable_dropdowns(self):
        # pick.js and the search boxes set up new content on htmx:afterSwap;
        # the pop-up must tell them it has some (merged with System Roles).
        page = self.client.get(reverse("accounts:user_create"))
        self.assertContains(page, "data-pick-many")
        self.assertContains(page, "js/pick.js")
        for name in ("js/form_modal.js", "js/soft_nav.js"):
            with self.subTest(script=name):
                code = Path(finders.find(name)).read_text(encoding="utf-8")
                self.assertIn('new CustomEvent("htmx:afterSwap"', code)

    def test_ministries_open_in_a_pop_up(self):
        vocals = Tag.objects.get(name="Vocals")
        page = self.client.get(reverse("accounts:tags_list")).content.decode()
        for target in (
            reverse("accounts:tags_create"),
            reverse("accounts:tags_update", kwargs={"pk": vocals.pk}),
        ):
            with self.subTest(target=target):
                link = page.split(f'href="{target}"', 1)[1].split(">", 1)[0]
                self.assertIn("data-form-modal", link)
                form_page = self.client.get(target)
                self.assertContains(form_page, "data-modal-form")
                self.assertContains(form_page, "data-modal-title")

    def test_lists_in_settings_keep_their_own_forms(self):
        # The Settings modal shows them itself (settings_modal.js).
        page = self.client.get(reverse("songs:theme_tags_list"))
        target = reverse("songs:theme_tags_create")
        link = page.content.decode().split(f'href="{target}"', 1)[1].split(">", 1)[0]
        self.assertNotIn("data-form-modal", link)

    def test_a_user_page_shows_whole_in_a_pop_up(self):
        url = reverse("accounts:user_update", kwargs={"pk": self.admin.pk})
        self.assertContains(self.client.get(url), "data-modal-panel>")

    def test_planning_steps_save_in_place(self):
        ids = {"public_id": make_service().public_id}
        for name in ("worship:theme", "teams:assign", "worship:lineup"):
            with self.subTest(name=name):
                page = self.client.get(reverse(name, kwargs=ids))
                self.assertContains(page, "data-soft-post")
                home = reverse("worship:service", kwargs=ids)
                self.assertContains(page, f'data-soft-home="{home}"')

    def test_the_church_page_loads_the_pop_up_for_managers_only(self):
        self.assertContains(self.client.get(church_page(self.church)), "form_modal.js")
        self.client.logout()
        page = self.client.get(church_page(self.church))
        self.assertNotContains(page, "form_modal.js")

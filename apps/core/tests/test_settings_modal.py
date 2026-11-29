"""The Settings modal (UI/UX owner, 29 Nov 2026): the sidebar's Settings link opens a modal that shows each
settings page's own content; direct settings addresses still work. Layout only; no endpoint was added."""

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from apps.core.testing import complete_setup, make_administrator, make_user


class SettingsModalTests(TestCase):
    def setUp(self):
        complete_setup()
        self.client.force_login(make_administrator(first_name="Ruth", last_name="Cole"))

    def test_every_app_page_has_the_modal_shell(self):
        page = self.client.get(reverse("home"))
        self.assertContains(page, 'id="chord-settings" role="dialog" aria-modal="true"')
        self.assertContains(page, "data-settings-search")
        self.assertContains(page, "data-settings-nav")
        self.assertContains(page, 'aria-label="Close settings"')
        self.assertContains(page, "js/settings_modal.js")
        self.assertContains(page, "css/settings_modal.css")
        self.assertTrue(finders.find("js/settings_modal.js"))
        self.assertTrue(finders.find("css/settings_modal.css"))

    def test_the_sidebar_settings_link_opens_it_and_stays_a_link(self):
        page = self.client.get(reverse("home"))
        self.assertContains(
            page, 'title="Settings" data-settings-open aria-haspopup="dialog"'
        )

    def test_the_list_holds_every_settings_page_the_person_may_open(self):
        page = self.client.get(reverse("home"))
        self.assertContains(
            page, f'href="{reverse("accounts:appearance")}" class="chord-set__link"'
        )
        self.assertContains(
            page, f'href="{reverse("accounts:profile")}" class="chord-set__link"'
        )

    def test_a_settings_page_marks_the_content_the_modal_shows(self):
        page = self.client.get(reverse("accounts:appearance"))
        self.assertContains(page, "data-settings-content")
        # The direct address still renders the whole page.
        self.assertContains(page, "chord-settings-menu")

    def test_the_person_and_search_are_at_the_top_of_the_list(self):
        page = self.client.get(reverse("home"))
        self.assertContains(
            page, '<span class="chord-set__name" data-account-name>Ruth Cole</span>'
        )


class NoSettingsTests(TestCase):
    def test_a_person_with_any_settings_page_gets_it(self):
        complete_setup()
        self.client.force_login(make_user(roles=["church_member"]))
        page = self.client.get(reverse("home"))
        # Everyone has Personal (Account, Appearance).
        self.assertContains(page, "data-settings-modal")

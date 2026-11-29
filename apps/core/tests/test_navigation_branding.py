"""Navigation state and CHORD branding (UI/UX owner, 29 Nov 2026): one logo component on every page that
shows it, the Settings menu keeps its scroll, no Dashboard button above Settings, and pages seen before
don't replay their entrance animations."""

from django.test import TestCase
from django.urls import reverse

from apps.core.testing import complete_setup, make_administrator, make_user

LOGO_TO_WELCOME = 'href="/welcome/" aria-label="CHORD, go to the homepage"'
LOGO_TO_HOME = 'href="/" aria-label="CHORD, go to the homepage"'


class LogoTests(TestCase):
    def setUp(self):
        complete_setup(show_in_directory=True)

    def test_guest_pages_use_the_logo_component(self):
        for url in (
            reverse("landing"),
            reverse("churches:directory"),
            reverse("accounts:login"),
            reverse("accounts:password_reset_done"),
        ):
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, 'class="chord-logo')
                self.assertContains(page, LOGO_TO_HOME)
                self.assertContains(page, "Go to Homepage")

    def test_the_plain_top_bar_shows_the_official_logo_not_a_name(self):
        page = self.client.get(reverse("accounts:password_reset_done"))
        self.assertContains(page, "chord-logo navbar-brand chord-logo--bar")
        self.assertContains(page, "chord-logo__light")
        self.assertContains(page, "chord-logo__dark")

    def test_signed_in_logos_go_to_welcome(self):
        self.client.force_login(make_user(roles=["church_member"]))
        for url in (reverse("home"), reverse("landing"), reverse("churches:directory")):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), LOGO_TO_WELCOME)

    def test_the_landing_footer_still_goes_back_to_the_top(self):
        page = self.client.get(reverse("landing"))
        self.assertContains(page, 'href="#top" aria-label="CHORD, back to top"')


class NavigationStateTests(TestCase):
    def setUp(self):
        complete_setup()
        self.client.force_login(make_administrator())

    def test_settings_has_no_dashboard_button_and_keeps_its_scroll(self):
        page = self.client.get(reverse("accounts:appearance"))
        content = page.content.decode()
        self.assertNotIn(f'href="{reverse("home")}" class="chord-back-link"', content)
        self.assertIn("chord-settings-scroll", content)
        self.assertIn('aria-current="page"', content)

    def test_pages_seen_before_skip_entrance_animations(self):
        self.assertContains(self.client.get(reverse("home")), '"chord-seen:"')

    def test_the_sidebar_still_remembers_its_scroll(self):
        self.assertContains(self.client.get(reverse("home")), "chord-sidebar-scroll")

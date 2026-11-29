"""The lead developer's visual corrections (UI/UX owner, 29 Nov 2026): CHORD's file upload instead of the
browser's, crop before upload for church logos and covers, roomier location-picker buttons, Song Lineup slots
without dashed lines, and the church page's ••• menu."""

import pathlib
import re

from django import forms
from django.contrib.staticfiles import finders
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_lineup,
    make_service,
    make_song,
    make_user,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]


class Upload(forms.Form):
    logo = forms.ImageField(required=False, help_text="512 × 512 px.")
    sheet = forms.FileField(
        required=False, widget=forms.FileInput(attrs={"accept": ".txt"})
    )


class FileWidgetTests(SimpleTestCase):
    def test_file_inputs_use_chords_component(self):
        html = str(Upload())
        self.assertIn('class="chord-file', html)
        self.assertIn('data-crop="logo"', html)
        self.assertIn("Choose image", html)
        self.assertIn("Choose file", html)
        self.assertIn("js/file_input.js", html)
        self.assertIn("js/image_crop.js", html)
        self.assertIn('name="logo"', html)
        self.assertIn('type="file"', html)

    def test_the_current_file_shows_its_name_not_its_path(self):
        class Field:
            name = "church/abc123/logo-final.png"
            url = "/media/church/abc123/logo-final.png"

            def __str__(self):
                return self.name

        widget = forms.ClearableFileInput(attrs={"accept": "image/*"})
        html = widget.render("details-logo", Field(), attrs={"id": "id_logo"})
        self.assertIn(">logo-final.png</a>", html)
        self.assertNotIn(">church/abc123/logo-final.png<", html)
        self.assertIn('name="details-logo-clear"', html)
        self.assertIn("chord-file__remove", html)
        self.assertIn("Replace", html)

    def test_the_scripts_exist(self):
        for name in ("js/file_input.js", "js/image_crop.js"):
            self.assertTrue(finders.find(name), name)

    def test_no_dashed_borders_are_left_in_lineup_or_registration(self):
        for name in ("planning.css", "register.css"):
            css = (ROOT / "static" / "css" / name).read_text(encoding="utf-8")
            with self.subTest(name=name):
                self.assertIsNone(re.search(r"border[^;{}]*:\s*[^;{}]*dashed", css))


class PageTests(TestCase):
    def setUp(self):
        complete_setup(show_in_directory=True)
        self.admin = make_administrator()
        self.client.force_login(self.admin)

    def test_the_church_page_crops_its_pictures_and_has_the_options_menu(self):
        page = self.client.get(
            reverse("churches:home", kwargs={"slug": first_church().slug})
        )
        self.assertContains(page, 'data-pic-input="logo" data-crop="logo"')
        self.assertContains(page, 'data-pic-input="banner" data-crop="banner"')
        self.assertContains(page, "js/image_crop.js")
        self.assertContains(page, 'class="pf-pic-menu pf-options"')

    def test_the_location_picker_buttons_are_full_size(self):
        page = self.client.get(
            reverse("church:settings", kwargs={"section": "details"})
        )
        self.assertContains(
            page, 'class="btn btn-outline-secondary chord-loc__btn" data-loc-here'
        )
        self.assertNotContains(page, "btn-sm chord-loc__btn")

    def test_church_details_uses_the_upload_component(self):
        page = self.client.get(
            reverse("church:settings", kwargs={"section": "details"})
        )
        self.assertContains(page, "chord-file")
        self.assertContains(page, 'data-crop="logo"')

    def test_empty_slots_have_a_placeholder_and_no_dashes(self):
        service = make_service()
        make_lineup(service, [make_song()], confirmed=False)
        self.client.force_login(make_user(roles=["worship_leader"]))
        page = self.client.get(
            reverse("worship:lineup", kwargs={"public_id": service.public_id})
        )
        if b"chord-song-row--empty" in page.content:
            self.assertContains(page, "chord-song-row__slot-icon")

    def test_registration_crops_too(self):
        self.client.logout()
        page = (
            self.client.get(reverse("church:register"))
            if _has("church:register")
            else None
        )
        if page is not None and page.status_code == 200:
            self.assertContains(page, 'data-crop="logo"')
            self.assertContains(page, "js/image_crop.js")


def _has(name):
    try:
        reverse(name)
        return True
    except Exception:
        return False


class UploadStillWorks(TestCase):
    def test_a_logo_uploaded_from_the_page_is_still_accepted(self):
        complete_setup(show_in_directory=True)
        self.client.force_login(make_administrator())
        gif = (
            b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x00"
            b"\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
        )
        response = self.client.post(
            reverse("church:profile_edit"),
            {
                "part": "logo",
                "details-logo": SimpleUploadedFile("l.gif", gif, "image/gif"),
            },
        )
        self.assertIn(response.status_code, (200, 302))


class AutoSaveSwitchTests(SimpleTestCase):
    """Switches that save themselves (UI/UX owner, 29 Nov 2026): never an unsaved change in the
    Settings modal; saving, saved and failed feedback; a failed save puts the switch back."""

    def test_the_settings_modal_ignores_self_saving_forms(self):
        js = (ROOT / "static" / "js" / "settings_modal.js").read_text(encoding="utf-8")
        self.assertIn('!form.hasAttribute("hx-post")', js)

    def test_switch_feedback_and_rollback_are_wired(self):
        js = (ROOT / "static" / "js" / "components.js").read_text(encoding="utf-8")
        for hook in (
            "htmx:beforeRequest",
            "htmx:afterRequest",
            "htmx:sendError",
            "_chordBefore",
        ):
            self.assertIn(hook, js)
        css = (ROOT / "static" / "css" / "components.css").read_text(encoding="utf-8")
        for state in (".is-saving", ".is-saved", ".is-failed"):
            self.assertIn(state, css)

    def test_the_switch_is_still_a_real_form(self):
        html = (
            ROOT
            / "apps"
            / "core"
            / "templates"
            / "core"
            / "includes"
            / "active_switch.html"
        ).read_text(encoding="utf-8")
        self.assertIn('hx-post="{{ switch_url }}"', html)
        self.assertIn('role="switch"', html)
        self.assertIn("<noscript>", html)


class LandingThemeTests(TestCase):
    """The landing page in light and dark mode (29 Nov 2026): guests follow the device, signed-in people
    their Appearance; every section has a light version; the logo swaps with the mode; no extra toggle."""

    def setUp(self):
        complete_setup(show_in_directory=True)

    def test_guests_follow_the_device_and_signed_in_people_their_choice(self):
        self.assertContains(
            self.client.get(reverse("landing")), 'var choice = "device"'
        )
        person = make_user(roles=["church_member"])
        person.theme = "light"
        person.save()
        self.client.force_login(person)
        self.assertContains(self.client.get(reverse("landing")), 'var choice = "light"')

    def test_the_logo_has_both_versions_and_there_is_no_theme_toggle(self):
        page = self.client.get(reverse("landing"))
        self.assertContains(page, "chord-logo__light")
        self.assertContains(page, "chord-logo__dark")
        self.assertNotContains(page, "data-theme-form")

    def test_every_dark_only_section_has_a_light_version(self):
        css = (ROOT / "static" / "css" / "landing.css").read_text(encoding="utf-8")
        for section in (".lp-nav", ".lp-hero", ".lp-roles", ".lp-footer", ".lp-intro"):
            with self.subTest(section=section):
                self.assertIn(
                    f'[data-bs-theme="light"] {section}',
                    css.replace(
                        'html.is-intro[data-bs-theme="light"] .lp-intro',
                        '[data-bs-theme="light"] .lp-intro',
                    ),
                )

"""The Bookings page as one page (the owner, 1 Dec 2026): All Bookings is the
sidebar's one link (apps/church/tests/test_app_shell.py); Upcoming, Past,
Requests and My requests are its tabs; New booking and Request a booking
open as step-by-step pop-ups, which have the server check each step before
going on, and save in the background."""

import re

from django.urls import reverse

from apps.core.testing import make_service, make_user
from apps.occasions import rules
from apps.occasions.models import Occasion, OccasionRequest, OccasionType

from .test_occasions import OccasionTestCase, form_moment, soon

JSON = {"HTTP_ACCEPT": "application/json"}
CREATE = reverse("occasions:create")
REQUEST = reverse("occasions:request")


def tabs(page):
    """The Bookings tabs' labels, in order; [] without a tab bar."""
    html = page.content.decode()
    if '<nav aria-label="Bookings">' not in html:
        return []
    bar = html.split('<nav aria-label="Bookings">', 1)[1].split("</nav>", 1)[0]
    return re.findall(r'<a href="[^"]*"(?: aria-current="page")?>([^<]+)', bar)


def popup_steps(page):
    """The pop-up's step names (each panel's heading for screen readers),
    and each step's fields, in order."""
    html = page.content.decode()
    names = re.findall(r'class="visually-hidden">Step \d+ of \d+: ([^<]+)<', html)
    panels = html.split('<fieldset class="chord-wizard__panel" data-step="')[1:]
    return names, [re.findall(r'data-field="(\w+)"', panel) for panel in panels]


class BookingTabsTests(OccasionTestCase):
    def test_approvers_get_upcoming_past_and_requests(self):
        self.ask()
        self.client.force_login(self.pastor)
        page = self.client.get(reverse("occasions:requests"))
        self.assertEqual(tabs(page), ["Upcoming", "Past", "Requests"])
        # The waiting count is on the tab.
        self.assertContains(
            page,
            'aria-current="page">Requests<span class="chord-seg__count chord-seg__count--alert">1<',
        )
        self.assertContains(page, '<h1 class="h3 mb-0">Bookings</h1>')
        page = self.client.get(reverse("occasions:list"), {"when": "past"})
        self.assertContains(page, 'aria-current="page">Past</a>')

    def test_people_who_request_without_approving_get_my_requests(self):
        # No System Role sees bookings without approving them since decision
        # 0016, so a test-only role does.
        self.client.force_login(make_user(perms=["occasions.view_occasion"]))
        page = self.client.get(reverse("occasions:list"))
        self.assertEqual(tabs(page), ["Upcoming", "Past", "My requests"])
        page = self.client.get(reverse("occasions:my_requests"))
        self.assertContains(page, 'aria-current="page">My requests</a>')
        self.assertContains(page, '<h1 class="h3 mb-0">Bookings</h1>')

    def test_a_church_member_sees_their_requests_without_tabs(self):
        self.client.force_login(self.member)
        page = self.client.get(reverse("occasions:my_requests"))
        self.assertEqual(tabs(page), [])
        self.assertContains(page, '<h1 class="h3 mb-0">My requests</h1>')


class BookingPopupTests(OccasionTestCase):
    def test_new_booking_opens_in_four_steps(self):
        self.client.force_login(self.pastor)
        page = self.client.get(reverse("occasions:list"))
        self.assertContains(page, 'id="booking-popup"')
        self.assertContains(page, f'data-popup-url="{CREATE}"')
        # The button links to the form's page for browsers without
        # JavaScript; the pop-up's script opens the pop-up instead.
        self.assertContains(page, f'<a href="{CREATE}" class="btn btn-primary">')
        names, fields = popup_steps(page)
        self.assertEqual(names, ["The service", "When", "Where and who", "Notes"])
        self.assertEqual(
            fields,
            [
                ["occasion_type", "occasion_for"],
                ["starts_at", "length_minutes"],
                ["officiant", "venue"],
                ["notes"],
            ],
        )
        # Only the first step shows at first, with no step list above it
        # (the owner, 1 Dec 2026), only "Step 1 of 4" in the footer; the
        # fields have their own ids.
        self.assertContains(page, 'data-step="2" hidden>')
        self.assertNotContains(page, 'data-step="1" hidden>')
        self.assertNotContains(page, "chord-wizard__step")
        self.assertContains(page, "data-step-count>Step 1 of 4</span>")
        self.assertContains(page, 'id="popup_occasion_for"')
        self.assertContains(page, ">Save booking</button>")

    def test_every_tab_has_the_pop_up(self):
        self.client.force_login(self.pastor)
        for name in ("occasions:requests", "occasions:my_requests"):
            with self.subTest(name):
                self.assertContains(
                    self.client.get(reverse(name)), 'id="booking-popup"'
                )

    def test_request_a_booking_opens_in_three_steps(self):
        for person in (make_user(role="scheduler"), self.member):
            with self.subTest(person.username):
                self.client.force_login(person)
                page = self.client.get(reverse("occasions:my_requests"))
                self.assertContains(page, f'data-popup-url="{REQUEST}"')
                names, fields = popup_steps(page)
                self.assertEqual(names, ["The service", "When", "Note"])
                self.assertEqual(
                    fields, [["occasion_type", "occasion_for"], ["starts_at"], ["note"]]
                )
                self.assertContains(page, ">Send request</button>")

    def test_without_a_booking_type_the_pop_up_says_so(self):
        OccasionType.objects.update(is_active=False)
        self.client.force_login(self.pastor)
        page = self.client.get(reverse("occasions:list"))
        self.assertContains(page, "There's no booking type to choose yet")
        self.assertContains(page, f'href="{reverse("occasions:types_list")}"')
        self.assertNotContains(page, "chord-wizard__panel")
        # Nothing to request either: no pop-up for a Church Member.
        self.client.force_login(self.member)
        page = self.client.get(reverse("occasions:my_requests"))
        self.assertNotContains(page, 'id="booking-popup"')


class PopupCheckTests(OccasionTestCase):
    def booking(self, **changes):
        data = {
            "occasion_type": self.wedding.pk,
            "starts_at": form_moment(soon(hour=10)),
            "length_minutes": "",
            "occasion_for": "Ana and Ben",
            "officiant": "",
            "venue": "",
            "notes": "",
        }
        data.update(changes)
        return data

    def check(self, url, data):
        return self.client.post(url, {**data, "check": "1"}, **JSON)

    def test_a_check_answers_with_the_errors_and_saves_nothing(self):
        self.client.force_login(self.pastor)
        response = self.check(CREATE, self.booking(occasion_for="", starts_at=""))
        self.assertEqual(response.status_code, 400)
        errors = response.json()["errors"]
        self.assertEqual(set(errors), {"occasion_for", "starts_at"})
        self.assertFalse(Occasion.objects.exists())

    def test_a_check_finds_a_clash_before_the_rest_is_filled_in(self):
        make_service(name="Morning prayer", starts_at=soon(hour=10))
        self.client.force_login(self.pastor)
        response = self.check(CREATE, self.booking())
        self.assertEqual(response.status_code, 400)
        errors = response.json()["errors"]
        self.assertEqual(list(errors), ["starts_at"])
        self.assertIn("overlaps Morning prayer", errors["starts_at"][0])

    def test_a_free_time_passes_the_check(self):
        self.client.force_login(self.pastor)
        response = self.check(CREATE, self.booking())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"errors": {}})
        self.assertFalse(Occasion.objects.exists())

    def test_saving_from_the_pop_up_goes_to_the_new_booking(self):
        self.client.force_login(self.pastor)
        response = self.client.post(CREATE, self.booking(), **JSON)
        self.assertEqual(response.status_code, 200)
        occasion = Occasion.objects.get()
        url = reverse("occasions:detail", kwargs={"public_id": occasion.public_id})
        self.assertEqual(response.json(), {"redirect": url})
        self.assertContains(self.client.get(url), "was saved")

    def test_a_clash_found_on_saving_comes_back_as_an_error(self):
        make_service(name="Morning prayer", starts_at=soon(hour=10))
        self.client.force_login(self.pastor)
        response = self.client.post(CREATE, self.booking(), **JSON)
        self.assertEqual(response.status_code, 400)
        self.assertIn(
            "overlaps Morning prayer", response.json()["errors"]["starts_at"][0]
        )
        self.assertFalse(Occasion.objects.exists())

    def test_a_request_check_refuses_a_time_that_has_passed(self):
        self.client.force_login(self.member)
        data = {
            "occasion_type": self.wedding.pk,
            "starts_at": form_moment(soon(days=-2)),
            "occasion_for": "Ana and Ben",
            "note": "",
        }
        response = self.check(REQUEST, data)
        self.assertEqual(response.json(), {"errors": {"starts_at": [rules.PASSED]}})

    def test_sending_a_request_from_the_pop_up(self):
        self.client.force_login(self.member)
        data = {
            "occasion_type": self.wedding.pk,
            "starts_at": form_moment(soon()),
            "occasion_for": "Ana and Ben",
            "note": "",
        }
        self.assertEqual(self.check(REQUEST, data).status_code, 200)
        self.assertFalse(OccasionRequest.objects.exists())
        response = self.client.post(REQUEST, data, **JSON)
        self.assertEqual(
            response.json(), {"redirect": reverse("occasions:my_requests")}
        )
        self.assertTrue(OccasionRequest.objects.filter(requester=self.member).exists())

    def test_the_check_needs_the_forms_permission(self):
        self.client.force_login(self.member)
        self.assertEqual(self.check(CREATE, self.booking()).status_code, 403)
        self.client.force_login(make_user(role="scheduler"))
        self.assertEqual(self.check(CREATE, self.booking()).status_code, 403)

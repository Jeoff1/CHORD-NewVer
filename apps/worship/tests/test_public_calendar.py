"""The public calendar on a church's page (UI/UX owner, 3 Dec 2026): coming
services' date, time and kind only, and only while the church shows its
upcoming services."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.testing import (
    complete_setup,
    first_church,
    make_assignment,
    make_church,
    make_lineup,
    make_occasion,
    make_occasion_type,
    make_service,
    make_song,
    make_theme,
    make_user,
)
from apps.occasions.models import OccasionRequest
from apps.worship.models import ServiceTemplate
from apps.worship.public import MONTHS_AHEAD, calendar_section, chosen_month
from apps.worship.scheduling import shift_month

PRIVATE = "Quillfeather"


class ChosenMonthTests(TestCase):
    today = datetime.date(2026, 12, 3)

    def test_months_between_this_one_and_a_year_ahead(self):
        for value, expected in (
            ("2027-03", (2027, 3)),
            ("", (2026, 12)),
            ("nonsense", (2026, 12)),
            ("2027-13", (2026, 12)),
            ("2027-01-01", (2026, 12)),
            ("2020-01", (2026, 12)),
            ("2099-01", shift_month(2026, 12, MONTHS_AHEAD)),
        ):
            with self.subTest(value):
                self.assertEqual(chosen_month(value, self.today), expected)


class PublicCalendarTests(TestCase):
    def setUp(self):
        self.church = complete_setup(
            show_in_directory=True,
            show_upcoming_services=True,
            address="1 River Road",
        )
        ServiceTemplate.objects.for_church(self.church).update(name="Main gathering")
        self.url = reverse("churches:home", kwargs={"slug": self.church.slug})
        today = timezone.localdate()
        year, month = shift_month(today.year, today.month, 1)
        self.value = f"{year}-{month:02d}"
        self.when = timezone.make_aware(datetime.datetime(year, month, 10, 9))

    def service(self, name=f"{PRIVATE} service", **fields):
        fields.setdefault("starts_at", self.when)
        return make_service(name=name, **fields)

    def get(self, month=None, **params):
        if month:
            params["month"] = month
        return self.client.get(self.url, params)

    def days(self, page):
        section = next(s for s in page.context["tab_sections"] if s.label == "Calendar")
        return [day.date.day for day in section.context["days"]]

    def test_a_visitor_sees_the_day_the_time_and_the_kind(self):
        self.service()
        page = self.get(self.value)
        self.assertEqual(self.days(page), [10])
        self.assertContains(page, f'data-cal-day="{self.value}-10"')
        self.assertContains(page, "<dd>Main gathering</dd>", html=True)
        self.assertContains(page, "9:00 AM")
        facts = page.content.decode().split("pf-cal__facts", 1)[1].split("</dl>")[0]
        self.assertNotIn("1 River Road", facts)

    def test_nothing_private_is_shown(self):
        service = self.service(notes=f"{PRIVATE} notes")
        make_theme(service, title=f"{PRIVATE} theme")
        make_lineup(service, [make_song(title=f"{PRIVATE} song")])
        make_assignment(service, make_user(first_name=PRIVATE))
        make_occasion(
            occasion_for=f"{PRIVATE} couple",
            starts_at=self.when + datetime.timedelta(days=1),
        )
        page = self.get(self.value)
        self.assertEqual(self.days(page), [10, 11])
        self.assertNotContains(page, PRIVATE)
        # Not even for people who may see them in CHORD.
        self.client.force_login(make_user(role="administrator"))
        self.assertNotContains(self.get(self.value), PRIVATE)

    def test_cancelled_past_and_other_churches_services_stay_out(self):
        self.service(is_cancelled=True)
        make_service(
            name="Past", starts_at=timezone.now() - datetime.timedelta(hours=2)
        )
        other = complete_setup(make_church("Hope Hall"))
        make_service(church=other, starts_at=self.when)
        self.assertEqual(self.days(self.get(self.value)), [])
        self.assertEqual(self.days(self.get()), [])
        self.assertContains(self.get(self.value), "Nothing is scheduled in")

    def test_an_approved_booking_is_only_a_booked_time(self):
        when = self.when + datetime.timedelta(days=1)
        kind = make_occasion_type(name=f"{PRIVATE} wedding")
        make_occasion(kind, occasion_for=PRIVATE, venue=PRIVATE, starts_at=when)
        make_occasion(
            kind, starts_at=when + datetime.timedelta(days=2), is_cancelled=True
        )
        OccasionRequest.objects.create(  # only asked for, not approved
            church=self.church,
            requester=make_user(first_name=PRIVATE),
            occasion_type=kind,
            starts_at=when + datetime.timedelta(days=3),
            occasion_for=PRIVATE,
        )
        for role in (None, "administrator"):
            if role:  # the page reads the same for people who see bookings
                self.client.force_login(make_user(role=role))
            page = self.get(self.value)
            self.assertEqual(self.days(page), [11])
            self.assertContains(page, "<dd>Booked</dd>", html=True)
            self.assertNotContains(page, PRIVATE)

    def test_bookings_switched_off_marks_none(self):
        make_occasion(starts_at=self.when)
        church = first_church()
        church.disabled_modules = ["occasions"]
        church.save()
        self.assertEqual(self.days(self.get(self.value)), [])

    def test_it_offers_nothing_to_manage(self):
        self.service()
        self.client.force_login(make_user(role="administrator"))
        page = self.get(self.value).content.decode()
        calendar = page.split('id="pf-calendar"', 1)[1].split("</ol>", 1)[0]
        for tool in ("<form", "/worship/", "/occasions/", "data-form-modal"):
            self.assertNotIn(tool, calendar)

    def test_only_when_the_church_shows_its_services(self):
        self.service()
        for change in (
            {"show_upcoming_services": False},
            {"show_upcoming_services": True, "disabled_modules": ["worship"]},
        ):
            with self.subTest(change):
                church = first_church()
                for name, value in change.items():
                    setattr(church, name, value)
                church.save()
                page = self.get(self.value)
                self.assertNotContains(page, 'id="pf-calendar"')
                self.assertIsNone(calendar_section(church, page.wsgi_request))

    def test_a_private_church_has_no_page(self):
        complete_setup(show_in_directory=False)
        self.assertEqual(self.get(self.value).status_code, 404)

    def test_the_months(self):
        page = self.get()
        self.assertNotContains(page, 'aria-label="Previous month"')
        self.assertContains(page, f'href="?month={self.value}#pf-calendar"')
        page = self.get("2099-01")
        self.assertContains(page, 'aria-label="Previous month"')
        self.assertNotContains(page, 'aria-label="Next month"')

    def test_the_church_day_follows_its_time_zone(self):
        church = first_church()
        church.time_zone = "Pacific/Auckland"
        church.save()
        self.service(starts_at=self.when.replace(hour=20))
        self.assertEqual(self.days(self.get(self.value)), [11])


class MemberCalendarTests(TestCase):
    """CHORD's own calendar, as an ordinary member sees it: every service with
    its theme title, none of them a link (decision 0019)."""

    URL = reverse("worship:calendar")

    def setUp(self):
        complete_setup()
        self.service = make_service(
            name="Sunday gathering", starts_at=timezone.now() + datetime.timedelta(1)
        )
        make_theme(self.service, title="Shepherd theme")
        make_lineup(self.service, [make_song(title=f"{PRIVATE} song")])
        make_assignment(self.service, make_user(first_name=PRIVATE))
        make_occasion(occasion_for=PRIVATE, starts_at=self.service.starts_at)
        self.link = reverse(
            "worship:service", kwargs={"public_id": self.service.public_id}
        )
        local = timezone.localtime(self.service.starts_at)
        self.month = {"month": f"{local:%Y-%m}"}

    def get(self, **user):
        self.client.force_login(make_user(**user))
        return self.client.get(self.URL, self.month)

    def test_names_times_and_themes_only(self):
        page = self.get()
        self.assertContains(page, "Sunday gathering: Shepherd theme")
        self.assertContains(page, "Booked")
        self.assertContains(page, "has-events")
        self.assertNotContains(page, PRIVATE)
        self.assertNotContains(page, f'href="{self.link}"')
        self.assertNotContains(page, reverse("worship:service_create"))
        self.assertNotContains(page, reverse("worship:schedule_ahead"))
        self.assertContains(page, 'aria-label="Next month"')

    def test_everyone_with_more_keeps_theirs(self):
        for role in ("administrator", "editor", "scheduler"):
            with self.subTest(role):
                page = self.get(role=role)
                self.assertContains(page, f'href="{self.link}"')
                self.assertNotContains(page, "has-events")
        # A Viewer opens only the services they are assigned to.
        page = self.get(role="viewer")
        self.assertNotContains(page, f'href="{self.link}"')
        self.assertNotContains(page, "has-events")
        self.assertContains(
            self.get(role="scheduler"), reverse("worship:service_create")
        )

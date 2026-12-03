"""The shorter menu and the Requests page of people who only ask for bookings
(UI/UX owner, 3 Dec 2026; Design-Decisions.md, "Members who only ask for
bookings"). Everyone holding more keeps the menu they had."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Membership
from apps.core.testing import (
    complete_setup,
    first_church,
    make_church,
    make_occasion,
    make_occasion_type,
    make_service,
    make_tag,
    make_user,
)
from apps.occasions.models import OccasionRequest

HOME = reverse("home")
REQUESTS = reverse("public_requests:my_requests")
MINE = reverse("occasions:my_requests")
Status = OccasionRequest.Status


def page_of(church):
    return f'href="{reverse("churches:home", kwargs={"slug": church.slug})}'


class ApplicantTests(TestCase):
    def setUp(self):
        self.church = complete_setup(name="Grace Hall", show_in_directory=True)
        self.other = complete_setup(make_church("Hope Hall"), show_in_directory=True)
        self.member = make_user()
        self.days = 20

    def ask(self, church, requester=None, **fields):
        self.days += 1
        return OccasionRequest.objects.create(
            church=church,
            requester=requester or self.member,
            occasion_type=make_occasion_type(church=church),
            starts_at=timezone.now() + datetime.timedelta(days=self.days),
            occasion_for="Ana and Ben",
            **fields,
        )

    def get(self, url=HOME, user=None):
        self.client.force_login(user or self.member)
        return self.client.get(url)

    def sidebar(self, user=None, url=HOME):
        html = self.get(url, user).content.decode()
        return html.split('id="chord-sidebar"', 1)[1].split("</aside>", 1)[0]

    def test_the_menu_is_dashboard_requests_and_announcements(self):
        sidebar = self.sidebar()
        for label in (
            "Dashboard",
            "Requests",
            "Announcements",
            "Settings",
            "Sign Out",
        ):
            self.assertIn(f'<span class="chord-sb__label">{label}</span>', sidebar)
        for label in ("Planning", "Management", "Songs", "Members"):
            self.assertNotIn(f'<span class="chord-sb__label">{label}</span>', sidebar)
        self.assertNotIn("My Requests", sidebar)
        self.assertIn(f'href="{REQUESTS}"', sidebar)

    def test_the_pending_count_is_their_own_at_every_church(self):
        self.assertNotIn("chord-sb__badge", self.sidebar())
        self.ask(self.church)
        self.ask(self.other)
        self.ask(self.church, status=Status.DECLINED)
        self.ask(self.church, requester=make_user())
        self.assertIn('aria-label="2 pending requests">2</span>', self.sidebar())

    def test_requests_is_the_current_page(self):
        current = f'class="chord-sb__link is-active" href="{REQUESTS}"'
        for url in (REQUESTS, MINE):
            with self.subTest(url):
                self.assertIn(current, self.sidebar(url=url))

    def test_requests_lists_every_church_with_its_page(self):
        self.ask(self.church)
        self.ask(self.other, status=Status.DECLINED, decline_reason="Hall closed.")
        self.ask(self.other, requester=make_user(), note="Not theirs")
        page = self.get(REQUESTS)
        self.assertContains(page, '<h1 class="h3 mb-0">Requests</h1>')
        self.assertEqual(len(page.context["object_list"]), 2)
        for church in (self.church, self.other):
            self.assertContains(page, f"{church.name} · ")
            self.assertContains(page, f'aria-label="View Church: {church.name}"')
            self.assertContains(page, page_of(church))
        self.assertContains(page, "Pending")
        self.assertContains(page, "Declined")
        self.assertContains(page, "Reason: Hall closed.")

    def test_an_approved_request_shows_a_moved_time(self):
        record = self.ask(self.church, status=Status.APPROVED)
        record.occasion = make_occasion(record.occasion_type)
        record.save()
        self.assertContains(self.get(REQUESTS), "Booked for")

    def test_a_private_church_has_no_view_church(self):
        self.other.show_in_directory = False
        self.other.save()
        self.ask(self.church)
        self.ask(self.other)
        page = self.get(REQUESTS)
        self.assertContains(page, "Hope Hall · ")
        self.assertNotContains(page, 'aria-label="View Church: Hope Hall"')
        self.assertNotContains(page, page_of(self.other))
        self.assertContains(page, 'aria-label="View Church: Grace Hall"')
        # The panel names the latest request's church, with no link.
        sidebar = self.sidebar()
        self.assertIn('class="chord-sb__church" title="Hope Hall">', sidebar)
        self.assertNotIn("chord-sb__church--link", sidebar)

    def test_the_church_panel_is_the_latest_requests_church(self):
        # No request yet: the Current Church.
        sidebar = self.sidebar()
        self.assertIn(page_of(self.church), sidebar)
        self.assertIn('<span class="chord-sb__church-name">Grace Hall</span>', sidebar)
        self.ask(self.other)
        sidebar = self.sidebar()
        self.assertIn(page_of(self.other), sidebar)
        self.assertIn('<span class="chord-sb__church-name">Hope Hall</span>', sidebar)
        self.assertNotIn(page_of(self.church), sidebar)
        self.ask(self.church)
        self.assertIn(page_of(self.church), self.sidebar())

    def test_a_member_of_two_churches_still_switches(self):
        Membership.objects.create(user=self.member, church=self.other)
        self.ask(self.other)
        sidebar = self.sidebar()
        self.assertIn(
            reverse("church:switch", kwargs={"slug": self.other.slug}), sidebar
        )
        self.assertIn("View Hope Hall", sidebar)
        self.assertIn(page_of(self.other), sidebar)

    def test_request_a_booking_is_on_the_page(self):
        self.assertNotContains(self.get(REQUESTS), 'id="booking-popup"')
        make_occasion_type(church=self.church)
        page = self.get(REQUESTS)
        self.assertContains(page, 'id="booking-popup"')
        self.assertContains(page, f'href="{reverse("occasions:request")}"')
        # The panel names another church, so the button names this one.
        self.ask(self.other)
        self.assertContains(self.get(REQUESTS), "Request a booking at Grace Hall")

    def test_the_calendar_opens_from_the_dashboard(self):
        service = make_service(name="Sunday gathering")
        page = self.get()
        self.assertContains(page, "Sunday gathering")
        self.assertContains(page, "View calendar")
        # They open no service (decision 0019): the list leads to the calendar.
        self.assertEqual(self.get(reverse("worship:calendar")).status_code, 200)
        self.assertRedirects(
            self.get(reverse("worship:home")), reverse("worship:calendar")
        )
        one = reverse("worship:service", kwargs={"public_id": service.public_id})
        self.assertEqual(self.get(one).status_code, 404)
        self.assertContains(
            self.get(reverse("worship:calendar")),
            '<span class="chord-hd__page">Calendar</span>',
            html=True,
        )

    def test_a_ministry_label_changes_nothing(self):
        person = make_user(tags=[make_tag("Elder")])
        self.assertIn(">Requests</span>", self.sidebar(person))

    def test_everyone_with_more_keeps_their_menu(self):
        # Administrators have My Requests too: test_my_requests_admin.py.
        people = [
            make_user(role=role)
            for role in (
                "editor",
                "scheduler",
                "scheduler_editor",
                "viewer",
            )
        ]
        for person in people:
            with self.subTest(person.role_in(first_church())):
                self.ask(self.other, requester=person)
                sidebar = self.sidebar(person)
                self.assertIn('<span class="chord-sb__label">Planning</span>', sidebar)
                self.assertIn(
                    '<span class="chord-sb__label">Management</span>', sidebar
                )
                self.assertNotIn(">Requests</span>", sidebar)
                self.assertNotIn(
                    '<span class="chord-sb__church-name">Hope Hall</span>', sidebar
                )
                page = self.get(REQUESTS, person)
                self.assertContains(page, '<h1 class="h3 mb-0">My requests</h1>')
                self.assertNotContains(page, "View Church")

    def test_with_bookings_switched_off_the_menu_is_as_before(self):
        complete_setup(disabled_modules=["occasions"])
        sidebar = self.sidebar()
        self.assertIn('<span class="chord-sb__label">Planning</span>', sidebar)
        self.assertNotIn(">Requests</span>", sidebar)

    def test_a_person_with_no_church_has_view_church(self):
        person = make_user(church=False)
        self.ask(self.other, requester=person)
        page = self.get(REQUESTS, person)
        self.assertContains(page, 'aria-label="View Church: Hope Hall"')
        self.assertNotContains(page, 'id="chord-sidebar"')
        self.assertNotContains(page, 'id="booking-popup"')

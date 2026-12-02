"""Administrators' own requests (UI/UX owner, 3 Dec 2026): My Requests beside
All Bookings, each with its own pending count. Editors, who approve without
managing the church, keep the menu they had (28 Nov 2026)."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.testing import (
    complete_setup,
    make_church,
    make_occasion_type,
    make_user,
)
from apps.occasions.models import Occasion, OccasionRequest

HOME = reverse("home")
MINE = reverse("public_requests:my_requests")
ALL = reverse("occasions:list")


class AdministratorRequestsTests(TestCase):
    def setUp(self):
        self.church = complete_setup(show_in_directory=True)
        self.other = complete_setup(make_church("Hope Hall"), show_in_directory=True)
        self.type = make_occasion_type(church=self.church, name="Garden wedding")
        self.admin = make_user(role="administrator")
        self.days = 20

    def ask(self, requester, church=None):
        self.days += 1
        church = church or self.church
        return OccasionRequest.objects.create(
            church=church,
            requester=requester,
            occasion_type=self.type
            if church == self.church
            else make_occasion_type(church=church),
            starts_at=timezone.now() + datetime.timedelta(days=self.days),
            occasion_for="Ana and Ben",
        )

    def get(self, url=HOME, user=None):
        self.client.force_login(user or self.admin)
        return self.client.get(url)

    def menu(self, user=None, url=HOME):
        html = self.get(url, user).content.decode()
        return html.split('id="chord-sb-nav"', 1)[1].split("</nav>", 1)[0]

    def test_both_links_are_in_the_bookings_group(self):
        menu = self.menu()
        self.assertIn(f'href="{ALL}"', menu)
        self.assertIn(f'href="{MINE}"', menu)
        self.assertIn(">My Requests<", menu)

    def test_each_has_its_own_count(self):
        self.ask(make_user())
        self.ask(make_user())
        self.ask(self.admin, church=self.other)
        menu = self.menu()
        self.assertIn('All Bookings <span class="chord-sb__badge" aria-label="2 ', menu)
        self.assertIn('aria-label="1 pending of your own">1</span>', menu)

    def test_the_page_lists_only_their_own_at_every_church(self):
        self.ask(make_user())
        mine = self.ask(self.admin)
        there = self.ask(self.admin, church=self.other)
        page = self.get(MINE)
        self.assertEqual(set(page.context["object_list"]), {mine, there})
        self.assertContains(page, '<h1 class="h3 mb-0">My requests</h1>')
        self.assertContains(page, 'aria-label="View Church: Hope Hall"')
        self.assertIn('aria-current="page">My Requests', self.menu(url=MINE))
        self.assertIn('aria-current="page">All Bookings', self.menu(url=ALL))

    def test_they_request_a_booking_from_it(self):
        page = self.get(MINE)
        self.assertContains(page, "Request a booking")
        self.assertContains(page, f'data-popup-url="{reverse("occasions:request")}"')
        start = timezone.localtime() + datetime.timedelta(days=30)
        self.client.post(
            reverse("occasions:request"),
            {
                "occasion_type": self.type.pk,
                "occasion_for": "My own",
                "starts_at_0": f"{start:%Y-%m-%d}",
                "starts_at_1": "13:00",
            },
        )
        self.assertEqual(OccasionRequest.objects.get().requester, self.admin)

    def test_the_bookings_page_still_offers_new_booking(self):
        page = self.get(ALL)
        self.assertContains(page, f'data-popup-url="{reverse("occasions:create")}"')
        self.assertNotContains(page, ">My requests</a>")

    def test_approving_works_as_before_their_own_included(self):
        for requester in (make_user(), self.admin):
            record = self.ask(requester)
            url = reverse("occasions:decide", kwargs={"public_id": record.public_id})
            start = timezone.localtime(record.starts_at)
            self.client.force_login(self.admin)
            self.client.post(
                url,
                {
                    "action": "approve",
                    "starts_at_0": f"{start:%Y-%m-%d}",
                    "starts_at_1": f"{start:%H:%M}",
                },
            )
            record.refresh_from_db()
            self.assertEqual(record.status, OccasionRequest.Status.APPROVED)
        self.assertEqual(Occasion.objects.count(), 2)

    def test_editors_and_the_rest_are_unchanged(self):
        for role in ("editor", "scheduler", "schedule_viewer", "viewer"):
            person = make_user(role=role)
            self.ask(person)
            with self.subTest(role):
                menu = self.menu(person)
                self.assertNotIn(f'href="{MINE}"', menu)
                self.assertNotIn("of your own", menu)
                page = self.get(MINE, person)
                self.assertNotContains(page, "View Church")
                self.assertNotContains(page, 'id="booking-popup"')

    def test_with_bookings_off_there_is_no_link(self):
        complete_setup(disabled_modules=["occasions"])
        self.assertNotIn(f'href="{MINE}"', self.menu())

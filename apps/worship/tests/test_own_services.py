"""A Viewer sees only the services they are assigned to (the owner, 3 Dec
2026; decision 0019): in the list, the calendar, the dashboard, My schedule,
on service pages and in booking messages. Everyone else sees every one."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.church import dashboard
from apps.core.testing import (
    complete_setup,
    first_church,
    make_assignment,
    make_lineup,
    make_service,
    make_song,
    make_team_tag,
    make_theme,
    make_user,
)
from apps.occasions import rules
from apps.teams import rostering

EVERYONE_ELSE = (None, "scheduler", "editor", "scheduler_editor", "administrator")


class OwnServicesTestCase(TestCase):
    def setUp(self):
        complete_setup()
        now = timezone.now()
        self.mine = make_service(
            name="Mine Today", starts_at=now + datetime.timedelta(days=2)
        )
        self.other = make_service(
            name="Someone Elses", starts_at=now + datetime.timedelta(days=3)
        )
        self.past_other = make_service(
            name="Past Elses", starts_at=now - datetime.timedelta(days=9)
        )
        make_theme(self.other, title="Hidden theme")
        self.vocals = make_team_tag("Alto")
        self.viewer = make_user(role="viewer")
        self.assignment = make_assignment(self.mine, self.viewer, self.vocals)
        self.client.force_login(self.viewer)

    def page(self, name, **query):
        return self.client.get(reverse(name), query)

    def service_page(self, service, name="service"):
        return self.client.get(
            reverse(f"worship:{name}", kwargs={"public_id": service.public_id})
        )

    def reply(self, answer, **data):
        return self.client.post(
            reverse("teams:reply", kwargs={"public_id": self.assignment.public_id}),
            {"reply": answer, **data},
        )


class ViewerTests(OwnServicesTestCase):
    def test_the_list_shows_only_their_own(self):
        page = self.page("worship:home")
        self.assertContains(page, "Mine Today")
        self.assertNotContains(page, "Someone Elses")
        self.assertNotContains(page, "Hidden theme")
        self.assertNotContains(self.page("worship:home", when="past"), "Past Elses")

    def test_searching_doesnt_find_the_others(self):
        self.assertNotContains(self.page("worship:home", q="Elses"), "Someone Elses")
        self.assertNotContains(self.page("worship:home", q="Hidden"), "Someone Elses")

    def test_the_calendar_shows_only_their_own(self):
        for service in (self.mine, self.other):
            month = timezone.localtime(service.starts_at).strftime("%Y-%m")
            page = self.page("worship:calendar", month=month)
            self.assertNotContains(page, "Someone Elses")
            if service == self.mine:
                self.assertContains(page, "Mine Today")

    def test_the_dashboard_shows_and_counts_only_their_own(self):
        page = self.page("home")
        self.assertContains(page, "Mine Today")
        self.assertNotContains(page, "Someone Elses")
        upcoming = next(
            stat
            for stat in dashboard.stats(page.wsgi_request)
            if stat.label.startswith("Upcoming")
        )
        self.assertEqual(upcoming.value, 1)

    def test_pages_of_other_services_dont_open(self):
        make_lineup(self.other, [make_song()])
        self.assertEqual(self.service_page(self.mine).status_code, 200)
        for name in ("service", "lineup"):
            self.assertEqual(self.service_page(self.other, name).status_code, 404, name)

    def test_accepting_keeps_it_and_declining_takes_it_away(self):
        self.reply("accepted")
        self.assertEqual(self.service_page(self.mine).status_code, 200)
        self.assignment.reply = "pending"
        self.assignment.save()
        response = self.reply("declined", back="service")
        # Not back to a page they can no longer open.
        self.assertRedirects(response, reverse("teams:my_schedule"))
        self.assertEqual(self.service_page(self.mine).status_code, 404)
        self.assertNotContains(self.page("worship:home"), "Mine Today")

    def test_my_schedule_links_only_what_opens(self):
        link = reverse("worship:service", kwargs={"public_id": self.mine.public_id})
        self.assertContains(self.page("teams:my_schedule"), link)
        self.reply("declined")
        page = self.page("teams:my_schedule")
        self.assertContains(page, "Mine Today")
        self.assertNotContains(page, link)

    def test_a_swap_they_can_take_is_named_but_doesnt_open_until_taken(self):
        asker = make_user(role="viewer")
        theirs = make_assignment(self.other, asker, self.vocals, reply="accepted")
        rostering.request_swap(theirs, asker)
        link = reverse("worship:service", kwargs={"public_id": self.other.public_id})
        page = self.page("teams:my_schedule")
        self.assertContains(page, "Someone Elses")
        self.assertNotContains(page, link)
        rostering.take_swap(theirs.swap_requests.get(), self.viewer)
        self.assertEqual(self.service_page(self.other).status_code, 200)
        self.assertContains(self.page("teams:my_schedule"), link)
        # The person who gave it away no longer sees it.
        self.client.force_login(asker)
        self.assertEqual(self.service_page(self.other).status_code, 404)

    def test_with_nothing_assigned_the_list_says_so(self):
        self.client.force_login(make_user(role="viewer"))
        self.assertContains(
            self.page("worship:home"), "You aren&#x27;t assigned to any coming"
        )

    def test_a_booking_message_names_only_their_own(self):
        self.viewer.current_church = first_church()
        for service, named in ((self.mine, True), (self.other, False)):
            found = rules.clashes(first_church(), service.starts_at, service.ends_at)
            message = rules.clash_message(found, self.viewer)
            self.assertEqual(service.name in message, named, service.name)


class OthersTests(OwnServicesTestCase):
    def test_everyone_else_still_sees_every_service(self):
        for role in EVERYONE_ELSE:
            with self.subTest(role=role):
                self.client.force_login(make_user(role=role))
                page = self.page("worship:home")
                self.assertContains(page, "Mine Today")
                self.assertContains(page, "Someone Elses")
                self.assertEqual(self.service_page(self.other).status_code, 200)

    def test_with_teams_off_a_viewer_sees_every_service(self):
        complete_setup(disabled_modules=["teams"])
        self.assertContains(self.page("worship:home"), "Someone Elses")
        self.assertEqual(self.service_page(self.other).status_code, 200)

    def test_planners_in_both_jobs_arent_limited_when_assigned(self):
        for role in ("scheduler", "editor"):
            person = make_user(role=role)
            make_assignment(self.mine, person, make_team_tag())
            self.client.force_login(person)
            self.assertContains(self.page("worship:home"), "Someone Elses")

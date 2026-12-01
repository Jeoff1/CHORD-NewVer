"""Several services a day (owner, 1 Dec 2026): a worship service can't
overlap another worship service or a booking, neither cancelled, nor can a
longer template make its services overlap; back-to-back times are fine.
Services carry their time in their name, and a song sung at several
services in one day counts once."""

import datetime
import zoneinfo

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_lineup,
    make_occasion,
    make_occasion_type,
    make_service,
    make_song,
    make_user,
)
from apps.worship import ranking, reports, scheduling
from apps.worship.models import ServiceTemplate, WorshipService
from apps.worship.playlists import playlist_name

MANILA = zoneinfo.ZoneInfo("Asia/Manila")
SCHEDULER = [
    "worship.view_worshipservice",
    "worship.add_worshipservice",
    "worship.change_worshipservice",
]
SEES_BOOKINGS = SCHEDULER + ["occasions.view_occasion"]


def at(hour, minute=0, day=2):
    """A moment on a Sunday in March 2031, in the church's time zone."""
    return datetime.datetime(2031, 3, day, hour, minute, tzinfo=MANILA)


def typed(moment):
    return moment.astimezone(MANILA).strftime("%Y-%m-%dT%H:%M")


class BookedTimeTestCase(TestCase):
    def setUp(self):
        complete_setup()
        # The church's default template is 90 minutes long.
        self.main = ServiceTemplate.objects.get()
        self.youth = ServiceTemplate.objects.create(
            church=first_church(), name="Youth Service", length_minutes=60
        )
        self.client.force_login(make_user(perms=SEES_BOOKINGS))

    def add(self, template, moment):
        return self.client.post(
            reverse("worship:service_create"),
            {
                "template": template.pk,
                "name": "",
                "starts_at": typed(moment),
                "rehearsal_at": "",
                "notes": "",
            },
        )

    def move(self, service, moment, **extra):
        data = {
            "template": service.template_id,
            "name": service.name,
            "starts_at": typed(moment),
            "rehearsal_at": "",
            "notes": service.notes,
            **extra,
        }
        return self.client.post(
            reverse("worship:service_update", kwargs={"public_id": service.public_id}),
            data,
        )


class ServiceClashTests(BookedTimeTestCase):
    def test_four_services_a_day_and_back_to_back_times_are_fine(self):
        for moment in (at(7), at(9), at(13), at(18)):
            with self.subTest(moment=moment):
                self.assertEqual(self.add(self.main, moment).status_code, 302)
        # 9:00 to 10:30, then 10:30: back to back.
        self.assertEqual(self.add(self.youth, at(10, 30)).status_code, 302)
        self.assertEqual(WorshipService.objects.count(), 5)

    def test_an_overlapping_service_is_refused(self):
        self.add(self.main, at(9))
        response = self.add(self.youth, at(10))
        self.assertContains(
            response,
            "That time overlaps Worship Service on Mar 2 from 9:00 AM to 10:30 AM. "
            "Choose another date or time.",
        )
        self.assertEqual(WorshipService.objects.count(), 1)

    def test_the_same_time_on_another_template_is_refused(self):
        self.add(self.main, at(9))
        response = self.add(self.youth, at(9))
        self.assertContains(response, "That time overlaps Worship Service")
        self.assertEqual(WorshipService.objects.count(), 1)

    def test_a_service_starting_inside_a_later_one_is_refused(self):
        self.add(self.youth, at(10))
        response = self.add(self.main, at(9))
        self.assertContains(response, "That time overlaps Youth Service")

    def test_a_cancelled_service_frees_its_time(self):
        make_service(template=self.main, starts_at=at(9), is_cancelled=True)
        self.assertEqual(self.add(self.youth, at(9)).status_code, 302)

    def test_moving_a_service_into_another_is_refused(self):
        make_service(template=self.main, starts_at=at(9))
        youth = make_service(template=self.youth, starts_at=at(11))
        response = self.move(youth, at(10))
        self.assertContains(response, "That time overlaps Worship Service")
        youth.refresh_from_db()
        self.assertEqual(youth.starts_at, at(11))

    def test_uncancelling_into_a_taken_time_is_refused(self):
        make_service(template=self.main, starts_at=at(9))
        youth = make_service(template=self.youth, starts_at=at(9), is_cancelled=True)
        response = self.move(youth, at(9), is_cancelled="")
        self.assertContains(response, "That time overlaps Worship Service")
        youth.refresh_from_db()
        self.assertTrue(youth.is_cancelled)

    def test_notes_alone_save_over_an_older_overlap(self):
        make_service(template=self.main, starts_at=at(9))
        # Stored directly, from before the rule.
        youth = make_service(template=self.youth, starts_at=at(10))
        response = self.move(youth, at(10), notes="Bring the chairs")
        self.assertEqual(response.status_code, 302)
        youth.refresh_from_db()
        self.assertEqual(youth.notes, "Bring the chairs")


class BookingClashTests(BookedTimeTestCase):
    def setUp(self):
        super().setUp()
        self.wedding = make_occasion_type(name="Anniversary")

    def test_a_booking_blocks_the_time(self):
        make_occasion(self.wedding, starts_at=at(10), occasion_for="Ana and Ben")
        response = self.add(self.main, at(9))
        self.assertContains(
            response,
            "That time overlaps Anniversary: Ana and Ben on Mar 2 from 10:00 AM to "
            "12:00 PM. Choose another date or time.",
        )
        self.assertFalse(WorshipService.objects.exists())

    def test_without_seeing_bookings_it_says_a_booking(self):
        self.client.force_login(make_user(perms=SCHEDULER))
        make_occasion(self.wedding, starts_at=at(10))
        response = self.add(self.main, at(9))
        self.assertContains(
            response, "That time overlaps a booking on Mar 2 from 10:00 AM to 12:00 PM."
        )
        self.assertNotContains(response, "Anniversary")

    def test_after_a_booking_ends_the_time_is_free(self):
        make_occasion(self.wedding, starts_at=at(7))
        self.assertEqual(self.add(self.main, at(9)).status_code, 302)

    def test_a_cancelled_booking_doesnt_block(self):
        make_occasion(self.wedding, starts_at=at(9), is_cancelled=True)
        self.assertEqual(self.add(self.main, at(9)).status_code, 302)

    def test_bookings_switched_off_dont_block(self):
        make_occasion(self.wedding, starts_at=at(9))
        complete_setup(disabled_modules=["occasions"])
        self.assertEqual(self.add(self.main, at(9)).status_code, 302)


class ScheduleAheadClashTests(BookedTimeTestCase):
    def setUp(self):
        super().setUp()
        self.main.weekday = ServiceTemplate.Weekday.SUNDAY
        self.main.start_time = datetime.time(9, 0)
        self.main.save()

    def test_a_taken_week_is_skipped_and_named(self):
        make_service(template=self.youth, starts_at=at(9, 30, day=9))
        skipped = []
        created = scheduling.schedule_ahead(
            self.main, 3, None, today=datetime.date(2031, 2, 28), skipped=skipped
        )
        self.assertEqual(
            [service.starts_at for service in created], [at(9), at(9, day=16)]
        )
        self.assertEqual(skipped, [datetime.date(2031, 3, 9)])

    def test_the_page_says_which_dates_were_skipped(self):
        tomorrow = timezone.localdate(timezone=MANILA) + datetime.timedelta(days=1)
        self.main.weekday = tomorrow.weekday()
        self.main.save()
        make_service(
            template=self.youth,
            starts_at=datetime.datetime.combine(
                tomorrow, datetime.time(9, 30), tzinfo=MANILA
            ),
        )
        response = self.client.post(
            reverse("worship:schedule_ahead"),
            {"template": self.main.pk, "weeks": 2},
            follow=True,
        )
        self.assertContains(response, "1 service was added to the schedule.")
        self.assertContains(
            response,
            f"Not added on {tomorrow:%b} {tomorrow.day}: that time overlaps another "
            "worship service or a booking.",
        )


class NamesWithTheTimeTests(TestCase):
    def setUp(self):
        complete_setup()

    def test_a_service_is_named_with_its_date_and_time(self):
        service = make_service(name="Sunday Service", starts_at=at(9))
        with timezone.override(MANILA):
            self.assertEqual(str(service), "Sunday Service, Mar 2, 2031, 9:00 AM")
        evening = make_service(name="Sunday Service", starts_at=at(18))
        with timezone.override(MANILA):
            self.assertNotEqual(str(service), str(evening))

    def test_its_playlist_is_named_with_the_time_too(self):
        service = make_service(name="Sunday Service", starts_at=at(18, 30))
        lineup = make_lineup(service, [make_song()])
        self.assertEqual(playlist_name(lineup), "Sunday Service – Mar 2, 6:30 PM")


class OnceADayTests(TestCase):
    """A song counts once a day (owner, 1 Dec 2026): several services that
    day singing it are one use, and an earlier service the same day doesn't
    hold it back at the next one."""

    def setUp(self):
        complete_setup()
        self.song = make_song(title="Holy, Holy, Holy")

    def test_an_earlier_service_that_day_doesnt_hold_a_song_back(self):
        last_week = make_service(starts_at=at(9, day=2) - datetime.timedelta(weeks=1))
        make_lineup(last_week, [self.song])
        early = make_service(starts_at=at(7))
        make_lineup(early, [self.song])
        late = make_service(starts_at=at(9))
        usage = ranking.song_usage(late)[self.song.pk]
        self.assertEqual(usage.times, 1)
        self.assertEqual(usage.last_used, datetime.date(2031, 2, 23))

    def test_only_that_day_means_no_usage_at_all(self):
        make_lineup(make_service(starts_at=at(7)), [self.song])
        self.assertNotIn(
            self.song.pk, ranking.song_usage(make_service(starts_at=at(9)))
        )

    def test_the_report_counts_a_day_once_and_not_as_a_repeat(self):
        held = datetime.datetime(2025, 3, 2, 7, 0, tzinfo=MANILA)
        for hour in (0, 2, 6):
            service = make_service(starts_at=held + datetime.timedelta(hours=hour))
            make_lineup(service, [self.song])
        rows = reports.song_usage(first_church(), window_weeks=4)
        row = next(row for row in rows if row.song == self.song)
        self.assertEqual(row.times, 1)
        self.assertFalse(row.sung_again)


class LongerTemplateTests(BookedTimeTestCase):
    """Making a template longer mustn't make its upcoming services overlap
    anything (owner, 1 Dec 2026); shortening never checks."""

    def setUp(self):
        super().setUp()
        self.client.force_login(make_administrator())

    def lengthen(self, minutes):
        return self.client.post(
            reverse("worship:template_update", kwargs={"pk": self.main.pk}),
            {
                "name": self.main.name,
                "length_minutes": str(minutes),
                "sort_order": "10",
                "is_active": "on",
                "slots-TOTAL_FORMS": "0",
                "slots-INITIAL_FORMS": "0",
                "slots-MIN_NUM_FORMS": "0",
                "slots-MAX_NUM_FORMS": "1000",
            },
        )

    def test_its_own_services_running_into_each_other_are_refused(self):
        make_service(template=self.main, starts_at=at(9))
        make_service(template=self.main, starts_at=at(10, 30))
        response = self.lengthen(120)
        self.assertContains(
            response,
            "At 120 minutes, Worship Service, Mar 2, 2031, 9:00 AM would overlap "
            "Worship Service from 10:30 AM to 12:00 PM. Keep it shorter, or move "
            "one of them first.",
        )
        self.main.refresh_from_db()
        self.assertEqual(self.main.length_minutes, 90)

    def test_a_booking_in_the_way_is_refused(self):
        make_service(template=self.main, starts_at=at(9))
        make_occasion(
            make_occasion_type(name="Anniversary"),
            starts_at=at(10, 45),
            occasion_for="Ana and Ben",
        )
        response = self.lengthen(120)
        self.assertContains(response, "would overlap Anniversary: Ana and Ben")
        self.main.refresh_from_db()
        self.assertEqual(self.main.length_minutes, 90)

    def test_with_room_it_saves(self):
        make_service(template=self.main, starts_at=at(9))
        make_service(template=self.youth, starts_at=at(11))
        self.assertRedirects(self.lengthen(120), reverse("worship:template_list"))
        self.main.refresh_from_db()
        self.assertEqual(self.main.length_minutes, 120)

    def test_services_already_held_and_shortening_dont_count(self):
        held = datetime.datetime(2025, 3, 2, 9, 0, tzinfo=MANILA)
        make_service(template=self.main, starts_at=held)
        make_service(template=self.main, starts_at=held + datetime.timedelta(hours=1))
        self.assertEqual(self.lengthen(120).status_code, 302)
        # An older overlap among upcoming services doesn't block shortening.
        make_service(template=self.main, starts_at=at(9))
        make_service(template=self.youth, starts_at=at(10))
        self.assertEqual(self.lengthen(60).status_code, 302)

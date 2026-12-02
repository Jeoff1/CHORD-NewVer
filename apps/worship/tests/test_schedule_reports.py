"""The schedule reports (the owner, 3 Dec 2026): services, coming up, team and
readiness, as a monthly calendar or a list, printed or as CSV."""

import csv
import datetime
import io
import zoneinfo

from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts import admin_access
from apps.accounts.models import Membership, Tag
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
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
from apps.worship import schedule_reports as sr

MANILA = zoneinfo.ZoneInfo("Asia/Manila")
TODAY = datetime.date(2026, 12, 3)  # a Thursday
URLS = {
    sr.SERVICES: reverse("worship:report_services"),
    sr.COMING_UP: reverse("worship:report_coming_up"),
    sr.TEAM: reverse("worship:report_team"),
    sr.READINESS: reverse("worship:report_readiness"),
}
CSV_MARK = "﻿"


def at(year, month, day, hour=9, minute=0):
    return datetime.datetime(year, month, day, hour, minute, tzinfo=MANILA)


class PeriodTests(SimpleTestCase):
    """The next 30 days first, quick dates, months and custom dates."""

    def dates(self, **data):
        period = sr.read_period(data, TODAY)
        return period.start.isoformat(), period.end.isoformat()

    def test_the_next_30_days_unless_asked(self):
        for data in ({}, {"period": ""}, {"period": "nonsense"}):
            self.assertEqual(self.dates(**data), ("2026-12-03", "2027-01-01"))

    def test_quick_dates(self):
        self.assertEqual(self.dates(period="week"), ("2026-11-29", "2026-12-05"))
        self.assertEqual(self.dates(period="month"), ("2026-12-01", "2026-12-31"))
        self.assertEqual(self.dates(period="next-month"), ("2027-01-01", "2027-01-31"))

    def test_a_week_starts_on_sunday(self):
        for day in (datetime.date(2026, 11, 29), datetime.date(2026, 12, 5)):
            self.assertEqual(
                sr.read_period({"period": "week"}, day).start,
                datetime.date(2026, 11, 29),
            )

    def test_the_calendars_arrows_name_a_month(self):
        self.assertEqual(
            self.dates(period="month", month="2027-02"), ("2027-02-01", "2027-02-28")
        )
        for wrong in ("2027-13", "x", "2027", ""):
            self.assertEqual(
                self.dates(period="month", month=wrong), ("2026-12-01", "2026-12-31")
            )

    def test_custom_dates(self):
        self.assertEqual(
            self.dates(period="custom", start="2026-01-05", end="2026-01-05"),
            ("2026-01-05", "2026-01-05"),
        )

    def test_dates_that_cant_be_used_say_why(self):
        for start, end, message in (
            ("", "2026-01-05", "Choose both"),
            ("2026-01-05", "x", "Choose both"),
            ("2026-01-06", "2026-01-05", "before the From date"),
            ("2026-01-01", "2027-01-02", "one year apart"),
        ):
            period = sr.read_period(
                {"period": "custom", "start": start, "end": end}, TODAY
            )
            self.assertIn(message, period.error)
            self.assertEqual(period.start, TODAY)

    def test_every_month_the_dates_touch(self):
        period = sr.read_period({}, TODAY)
        self.assertEqual(
            period.months, [datetime.date(2026, 12, 1), datetime.date(2027, 1, 1)]
        )
        year = sr.Period(
            "custom", datetime.date(2026, 1, 31), datetime.date(2027, 1, 1)
        )
        self.assertEqual(len(year.months), 13)

    def test_the_day_of_the_week(self):
        self.assertEqual(sr.read_weekday({"day": "6"}), 6)
        for nothing in ("", "7", "x", "-1", "06"):
            self.assertIsNone(sr.read_weekday({"day": nothing}))


class ReportTestCase(TestCase):
    def setUp(self):
        complete_setup()
        self.church = first_church()
        self.admin = make_administrator()
        self.scheduler = make_user(role="scheduler")
        self.client.force_login(self.scheduler)

    def get(self, kind, *, dates=("2026-12-01", "2026-12-31"), **data):
        if dates:
            data = {"period": "custom", "start": dates[0], "end": dates[1], **data}
        return self.client.get(URLS[kind], data)

    def report(self, kind, **data):
        return self.get(kind, **data).context["report"]

    def table(self, kind, **data):
        """The list as ``{column: text}`` rows."""
        report = self.report(kind, **data)
        return [
            dict(
                zip(
                    report.columns,
                    ["; ".join(c.lines) or c.text for c in row],
                    strict=True,
                )
            )
            for row in report.rows
        ]

    def csv(self, kind, **data):
        answer = self.get(kind, format="csv", **data)
        text = answer.content.decode()
        self.assertTrue(text.startswith(CSV_MARK))
        return answer, list(csv.reader(io.StringIO(text.removeprefix(CSV_MARK))))


class WhoTests(ReportTestCase):
    """Admin, Scheduler and Editor; booking details for the Admin only."""

    def test_who_opens_them(self):
        for key, status in (
            ("administrator", 200),
            ("scheduler_editor", 200),
            ("scheduler", 200),
            ("editor", 200),
            ("viewer", 403),
            (None, 403),
        ):
            self.client.force_login(make_user(role=key))
            for kind in sr.KINDS:
                for extra in ({}, {"view": "list"}, {"format": "csv"}):
                    with self.subTest(key=key, kind=kind, **extra):
                        answer = self.client.get(URLS[kind], extra)
                        self.assertEqual(answer.status_code, status)

    def test_signed_out_people_sign_in_first(self):
        self.client.logout()
        for url in URLS.values():
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_the_reports_page_and_the_sidebar_lead_to_them(self):
        page = self.client.get(reverse("worship:reports"))
        for url in URLS.values():
            self.assertContains(page, f'href="{url}"')
        self.client.force_login(make_user(role="viewer"))
        home = self.client.get(reverse("home"))
        self.assertNotContains(home, f'href="{reverse("worship:reports")}"')

    def test_booking_details_only_for_people_who_see_bookings(self):
        wedding = make_occasion_type(church=self.church, name="Vow renewal")
        make_occasion(wedding, starts_at=at(2026, 12, 12), occasion_for="Ana and Ben")
        for user, shown in ((self.admin, True), (self.scheduler, False)):
            self.client.force_login(user)
            for view in ("calendar", "list"):
                page = self.get(sr.COMING_UP, view=view)
                self.assertEqual("Ana and Ben" in page.content.decode(), shown)
                self.assertEqual("Vow renewal" in page.content.decode(), shown)
            answer, rows = self.csv(sr.COMING_UP)
            self.assertEqual("Ana and Ben" in str(rows), shown)
            self.assertEqual("Booked" in str(rows), not shown)

    def test_an_editor_with_admin_access_sees_booking_details(self):
        editor = make_user(role="editor")
        wedding = make_occasion_type(church=self.church, name="Vow renewal")
        make_occasion(wedding, starts_at=at(2026, 12, 12), occasion_for="Ana and Ben")
        self.client.force_login(editor)
        self.assertNotContains(self.get(sr.COMING_UP), "Ana and Ben")
        admin_access.lend(Membership.objects.get(user=editor), self.admin)
        self.assertContains(self.get(sr.COMING_UP), "Ana and Ben")

    def test_another_churchs_schedule_is_never_shown(self):
        other = make_church("Hope Chapel")
        theirs = make_service(church=other, name="Theirs", starts_at=at(2026, 12, 6))
        make_theme(theirs, title="Their theme")
        make_assignment(theirs, make_user(role="viewer", church=other))
        make_occasion(
            make_occasion_type(church=other, name="Their wedding"),
            starts_at=at(2026, 12, 12),
        )
        self.client.force_login(self.admin)
        for kind in sr.KINDS:
            for view in ("calendar", "list"):
                page = self.get(kind, view=view)
                self.assertNotContains(page, "Their")
                self.assertEqual(page.context["report"].rows, [])


class ServicesTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.service = make_service(name="Sunday Worship", starts_at=at(2026, 12, 6))
        make_theme(self.service, title="Hope", scripture="Isaiah 9:2")
        self.lineup = make_lineup(
            self.service, [make_song(title="Alpha Song"), make_song(title="Beta Song")]
        )
        self.vocals = Tag.objects.get(church=self.church, name="Vocals")
        self.ana = make_user(role="viewer", first_name="Ana", last_name="Cruz")
        make_assignment(self.service, self.ana, self.vocals)

    def test_the_list(self):
        self.assertEqual(
            self.table(sr.SERVICES),
            [
                {
                    "Date": "Dec 6, 2026",
                    "Day": "Sun",
                    "Time": "9:00 AM",
                    "Worship Service": "Sunday Worship",
                    "Status": "Planned"
                    if self.service.starts_at > timezone.now()
                    else "Held",
                    "Theme": "Hope",
                    "Main scripture": "Isaiah 9:2",
                    "Songs": "Alpha Song; Beta Song",
                    "Praise Team": "Vocals: Ana Cruz",
                }
            ],
        )

    def test_the_calendar_has_the_theme_scripture_and_songs_on_its_day(self):
        page = self.get(sr.SERVICES)
        for text in (
            "Sunday Worship",
            "Hope",
            "Isaiah 9:2",
            "1. Alpha Song",
            "2. Beta Song",
        ):
            self.assertContains(page, text)
        weeks = page.context["months"][0]["weeks"]
        days = {
            day["date"]: [item.name for item in day["items"]]
            for week in weeks
            for day in week
        }
        self.assertEqual(days[datetime.date(2026, 12, 6)], ["Sunday Worship"])
        self.assertEqual(sum(map(len, days.values())), 1)

    def test_songs_only_from_a_confirmed_lineup(self):
        self.lineup.status = self.lineup.Status.DRAFT
        self.lineup.save()
        for view in ("calendar", "list"):
            self.assertNotContains(self.get(sr.SERVICES, view=view), "Alpha Song")
        self.assertEqual(self.table(sr.SERVICES)[0]["Songs"], "No confirmed lineup")

    def test_someone_who_declined_isnt_on_the_team(self):
        self.service.assignments.update(reply="declined")
        self.assertEqual(self.table(sr.SERVICES)[0]["Praise Team"], "")

    def test_planned_held_and_cancelled(self):
        now = timezone.now()
        day = datetime.timedelta(days=1)
        self.service.delete()
        make_service(name="Was", starts_at=now - 2 * day)
        make_service(name="Off", starts_at=now + 2 * day, is_cancelled=True)
        make_service(name="Next", starts_at=now + 3 * day)
        today = timezone.localdate()
        dates = [str(today - 5 * day), str(today + 5 * day)]
        rows = self.table(sr.SERVICES, dates=dates)
        self.assertEqual(
            {row["Worship Service"]: row["Status"] for row in rows},
            {"Was": "Held", "Off": "Cancelled", "Next": "Planned"},
        )
        self.assertEqual(
            self.report(sr.SERVICES, dates=dates).stats,
            [(1, "planned"), (1, "held"), (1, "cancelled")],
        )
        self.assertContains(self.get(sr.SERVICES, dates=dates), "is-cancelled")

    def test_past_dates_show_past_services(self):
        make_service(name="Long ago", starts_at=at(2025, 3, 2))
        page = self.get(sr.SERVICES, dates=("2025-03-01", "2025-03-31"))
        self.assertContains(page, "Long ago")
        self.assertContains(page, "March 2025")

    def test_only_one_day_of_the_week(self):
        make_service(name="Midweek", starts_at=at(2026, 12, 9, 19))
        names = [r["Worship Service"] for r in self.table(sr.SERVICES, day="6")]
        self.assertEqual(names, ["Sunday Worship"])
        names = [r["Worship Service"] for r in self.table(sr.SERVICES, day="2")]
        self.assertEqual(names, ["Midweek"])
        self.assertEqual(len(self.table(sr.SERVICES)), 2)
        self.assertContains(
            self.get(sr.SERVICES, day="6"), '<option value="6" selected>Sundays only'
        )

    def test_the_first_and_last_minutes_of_the_dates_count(self):
        make_service(name="Start", starts_at=at(2026, 12, 1, 0, 0))
        make_service(name="Last", starts_at=at(2026, 12, 31, 23, 59))
        make_service(name="After", starts_at=at(2027, 1, 1, 0, 0))
        make_service(name="Before", starts_at=at(2026, 11, 30, 23, 59))
        names = [r["Worship Service"] for r in self.table(sr.SERVICES)]
        self.assertEqual(names, ["Start", "Sunday Worship", "Last"])

    def test_a_service_shows_once_when_weeks_overlap_two_months(self):
        # Dec 31 is in the last week of December and the first of January.
        make_service(name="Year end", starts_at=at(2026, 12, 31))
        page = self.get(sr.SERVICES, dates=("2026-12-01", "2027-01-31"))
        self.assertEqual(
            page.content.decode().count('class="chord-cal__time">9:00 AM</span> Year'),
            1,
        )

    def test_without_teams_there_is_no_team_column(self):
        complete_setup(disabled_modules=["teams"])
        self.assertNotIn("Praise Team", self.report(sr.SERVICES).columns)


class ComingUpTests(ReportTestCase):
    def test_services_and_bookings_in_date_order(self):
        self.client.force_login(self.admin)
        wedding = make_occasion_type(church=self.church, name="Vow renewal")
        make_service(name="Evening", starts_at=at(2026, 12, 12, 18))
        make_service(name="Sunday", starts_at=at(2026, 12, 6))
        make_occasion(wedding, starts_at=at(2026, 12, 12, 10), occasion_for="Ana")
        make_occasion(
            wedding,
            starts_at=at(2026, 12, 20, 10),
            occasion_for="Off",
            is_cancelled=True,
        )
        rows = self.table(sr.COMING_UP)
        self.assertEqual(
            [(r["Date"], r["What"], r["Kind"]) for r in rows],
            [
                ("Dec 6, 2026", "Sunday", "Worship Service"),
                ("Dec 12, 2026", "Vow renewal: Ana", "Booking"),
                ("Dec 12, 2026", "Evening", "Worship Service"),
                ("Dec 20, 2026", "Vow renewal: Off", "Booking"),
            ],
        )
        self.assertEqual(rows[1]["Ends"], "12:00 PM")
        self.assertEqual(rows[3]["Status"], "Cancelled")
        page = self.get(sr.COMING_UP)
        self.assertContains(page, "chord-cal__event--booking")
        self.assertContains(page, "chord-cal__event--service")
        self.assertEqual(
            page.context["report"].stats, [(2, "worship services"), (2, "bookings")]
        )

    def test_not_there_when_bookings_are_off(self):
        complete_setup(disabled_modules=["occasions"])
        self.assertEqual(self.client.get(URLS[sr.COMING_UP]).status_code, 404)
        self.assertNotContains(
            self.client.get(reverse("worship:reports")), URLS[sr.COMING_UP]
        )


class TeamTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.vocals = Tag.objects.get(church=self.church, name="Vocals")
        self.bass = Tag.objects.get(church=self.church, name="Bass")
        self.first = make_service(name="First", starts_at=at(2026, 12, 6))
        self.second = make_service(name="Second", starts_at=at(2026, 12, 13))
        ana = make_user(role="viewer", first_name="Ana", last_name="Cruz")
        ben = make_user(role="viewer", first_name="Ben", last_name="Reyes")
        make_assignment(self.second, ana, self.vocals, reply="accepted")
        make_assignment(self.first, ben, self.bass, reply="declined")
        make_assignment(self.first, ana, self.vocals)

    def test_by_person_then_date(self):
        rows = self.table(sr.TEAM)
        self.assertEqual(
            [
                (
                    r["Person"],
                    r["Date"],
                    r["Worship Service"],
                    r["Ministry"],
                    r["Reply"],
                )
                for r in rows
            ],
            [
                ("Ana Cruz", "Dec 6, 2026", "First", "Vocals", "Pending"),
                ("Ana Cruz", "Dec 13, 2026", "Second", "Vocals", "Accepted"),
                ("Ben Reyes", "Dec 6, 2026", "First", "Bass", "Declined"),
            ],
        )
        self.assertEqual(
            self.report(sr.TEAM).stats,
            [(1, "accepted"), (1, "pending"), (1, "declined")],
        )

    def test_the_calendar_names_people_and_open_replies(self):
        make_service(name="Empty", starts_at=at(2026, 12, 20))
        page = self.get(sr.TEAM)
        self.assertContains(page, "Vocals: Ana Cruz (Pending)")
        self.assertContains(page, "Vocals: Ana Cruz<")
        self.assertContains(page, "Bass: Ben Reyes (Declined)")
        self.assertContains(page, "Nobody yet")

    def test_cancelled_services_are_left_out(self):
        self.first.is_cancelled = True
        self.first.save()
        self.assertEqual(len(self.table(sr.TEAM)), 1)
        self.assertNotContains(self.get(sr.TEAM), "Ben Reyes")

    def test_not_there_when_teams_is_off(self):
        complete_setup(disabled_modules=["teams"])
        self.assertEqual(self.client.get(URLS[sr.TEAM]).status_code, 404)


class ReadinessTests(ReportTestCase):
    def setUp(self):
        super().setUp()
        self.service = make_service(name="Sunday", starts_at=at(2026, 12, 6))

    def result(self):
        row = self.table(sr.READINESS)[0]
        return [
            row[name]
            for name in ("Result", "Theme", "Praise Team", "Songs", "Confirmed lineup")
        ]

    def test_each_step_until_it_is_ready(self):
        missing = "Missing"
        self.assertEqual(self.result(), ["Needs work", *[missing] * 4])
        self.assertContains(
            self.get(sr.READINESS),
            "Needs: Theme, Praise Team, Songs, Confirmed lineup",
        )
        make_theme(self.service)
        person = make_user(role="viewer")
        assignment = make_assignment(self.service, person, reply="declined")
        self.assertEqual(self.result(), ["Needs work", "Yes", *[missing] * 3])
        assignment.reply = "pending"
        assignment.save()
        lineup = make_lineup(self.service, [make_song()], confirmed=False)
        self.assertEqual(self.result(), ["Needs work", "Yes", "Yes", "Yes", missing])
        lineup.status = lineup.Status.CONFIRMED
        lineup.save()
        self.assertEqual(self.result(), ["Ready", *["Yes"] * 4])
        page = self.get(sr.READINESS)
        self.assertContains(page, ">Ready</span>")
        self.assertEqual(page.context["report"].stats, [(1, "ready"), (0, "need work")])

    def test_without_teams_no_team_is_needed(self):
        complete_setup(disabled_modules=["teams"])
        make_theme(self.service)
        make_lineup(self.service, [make_song()])
        self.assertEqual(self.table(sr.READINESS)[0]["Result"], "Ready")

    def test_cancelled_services_are_left_out(self):
        make_service(name="Off", starts_at=at(2026, 12, 13), is_cancelled=True)
        self.assertEqual(len(self.table(sr.READINESS)), 1)


class PageTests(ReportTestCase):
    def test_a_calendar_first_and_a_list_beside_it(self):
        make_service(name="Sunday", starts_at=at(2026, 12, 6))
        page = self.get(sr.SERVICES)
        self.assertEqual(page.context["view_as"], "calendar")
        self.assertContains(page, "December 2026")
        self.assertContains(page, "chord-sched-cal")
        page = self.get(sr.SERVICES, view="list")
        self.assertContains(page, "chord-sched-list")
        self.assertNotContains(page, "chord-sched-cal")

    def test_the_next_30_days_first(self):
        page = self.get(sr.SERVICES, dates=None)
        self.assertEqual(page.context["period"].start, timezone.localdate())
        self.assertContains(
            page, '<a href="?period=next-30" aria-current="true">Next 30 days</a>'
        )

    def test_days_outside_the_dates_are_greyed(self):
        page = self.get(sr.SERVICES, dates=("2026-12-03", "2026-12-04"))
        days = [d for w in page.context["months"][0]["weeks"] for d in w]
        self.assertEqual(
            [d["date"].day for d in days if d["in_period"]],
            [3, 4],
        )

    def test_a_note_says_what_the_grey_days_are(self):
        note = "Grey days are outside the dates of this report"
        self.assertContains(
            self.get(sr.SERVICES, dates=("2026-12-03", "2027-01-01")), note
        )
        # Whole months have no days to explain.
        for dates in (("2026-12-01", "2026-12-31"), ("2026-11-01", "2027-02-28")):
            self.assertNotContains(self.get(sr.SERVICES, dates=dates), note)

    def test_every_printed_month_names_the_church_and_report(self):
        page = self.get(sr.SERVICES, dates=("2026-12-01", "2027-02-28"))
        self.assertContains(
            page, f"{self.church.name}: Worship Service schedule</p>", count=2
        )

    def test_the_arrows_go_month_by_month(self):
        page = self.get(sr.SERVICES)
        self.assertContains(page, "period=month&amp;month=2026-11")
        self.assertContains(page, "period=month&amp;month=2027-01")

    def test_choices_are_kept_between_them(self):
        page = self.get(sr.SERVICES, view="list", day="6")
        self.assertContains(page, '<input type="hidden" name="view" value="list">')
        self.assertContains(page, "day=6")

    def test_wrong_dates_are_explained(self):
        page = self.get(sr.SERVICES, dates=("2026-12-31", "2026-12-01"))
        self.assertContains(page, "The To date is before the From date.")
        self.assertContains(page, "Showing the next 30 days instead.")

    def test_nothing_scheduled(self):
        for kind in sr.KINDS:
            for view in ("calendar", "list"):
                page = self.get(kind, view=view)
                self.assertContains(page, "Nothing is scheduled on these dates.")

    def test_printing(self):
        page = self.get(sr.SERVICES, day="6")
        self.assertContains(page, "data-print-page")
        self.assertContains(page, "schedule_report.css")
        self.assertContains(page, "Dec 1, 2026 to Dec 31, 2026. Printed")
        self.assertContains(page, "Worship Service schedule: Sundays")

    def test_each_report_names_the_dates_in_its_csv_file(self):
        make_service(name="Sunday", starts_at=at(2026, 12, 6))
        for kind in sr.KINDS:
            answer, rows = self.csv(kind)
            self.assertEqual(answer["Content-Type"], "text/csv; charset=utf-8")
            self.assertEqual(
                answer["Content-Disposition"],
                f'attachment; filename="{kind}-2026-12-01-to-2026-12-31.csv"',
            )
            self.assertEqual(rows[0], self.report(kind).columns)
            self.assertEqual(len(rows) - 1, len(self.report(kind).rows))

    def test_the_csv_is_safe_in_a_spreadsheet(self):
        service = make_service(name="=1+1", starts_at=at(2026, 12, 6))
        make_theme(service, title="@SUM(A1)", scripture="Niño 1:1")
        _, rows = self.csv(sr.SERVICES)
        self.assertIn("'=1+1", rows[1])
        self.assertIn("'@SUM(A1)", rows[1])
        self.assertIn("Niño 1:1", rows[1])

    def test_names_are_never_read_as_html(self):
        make_service(name="<b>Bold</b>", starts_at=at(2026, 12, 6))
        for view in ("calendar", "list"):
            page = self.get(sr.SERVICES, view=view)
            self.assertNotContains(page, "<b>Bold</b>")
            self.assertContains(page, "&lt;b&gt;Bold&lt;/b&gt;")

    def test_a_long_schedule_doesnt_ask_the_database_for_each_service(self):
        def queries():
            with self.assertNumQueries(self.QUERIES):
                sr.build(
                    sr.SERVICES, self.church, self.scheduler, sr.Period("", *self.DATES)
                )

        self.fill(1)
        queries()
        self.fill(6)
        queries()

    DATES = (datetime.date(2026, 12, 1), datetime.date(2026, 12, 31))
    QUERIES = 6

    def fill(self, count):
        for _ in range(count):
            day = 1 + self.church.pk % 2 + len(self.filled())
            service = make_service(starts_at=at(2026, 12, day))
            make_theme(service)
            make_lineup(service, [make_song(), make_song()])
            make_assignment(service, make_user(role="viewer"))

    def filled(self):
        from apps.worship.models import WorshipService

        return WorshipService.objects.for_church(self.church)

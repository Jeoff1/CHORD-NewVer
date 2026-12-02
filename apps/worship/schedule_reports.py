"""Schedule reports (the owner, 3 Dec 2026): the worship services, what is
coming up, the team's schedule, and how ready each service is, over dates the
person chooses. Each is a monthly calendar or a list, and can be printed or
downloaded as CSV.

Nothing is stored: every report is worked out from the services, bookings,
themes, lineups and assignments CHORD already has. Songs come only from
confirmed lineups, because a printed report may be handed to the team.
Bookings come from the calendar's own sources, so who may not see one gets
only "Booked".
"""

import calendar
import csv
import datetime
import io
from dataclasses import dataclass, field

from django.urls import reverse
from django.utils import timezone

from apps.church.modules import is_enabled
from apps.core.people import display_name

from . import bookings, scheduling
from .models import WorshipService

SERVICES, COMING_UP, TEAM, READINESS = "services", "coming-up", "team", "readiness"
KINDS = (SERVICES, COMING_UP, TEAM, READINESS)
ICONS = {
    SERVICES: "book",
    COMING_UP: "calendar",
    TEAM: "people",
    READINESS: "check-circle",
}

NEXT_30, WEEK, MONTH, NEXT_MONTH, CUSTOM = (
    "next-30",
    "week",
    "month",
    "next-month",
    "custom",
)
PERIODS = (
    (NEXT_30, "Next 30 days"),
    (WEEK, "This week"),
    (MONTH, "This month"),
    (NEXT_MONTH, "Next month"),
)
MAX_DAYS = 366
SERVING = ("pending", "accepted")
# Sunday first, as the calendar has them: (date.weekday(), name).
WEEKDAYS = [(n, calendar.day_name[n]) for n in (6, 0, 1, 2, 3, 4, 5)]


def available(church):
    """The reports ``church`` has: one about a Module that is off isn't there."""
    off = set()
    if not is_enabled("occasions", church):
        off.add(COMING_UP)  # it would only repeat the service schedule
    if not is_enabled("teams", church):
        off.add(TEAM)
    return [kind for kind in KINDS if kind not in off]


def title(kind, labels):
    service, team = labels.get("worship_service"), labels.get("team")
    return {
        SERVICES: f"{service} schedule",
        COMING_UP: "Coming up",
        TEAM: f"{team} schedule",
        READINESS: f"{service} readiness",
    }[kind]


def description(kind, labels):
    services = labels.get("worship_service", plural=True).lower()
    team, lineup = labels.get("team"), labels.get("lineup").lower()
    return {
        SERVICES: f"The {services}, with their themes, songs and team.",
        COMING_UP: f"The {services} and bookings together, in date order.",
        TEAM: f"Who on the {team} serves when, and what they replied.",
        READINESS: f"Which {services} still need a theme, a team or a "
        f"confirmed {lineup}.",
    }[kind]


# --- The dates ----------------------------------------------------------------


@dataclass
class Period:
    key: str
    start: datetime.date
    end: datetime.date  # included
    error: str = ""

    @property
    def months(self):
        """The first day of each month the period touches."""
        found, month = [], self.start.replace(day=1)
        while month <= self.end:
            found.append(month)
            month = datetime.date(
                *scheduling.shift_month(month.year, month.month, 1), 1
            )
        return found

    @property
    def whole_months(self):
        """Whether it covers every day of the months it touches."""
        after = self.end + datetime.timedelta(days=1)
        return self.start.day == 1 and after.day == 1

    def moments(self, church):
        zone = scheduling.church_time_zone(church)
        start = datetime.datetime.combine(self.start, datetime.time.min, tzinfo=zone)
        after = self.end + datetime.timedelta(days=1)
        return start, datetime.datetime.combine(after, datetime.time.min, tzinfo=zone)


def month_period(key, year, month):
    last = calendar.monthrange(year, month)[1]
    return Period(key, datetime.date(year, month, 1), datetime.date(year, month, last))


def _date(text):
    try:
        return datetime.date.fromisoformat(text)
    except ValueError:
        return None


def read_period(data, today):
    """The period a request asks for: the next 30 days unless it says."""
    key = data.get("period", "")
    default = Period(NEXT_30, today, today + datetime.timedelta(days=29))
    if key == WEEK:
        sunday = today - datetime.timedelta(days=(today.weekday() + 1) % 7)
        return Period(WEEK, sunday, sunday + datetime.timedelta(days=6))
    if key == NEXT_MONTH:
        return month_period(key, *scheduling.shift_month(today.year, today.month, 1))
    if key == MONTH:
        # The calendar's arrows name a month; without one, this month.
        chosen = _date(f"{data.get('month', '')}-01")
        if chosen is None or (chosen.year, chosen.month) == (today.year, today.month):
            return month_period(MONTH, today.year, today.month)
        return month_period(CUSTOM, chosen.year, chosen.month)
    if key != CUSTOM:
        return default
    start, end = _date(data.get("start", "")), _date(data.get("end", ""))
    if start is None or end is None:
        default.error = "Choose both a From and a To date."
    elif end < start:
        default.error = "The To date is before the From date."
    elif (end - start).days >= MAX_DAYS:
        default.error = "Choose dates up to one year apart."
    else:
        return Period(CUSTOM, start, end)
    return default


def read_weekday(data):
    """The day of the week to show, or None for every day."""
    value = data.get("day", "")
    return int(value) if value in {"0", "1", "2", "3", "4", "5", "6"} else None


# --- What the reports show --------------------------------------------------------


@dataclass
class Item:
    """One thing on the calendar."""

    starts_at: datetime.datetime
    name: str
    kind: str = "service"  # or "booking", or "hidden"
    ends_at: datetime.datetime | None = None
    url: str = ""
    is_cancelled: bool = False
    lines: list = field(default_factory=list)  # (text, tone) under the name

    @property
    def date(self):
        return timezone.localtime(self.starts_at).date()


@dataclass
class Cell:
    """One cell of the list. ``lines`` shows as separate lines."""

    text: str
    url: str = ""
    tone: str = ""  # a pill's: success, warning or neutral
    nowrap: bool = False
    lines: list = field(default_factory=list)


@dataclass
class Report:
    kind: str
    columns: list
    rows: list  # lists of Cells
    items: list  # of Items
    stats: list  # (number, words)

    def weeks(self, month, period):
        """``month``'s weeks for the calendar, Sunday first."""
        by_day = {}
        for item in self.items:
            by_day.setdefault(item.date, []).append(item)
        today = timezone.localdate()
        weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdatescalendar(
            month.year, month.month
        )
        return [
            [
                {
                    "date": day,
                    "is_today": day == today,
                    "in_period": day.month == month.month
                    and period.start <= day <= period.end,
                    "items": by_day.get(day, []) if day.month == month.month else [],
                }
                for day in week
            ]
            for week in weeks
        ]

    def csv(self):
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(self.columns)
        for row in self.rows:
            writer.writerow([_csv_cell("; ".join(c.lines) or c.text) for c in row])
        return out.getvalue()


def _csv_cell(text):
    """A cell a spreadsheet won't run as a formula."""
    return f"'{text}" if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def build(kind, church, user, period, weekday=None):
    """The report ``kind`` for ``user``, over ``period``."""
    start, end = period.moments(church)
    services = [
        service
        for service in WorshipService.objects.for_church(church)
        .filter(starts_at__gte=start, starts_at__lt=end)
        .select_related("template", "theme", "lineup")
        .prefetch_related("assignments__part", "assignments__person")
        .prefetch_related("lineup__items__song")
        if weekday is None or service.local_date.weekday() == weekday
    ]
    if kind == COMING_UP:
        booked = [
            booking
            for booking in bookings.calendar_bookings(start, end, church, user)
            if weekday is None
            or timezone.localtime(booking.starts_at).weekday() == weekday
        ]
        return _coming_up(services, booked, church.label_set)
    maker = {SERVICES: _services, TEAM: _team, READINESS: _readiness}[kind]
    return maker(services, church, church.label_set)


def _service_item(service, lines=()):
    return Item(
        service.starts_at,
        service.name,
        ends_at=service.ends_at,
        url=reverse("worship:service", kwargs={"public_id": service.public_id}),
        is_cancelled=service.is_cancelled,
        lines=list(lines),
    )


def clock(moment):
    local = timezone.localtime(moment)
    return f"{local.hour % 12 or 12}:{local:%M %p}"


def day_text(moment):
    local = timezone.localtime(moment)
    return f"{local:%b} {local.day}, {local.year}"


def _when(moment):
    """The Date, Day and Time cells every list starts with."""
    return [
        Cell(day_text(moment), nowrap=True),
        Cell(f"{timezone.localtime(moment):%a}"),
        Cell(clock(moment), nowrap=True),
    ]


WHEN = ["Date", "Day", "Time"]


def _named(service):
    return Cell(
        service.name,
        url=reverse("worship:service", kwargs={"public_id": service.public_id}),
    )


def _status(service):
    if service.is_cancelled:
        return Cell("Cancelled", tone="neutral")
    if service.has_started:
        return Cell("Held", tone="success")
    return Cell("Planned", tone="accent")


def _lineup(service):
    return getattr(service, "lineup", None)


def _songs(service):
    """The titles in the service's confirmed lineup, in order."""
    lineup = _lineup(service)
    if lineup is None or not lineup.is_confirmed:
        return []
    return [item.song.title for item in lineup.items.all()]


def _serving(service):
    return [a for a in service.assignments.all() if a.reply in SERVING]


def _count(number, word):
    return (number, word if number == 1 else f"{word}s")


def _services(services, church, labels):
    teams_on = is_enabled("teams", church)
    team, lineup = labels.get("team"), labels.get("lineup").lower()
    columns = [*WHEN, labels.get("worship_service"), "Status", "Theme"]
    columns += ["Main scripture", "Songs", *([team] if teams_on else [])]
    rows, items = [], []
    for service in services:
        theme, songs = service.posted_theme, _songs(service)
        people = [f"{a.part.name}: {display_name(a.person)}" for a in _serving(service)]
        row = [*_when(service.starts_at), _named(service), _status(service)]
        row += [
            Cell(theme.title if theme else ""),
            Cell(theme.scripture if theme else ""),
            Cell("" if songs else f"No confirmed {lineup}", lines=songs),
        ]
        rows.append([*row, Cell("", lines=people)] if teams_on else row)
        lines = [(theme.title, "strong")] if theme else []
        lines += [(theme.scripture, "")] if theme and theme.scripture else []
        lines += [(f"{n}. {song}", "") for n, song in enumerate(songs, 1)]
        items.append(_service_item(service, [] if service.is_cancelled else lines))
    cancelled = sum(1 for s in services if s.is_cancelled)
    held = sum(1 for s in services if s.has_started and not s.is_cancelled)
    stats = [
        (len(services) - cancelled - held, "planned"),
        (held, "held"),
        (cancelled, "cancelled"),
    ]
    return Report(SERVICES, columns, rows, items, stats)


def _coming_up(services, booked, labels):
    word = labels.get("worship_service")
    found = [(s.starts_at, _service_item(s), word, _status(s)) for s in services]
    for booking in booked:
        hidden = not booking.url
        item = Item(
            booking.starts_at,
            "Booked" if hidden else booking.label,
            kind="hidden" if hidden else "booking",
            ends_at=booking.ends_at,
            url=booking.url,
            is_cancelled=booking.is_cancelled,
        )
        if booking.is_cancelled:
            status = Cell("Cancelled", tone="neutral")
        elif booking.starts_at <= timezone.now():
            status = Cell("Held", tone="success")
        else:
            status = Cell("Planned", tone="accent")
        found.append((booking.starts_at, item, "Booking", status))
    found.sort(key=lambda each: each[0])
    rows = [
        [
            *_when(moment),
            Cell(clock(item.ends_at)),
            Cell(item.name, url=item.url),
            Cell(kind),
            status,
        ]
        for moment, item, kind, status in found
    ]
    return Report(
        COMING_UP,
        [*WHEN, "Ends", "What", "Kind", "Status"],
        rows,
        [item for _, item, _, _ in found],
        [_count(len(services), word.lower()), _count(len(booked), "booking")],
    )


def _team(services, church, labels):
    """Cancelled services are left out: nobody serves at them."""
    services = [service for service in services if not service.is_cancelled]
    tones = {"accepted": "success", "pending": "accent", "declined": "neutral"}
    found, items = [], []
    for service in services:
        assignments = list(service.assignments.all())
        found += [(a, service) for a in assignments]
        lines = [
            (
                f"{a.part.name}: {display_name(a.person)}"
                + ("" if a.reply == "accepted" else f" ({a.get_reply_display()})"),
                "muted" if a.reply == "declined" else "",
            )
            for a in assignments
        ]
        items.append(_service_item(service, lines or [("Nobody yet", "muted")]))
    # By person, so each can see their own turns together.
    found.sort(
        key=lambda each: (display_name(each[0].person).lower(), each[1].starts_at)
    )
    rows = [
        [
            Cell(display_name(assignment.person)),
            *_when(service.starts_at),
            _named(service),
            Cell(assignment.part.name),
            Cell(assignment.get_reply_display(), tone=tones[assignment.reply]),
        ]
        for assignment, service in found
    ]
    replies = [assignment.reply for assignment, _ in found]
    return Report(
        TEAM,
        ["Person", *WHEN, labels.get("worship_service"), "Ministry", "Reply"],
        rows,
        items,
        [(replies.count(key), key) for key in ("accepted", "pending", "declined")],
    )


def missing(service, teams_on, labels):
    """What ``service`` still needs, in the order it is planned."""
    lineup, needs = _lineup(service), []
    if service.posted_theme is None:
        needs.append("Theme")
    if teams_on and not _serving(service):
        needs.append(labels.get("team"))
    if lineup is None or not lineup.items.all():
        needs.append("Songs")
    if lineup is None or not lineup.is_confirmed:
        needs.append(f"Confirmed {labels.get('lineup').lower()}")
    return needs


def _readiness(services, church, labels):
    services = [service for service in services if not service.is_cancelled]
    teams_on = is_enabled("teams", church)
    checks = ["Theme", *([labels.get("team")] if teams_on else []), "Songs"]
    checks.append(f"Confirmed {labels.get('lineup').lower()}")
    rows, items, ready = [], [], 0
    for service in services:
        needs = missing(service, teams_on, labels)
        ready += not needs
        result = (
            Cell("Needs work", tone="warning")
            if needs
            else Cell("Ready", tone="success")
        )
        rows.append(
            [
                *_when(service.starts_at),
                _named(service),
                result,
                *[
                    Cell("Missing", tone="neutral") if check in needs else Cell("Yes")
                    for check in checks
                ],
            ]
        )
        lines = [(f"Needs: {', '.join(needs)}", "warning")] if needs else []
        items.append(_service_item(service, lines or [("Ready", "success")]))
    return Report(
        READINESS,
        [*WHEN, labels.get("worship_service"), "Result", *checks],
        rows,
        items,
        [(ready, "ready"), (len(services) - ready, "need work")],
    )

"""Upcoming services on a church's homepage (Phase 9B): only when the
church switches it on, and only each service's date, time and kind (its
template's name). Never its theme, lineup, songs or team.

They show in the sidebar (the next few) and, since 3 Dec 2026, as a
calendar of months (the Calendar tab). Neither shows a past or cancelled
service. The calendar also marks approved bookings, as everyone who may not
see them reads them in CHORD: only "Booked" and the time (decision 0013)."""

import datetime
from dataclasses import dataclass

from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.church.homepage import Section
from apps.church.modules import is_enabled

from .bookings import calendar_bookings
from .models import WorshipService
from .scheduling import (
    church_time_zone,
    month_bounds,
    month_grid,
    shift_month,
)

SHOWN = 5
# How many months after this one the calendar opens.
MONTHS_AHEAD = 12
WEEKDAYS = [
    ("Sun", "Sunday"),
    ("Mon", "Monday"),
    ("Tue", "Tuesday"),
    ("Wed", "Wednesday"),
    ("Thu", "Thursday"),
    ("Fri", "Friday"),
    ("Sat", "Saturday"),
]


BOOKED = "Booked"


@dataclass(frozen=True)
class PublicService:
    """All the homepage knows of a service, or of an approved booking (its
    ``kind`` is then only "Booked")."""

    starts_at: object  # in the church's time zone
    kind: str


def shows_services(church):
    return church.show_upcoming_services and is_enabled("worship", church)


def upcoming(church):
    if not shows_services(church):
        return []
    zone = church_time_zone(church)
    services = (
        WorshipService.objects.for_church(church)
        .filter(is_cancelled=False, starts_at__gte=timezone.now())
        .select_related("template")
        .order_by("starts_at")[:SHOWN]
    )
    return [
        PublicService(timezone.localtime(s.starts_at, zone), s.template.name)
        for s in services
    ]


def homepage_section(church, request):
    services = upcoming(church)
    if not services:
        return None
    return Section(
        template="worship/includes/homepage_upcoming.html",
        context={"upcoming": services},
        order=10,
        slot="side",
    )


def chosen_month(value, today):
    """``(year, month)`` from "2026-12": this month for anything else, and
    never before it or more than ``MONTHS_AHEAD`` after it."""
    first = (today.year, today.month)
    try:
        year, month = (int(part) for part in value.split("-"))
        datetime.date(year, month, 1)
    except ValueError:
        return first
    return min(max((year, month), first), shift_month(*first, MONTHS_AHEAD))


def calendar_section(church, request):
    """The Calendar tab: one month of services and booked times to come.
    Read-only, and the same for everyone: bookings are read as a visitor."""
    if not shows_services(church):
        return None
    zone = church_time_zone(church)
    now = timezone.now()
    today = timezone.localdate(timezone=zone)
    year, month = chosen_month(request.GET.get("month", ""), today)
    start, end = month_bounds(year, month, church)
    services = (
        WorshipService.objects.for_church(church)
        .filter(is_cancelled=False, starts_at__gte=max(start, now), starts_at__lt=end)
        .select_related("template")
        .order_by("starts_at")
    )
    shown = [
        PublicService(timezone.localtime(s.starts_at, zone), s.template.name)
        for s in services
    ]
    shown += [
        PublicService(timezone.localtime(b.starts_at, zone), BOOKED)
        for b in calendar_bookings(start, end, church, AnonymousUser())
        if b.starts_at >= now and not b.is_cancelled
    ]
    shown.sort(key=lambda event: event.starts_at)
    weeks = month_grid(year, month, shown, church, today=today)
    is_first = (year, month) == (today.year, today.month)
    is_last = (year, month) == shift_month(today.year, today.month, MONTHS_AHEAD)

    def link(step):
        return "{}-{:02d}".format(*shift_month(year, month, step))

    return Section(
        template="worship/includes/homepage_calendar.html",
        context={
            "month": datetime.date(year, month, 1),
            "weeks": weeks,
            "weekdays": WEEKDAYS,
            "days": [d for week in weeks for d in week if d.in_month and d.services],
            "previous": None if is_first else link(-1),
            "next": None if is_last else link(1),
            "is_first": is_first,
        },
        order=30,
        label="Calendar",
        icon="calendar",
    )

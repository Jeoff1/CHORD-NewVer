"""Rules for the worship schedule: weekly scheduling, booked time, the
calendar grid and what the audit trail records.

**Booked time** (owner, 1 Dec 2026): a worship service books the time from
its start for its template's length, as a booking (an Occasion) books its
own. A new or moved service is refused when that time overlaps another
worship service or a booking, neither cancelled; back-to-back times are
fine. Bookings already refuse a time that overlaps a service (Occasions'
``rules.py``); both check under the same lock.
"""

import calendar
import datetime
import zoneinfo
from dataclasses import dataclass, field

from django.contrib.auth.models import AnonymousUser
from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.core.locks import BOOKINGS, wait_for_transaction_lock

from . import bookings
from .models import WorshipService
from .models.schedule import MAX_LENGTH_MINUTES

MAX_WEEKS_AHEAD = 26


def church_time_zone(church):
    return zoneinfo.ZoneInfo(church.time_zone)


def format_moment(value, church):
    """A date and time in the church's wording style and time zone:
    Nov 22, 2026 9:00 AM."""
    if value is None:
        return ""
    local = timezone.localtime(value, church_time_zone(church))
    hour = local.hour % 12 or 12
    return f"{local:%b} {local.day}, {local.year} {hour}:{local:%M %p}"


SERVICE_AUDIT_FIELDS = {
    "Name": "name",
    "Template": "template",
    "Date and time": lambda service: format_moment(service.starts_at, service.church),
    "Rehearsal": lambda service: format_moment(service.rehearsal_at, service.church),
    "Notes": "notes",
    "Headcount": "attendance",
    "Cancelled": "is_cancelled",
}
THEME_AUDIT_FIELDS = {
    "Title": "title",
    "Main scripture": "scripture",
    "Bible": lambda theme: theme.bible.name if theme.bible else "",
    "Notes": "notes",
    "Series": "series",
    # The file's name only; its text is never copied into the audit trail.
    "Sermon PDF": lambda theme: theme.document_name,
}
TEMPLATE_AUDIT_FIELDS = {
    "Name": "name",
    "Description": "description",
    "Usual day": lambda template: template.get_weekday_display() or "",
    "Usual start time": lambda template: (
        f"{template.start_time:%H:%M}" if template.start_time else ""
    ),
    "Usual length (minutes)": "length_minutes",
    "Order": "sort_order",
    "Active": "is_active",
    "Song slots": lambda template: " / ".join(str(s) for s in template.slots.all()),
}


@transaction.atomic
def suggested_start(church, template=None, *, now=None):
    """When a new worship service most likely starts, to fill in the form so
    people type less (the owner, 28 Nov 2026): the template's next usual day
    at its usual time; without a usual day, today (tomorrow once the time has
    passed) at its usual time; without either, the next whole hour."""
    zone = church_time_zone(church)
    now = timezone.localtime(now or timezone.now(), zone)
    if template is not None and template.start_time is not None:
        days = 0
        if template.weekday is not None:
            days = (template.weekday - now.weekday()) % 7
        day = now.date() + datetime.timedelta(days=days)
        start = datetime.datetime.combine(day, template.start_time, tzinfo=zone)
        if start <= now:
            step = 7 if template.weekday is not None else 1
            start += datetime.timedelta(days=step)
        return start
    next_hour = now + datetime.timedelta(hours=1)
    return next_hour.replace(minute=0, second=0, microsecond=0)


def schedule_ahead(template, weeks, actor, *, today=None, skipped=None):
    """Create the template's services for the next ``weeks`` weeks.

    Dates that already have this template's service are left alone, so
    running it again only fills the gaps. A date whose time overlaps
    another service or a booking is skipped and added to ``skipped`` (a
    list), when given. Returns the services created.
    """
    if not template.repeats_weekly:
        raise ValueError("The template has no usual day and time.")
    church = template.church
    zone = church_time_zone(church)
    today = today or timezone.localdate(timezone=zone)
    first = today + datetime.timedelta(days=(template.weekday - today.weekday()) % 7)
    length = datetime.timedelta(minutes=template.length_minutes)
    created = []
    with transaction.atomic():
        wait_for_transaction_lock(BOOKINGS)
        for week in range(min(weeks, MAX_WEEKS_AHEAD)):
            day = first + datetime.timedelta(weeks=week)
            starts_at = datetime.datetime.combine(day, template.start_time, tzinfo=zone)
            if WorshipService.objects.filter(
                template=template, starts_at=starts_at
            ).exists():
                continue
            if clashes(church, starts_at, starts_at + length, actor):
                if skipped is not None:
                    skipped.append(day)
                continue
            service = WorshipService.objects.create(
                template=template,
                starts_at=starts_at,
                name=template.name,
                church=church,
            )
            record_change(
                actor,
                service,
                AuditEvent.Action.CREATED,
                diff({}, snapshot(service, SERVICE_AUDIT_FIELDS)),
            )
            created.append(service)
    return created


@dataclass(frozen=True)
class Clash:
    """Something already booked in a time: a worship service or a booking.
    ``label`` is empty for a booking the person may not see in full."""

    starts_at: datetime.datetime
    ends_at: datetime.datetime
    label: str


def clashes(church, starts_at, ends_at, user, *, exclude=None):
    """What ``starts_at`` to ``ends_at`` overlaps in ``church``: its worship
    services and its bookings (from the Modules registered in
    ``bookings.py``), none cancelled, soonest first. ``exclude`` is a
    service being moved. Back-to-back times don't overlap."""
    earliest = starts_at - datetime.timedelta(minutes=MAX_LENGTH_MINUTES)
    services = WorshipService.objects.for_church(church).filter(
        is_cancelled=False, starts_at__lt=ends_at, starts_at__gt=earliest
    )
    if exclude is not None and exclude.pk:
        services = services.exclude(pk=exclude.pk)
    found = [
        Clash(service.starts_at, service.ends_at, service.name)
        for service in services.select_related("template")
        if service.ends_at > starts_at
    ]
    found += [
        Clash(booking.starts_at, booking.ends_at, booking.label)
        for booking in bookings.calendar_bookings(
            earliest, ends_at, church, user or AnonymousUser()
        )
        if not booking.is_cancelled and booking.ends_at > starts_at
    ]
    return sorted(found, key=lambda clash: clash.starts_at)


def lengthening_clash(template, user, *, now=None):
    """Why ``template`` can't take its new, longer length, or "": the first
    of its upcoming services that would then overlap another service or a
    booking (owner, 1 Dec 2026). Services already held and cancelled ones
    don't count. Checking every one also catches two of its own services
    that would run into each other: the earlier one is the one named."""
    church = template.church
    length = datetime.timedelta(minutes=template.length_minutes)
    upcoming = WorshipService.objects.filter(
        template=template, is_cancelled=False, starts_at__gte=now or timezone.now()
    ).order_by("starts_at")
    for service in upcoming:
        found = clashes(
            church, service.starts_at, service.starts_at + length, user, exclude=service
        )
        if found:
            clash = found[0]
            return (
                f"At {template.length_minutes} minutes, {service} would overlap "
                f"{clash.label or 'a booking'} from {clock(clash.starts_at, church)} "
                f"to {clock(clash.ends_at, church)}. Keep it shorter, or move one "
                "of them first."
            )
    return ""


def clock(value, church):
    """A time of day in the church's time zone: 9:00 AM."""
    local = timezone.localtime(value, church_time_zone(church))
    return f"{local.hour % 12 or 12}:{local:%M %p}"


def clash_message(found, church):
    """Why a worship service can't take a time: the first thing it overlaps,
    named only when the person may see it (else "a booking")."""
    clash = found[0]
    local = timezone.localtime(clash.starts_at, church_time_zone(church))
    return (
        f"That time overlaps {clash.label or 'a booking'} on {local:%b} {local.day} "
        f"from {clock(clash.starts_at, church)} to {clock(clash.ends_at, church)}. "
        "Choose another date or time."
    )


@dataclass
class CalendarDay:
    date: datetime.date
    in_month: bool
    is_today: bool
    services: list = field(default_factory=list)
    # Other Modules' bookings on this day (``bookings.Booking``).
    bookings: list = field(default_factory=list)


def month_grid(year, month, services, church, *, bookings=(), today=None):
    """Weeks of ``CalendarDay`` for one month, Sunday first, holding the
    given services and other bookings on the church's local dates."""
    zone = church_time_zone(church)
    today = today or timezone.localdate(timezone=zone)
    by_date, others = {}, {}
    for service in services:
        local_date = timezone.localtime(service.starts_at, zone).date()
        by_date.setdefault(local_date, []).append(service)
    for booking in sorted(bookings, key=lambda b: b.starts_at):
        local_date = timezone.localtime(booking.starts_at, zone).date()
        others.setdefault(local_date, []).append(booking)
    weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdatescalendar(
        year, month
    )
    return [
        [
            CalendarDay(
                date=day,
                in_month=day.month == month,
                is_today=day == today,
                services=by_date.get(day, []),
                bookings=others.get(day, []),
            )
            for day in week
        ]
        for week in weeks
    ]


def month_bounds(year, month, church):
    """The aware datetimes covering every day the month's grid shows."""
    zone = church_time_zone(church)
    weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdatescalendar(
        year, month
    )
    first, last = weeks[0][0], weeks[-1][-1]
    start = datetime.datetime.combine(first, datetime.time.min, tzinfo=zone)
    end = datetime.datetime.combine(
        last + datetime.timedelta(days=1), datetime.time.min, tzinfo=zone
    )
    return start, end


def shift_month(year, month, delta):
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1

"""Reports pages: the schedule reports, song usage and attendance."""

from django import forms
from django.http import Http404, HttpResponse
from django.urls import reverse
from django.utils import timezone
from django.views.generic import TemplateView

from .. import reports, schedule_reports, scheduling
from ..models import SuggestionSettings
from .base import WorshipMixin

USAGE = "worship.view_song_usage"
ATTENDANCE = "worship.record_attendance"
SCHEDULE = "worship.view_schedule_report"
ANY_REPORT = (SCHEDULE, USAGE, ATTENDANCE)


def schedule_url(kind):
    return reverse(f"worship:report_{kind.replace('-', '_')}")


class PeriodForm(forms.Form):
    start = forms.DateField(
        label="From", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )
    end = forms.DateField(
        label="To", required=False, widget=forms.DateInput(attrs={"type": "date"})
    )

    def period(self):
        if not self.is_valid():
            return None, None
        return self.cleaned_data["start"], self.cleaned_data["end"]


def report_cards(user):
    """(label, URL, icon, what it shows) for each report ``user`` may open.
    The attendance report exists only once a headcount has been recorded."""
    church, cards = user.current_church, []
    labels = church.label_set
    if user.has_perm(SCHEDULE):
        cards += [
            (
                schedule_reports.title(kind, labels),
                schedule_url(kind),
                schedule_reports.ICONS[kind],
                schedule_reports.description(kind, labels),
            )
            for kind in schedule_reports.available(church)
        ]
    if user.has_perm(USAGE):
        lineups = labels.get("lineup", plural=True).lower()
        cards.append(
            (
                "Song usage",
                reverse("worship:report_song_usage"),
                "music-note",
                f"The songs sung from confirmed {lineups}, and how often.",
            )
        )
    if user.has_perm(ATTENDANCE) and reports.has_attendance(church):
        services = labels.get("worship_service", plural=True).lower()
        cards.append(
            (
                "Attendance",
                reverse("worship:report_attendance"),
                "person",
                f"The headcount of the {services} already held.",
            )
        )
    return cards


def report_links(user):
    """(label, URL) for each report ``user`` may open."""
    return [(label, url) for label, url, _, _ in report_cards(user)]


class ReportsView(WorshipMixin, TemplateView):
    """The reports the user may open."""

    template_name = "worship/reports.html"

    def has_permission(self):
        return any(self.request.user.has_perm(name) for name in ANY_REPORT)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["reports"] = report_cards(self.request.user)
        return context


class ScheduleReportView(WorshipMixin, TemplateView):
    """One of the schedule reports (``schedule_reports.py``): a monthly
    calendar (the default) or a list, or the list as CSV."""

    permission_required = SCHEDULE
    template_name = "worship/report_schedule.html"
    kind = None

    def get(self, request, *args, **kwargs):
        church, labels = request.church, request.church.label_set
        if self.kind not in schedule_reports.available(church):
            raise Http404("This report's Module is off.")
        period = schedule_reports.read_period(request.GET, timezone.localdate())
        weekday = schedule_reports.read_weekday(request.GET)
        report = schedule_reports.build(
            self.kind, church, request.user, period, weekday
        )
        if request.GET.get("format") == "csv":
            # The mark at the start tells Excel the text is UTF-8 ("Niño").
            response = HttpResponse(
                "\ufeff" + report.csv(), content_type="text/csv; charset=utf-8"
            )
            name = f"{self.kind}-{period.start}-to-{period.end}.csv"
            response["Content-Disposition"] = f'attachment; filename="{name}"'
            return response
        first = period.months[0]
        context = self.get_context_data(
            report=report,
            title=schedule_reports.title(self.kind, labels),
            description=schedule_reports.description(self.kind, labels),
            links=report_links(request.user),
            # Moving between these changes only their part of the page.
            soft_paths=" ".join(map(schedule_url, schedule_reports.available(church))),
            period=period,
            periods=schedule_reports.PERIODS,
            weekday=weekday,
            weekdays=schedule_reports.WEEKDAYS,
            weekday_name=dict(schedule_reports.WEEKDAYS).get(weekday, ""),
            weekday_names=[name[:3] for _, name in schedule_reports.WEEKDAYS],
            view_as="list" if request.GET.get("view") == "list" else "calendar",
            months=[
                {"first": month, "weeks": report.weeks(month, period)}
                for month in period.months
            ],
            previous_month=self.month_text(first, -1),
            next_month=self.month_text(first, 1),
        )
        return self.render_to_response(context)

    @staticmethod
    def month_text(first, delta):
        year, month = scheduling.shift_month(first.year, first.month, delta)
        return f"{year:04d}-{month:02d}"


class SongUsageReportView(WorshipMixin, TemplateView):
    permission_required = USAGE
    template_name = "worship/report_song_usage.html"

    def get(self, request, *args, **kwargs):
        form = PeriodForm(request.GET or None)
        start, end = form.period()
        window = SuggestionSettings.load(request.church).repeat_window_weeks
        rows = reports.song_usage(request.church, start, end, window_weeks=window)
        if request.GET.get("format") == "csv":
            response = HttpResponse(
                reports.song_usage_csv(rows, window), content_type="text/csv"
            )
            response["Content-Disposition"] = 'attachment; filename="song-usage.csv"'
            return response
        context = self.get_context_data(
            form=form,
            rows=rows,
            window_weeks=window,
            sung_again=sum(1 for row in rows if row.sung_again),
            links=report_links(request.user),
            query=request.GET.urlencode(),
        )
        return self.render_to_response(context)


class AttendanceReportView(WorshipMixin, TemplateView):
    permission_required = ATTENDANCE
    template_name = "worship/report_attendance.html"

    def get(self, request, *args, **kwargs):
        if not reports.has_attendance(request.church):
            # A church that never records a headcount has no such report.
            raise Http404("No headcount has been recorded yet.")
        form = PeriodForm(request.GET or None)
        services = reports.attendance(request.church, *form.period())
        counts = [service.attendance for service in services]
        context = self.get_context_data(
            form=form,
            services=services,
            average=round(sum(counts) / len(counts)) if counts else None,
            links=report_links(request.user),
        )
        return self.render_to_response(context)

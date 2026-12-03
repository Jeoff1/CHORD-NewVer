"""The worship schedule: services, their themes, attendance and templates."""

import datetime

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.functional import cached_property
from django.views import View
from django.views.generic import (
    CreateView,
    DetailView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
)

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.church.modules import is_enabled
from apps.church.navigation import is_ordinary_member
from apps.church.scoping import (
    ChurchFormKwargsMixin,
    ChurchScopedMixin,
    get_in_church,
)
from apps.core.locks import BOOKINGS, wait_for_transaction_lock
from apps.core.storage import private_file_response
from apps.core.views import FilteredListView, FormPageMixin
from apps.teams.views import service_team_context

from .. import bible, bookings, defaults, editions, lineups, scheduling
from ..forms import (
    PREMADE_PREFIX,
    AttendanceForm,
    ScheduleAheadForm,
    ServiceForm,
    SlotFormSet,
    TemplateForm,
    ThemeForm,
)
from ..models import BibleSettings, Lineup, ServiceTemplate, Theme, WorshipService
from ..planning import THEME, planning_context, plans
from .base import ServiceMixin, WorshipMixin, can_plan, service_url
from .lineups import lineup_context
from .suggestions import can_suggest

# --- Services ----------------------------------------------------------------


class ServiceListView(ChurchScopedMixin, WorshipMixin, FilteredListView):
    permission_required = "worship.view_worshipservice"
    model = WorshipService
    template_name = "worship/service_list.html"
    search_fields = ("name", "theme__title", "theme__scripture")
    WHEN = {"upcoming": "Upcoming", "past": "Past"}

    def get(self, request, *args, **kwargs):
        # Someone who opens no services has nothing to list: the calendar
        # shows them what is scheduled.
        if not lineups.opens_services(request.user, request.church):
            return redirect("worship:calendar")
        return super().get(request, *args, **kwargs)

    def get_when(self):
        when = self.request.GET.get("when", "upcoming")
        return when if when in self.WHEN else "upcoming"

    def get_queryset(self):
        queryset = lineups.seen_services(
            super().get_queryset().select_related("template", "theme", "lineup"),
            self.request.user,
            self.request.church,
        )
        if show_team(self.request.user):
            # The Team column: who accepted, of the people assigned (Pending
            # or Accepted). Phase 9A, A7.
            queryset = queryset.annotate(
                team_assigned=Count(
                    "assignments",
                    filter=Q(assignments__reply__in=("pending", "accepted")),
                    distinct=True,
                ),
                team_accepted=Count(
                    "assignments",
                    filter=Q(assignments__reply="accepted"),
                    distinct=True,
                ),
            )
        if self.get_when() == "past":
            return queryset.past().order_by("-starts_at")
        return queryset.upcoming()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update(
            when=self.get_when(),
            when_choices=self.WHEN.items(),
            can_schedule_ahead=can_schedule_ahead(self.request),
            show_lineup=user.has_perm("worship.view_lineup"),
            show_team=show_team(user),
            can_plan=can_plan(user),
            only_own=lineups.sees_only_own(user, self.request.church),
        )
        return context


def can_schedule_ahead(request):
    """Whether "Schedule weeks ahead" has anything to offer this person."""
    return (
        request.user.has_perm("worship.add_worshipservice")
        and ServiceTemplate.objects.for_church(request.church)
        .active()
        .filter(weekday__isnull=False, start_time__isnull=False)
        .exists()
    )


def show_team(user):
    """The schedule's Team column: while Teams is on, for people who may
    see each service's team."""
    return is_enabled("teams", user.current_church) and user.has_perm(
        "teams.view_assignment"
    )


class CalendarView(WorshipMixin, TemplateView):
    permission_required = "worship.view_worshipservice"
    template_name = "worship/calendar.html"

    def get_month(self):
        today = timezone.localdate()
        try:
            year, month = self.request.GET.get("month", "").split("-")
            first = datetime.date(int(year), int(month), 1)
        except ValueError:
            first = today.replace(day=1)
        return first.year, first.month

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year, month = self.get_month()
        church = self.request.church
        start, end = scheduling.month_bounds(year, month, church)
        # Everyone sees every service here, but opens only their own ones
        # (the owner, 3 Dec 2026).
        found = WorshipService.objects.for_church(church).filter(
            starts_at__gte=start, starts_at__lt=end
        )
        services = list(found.select_related("theme", "template"))
        openable = set(
            lineups.seen_services(found, self.request.user, church).values_list(
                "pk", flat=True
            )
        )
        for service in services:
            service.may_open = service.pk in openable
        context.update(
            month=datetime.date(year, month, 1),
            weeks=scheduling.month_grid(
                year,
                month,
                services,
                church,
                bookings=bookings.calendar_bookings(
                    start, end, church, self.request.user
                ),
            ),
            previous_month="{}-{:02d}".format(*scheduling.shift_month(year, month, -1)),
            next_month="{}-{:02d}".format(*scheduling.shift_month(year, month, 1)),
            weekday_names=["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
            # An ordinary member's marks the days with something on (UI/UX
            # owner, 3 Dec 2026); they open no service.
            read_only=is_ordinary_member(self.request.user),
            can_schedule_ahead=can_schedule_ahead(self.request),
        )
        return context


class ServiceDetailView(ServiceMixin, DetailView):
    permission_required = "worship.view_worshipservice"
    template_name = "worship/service_detail.html"

    def get_object(self, queryset=None):
        return self.service

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        service = self.service
        user = self.request.user
        theme = service.posted_theme
        context.update(
            theme=theme,
            scripture=scripture_context(
                theme.scripture,
                service.church,
                editions.for_theme(theme, service.church),
            )
            if theme and theme.scripture
            else None,
            can_plan=can_plan(user),
            attendance_form=AttendanceForm(instance=service),
            # Suggestions live on the Song Lineup page since Phase 9C.
            can_suggest=can_suggest(user),
        )
        # The service's team, while Teams is on (Phase 8).
        context.update(service_team_context(service, user))
        # The lineup itself: team members get it only once it is confirmed.
        lineup = Lineup.objects.filter(service=service).first()
        if user.has_perm("worship.view_lineup"):
            context.update(lineup_context(lineup, user))
        # The step bar and the next-step panel, for people who plan
        # (Phase 9C).
        if context["can_plan"]:
            context.update(planning_context(service, user))
        return context


class ServiceFormMixin(
    ChurchScopedMixin, ChurchFormKwargsMixin, WorshipMixin, FormPageMixin
):
    model = WorshipService
    form_class = ServiceForm

    # A change to any of these moves the service's booked time.
    TIME_FIELDS = {"starts_at", "template", "is_cancelled"}

    def worship_service_label(self):
        return self.request.church.label_set.get("worship_service").lower()

    def get_success_url(self):
        return service_url(self.object)

    def books_time(self, form):
        """Whether saving takes a time to check: a new service, or a change
        to its time, template or cancelling, never a cancelled one. Notes
        alone never check, so an older overlap doesn't block them."""
        service = form.instance
        if service.is_cancelled:
            return False
        return service.pk is None or bool(self.TIME_FIELDS & set(form.changed_data))

    def form_valid(self, form):
        """Save, refusing a time that overlaps another service or a booking
        (owner, 1 Dec 2026; ``scheduling.py``, "Booked time"). The check and
        the save hold the bookings lock, as Occasions' do."""
        service = form.instance
        with transaction.atomic():
            if self.books_time(form):
                wait_for_transaction_lock(BOOKINGS)
                found = scheduling.clashes(
                    self.request.church,
                    service.starts_at,
                    service.ends_at,
                    self.request.user,
                    exclude=service,
                )
                if found:
                    form.add_error(
                        "starts_at",
                        scheduling.clash_message(found, self.request.church),
                    )
                    return self.form_invalid(form)
            response = super().form_valid(form)
            self.record_saved()
        return response


class ServiceCreateView(ServiceFormMixin, CreateView):
    permission_required = "worship.add_worshipservice"
    cancel_url = reverse_lazy("worship:home")

    def get_page_title(self):
        return f"Add {self.worship_service_label()}"

    def may_use_premade(self):
        return self.request.user.has_perm("worship.add_servicetemplate")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["offer_premade"] = self.may_use_premade()
        return kwargs

    def post(self, request, *args, **kwargs):
        """A premade template chosen becomes the church's own, and the
        service uses it; nothing is kept when the service isn't saved."""
        choice = request.POST.get("template", "")
        if not (choice.startswith(PREMADE_PREFIX) and self.may_use_premade()):
            return super().post(request, *args, **kwargs)
        with transaction.atomic():
            template = defaults.make_from_premade(
                request.church, choice.removeprefix(PREMADE_PREFIX), request.user
            )
            data = request.POST.copy()
            data["template"] = str(template.pk) if template else ""
            request.POST = data
            response = super().post(request, *args, **kwargs)
            if response.status_code != 302:
                # Not saved: show the form again with the premade choice.
                transaction.set_rollback(True)
                form = response.context_data["form"]
                form.data = data.copy()
                form.data["template"] = choice
                form.fields["template"].widget.premade = [
                    each
                    for each in defaults.PREMADE
                    if PREMADE_PREFIX + each.key == choice
                ] + [
                    each
                    for each in form.fields["template"].widget.premade
                    if PREMADE_PREFIX + each.key != choice
                ]
        return response

    def record_saved(self):
        record_change(
            self.request.user,
            self.object,
            AuditEvent.Action.CREATED,
            diff({}, snapshot(self.object, scheduling.SERVICE_AUDIT_FIELDS)),
        )
        messages.success(self.request, f"{self.object} was added.")


class ServiceUpdateView(ServiceFormMixin, UpdateView):
    permission_required = "worship.change_worshipservice"
    slug_field = "public_id"
    slug_url_kwarg = "public_id"

    def get_page_title(self):
        return f"Edit {self.object}"

    def get_cancel_url(self):
        return self.get_success_url()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.before = snapshot(self.object, scheduling.SERVICE_AUDIT_FIELDS)
        return kwargs

    def record_saved(self):
        record_change(
            self.request.user,
            self.object,
            AuditEvent.Action.CHANGED,
            diff(self.before, snapshot(self.object, scheduling.SERVICE_AUDIT_FIELDS)),
        )
        messages.success(self.request, f"{self.object} was saved.")


class ThemeView(ServiceMixin, FormPageMixin, UpdateView):
    """Post a service's theme, or edit the one already posted: the Theme
    step, laid out like the other Planning Steps (owner, 1 Dec 2026)."""

    permission_required = "worship.change_theme"
    form_class = ThemeForm
    submit_label = "Save theme"
    template_name = "worship/theme_form.html"

    def get_object(self, queryset=None):
        theme = self.service.posted_theme
        # The saved title, for under the heading: the form changes the
        # instance's fields as it checks them.
        self.saved_title = theme.title if theme else ""
        # A new theme by the service's id only: built with the service itself,
        # it would hang on the service as its posted theme before it is saved,
        # and the step bar would call the Theme step done.
        return theme or Theme(service_id=self.service.pk)

    def get_page_title(self):
        # The service is in the back link and under the heading.
        return "Edit the theme" if self.object.pk else "Post the theme"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["theme_title"] = self.saved_title
        if plans(self.request.user):
            context.update(planning_context(self.service, self.request.user))
            context["step_here"] = THEME
        return context

    def get_cancel_url(self):
        return self.service_url()

    def get_success_url(self):
        return self.service_url()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["labels"] = self.request.church.label_set
        kwargs["church"] = self.request.church
        kwargs["document_url"] = reverse(
            "worship:theme_document", kwargs={"public_id": self.service.public_id}
        )
        kwargs["scripture_urls"] = (
            reverse("worship:scripture_suggest"),
            reverse("worship:scripture_passage"),
        )
        self.is_new = not self.object.pk
        self.before = (
            {} if self.is_new else snapshot(self.object, scheduling.THEME_AUDIT_FIELDS)
        )
        self.old_document = self.object.document.name if self.object.pk else ""
        return kwargs

    def form_valid(self, form):
        if self.is_new:
            form.instance.posted_by = self.request.user
        response = super().form_valid(form)
        theme = self.object
        if self.old_document and self.old_document != theme.document.name:
            # Replaced or cleared: the old sermon file goes too.
            theme.document.storage.delete(self.old_document)
        record_change(
            self.request.user,
            theme,
            AuditEvent.Action.CREATED if self.is_new else AuditEvent.Action.CHANGED,
            diff(self.before, snapshot(theme, scheduling.THEME_AUDIT_FIELDS)),
        )
        messages.success(self.request, "The theme was saved.")
        if form.document_text is not None and theme.document:
            sermon = self.request.church.label_set.get("sermon").lower()
            if theme.document_words:
                messages.info(
                    self.request,
                    f"{theme.document_words} words were read from the {sermon} "
                    "PDF; song suggestions use them.",
                )
            else:
                messages.warning(
                    self.request,
                    f"No text could be read from the {sermon} PDF (it may be "
                    "scanned). It is kept for you, and song suggestions use the "
                    "title, passage and notes.",
                )
        return response


def scripture_context(reference, church, edition):
    """A Main scripture passage for ``scripture_passage.html``, from the Bible
    ``edition``; nothing when no Bible is on (decision 0021)."""
    if edition is None:
        return {"reference": "", "passage": None}
    reference = (reference or "").strip()
    passage = bible.parse(
        reference,
        deuterocanon=BibleSettings.load(church).include_deuterocanon,
        edition=edition,
    )
    verses = passage.verses() if passage else []
    return {
        "reference": reference,
        "passage": passage,
        "verses": verses,
        "cut": len(verses) >= bible.MAX_VERSES,
        "source": edition.name,
    }


def chosen_edition(request):
    """The Bible picked in the theme form (``?bible=``), else the first on."""
    return editions.pick(
        editions.available(request.church), request.GET.get("bible", "")
    )


class ScriptureSuggestView(WorshipMixin, View):
    """Passages to suggest while the Main scripture is typed (Phase 9C)."""

    permission_required = "worship.change_theme"

    def get(self, request):
        typed = request.GET.get("scripture", "")[:100]
        edition = chosen_edition(request)
        suggestions = (
            bible.suggest(
                typed,
                deuterocanon=BibleSettings.load(request.church).include_deuterocanon,
                edition=edition,
            )
            if edition
            else []
        )
        return render(
            request,
            "worship/includes/scripture_suggestions.html",
            {
                # A value ending in a space or ":" (a book or a chapter) goes
                # on to the next list; its label drops that ending.
                "suggestions": [
                    (value, value.rstrip(": "), value[-1] in ": ", description)
                    for value, description in suggestions
                ]
            },
        )


class ScripturePassageView(WorshipMixin, View):
    """The text of the passage typed in the Main scripture (Phase 9C)."""

    permission_required = "worship.change_theme"

    def get(self, request):
        context = scripture_context(
            request.GET.get("scripture", "")[:100],
            request.church,
            chosen_edition(request),
        )
        if request.GET.get("live") and context["passage"] is None:
            # While typing or browsing, half a reference ("Jo", "John ") shows
            # nothing rather than "Not found".
            return HttpResponse("")
        return render(request, "worship/includes/scripture_passage.html", context)


class ThemeDocumentView(ServiceMixin, View):
    """The sermon PDF, for people who plan (they see the theme's notes too);
    never for the team."""

    def has_permission(self):
        return can_plan(self.request.user)

    def get(self, request, public_id):
        theme = self.service.posted_theme
        if theme is None or not theme.document:
            raise Http404("This theme has no PDF.")
        return private_file_response(theme.document.name, inline=True)


class AttendanceView(ServiceMixin, View):
    permission_required = "worship.record_attendance"

    def post(self, request, public_id):
        service = self.service
        before = snapshot(service, scheduling.SERVICE_AUDIT_FIELDS)
        form = AttendanceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            record_change(
                request.user,
                service,
                AuditEvent.Action.CHANGED,
                diff(before, snapshot(service, scheduling.SERVICE_AUDIT_FIELDS)),
            )
            messages.success(request, "The headcount was saved.")
        else:
            messages.error(request, "Enter the headcount as a whole number.")
        return redirect(self.service_url())


class ScheduleAheadView(ChurchFormKwargsMixin, WorshipMixin, FormPageMixin, FormView):
    permission_required = "worship.add_worshipservice"
    form_class = ScheduleAheadForm
    page_title = "Schedule weeks ahead"
    intro = (
        "Adds the chosen template's service on its usual day and time for the "
        "coming weeks. Dates that already have it are left as they are."
    )
    submit_label = "Schedule"
    success_url = reverse_lazy("worship:home")
    cancel_url = reverse_lazy("worship:home")

    def form_valid(self, form):
        skipped = []
        created = scheduling.schedule_ahead(
            form.cleaned_data["template"],
            form.cleaned_data["weeks"],
            self.request.user,
            skipped=skipped,
        )
        count = len(created)
        if count:
            noun = "service was" if count == 1 else "services were"
            messages.success(self.request, f"{count} {noun} added to the schedule.")
        elif not skipped:
            messages.info(self.request, "Those weeks were already scheduled.")
        if skipped:
            # The time is taken on those dates (owner, 1 Dec 2026).
            days = ", ".join(f"{day:%b} {day.day}" for day in skipped)
            messages.warning(
                self.request,
                f"Not added on {days}: that time overlaps another "
                f"{self.request.church.label_set.get('worship_service').lower()} "
                "or a booking.",
            )
        return super().form_valid(form)


# --- Service templates -------------------------------------------------------


def as_pk(value):
    """``value`` as a primary key, or 404."""
    if not value.isdecimal():
        raise Http404("No such template.")
    return int(value)


class TemplateListView(WorshipMixin, ListView):
    permission_required = "worship.view_servicetemplate"
    template_name = "worship/template_list.html"

    def get_queryset(self):
        return ServiceTemplate.objects.for_church(self.request.church).prefetch_related(
            "slots"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.has_perm("worship.add_servicetemplate"):
            context["premade"] = defaults.available_premade(self.request.church)
        return context


class TemplateFormMixin(ChurchScopedMixin, ChurchFormKwargsMixin, WorshipMixin):
    model = ServiceTemplate
    form_class = TemplateForm
    template_name = "worship/template_form.html"
    success_url = reverse_lazy("worship:template_list")

    def get_slot_formset(self):
        kwargs = {"instance": self.object, "prefix": "slots"}
        if self.request.method == "POST":
            return SlotFormSet(self.request.POST, **kwargs)
        return SlotFormSet(**kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("slots", self.get_slot_formset())
        context.update(
            page_title=self.get_page_title(),
            cancel_url=self.success_url,
        )
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object() if self.is_edit else None
        before = (
            snapshot(self.object, scheduling.TEMPLATE_AUDIT_FIELDS)
            if self.is_edit
            else {}
        )
        old_length = self.object.length_minutes if self.is_edit else None
        form = self.get_form()
        slots = self.get_slot_formset()
        if not (form.is_valid() and slots.is_valid()):
            return self.render_to_response(
                self.get_context_data(form=form, slots=slots)
            )
        with transaction.atomic():
            # A longer template mustn't make its upcoming services overlap
            # anything (owner, 1 Dec 2026; scheduling.py, "Booked time").
            if self.is_edit and form.instance.length_minutes > old_length:
                wait_for_transaction_lock(BOOKINGS)
                problem = scheduling.lengthening_clash(form.instance, request.user)
                if problem:
                    form.add_error("length_minutes", problem)
                    return self.render_to_response(
                        self.get_context_data(form=form, slots=slots)
                    )
            self.object = form.save()
            slots.instance = self.object
            slots.save()
        template = ServiceTemplate.objects.prefetch_related("slots").get(
            pk=self.object.pk
        )
        record_change(
            request.user,
            template,
            AuditEvent.Action.CHANGED if self.is_edit else AuditEvent.Action.CREATED,
            diff(before, snapshot(template, scheduling.TEMPLATE_AUDIT_FIELDS)),
        )
        messages.success(request, f"{template.name} was saved.")
        return redirect(self.success_url)


class TemplateCreateView(TemplateFormMixin, CreateView):
    """Add a template: empty, or filled in from a premade one (``?premade=``)
    or from another of the church's (``?copy=``, Duplicate). Saving makes a
    new template with its own slots, so the first never changes."""

    permission_required = "worship.add_servicetemplate"
    is_edit = False

    @cached_property
    def source(self):
        """(initial values, slots) the form starts from, or None."""
        church, query = self.request.church, self.request.GET
        if "copy" in query:
            original = get_in_church(ServiceTemplate, church, pk=as_pk(query["copy"]))
            # No usual day and time: two templates never share one.
            initial = {
                "name": self.free_name(original.name),
                "description": original.description,
                "length_minutes": original.length_minutes,
                "sort_order": original.sort_order,
            }
            slots = [(slot.name, slot.feel) for slot in original.slots.all()]
            return initial, slots
        for premade in defaults.PREMADE:
            if premade.key == query.get("premade"):
                initial = {
                    "name": self.free_name(premade.name, premade.name),
                    "description": premade.description,
                    "length_minutes": premade.length_minutes,
                }
                return initial, premade.slots
        return None

    def free_name(self, name, wanted=None):
        """``wanted``, else "<name> (copy)", "(copy 2)" and on, not yet used."""
        used = {
            each.lower()
            for each in ServiceTemplate.objects.for_church(
                self.request.church
            ).values_list("name", flat=True)
        }
        limit = ServiceTemplate._meta.get_field("name").max_length
        candidate, n = wanted, 1
        while candidate is None or candidate.lower() in used:
            ending = " (copy)" if n == 1 else f" (copy {n})"
            candidate, n = name[: limit - len(ending)] + ending, n + 1
        return candidate

    def get_initial(self):
        initial = super().get_initial()
        if self.source:
            initial.update(self.source[0])
        return initial

    def get_slot_formset(self):
        if self.request.method == "POST" or not self.source:
            return super().get_slot_formset()
        slots = [
            {"name": name, "feel": feel, "position": n * 10}
            for n, (name, feel) in enumerate(self.source[1], start=1)
        ]
        formset = SlotFormSet(instance=self.object, prefix="slots", initial=slots)
        formset.extra = len(slots) + 1
        return formset

    def get_page_title(self):
        return (
            "Duplicate service template"
            if "copy" in self.request.GET
            else ("Add service template")
        )


class TemplateUpdateView(TemplateFormMixin, UpdateView):
    permission_required = "worship.change_servicetemplate"
    is_edit = True

    def get_page_title(self):
        return f"Edit service template: {self.object}"

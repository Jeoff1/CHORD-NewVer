"""Occasion pages (Phase 9A, A5; decision 0013): the list of Occasions,
adding and editing one, requests, and the church's occasion types.

On screen they are one Bookings page (the owner, 1 Dec 2026): the sidebar
holds only All Bookings, whose tabs are Upcoming, Past, Requests (for
approvers) and My requests (for people who request without approving).
New booking and Request a booking open as step-by-step pop-ups over it
(``occasions/includes/booking_popup.html``)."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.functional import cached_property
from django.views import View
from django.views.generic import CreateView, DetailView, FormView, UpdateView

from apps.audit.services import snapshot
from apps.church.modules import ModuleRequiredMixin
from apps.church.scoping import (
    ChurchFormKwargsMixin,
    ChurchScopedMixin,
    get_in_church,
)
from apps.core.views import FilteredListView, FormPageMixin

from . import rules
from .forms import (
    ApproveForm,
    DeclineForm,
    OccasionForm,
    OccasionRequestForm,
    form_steps,
)
from .models import Occasion, OccasionRequest

MY_REQUESTS = reverse_lazy("occasions:my_requests")
REQUESTS = reverse_lazy("occasions:requests")
Status = OccasionRequest.Status
ADD = "occasions.add_occasion"


def wants_json(request):
    return "application/json" in request.headers.get("Accept", "")


def finish(request, url):
    """Where a saved form goes: the pop-up gets the address and goes there
    itself; an ordinary form post is redirected."""
    if wants_json(request):
        return JsonResponse({"redirect": str(url)})
    return redirect(url)


def booking_tabs(user, current):
    """The Bookings page's tabs this person may open, as dicts with key,
    label, url and current. Approvers get Requests; people who request
    without approving get My requests instead (UI/UX owner, 28 Nov 2026)."""
    tabs = []
    if user.has_perm(rules.VIEW):
        url = reverse("occasions:list")
        tabs += [("upcoming", "Upcoming", url), ("past", "Past", f"{url}?when=past")]
    if user.has_perm(rules.APPROVE):
        tabs.append(("requests", "Requests", str(REQUESTS)))
    elif user.has_perm(rules.REQUEST):
        tabs.append(("mine", "My requests", str(MY_REQUESTS)))
    return [
        {"key": key, "label": label, "url": url, "current": key == current}
        for key, label, url in tabs
    ]


def request_popup(request):
    """Request a booking as a pop-up, while the person may ask and the church
    has a type to request; otherwise None."""
    user, church = request.user, request.church
    if not (user.has_perm(rules.REQUEST) and rules.requestable_types(church).exists()):
        return None
    form = OccasionRequestForm(church=church, auto_id="popup_%s")
    return {
        "kind": "request",
        "title": "Request a booking",
        "submit_label": "Send request",
        "url": reverse("occasions:request"),
        "steps": form_steps(form),
        "has_types": True,
        "hint": "It stays Pending until someone approves or declines it; "
        "you get a notification either way.",
    }


def booking_popup(request):
    """The pop-up the Bookings page's button opens: New booking for people
    who may book, otherwise Request a booking while the church has a type
    to request; None for anyone else. Its fields get their own ids, apart
    from anything else on the page."""
    user = request.user
    church = request.church
    if user.has_perm(ADD):
        form = OccasionForm(church=church, auto_id="popup_%s")
        return {
            "kind": "booking",
            "title": "New booking",
            "submit_label": "Save booking",
            "url": reverse("occasions:create"),
            "steps": form_steps(form),
            "has_types": form.fields["occasion_type"].queryset.exists(),
        }
    return request_popup(request)


class BookingsPageMixin:
    """A tab of the Bookings page: its header, tabs and pop-up."""

    tab = ""

    def get_tab(self):
        return self.tab

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update(
            booking_tabs=booking_tabs(user, self.get_tab()),
            popup=booking_popup(self.request),
            sees_bookings=user.has_perm(rules.VIEW) or user.has_perm(rules.APPROVE),
        )
        return context


class PopupFormMixin:
    """A form the pop-up (``occasions/booking_popup.js``) sends in the
    background with ``Accept: application/json``. With ``check`` the form is
    only checked, never saved: the answer holds every field's errors, the
    chosen time's clash among them, and the pop-up shows those of the steps
    done so far, so each Next can stop on a problem. Saving answers with
    the page to go to, or the errors (400). Without JavaScript these are
    ordinary form pages."""

    def post(self, request, *args, **kwargs):
        if wants_json(request) and request.POST.get("check"):
            self.object = None
            return self.check(self.get_form())
        return super().post(request, *args, **kwargs)

    def check(self, form):
        form.is_valid()
        errors = {name: list(found) for name, found in form.errors.items()}
        if "starts_at" not in errors:
            problem = form.time_problem(self.request.user)
            if problem:
                errors["starts_at"] = [problem]
        return JsonResponse({"errors": errors}, status=400 if errors else 200)

    def form_invalid(self, form):
        if wants_json(self.request):
            return JsonResponse(
                {"errors": {name: list(found) for name, found in form.errors.items()}},
                status=400,
            )
        return super().form_invalid(form)


def occasions_nav(request):
    """Tabs linking the Occasions pages the user may open."""
    user = request.user
    links = []
    if user.has_perm(rules.VIEW):
        links.append(("Occasions", reverse("occasions:list")))
    if user.has_perm(rules.APPROVE):
        links.append(("Requests", reverse("occasions:requests")))
    if user.has_perm(rules.REQUEST):
        links.append(("My requests", reverse("occasions:my_requests")))
    if user.has_perm("occasions.view_occasiontype"):
        links.append(("Settings", reverse("occasions:types_list")))
    return links


class OccasionsMixin(ModuleRequiredMixin, LoginRequiredMixin, PermissionRequiredMixin):
    module = "occasions"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["nav_links"] = occasions_nav(self.request)
        return context


class HomeView(ModuleRequiredMixin, LoginRequiredMixin, View):
    """The Module's page: the Occasions for people who see them, otherwise
    the person's own requests."""

    module = "occasions"

    def get(self, request):
        if request.user.has_perm(rules.VIEW):
            return redirect("occasions:list")
        if request.user.has_perm(rules.REQUEST):
            return redirect("occasions:my_requests")
        raise PermissionDenied


# --- Occasions ------------------------------------------------------------------


class OccasionListView(
    BookingsPageMixin, ChurchScopedMixin, OccasionsMixin, FilteredListView
):
    permission_required = rules.VIEW
    model = Occasion
    template_name = "occasions/list.html"
    search_fields = ("occasion_for", "venue", "occasion_type__name")
    WHEN = {"upcoming": "Upcoming", "past": "Past"}

    def get_when(self):
        when = self.request.GET.get("when", "upcoming")
        return when if when in self.WHEN else "upcoming"

    def get_tab(self):
        return self.get_when()

    def get_queryset(self):
        queryset = super().get_queryset().select_related("occasion_type", "officiant")
        today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        if self.get_when() == "past":
            return queryset.filter(starts_at__lt=today).order_by("-starts_at")
        return queryset.filter(starts_at__gte=today)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(when=self.get_when(), when_choices=self.WHEN.items())
        return context


class OccasionMixin(OccasionsMixin):
    @cached_property
    def occasion(self):
        return get_in_church(
            Occasion.objects.select_related("occasion_type", "officiant"),
            self.request.church,
            public_id=self.kwargs["public_id"],
        )


class OccasionDetailView(OccasionMixin, DetailView):
    permission_required = rules.VIEW
    template_name = "occasions/detail.html"

    def get_object(self, queryset=None):
        return self.occasion

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["request_record"] = getattr(self.occasion, "request", None)
        return context


class OccasionFormMixin(
    ChurchScopedMixin, ChurchFormKwargsMixin, OccasionsMixin, FormPageMixin
):
    model = Occasion
    form_class = OccasionForm
    # The same form in sections (UI/UX Phase 4), the pop-up's steps.
    template_name = "occasions/occasion_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["steps"] = form_steps(context["form"])
        return context

    def form_valid(self, form):
        occasion = form.save(commit=False)
        try:
            rules.save_occasion(occasion, self.request.user, before=self.before)
        except rules.OccasionRefused as refusal:
            form.add_error("starts_at", str(refusal))
            return self.form_invalid(form)
        self.object = occasion
        messages.success(self.request, f"{occasion} was saved.")
        return finish(
            self.request,
            reverse("occasions:detail", kwargs={"public_id": occasion.public_id}),
        )


class OccasionCreateView(PopupFormMixin, OccasionFormMixin, CreateView):
    """New booking. The Bookings page opens it as a pop-up; this page is for
    browsers without JavaScript."""

    permission_required = ADD
    page_title = "New booking"
    intro = (
        "A special event such as a wedding, a baptism or a funeral. It books "
        "its time on the calendar; a time that overlaps a worship service or "
        "another booking is refused."
    )
    cancel_url = reverse_lazy("occasions:list")
    before = None


class OccasionUpdateView(OccasionFormMixin, UpdateView):
    permission_required = "occasions.change_occasion"
    slug_field = "public_id"
    slug_url_kwarg = "public_id"

    def get_page_title(self):
        return f"Edit {self.object}"

    def get_cancel_url(self):
        return reverse("occasions:detail", kwargs={"public_id": self.object.public_id})

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.before = snapshot(self.object, rules.OCCASION_AUDIT_FIELDS)
        return kwargs


# --- Requests -------------------------------------------------------------------


class RequestCreateView(
    PopupFormMixin, ChurchFormKwargsMixin, OccasionsMixin, FormPageMixin, FormView
):
    """Request a booking. The Bookings page opens it as a pop-up; this page
    is for browsers without JavaScript."""

    permission_required = rules.REQUEST
    form_class = OccasionRequestForm
    page_title = "Request a booking"
    intro = (
        "Ask the church for a special event, such as a wedding, a baptism or a "
        "funeral. It stays Pending until someone approves or declines it, and "
        "you get a notification either way."
    )
    submit_label = "Send request"
    cancel_url = MY_REQUESTS

    def get(self, request, *args, **kwargs):
        if not rules.requestable_types(request.church).exists():
            messages.info(request, "The church hasn't set up any booking types yet.")
            return redirect(MY_REQUESTS)
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        data = form.cleaned_data
        try:
            rules.request_occasion(
                self.request.user,
                data["occasion_type"],
                data["starts_at"],
                data["occasion_for"],
                data["note"],
            )
        except rules.OccasionRefused as refusal:
            form.add_error("starts_at", str(refusal))
            return self.form_invalid(form)
        messages.success(self.request, "Your request was sent.")
        return finish(self.request, MY_REQUESTS)


class MyRequestsView(BookingsPageMixin, OccasionsMixin, FilteredListView):
    permission_required = rules.REQUEST
    model = OccasionRequest
    template_name = "occasions/my_requests.html"
    tab = "mine"

    def get_queryset(self):
        return (
            OccasionRequest.objects.for_church(self.request.church)
            .filter(requester=self.request.user)
            .select_related("occasion_type", "occasion")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_request"] = rules.requestable_types(self.request.church).exists()
        return context


class WithdrawView(OccasionsMixin, View):
    permission_required = rules.REQUEST

    def post(self, request, public_id):
        record = get_in_church(
            OccasionRequest.objects.filter(requester=request.user),
            request.church,
            public_id=public_id,
        )
        try:
            rules.withdraw(record, request.user)
        except rules.OccasionRefused as refusal:
            messages.error(request, str(refusal))
        else:
            messages.success(request, "Your request was withdrawn.")
        return redirect(MY_REQUESTS)


class RequestListView(BookingsPageMixin, OccasionsMixin, FilteredListView):
    """Pending requests, soonest first, then the latest decided ones: the
    Bookings page's Requests tab."""

    permission_required = rules.APPROVE
    model = OccasionRequest
    template_name = "occasions/requests.html"
    tab = "requests"
    DECIDED_SHOWN = 50

    def get_queryset(self):
        return (
            OccasionRequest.objects.for_church(self.request.church)
            .filter(status=Status.PENDING)
            .select_related("occasion_type", "requester")
            .order_by("starts_at", "pk")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            decided=OccasionRequest.objects.for_church(self.request.church)
            .exclude(status=Status.PENDING)
            .select_related("occasion_type", "requester", "decided_by", "occasion")
            .order_by("-updated_at")[: self.DECIDED_SHOWN],
            decided_shown=self.DECIDED_SHOWN,
        )
        return context


class DecideView(OccasionsMixin, View):
    """One request: approve it (which books the Occasion) or decline it."""

    permission_required = rules.APPROVE
    template_name = "occasions/decide.html"

    def get_record(self):
        return get_in_church(
            OccasionRequest.objects.select_related(
                "occasion_type", "requester", "occasion"
            ),
            self.request.church,
            public_id=self.kwargs["public_id"],
        )

    def render_page(self, record, approve_form=None, decline_form=None, error=""):
        clash = ""
        if record.is_pending:
            found = rules.clashes(record.church, record.starts_at, record.ends_at)
            clash = rules.clash_message(found, self.request.user) if found else ""
        return render(
            self.request,
            self.template_name,
            {
                "record": record,
                "approve_form": approve_form
                or ApproveForm(
                    initial={"starts_at": record.starts_at}, church=self.request.church
                ),
                "decline_form": decline_form or DeclineForm(),
                "clash": clash,
                "error": error,
                "nav_links": occasions_nav(self.request),
            },
        )

    def get(self, request, public_id):
        return self.render_page(self.get_record())

    def post(self, request, public_id):
        record = self.get_record()
        if request.POST.get("action") == "decline":
            return self.decline(record)
        return self.approve(record)

    def approve(self, record):
        form = ApproveForm(self.request.POST, church=self.request.church)
        if not form.is_valid():
            return self.render_page(record, approve_form=form)
        try:
            occasion = rules.approve(record, self.request.user, **form.cleaned_data)
        except rules.OccasionRefused as refusal:
            return self.render_page(record, approve_form=form, error=str(refusal))
        messages.success(self.request, f"Approved. {occasion} is booked.")
        return redirect("occasions:detail", public_id=occasion.public_id)

    def decline(self, record):
        form = DeclineForm(self.request.POST)
        if not form.is_valid():
            return self.render_page(record, decline_form=form)
        try:
            rules.decline(record, self.request.user, form.cleaned_data["reason"])
        except rules.OccasionRefused as refusal:
            return self.render_page(record, decline_form=form, error=str(refusal))
        messages.success(self.request, "The request was declined.")
        return redirect(REQUESTS)

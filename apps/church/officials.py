"""Church Officials: the people a church chooses to show on its public page
(UI/UX owner, 3 Dec 2026; decision 0022).

An official is only a name and a position, both typed by the church: no
account, Membership, Ministry or System Role, and no access to anything.
The people who edit the church page (``church.change_church_page``, decision
0020) add, edit, hide, reorder and remove them from the page itself.
"""

from django import forms
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db import transaction
from django.db.models import Max
from django.http import Http404
from django.shortcuts import redirect
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, UpdateView

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.core.views import FormPageMixin

from .homepage import Section
from .models import ChurchOfficial, ChurchProfile
from .scoping import (
    ChurchFormKwargsMixin,
    ChurchFormMixin,
    ChurchScopedMixin,
    get_in_church,
)

MANAGE_PERMISSION = "church.change_church_page"
AUDIT_FIELDS = {
    "Full name": "name",
    "Position": "position",
    "Shown on the church page": "is_public",
}


def homepage_section(church, request):
    """The page's Church Officials tab: the shown ones for everyone; the
    people who manage the page also see the hidden ones, marked, and the
    tab while it is empty."""
    from .views import manages_page

    officials = list(ChurchOfficial.objects.for_church(church))
    public = sum(official.is_public for official in officials)
    if not manages_page(request, church.slug):
        officials = [official for official in officials if official.is_public]
        if not officials:
            return None
    return Section(
        template="church/includes/homepage_officials.html",
        context={"officials": officials, "public_count": public},
        order=40,
        label="Church Officials",
        count=public,
        icon="people",
    )


class ChurchOfficialForm(ChurchFormMixin, forms.ModelForm):
    class Meta:
        model = ChurchOfficial
        fields = ["name", "position", "is_public"]


class OfficialsMixin(LoginRequiredMixin, PermissionRequiredMixin):
    permission_required = MANAGE_PERMISSION

    def page_url(self):
        return reverse("churches:home", kwargs={"slug": self.request.church.slug})


class OfficialFormMixin(
    ChurchFormKwargsMixin, ChurchScopedMixin, OfficialsMixin, FormPageMixin
):
    """Add and Edit; the church page opens them in a pop-up."""

    model = ChurchOfficial
    queryset = ChurchOfficial.objects.all()
    form_class = ChurchOfficialForm
    intro = (
        "Shown on the church's public page. This gives no access to CHORD: an "
        "official isn't an account, a ministry or a System Role."
    )
    action = AuditEvent.Action.CHANGED
    before = {}

    def get_success_url(self):
        return self.page_url()

    def get_cancel_url(self):
        return self.page_url()

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            record_change(
                self.request.user,
                self.object,
                self.action,
                diff(self.before, snapshot(self.object, AUDIT_FIELDS)),
            )
        messages.success(self.request, f"{self.object.name} was saved.")
        return response


class OfficialCreateView(OfficialFormMixin, CreateView):
    page_title = "Add church official"
    action = AuditEvent.Action.CREATED

    def form_valid(self, form):
        last = ChurchOfficial.objects.for_church(self.request.church).aggregate(
            last=Max("sort_order")
        )["last"]
        form.instance.sort_order = (last or 0) + 1
        return super().form_valid(form)


class OfficialUpdateView(OfficialFormMixin, UpdateView):
    page_title = "Edit church official"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.before = snapshot(self.object, AUDIT_FIELDS)
        return kwargs


class OfficialActionView(OfficialsMixin, View):
    """Move up or down, hide or show, or remove one official (POST)."""

    http_method_names = ["post"]
    ACTIONS = ("up", "down", "show", "hide", "remove")

    def post(self, request, pk, action):
        if action not in self.ACTIONS:
            raise Http404("Unknown action.")
        with transaction.atomic():
            # One change to a church's list at a time.
            ChurchProfile.objects.select_for_update().get(pk=request.church.pk)
            official = get_in_church(ChurchOfficial, request.church, pk=pk)
            if action in ("up", "down"):
                self.move(official, -1 if action == "up" else 1)
            elif action == "remove":
                self.remove(official)
            else:
                self.show(official, action == "show")
        return redirect(self.page_url())

    def move(self, official, step):
        officials = list(ChurchOfficial.objects.for_church(self.request.church))
        here = officials.index(official)
        there = here + step
        if not 0 <= there < len(officials):
            return
        before = [each.name for each in officials]
        officials[here], officials[there] = officials[there], officials[here]
        for order, each in enumerate(officials, start=1):
            if each.sort_order != order:
                each.sort_order = order
                each.save(update_fields=["sort_order", "updated_at"])
        record_change(
            self.request.user,
            self.request.church,
            AuditEvent.Action.CHANGED,
            {
                "Church Officials order": [
                    ", ".join(before),
                    ", ".join(each.name for each in officials),
                ]
            },
        )

    def show(self, official, is_public):
        before = snapshot(official, AUDIT_FIELDS)
        official.is_public = is_public
        official.save(update_fields=["is_public", "updated_at"])
        record_change(
            self.request.user,
            official,
            AuditEvent.Action.CHANGED,
            diff(before, snapshot(official, AUDIT_FIELDS)),
        )
        messages.success(
            self.request,
            f"{official.name} is now "
            + ("shown on" if is_public else "hidden from")
            + " the church page.",
        )

    def remove(self, official):
        record_change(
            self.request.user,
            official,
            AuditEvent.Action.DELETED,
            diff(snapshot(official, AUDIT_FIELDS), {}),
        )
        name = official.name
        official.delete()
        messages.success(self.request, f"{name} was removed.")

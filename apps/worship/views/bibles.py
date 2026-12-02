"""Bible settings: which Bibles and books the church uses (Phase 9C;
decision 0021)."""

from django.contrib import messages
from django.shortcuts import redirect, render
from django.template.defaultfilters import pluralize
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, UpdateView

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.church.scoping import get_in_church
from apps.core.views import FormPageMixin

from .. import bible, editions
from ..forms import BibleSettingsForm, BibleUploadForm
from ..models import Bible, BibleSettings
from .base import WorshipMixin

BIBLE_AUDIT_FIELDS = {"Deuterocanonical books": "include_deuterocanon"}
MANAGE = "worship.manage_bibles"
SETTINGS_URL = reverse_lazy("worship:bible_settings")


class DefaultBible:
    """The Bible that comes with CHORD, as the On switch names it."""

    pk = "default"

    def __str__(self):
        return bible.SOURCE


class BibleSettingsView(WorshipMixin, FormPageMixin, UpdateView):
    """The church's Bibles, for the Administrator to upload and turn on or
    off, and which books they offer."""

    permission_required = "worship.change_biblesettings"
    form_class = BibleSettingsForm
    template_name = "worship/bible_settings.html"
    page_title = "Bible"
    success_url = SETTINGS_URL

    def get_object(self, queryset=None):
        return BibleSettings.load(self.request.church)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.before = snapshot(self.object, BIBLE_AUDIT_FIELDS)
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        bibles = list(Bible.objects.for_church(self.request.church))
        context.update(
            default_bible=DefaultBible(),
            use_default=self.object.use_default,
            bibles=bibles,
            can_manage=self.request.user.has_perm(MANAGE),
            can_upload=len(bibles) < editions.MAX_BIBLES,
            max_bibles=editions.MAX_BIBLES,
        )
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        record_change(
            self.request.user,
            self.object,
            AuditEvent.Action.CHANGED,
            diff(self.before, snapshot(self.object, BIBLE_AUDIT_FIELDS)),
        )
        messages.success(self.request, "The Bible settings were saved.")
        return response


class BibleUploadView(WorshipMixin, FormPageMixin, FormView):
    """Upload a Bible of the church's own. Only its text is kept."""

    permission_required = MANAGE
    form_class = BibleUploadForm
    template_name = "worship/bible_upload.html"
    page_title = "Upload a Bible"
    submit_label = "Upload"
    success_url = SETTINGS_URL
    cancel_url = SETTINGS_URL

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["church"] = self.request.church
        return kwargs

    def form_valid(self, form):
        contents = form.contents
        record = editions.add(
            self.request.church, form.cleaned_data["name"], contents, self.request.user
        )
        messages.success(
            self.request,
            f"{record.name} was uploaded: {record.book_count} "
            f"book{pluralize(record.book_count)}, {record.verse_count:,} "
            f"verse{pluralize(record.verse_count)}. It is on.",
        )
        if contents.left_out:
            listed = ", ".join(contents.left_out[:5])
            more = " and more" if len(contents.left_out) > 5 else ""
            messages.warning(
                self.request,
                f"These parts of the file aren't books CHORD offers, so they were "
                f"left out: {listed}{more}.",
            )
        return super().form_valid(form)


class BibleSwitchView(WorshipMixin, View):
    """Turn a Bible on or off (POST). ``pk`` is an uploaded Bible's; none is
    the one that comes with CHORD. The post carries the state wanted."""

    permission_required = MANAGE

    def post(self, request, pk=None):
        wanted = "is_active" in request.POST
        if pk is None:
            item = BibleSettings.load(request.church)
            field, label = "use_default", bible.SOURCE
            shown = DefaultBible()
        else:
            item = get_in_church(Bible, request.church, pk=pk)
            field, label, shown = "is_active", "On", item
        if getattr(item, field) != wanted:
            setattr(item, field, wanted)
            item.save(update_fields=[field])
            states = ("No", "Yes") if pk else ("Off", "On")
            record_change(
                request.user,
                item,
                AuditEvent.Action.CHANGED,
                {label: [states[not wanted], states[wanted]]},
            )
        if request.headers.get("HX-Request"):
            return render(
                request,
                "core/includes/active_switch.html",
                {
                    "item": shown,
                    "value": wanted,
                    "field": "is_active",
                    "switch_url": request.path,
                },
            )
        return redirect(SETTINGS_URL)


class BibleDeleteView(WorshipMixin, View):
    """Delete an uploaded Bible (POST). Themes keep their references."""

    permission_required = MANAGE

    def post(self, request, pk):
        record = get_in_church(Bible, request.church, pk=pk)
        record_change(
            request.user,
            record,
            AuditEvent.Action.DELETED,
            {"Name": [record.name, ""]},
        )
        name = record.name
        record.delete()
        messages.success(request, f"{name} was deleted.")
        return redirect(SETTINGS_URL)

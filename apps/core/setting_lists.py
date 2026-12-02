"""Church-edited lists: small lists each church defines for itself.

Examples: Membership Statuses, relationship types, and later Event Types,
Funds and Payment Methods. A Module defines a model on ``ChoiceItem`` (or any
model) and gets list, add and edit pages from ``setting_list_urls``. Items
are switched off rather than deleted, so records that use them keep them;
the list's Active column, and any other yes-or-no column named in
``switches``, is a switch for people who may change items.
"""

from dataclasses import dataclass, field

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.forms import modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import path, reverse
from django.views.generic import CreateView, UpdateView, View

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.church.modules import is_enabled
from apps.church.scoping import ChurchFormMixin

# The base models live apart from the pages; importers still find them here.
from .choice_items import ChoiceItem, ChoiceItemQuerySet, ChurchChoiceItem  # noqa: F401
from .views import FilteredListView, FormPageMixin

LOCKED_HELP = "Only an Administrator can change this after it is added."


@dataclass
class SettingList:
    """How one church-edited list appears.

    ``columns`` are ``(header, attribute)`` pairs shown in the list.
    The Settings hub (``apps/core/settings_menu.py``) links the list to
    its sibling settings pages. ``title`` may be a
    ``callable(request) -> str`` when it uses one of the church's Labels.
    """

    model: type
    url_prefix: str
    title: object
    item_name: str
    intro: str = ""
    module: str | None = None
    fields: list = field(
        default_factory=lambda: ["name", "description", "sort_order", "is_active"]
    )
    form_class: type | None = None
    columns: list = field(
        default_factory=lambda: [
            ("Name", "name"),
            ("Description", "description"),
            ("Order", "sort_order"),
            ("Active", "is_active"),
        ]
    )
    # Yes-or-no fields whose column is a switch for people who may change
    # items; ticking it saves at once.
    switches: tuple = ("is_active",)
    # Fields chosen when an item is added, which only holders of the
    # permission may change afterwards: {field: permission}.
    locked_fields: dict = field(default_factory=dict)
    # For a list that may grow long: a search box, and 25 to a page.
    searchable: bool = False
    # 2 inside the Settings hub; 1 for a list that is a page of its own,
    # such as Tags under Members in the sidebar.
    heading_level: int = 2

    def permission(self, action):
        opts = self.model._meta
        return f"{opts.app_label}.{action}_{opts.model_name}"

    def get_form_class(self):
        return self.form_class or modelform_factory(self.model, fields=self.fields)

    def get_title(self, request):
        return self.title(request) if callable(self.title) else self.title

    def audit_fields(self):
        """The form's fields, labelled by their verbose names."""
        return {
            str(self.model._meta.get_field(name).verbose_name).capitalize(): name
            for name in self.fields
        }

    def can_switch(self, name="is_active"):
        """Whether the yes-or-no field ``name`` can be switched from the
        list: it is one of ``switches`` and the form edits it."""
        return name in self.switches and name in self.fields


class SettingListMixin(LoginRequiredMixin, PermissionRequiredMixin):
    setting_list: SettingList = None
    action = "view"

    def dispatch(self, request, *args, **kwargs):
        module = self.setting_list.module
        church = getattr(request, "church", None)
        signing_in_first = church is None and not request.user.is_authenticated
        if module and not signing_in_first and not is_enabled(module, church):
            raise Http404("This module is switched off.")
        return super().dispatch(request, *args, **kwargs)

    @property
    def scoped(self):
        """Whether the list's items belong to a church (decision 0014)."""
        return hasattr(self.setting_list.model, "church_path")

    def items(self):
        """The list's items: the Current Church's, for a church's own list."""
        items = self.setting_list.model.objects.all()
        return items.for_church(self.request.church) if self.scoped else items

    def get_permission_required(self):
        return [self.setting_list.permission(self.action)]

    def url(self, name, **kwargs):
        namespace = self.request.resolver_match.namespace
        prefix = self.setting_list.url_prefix
        return reverse(f"{namespace}:{prefix}_{name}", kwargs=kwargs)


class SettingListView(SettingListMixin, FilteredListView):
    template_name = "core/setting_list.html"

    @property
    def search_fields(self):
        return ("name", "description") if self.setting_list.searchable else ()

    def get_paginate_by(self, queryset):
        return self.paginate_by if self.setting_list.searchable else None

    def get_queryset(self):
        self.queryset = self.items()
        return super().get_queryset()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        config = self.setting_list
        can_add = self.request.user.has_perm(config.permission("add"))
        can_change = self.request.user.has_perm(config.permission("change"))
        context.update(
            config=config,
            title=config.get_title(self.request),
            create_url=self.url("create") if can_add else None,
            rows=[
                (
                    item,
                    [
                        self._cell(item, attribute, can_change)
                        for _, attribute in config.columns
                    ],
                    self.url("update", pk=item.pk) if can_change else None,
                )
                for item in context["object_list"]
            ],
        )
        return context

    def _cell(self, item, attribute, can_change):
        """``(value, switch_url, field)``: a column of one of the list's
        ``switches`` gets a switch for people who may change items."""
        switch = (
            isinstance(attribute, str)
            and can_change
            and self.setting_list.can_switch(attribute)
        )
        return (
            self._value(item, attribute),
            self.url("switch", pk=item.pk) if switch else None,
            attribute if switch else None,
        )

    @staticmethod
    def _value(item, attribute):
        if callable(attribute):
            return attribute(item)
        display = getattr(item, f"get_{attribute}_display", None)
        return display() if display else getattr(item, attribute)


class SettingSwitchView(SettingListMixin, View):
    """Switches one yes-or-no field of an item from the list (POST only).

    ``field`` names the field (``is_active`` when left out), and the post
    carries the state wanted (the field's name present means yes), so a
    page left open, or a second click, never flips an item the wrong way.
    """

    action = "change"
    template_name = "core/includes/active_switch.html"

    def post(self, request, pk):
        config = self.setting_list
        name = request.POST.get("field", "is_active")
        if not config.can_switch(name):
            raise Http404("This list has no such switch.")
        item = get_object_or_404(self.items(), pk=pk)
        label = str(config.model._meta.get_field(name).verbose_name).capitalize()
        fields = {label: name}
        before = snapshot(item, fields)
        wanted = name in request.POST
        if getattr(item, name) == wanted:
            return self._respond(request, item, name)
        setattr(item, name, wanted)
        item.save(
            update_fields=[
                field for field in (name, "updated_at") if hasattr(item, field)
            ]
        )
        record_change(
            request.user,
            item,
            AuditEvent.Action.CHANGED,
            diff(before, snapshot(item, fields)),
        )
        return self._respond(request, item, name)

    def _respond(self, request, item, name):
        if request.headers.get("HX-Request"):
            return render(
                request,
                self.template_name,
                {
                    "item": item,
                    "value": getattr(item, name),
                    "field": name,
                    "switch_url": request.path,
                },
            )
        return redirect(self.url("list"))


class _SettingFormView(SettingListMixin, FormPageMixin):
    def get_form_class(self):
        return self.setting_list.get_form_class()

    def get_form_kwargs(self):
        """A church's list item gets the Current Church, never one from the
        form: a church-aware form is given it, any other form's new item
        starts with it."""
        kwargs = super().get_form_kwargs()
        if self.scoped:
            if issubclass(self.get_form_class(), ChurchFormMixin):
                kwargs["church"] = self.request.church
            elif kwargs.get("instance") is None:
                kwargs["instance"] = self.setting_list.model(church=self.request.church)
        return kwargs

    def get_success_url(self):
        return self.url("list")

    def get_cancel_url(self):
        return self.url("list")

    def get_links(self):
        # The Settings hub's menu links the other settings pages.
        return []

    def form_valid(self, form):
        response = super().form_valid(form)
        record_change(
            self.request.user,
            self.object,
            self.audit_action,
            diff(self.before, snapshot(self.object, self.setting_list.audit_fields())),
        )
        return response


class SettingCreateView(_SettingFormView, CreateView):
    action = "add"
    audit_action = AuditEvent.Action.CREATED
    before = {}

    def get_page_title(self):
        return f"Add {self.setting_list.item_name.lower()}"


class SettingUpdateView(_SettingFormView, UpdateView):
    action = "change"
    audit_action = AuditEvent.Action.CHANGED

    def get_queryset(self):
        return self.items()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        self.before = snapshot(self.object, self.setting_list.audit_fields())
        return kwargs

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for name, permission in self.setting_list.locked_fields.items():
            if not self.request.user.has_perm(permission):
                # Django ignores what is posted for a disabled field.
                form.fields[name].disabled = True
                form.fields[name].help_text = LOCKED_HELP
        return form

    def get_page_title(self):
        return f"Edit {self.setting_list.item_name.lower()}: {self.object}"


def setting_list_urls(config: SettingList, route_prefix=""):
    """List, add, edit and switch URLs for one church-edited list, named
    ``<url_prefix>_list``, ``_create``, ``_update`` and ``_switch``, under
    ``<route_prefix><url-prefix>/``."""
    prefix = config.url_prefix
    route = route_prefix + prefix.replace("_", "-")
    return [
        path(
            f"{route}/",
            SettingListView.as_view(setting_list=config),
            name=f"{prefix}_list",
        ),
        path(
            f"{route}/new/",
            SettingCreateView.as_view(setting_list=config),
            name=f"{prefix}_create",
        ),
        path(
            f"{route}/<int:pk>/",
            SettingUpdateView.as_view(setting_list=config),
            name=f"{prefix}_update",
        ),
        path(
            f"{route}/<int:pk>/switch/",
            SettingSwitchView.as_view(setting_list=config),
            name=f"{prefix}_switch",
        ),
    ]

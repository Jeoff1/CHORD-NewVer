"""Shared pieces for the worship views."""

from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.urls import reverse
from django.utils.functional import cached_property

from apps.church.modules import ModuleRequiredMixin
from apps.church.scoping import get_in_church

from .. import lineups
from ..models import WorshipService

# Settings pages of the Worship Module: (label, permission, URL name). Labels
# may contain "{sermon}", filled in with the church's word.
SETTINGS_PAGES = [
    ("Service templates", "worship.view_servicetemplate", "worship:template_list"),
    ("Seasons", "worship.view_season", "worship:seasons_list"),
    ("Bible", "worship.change_biblesettings", "worship:bible_settings"),
    ("Theme tags", "songs.view_themetag", "songs:theme_tags_list"),
    ("Trusted artists", "songs.view_trustedartist", "songs:trusted_artists_list"),
    ("Worship check", "songs.change_worshipchecksettings", "songs:check_settings"),
    (
        "Suggestion settings",
        "worship.change_suggestionsettings",
        "worship:suggestion_settings",
    ),
]
# Their groups in the Settings hub's Worship category (Phase 9A, A7).
SETTINGS_GROUPS = {
    "worship:template_list": "Worship services",
    "worship:seasons_list": "Worship services",
    "worship:bible_settings": "Worship services",
    "songs:theme_tags_list": "Songs and suggestions",
    "songs:trusted_artists_list": "Songs and suggestions",
    "songs:check_settings": "Songs and suggestions",
    "worship:suggestion_settings": "Songs and suggestions",
}


class WorshipMixin(ModuleRequiredMixin, LoginRequiredMixin, PermissionRequiredMixin):
    module = "worship"


class ServiceMixin(WorshipMixin):
    """Gives the service named in the URL as ``self.service``: 404 for one
    the person may not see (``lineups.seen_services``)."""

    @cached_property
    def service(self):
        return get_in_church(
            lineups.seen_services(
                WorshipService.objects.select_related("template"),
                self.request.user,
                self.request.church,
            ),
            self.request.church,
            public_id=self.kwargs["public_id"],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["service"] = self.service
        return context

    def service_url(self):
        return service_url(self.service)


def service_url(service):
    return reverse("worship:service", kwargs={"public_id": service.public_id})


def can_plan(user):
    """Whether the user plans services: they see the notes behind a theme."""
    return user.has_perm("worship.change_theme") or user.has_perm(
        "worship.change_lineup"
    )

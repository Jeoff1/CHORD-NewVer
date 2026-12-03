from functools import cached_property

from apps.church.modules import is_enabled
from apps.church.navigation import has_own_requests_link, is_applicant


class OwnRequests:
    """What the pages show of a person's own requests, at every church
    (UI/UX owner, 3 Dec 2026), read only when a template asks for it. People
    who only ask for bookings have it as ``applicant``; they and the people
    who manage the church have it as ``own_requests``."""

    def __init__(self, request):
        self.request = request

    @property
    def _requests(self):
        from .models import OccasionRequest

        return OccasionRequest.objects.filter(requester=self.request.user)

    @cached_property
    def pending(self):
        return self._requests.filter(status="pending").count()

    @cached_property
    def church(self):
        """The church of their latest request, else their Current Church."""
        latest = (
            self._requests.select_related("church")
            .order_by("-created_at", "-pk")
            .first()
        )
        return latest.church if latest else getattr(self.request, "church", None)

    @cached_property
    def popup(self):
        """Request a booking, at their Current Church."""
        from .views import request_popup

        if getattr(self.request, "church", None) is None:
            return None
        return request_popup(self.request)


def pending_requests(request):
    """Template context: how many Occasion Requests wait, for people who may
    approve them, while Occasions is switched on (Phase 9A, A5); and
    the person's own requests (``OwnRequests``)."""
    user = getattr(request, "user", None)
    if not (user and user.is_authenticated):
        return {}
    if is_applicant(user, getattr(request, "church", None)):
        own = OwnRequests(request)
        return {"applicant": own, "own_requests": own}
    if not user.has_perm("occasions.approve_occasion"):
        return {}
    if not is_enabled("occasions", getattr(request, "church", None)):
        return {}
    from .rules import pending_count

    found = {"pending_occasions": pending_count(request.church)}
    if has_own_requests_link(user, request.church):
        found["own_requests"] = OwnRequests(request)
    return found

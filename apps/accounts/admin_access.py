"""Temporary Admin Access (decision 0020): an Administrator lends most of
their access to one Editor while they can't be active.

The Editor keeps their own System Role; the lent permissions
(``roles.lent_permission_names``) are added to it until an Administrator
turns the access off. It has no end date. At most one person per church has
it, and it never makes them an Administrator: they can't manage users,
roles, the church's settings or Modules, so they can't keep it for
themselves or pass it on.

Who may be lent it is a permission (``roles.ADMIN_ACCESS``, held by the
Editor and the Scheduler and Editor), never a check on a role's name.
"""

from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.audit.services import record_change

from .models import Membership
from .roles import ADMIN_ACCESS

AUDIT_LABEL = "Temporary Admin access"


class AdminAccessRefused(Exception):
    """Something the rules don't allow; the message says why."""


def may_be_lent(membership):
    """Whether this person may be lent Admin access in this church: active,
    their role allows it, and they don't already have full access."""
    user, role = membership.user, membership.role
    if role is None or role.is_administrator or user.is_superuser:
        return False
    app_label, codename = ADMIN_ACCESS.split(".")
    return (
        user.is_active
        and membership.is_active
        and role.permissions.filter(
            content_type__app_label=app_label, codename=codename
        ).exists()
    )


def holder(church):
    """The Membership that has ``church``'s Admin access now, or None."""
    membership = (
        Membership.objects.filter(church=church, admin_access_since__isnull=False)
        .select_related("user", "role")
        .first()
    )
    if membership is None or not may_be_lent(membership):
        return None
    return membership


def is_on(user, church):
    """Whether Admin access is turned on for ``user`` in ``church``."""
    return Membership.objects.filter(
        user=user, church=church, admin_access_since__isnull=False
    ).exists()


@transaction.atomic
def lend(membership, actor):
    """Turn Admin access on for ``membership``'s person."""
    from apps.church.models import ChurchProfile

    # One person at a time, even when two Administrators act at once.
    church = ChurchProfile.objects.select_for_update().get(pk=membership.church_id)
    membership = Membership.objects.select_related("user", "role").get(pk=membership.pk)
    if not may_be_lent(membership):
        raise AdminAccessRefused("Only an Editor can be given Admin access.")
    current = holder(church)
    if current is not None:
        if current.pk == membership.pk:
            return
        raise AdminAccessRefused(
            f"{current.user.get_full_name() or current.user.get_username()} has "
            "Admin access now. Turn theirs off first."
        )
    # One left on someone who can't hold it any more gives no access.
    Membership.objects.filter(church=church).update(admin_access_since=None)
    membership.admin_access_since = timezone.now()
    membership.save(update_fields=["admin_access_since"])
    _record(membership, actor, "", "On")


@transaction.atomic
def end(membership, actor):
    """Turn Admin access off for ``membership``'s person. Their own role
    stays."""
    ended = Membership.objects.filter(
        pk=membership.pk, admin_access_since__isnull=False
    ).update(admin_access_since=None)
    if ended:
        _record(membership, actor, "On", "")


def _record(membership, actor, before, after):
    record_change(
        actor,
        membership.user,
        AuditEvent.Action.CHANGED,
        {AUDIT_LABEL: [before, after]},
        church=membership.church,
    )

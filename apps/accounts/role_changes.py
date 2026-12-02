"""What a change to a user's role or active status takes away (Phase 9A, A2).

Changing roles never deletes what a person did before: their lineups,
marks, chord sheets, past assignments and Audit Trail entries all point to
the user, never to a role, and users are deactivated, never deleted.

Some Modules hold things a person may keep only while they hold a
permission, such as a place on a coming service's team. Accounts is core
and never imports the Modules built on it, so a Module registers a
**consequence finder** here in its ``AppConfig.ready()``: given the user
and the permissions they would lose, it returns the things affected. The
user form lists them, and the admin chooses to end them or keep them.
"""

from dataclasses import dataclass, field

from django.contrib.auth.models import Permission

_finders = []


@dataclass
class Consequence:
    """Things a person holds that depend on a permission they would lose.

    ``title`` heads the list, ``items`` describes each thing for the admin,
    and ``end(actor)`` ends them all when the admin chooses to.
    """

    title: str
    items: list = field(default_factory=list)
    end: callable = None


def register(finder):
    """Add ``finder(user, lost_permissions, church)``, which returns a
    Consequence or None. Called once per Module, from its
    AppConfig.ready()."""
    if finder not in _finders:
        _finders.append(finder)


def permissions_after(user, *, role, is_active, member=True):
    """The "app_label.codename" permissions ``user`` would hold in a church
    with ``role`` (their System Role there, or None) and ``is_active``,
    without changing anything. A church member holds ``MEMBER_PERMISSIONS``
    and their role's (decision 0016); ``member=False`` is someone removed
    from the church, who holds none."""
    from .roles import MEMBER_PERMISSIONS

    if not is_active or not member:
        return set()
    if user.is_superuser:
        return {
            f"{p.content_type.app_label}.{p.codename}"
            for p in Permission.objects.select_related("content_type")
        }
    held = set(MEMBER_PERMISSIONS)
    if role is not None:
        held |= {
            f"{p.content_type.app_label}.{p.codename}"
            for p in Permission.objects.filter(group=role.pk).select_related(
                "content_type"
            )
        }
    return held


def lost_permissions(user, *, church, role, is_active, member=True):
    """Permissions ``user`` holds in ``church`` now but wouldn't hold after.
    "Now" is read from the database, because a ModelForm copies its data
    onto the instance while validating."""
    stored = type(user).objects.get(pk=user.pk)
    now = permissions_after(
        stored, role=stored.role_in(church), is_active=stored.is_active
    )
    return now - permissions_after(
        stored, role=role, is_active=is_active, member=member
    )


def consequences(user, *, church, role, is_active, member=True):
    """What the change would take away in ``church``, from every registered
    Module."""
    lost = lost_permissions(
        user, church=church, role=role, is_active=is_active, member=member
    )
    if not lost:
        return []
    person = type(user).objects.get(pk=user.pk)
    found = (finder(person, lost, church) for finder in _finders)
    return [consequence for consequence in found if consequence and consequence.items]

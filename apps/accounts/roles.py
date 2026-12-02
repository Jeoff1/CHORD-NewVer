"""System Roles: CHORD's fixed levels of access, and who holds a permission.

Since 2 Dec 2026 (decision 0016) a church no longer edits its roles. How
much a person can do is one of five fixed **System Roles**, or none; who
they are in the church (Pastor, Vocals, Guitar) is their **Tags**, which
the church edits and which give no access.

- **Church member:** everyone with an active Membership in a church. It
  isn't a role and nobody assigns it: its permissions
  (``MEMBER_PERMISSIONS``) come with the Membership itself.
- **System Roles** are jobs (decision 0019). A person holds one or none, and
  each holds exactly what ``LEVEL_PERMISSIONS`` gives it: the Scheduler and
  the Editor don't include each other, and "Scheduler and Editor" holds
  both. The Administrator holds every managed permission.

Each church has its own row for each level (decision 0014), whose
permissions ``sync_levels`` sets to exactly what this file says after
every migration, so a level can't drift from the code. Code still checks
only permissions, never a level's key or title (decision 0001).
"""

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db.models import Q

ADMINISTRATOR = "administrator"
SCHEDULER_EDITOR = "scheduler_editor"
SCHEDULER = "scheduler"
EDITOR = "editor"
VIEWER = "viewer"

# key, title, description, in the order the Roles page shows them.
LEVELS = [
    (
        ADMINISTRATOR,
        "Administrator",
        "Everything, including users and roles, bookings, the church page, "
        "settings, Modules and the church itself.",
    ),
    (
        SCHEDULER_EDITOR,
        "Scheduler and Editor",
        "Everything a Scheduler and an Editor can do.",
    ),
    (
        SCHEDULER,
        "Scheduler",
        "Creates and edits worship services and their themes, assigns the team, "
        "builds and confirms lineups, keeps songs and chord sheets, posts "
        "announcements, records attendance and keeps the Ministries.",
    ),
    (
        EDITOR,
        "Editor",
        "Builds, edits and confirms lineups, assigns the team, adds and corrects "
        "songs, keeps the song settings, and adds chord sheets.",
    ),
    (
        VIEWER,
        "Viewer",
        "Serves on the Praise Team, such as an instrumentalist: sees the calendar, "
        "opens only the services they are assigned to, with their confirmed "
        "lineups and chord sheets, and marks their own availability.",
    ),
]
LEVEL_KEYS = [key for key, _, _ in LEVELS]
LEVEL_TITLES = {key: title for key, title, _ in LEVELS}

# What every church member may do, with or without a role: see the calendar
# with each service's theme title, and request an occasion. Announcements
# to everyone and their own account need no permission.
MEMBER_PERMISSIONS = (
    "worship.view_worshipservice",
    "occasions.request_occasion",
)

# Temporary Admin Access (decision 0020): who may be lent it, and what the
# Administrator never lends. Without these a borrower can't make themselves
# an Administrator, pass the access on, or change how the church is set up.
ADMIN_ACCESS = "accounts.hold_admin_access"
NEVER_LENT = frozenset(
    {
        "accounts.view_user",
        "accounts.add_user",
        "accounts.change_user",
        "accounts.view_role",
        "church.change_churchprofile",
    }
)

# On the team: the lineups and chord sheets of the services they are assigned
# to (``lineups.visible_to``), only once confirmed; assignments, swaps,
# blackout dates and their own Praise Team ministries.
TEAM = [
    "worship.view_lineup",
    "songs.view_chordsheet",
    "teams.view_assignment",
]

# What the Scheduler and the Editor share: planning a worship service.
PLANNING = [
    *TEAM,
    # Building lineups, and the final say on them (decision 0008)
    "worship.view_all_lineups",
    "worship.add_lineup",
    "worship.change_lineup",
    "worship.finalize_lineup",
    "worship.suggest_songs",
    "worship.view_searchrun",
    # The schedule reports (the owner, 3 Dec 2026)
    "worship.view_schedule_report",
    # Songs to choose from, add and correct, and chord sheets, approved at once
    "songs.view_song",
    "songs.view_lyrics",
    "songs.add_song",
    "songs.change_song",
    "songs.add_chordsheet",
    "songs.approve_chordsheet",
    # The roster: assigning people and setting their Praise Team ministries
    "teams.add_assignment",
    "teams.delete_assignment",
    "accounts.set_team_tags",
]

SCHEDULER_ONLY = [
    # Worship services, templates, themes and the Bible books they use (the
    # Bibles themselves are the Administrator's, worship.manage_bibles)
    "worship.add_worshipservice",
    "worship.change_worshipservice",
    "worship.change_theme",
    "worship.view_servicetemplate",
    "worship.add_servicetemplate",
    "worship.change_servicetemplate",
    "worship.view_sermonseries",
    "worship.add_sermonseries",
    "worship.change_sermonseries",
    "worship.view_biblesettings",
    "worship.change_biblesettings",
    "worship.record_attendance",
    "announcements.add_announcement",
    # The church's list of Tags (giving label tags stays the
    # Administrator's, on the user's page)
    "accounts.view_tag",
    "accounts.add_tag",
    "accounts.change_tag",
]

EDITOR_ONLY = [
    # May stand in for the Administrator when asked (decision 0020)
    ADMIN_ACCESS,
    # The settings that choose songs, and the report on them
    "songs.view_themetag",
    "songs.add_themetag",
    "songs.change_themetag",
    "songs.view_trustedartist",
    "songs.add_trustedartist",
    "songs.change_trustedartist",
    "songs.view_worshipchecksettings",
    "songs.change_worshipchecksettings",
    "worship.view_season",
    "worship.add_season",
    "worship.change_season",
    "worship.view_suggestionsettings",
    "worship.change_suggestionsettings",
    "worship.view_song_usage",
]

# "app_label.codename" permissions each level holds. The Administrator isn't
# listed: it holds every managed permission, and alone has the bookings, the
# church page, users and the church's settings.
LEVEL_PERMISSIONS = {
    SCHEDULER_EDITOR: [*PLANNING, *SCHEDULER_ONLY, *EDITOR_ONLY],
    SCHEDULER: [*PLANNING, *SCHEDULER_ONLY],
    EDITOR: [*PLANNING, *EDITOR_ONLY],
    VIEWER: TEAM,
}

# Apps whose permissions appear in the permission matrix, besides the Modules.
CORE_PERMISSION_APPS = ("church", "accounts", "audit")


def level_permission_names(key):
    """The "app_label.codename" permissions the level ``key`` holds besides
    those of a church member. The Administrator's are every managed
    permission (``sync_levels``)."""
    return list(LEVEL_PERMISSIONS[key])


def managed_permission_apps():
    from apps.church.modules import MODULES

    module_apps = [label for m in MODULES for label in m.app_labels]
    return [
        label
        for label in (*CORE_PERMISSION_APPS, *module_apps)
        if django_apps.is_installed(f"apps.{label}")
    ]


def _declared_permissions():
    """``(app_label, model_name, codenames)`` for each managed model."""
    for label in managed_permission_apps():
        for model in django_apps.get_app_config(label).get_models():
            opts = model._meta
            codenames = [
                f"{action}_{opts.model_name}" for action in opts.default_permissions
            ]
            codenames += [codename for codename, _ in opts.permissions]
            yield opts.app_label, opts.model_name, codenames


def lent_permission_names():
    """The "app_label.codename" permissions Temporary Admin Access adds: the
    Administrator's, except those ``NEVER_LENT`` (decision 0020)."""
    return {
        f"{app_label}.{codename}"
        for app_label, _, codenames in _declared_permissions()
        for codename in codenames
    } - NEVER_LENT


def managed_permissions():
    """Permissions CHORD's models declare, in matrix order.

    Only declared permissions count, so a stale row left in the database
    (e.g. a permission a model no longer declares) never shows.
    """
    wanted = Q(pk__in=[])
    for app_label, model_name, codenames in _declared_permissions():
        wanted |= Q(
            content_type__app_label=app_label,
            content_type__model=model_name,
            codename__in=codenames,
        )
    return (
        Permission.objects.filter(wanted)
        .select_related("content_type")
        .order_by("content_type__app_label", "content_type__model", "codename")
    )


def _permissions_named(names):
    wanted = Q(pk__in=[])
    for name in names:
        app_label, codename = name.split(".")
        wanted |= Q(content_type__app_label=app_label, codename=codename)
    return Permission.objects.filter(wanted)


def seed_roles(church):
    """Give a new church its row for each System Role, with its permissions."""
    sync_levels(church)


def sync_levels(church=None):
    """In each church (or only ``church``), make sure every System Role has
    its row, with the title, description and permissions this file gives
    it, and nothing else."""
    from apps.church.models import ChurchProfile

    from .models import Role

    churches = [church] if church is not None else ChurchProfile.objects.all()
    managed = list(managed_permissions())
    for each in churches:
        for rank, (key, title, description) in enumerate(LEVELS):
            role, _ = Role.objects.get_or_create(
                church=each,
                key=key,
                defaults={"title": title, "description": description, "rank": rank},
            )
            if (role.title, role.description, role.rank) != (title, description, rank):
                role.title, role.description, role.rank = title, description, rank
                role.save()
            if key == ADMINISTRATOR:
                role.permissions.set(managed)
            else:
                role.permissions.set(_permissions_named(level_permission_names(key)))


def _holders(church, roles_condition, **membership_fields):
    """A condition on User: an active Membership in ``church`` whose role
    matches ``roles_condition`` (a Q on Role)."""
    from .models import Membership, Role

    return Q(
        memberships__in=Membership.objects.filter(
            church=church,
            is_active=True,
            role__in=Role.objects.filter(roles_condition),
            **membership_fields,
        )
    )


def _has_permission(perm):
    """A condition on Role: it holds ``perm``."""
    app_label, codename = perm.split(".")
    return Q(
        pk__in=Permission.objects.filter(
            content_type__app_label=app_label, codename=codename
        ).values("group")
    )


def _members(church):
    from .models import Membership

    return Q(memberships__in=Membership.objects.filter(church=church, is_active=True))


def users_with_perm(church, perm, *, include_superusers=False):
    """Active users holding ``perm`` ("app_label.codename") in ``church``,
    for code without a request (notifications, approvers, the worker)."""
    if perm in MEMBER_PERMISSIONS:
        condition = _members(church)
    else:
        condition = _holders(church, _has_permission(perm))
        if perm in lent_permission_names():
            condition |= _holders(
                church,
                _has_permission(ADMIN_ACCESS),
                admin_access_since__isnull=False,
            )
    if include_superusers:
        condition |= Q(is_superuser=True)
    return get_user_model().objects.filter(condition, is_active=True).distinct()


def administrators(church):
    """Active users with full access in ``church``: superusers and holders of
    its Administrator role."""
    condition = Q(is_superuser=True) | _holders(church, Q(key=ADMINISTRATOR))
    return get_user_model().objects.filter(condition, is_active=True).distinct()


def is_administrator(user, church):
    return administrators(church).filter(pk=user.pk).exists()

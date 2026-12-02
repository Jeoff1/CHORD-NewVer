"""System Roles: CHORD's fixed levels of access, and who holds a permission.

Since 2 Dec 2026 (decision 0016) a church no longer edits its roles. How
much a person can do is one of five fixed **System Roles**, or none; who
they are in the church (Pastor, Vocals, Guitar) is their **Tags**, which
the church edits and which give no access.

- **Church member:** everyone with an active Membership in a church. It
  isn't a role and nobody assigns it: its permissions
  (``MEMBER_PERMISSIONS``) come with the Membership itself.
- **System Roles** form a ladder. A person holds one or none, and each
  level holds every permission of the levels below it, plus its own
  (``LEVEL_PERMISSIONS``). The Administrator holds every managed
  permission.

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
EDITOR = "editor"
SCHEDULER = "scheduler"
SCHEDULE_VIEWER = "schedule_viewer"
VIEWER = "viewer"

# key, title, description: the ladder, highest first. The Roles page shows
# it in this order.
LEVELS = [
    (
        ADMINISTRATOR,
        "Administrator",
        "Everything, including users, settings, Modules and the church itself.",
    ),
    (
        EDITOR,
        "Editor",
        "Creates worship services and their themes, builds and confirms "
        "lineups with the final say, keeps songs and chord sheets, handles "
        "occasions, and keeps the church's Ministries.",
    ),
    (
        SCHEDULER,
        "Scheduler",
        "Assigns the team, handles availability and swaps, posts "
        "announcements, records attendance, and adds chord sheets.",
    ),
    (
        SCHEDULE_VIEWER,
        "Schedule Viewer",
        "Sees the schedule and records each service's attendance.",
    ),
    (
        VIEWER,
        "Viewer",
        "Sees the confirmed lineups, song pages and chord sheets of the "
        "services they are assigned to, and marks their own availability.",
    ),
]
LEVEL_KEYS = [key for key, _, _ in LEVELS]
LEVEL_TITLES = {key: title for key, title, _ in LEVELS}

# What every church member may do, with or without a role: see the schedule
# with each service's theme title, and request an occasion. Announcements
# to everyone and their own account need no permission.
MEMBER_PERMISSIONS = (
    "worship.view_worshipservice",
    "occasions.request_occasion",
)

# "app_label.codename" permissions each level adds to the levels below it.
# The Administrator isn't listed: it holds every managed permission.
LEVEL_PERMISSIONS = {
    VIEWER: [
        # Lineups and chord sheets of the services they are assigned to
        # (``lineups.visible_to``), only once confirmed
        "worship.view_lineup",
        "songs.view_chordsheet",
        # On the team: assignments, swaps, blackout dates and their own
        # Praise Team ministries
        "teams.view_assignment",
    ],
    SCHEDULE_VIEWER: [
        "worship.record_attendance",
    ],
    SCHEDULER: [
        # Every confirmed lineup, and the songs, to add their chord sheets;
        # a Scheduler's sheet is approved at once
        "worship.view_all_lineups",
        "songs.view_song",
        "songs.view_lyrics",
        "songs.add_chordsheet",
        "songs.approve_chordsheet",
        # The roster: assigning people and setting their Praise Team ministries
        "teams.add_assignment",
        "teams.delete_assignment",
        "accounts.set_team_tags",
        "announcements.add_announcement",
    ],
    EDITOR: [
        # Worship services, templates and themes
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
        # The song pool and its settings
        "songs.add_song",
        "songs.change_song",
        "songs.view_themetag",
        "songs.add_themetag",
        "songs.change_themetag",
        "songs.view_trustedartist",
        "songs.add_trustedartist",
        "songs.change_trustedartist",
        "songs.view_worshipchecksettings",
        "songs.change_worshipchecksettings",
        # Suggestions and their settings
        "worship.suggest_songs",
        "worship.view_searchrun",
        "worship.view_season",
        "worship.add_season",
        "worship.change_season",
        "worship.view_suggestionsettings",
        "worship.change_suggestionsettings",
        # Lineups, and the final say on them (decision 0008)
        "worship.add_lineup",
        "worship.change_lineup",
        "worship.finalize_lineup",
        "worship.view_song_usage",
        # Occasions: booking them, their types, and approving requests
        "occasions.view_occasion",
        "occasions.add_occasion",
        "occasions.change_occasion",
        "occasions.view_occasiontype",
        "occasions.add_occasiontype",
        "occasions.change_occasiontype",
        "occasions.approve_occasion",
        # The church's list of Tags (giving label tags stays the
        # Administrator's, on the user's page)
        "accounts.view_tag",
        "accounts.add_tag",
        "accounts.change_tag",
    ],
}

# Apps whose permissions appear in the permission matrix, besides the Modules.
CORE_PERMISSION_APPS = ("church", "accounts", "audit")


def level_rank(key):
    """0 for the Administrator, rising down the ladder; levels first."""
    return LEVEL_KEYS.index(key) if key in LEVEL_KEYS else len(LEVEL_KEYS)


def level_permission_names(key):
    """The "app_label.codename" permissions the level ``key`` holds besides
    those of a church member: its own and every lower level's. The
    Administrator's are every managed permission (``sync_levels``)."""
    names = []
    for level in reversed(LEVEL_KEYS[level_rank(key) :]):
        names.extend(LEVEL_PERMISSIONS.get(level, []))
    return names


def managed_permission_apps():
    from apps.church.modules import MODULES

    module_apps = [label for m in MODULES for label in m.app_labels]
    return [
        label
        for label in (*CORE_PERMISSION_APPS, *module_apps)
        if django_apps.is_installed(f"apps.{label}")
    ]


def managed_permissions():
    """Permissions CHORD's models declare, in matrix order.

    Only declared permissions count, so a stale row left in the database
    (e.g. a permission a model no longer declares) never shows.
    """
    wanted = Q(pk__in=[])
    for label in managed_permission_apps():
        for model in django_apps.get_app_config(label).get_models():
            opts = model._meta
            codenames = [
                f"{action}_{opts.model_name}" for action in opts.default_permissions
            ]
            codenames += [codename for codename, _ in opts.permissions]
            wanted |= Q(
                content_type__app_label=opts.app_label,
                content_type__model=opts.model_name,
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


def _holders(church, roles_condition):
    """A condition on User: an active Membership in ``church`` whose role
    matches ``roles_condition`` (a Q on Role)."""
    from .models import Membership, Role

    return Q(
        memberships__in=Membership.objects.filter(
            church=church,
            is_active=True,
            role__in=Role.objects.filter(roles_condition),
        )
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
        app_label, codename = perm.split(".")
        condition = _holders(
            church,
            Q(permissions__content_type__app_label=app_label)
            & Q(permissions__codename=codename),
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

"""System Roles and Tags (decision 0016, 2 Dec 2026), step 2 of 3.

Each person keeps one fixed System Role or none, and who they are in the
church becomes Tags. Every Membership, active or not, moves like this:

| Held before          | Becomes                         |
| -------------------- | ------------------------------- |
| Administrator        | Administrator                   |
| Pastoral Staff       | Editor + Pastor tag             |
| Worship Leader       | Scheduler + Worship Leader tag  |
| Office Staff         | Schedule Viewer                 |
| Team Member          | Viewer                          |
| Church Member        | No role (a church member)       |
| A role the church made | Viewer, to be checked         |

Someone who held several roles gets the highest level among them, and the
tags of each. Every move is written to the church's Audit Trail on the
person ("Roles" before, "System Role" and "Tags" after), and a move from a
role the church made says so, so an Administrator can find and fix it; the
migration also prints those. Then the old roles are deleted. Team Parts
become Praise Team tags in ``teams`` migration 0008. The permissions of the
new levels are set after migrating, by ``roles.sync_levels``.
"""

from django.db import migrations

LEVELS = [
    ("administrator", "Administrator"),
    ("editor", "Editor"),
    ("scheduler", "Scheduler"),
    ("schedule_viewer", "Schedule Viewer"),
    ("viewer", "Viewer"),
]
RANK = {key: rank for rank, (key, _) in enumerate(LEVELS)}
TITLE = dict(LEVELS)
# The old default roles' keys, and the level each becomes (None: no role).
MOVES = {
    "administrator": "administrator",
    "pastoral_staff": "editor",
    "worship_leader": "scheduler",
    "office_staff": "schedule_viewer",
    "team_member": "viewer",
    "church_member": None,
}
CUSTOM = "viewer"  # a role the church made
TAGS = {"pastoral_staff": "Pastor", "worship_leader": "Worship Leader"}
LABEL_TAG_ORDER = {"Pastor": 100, "Worship Leader": 110}
CHECK_NOTE = "Moved from a role this church made: check it"


def level_for(keys):
    """The level a person who held the roles ``keys`` (None for a role the
    church made) moves to: the highest among them, or None."""
    levels = [MOVES[key] if key in MOVES else CUSTOM for key in keys]
    levels = [level for level in levels if level is not None]
    return min(levels, key=RANK.__getitem__) if levels else None


def tags_for(keys):
    return [TAGS[key] for key in keys if key in TAGS]


def forwards(apps, schema_editor):
    ChurchProfile = apps.get_model("church", "ChurchProfile")
    Role = apps.get_model("accounts", "Role")
    Group = apps.get_model("auth", "Group")
    Membership = apps.get_model("accounts", "Membership")
    Tag = apps.get_model("accounts", "Tag")
    AuditEvent = apps.get_model("audit", "AuditEvent")
    ContentType = apps.get_model("contenttypes", "ContentType")
    user_type, _ = ContentType.objects.get_or_create(app_label="accounts", model="user")

    to_check = []
    for church in ChurchProfile.objects.order_by("pk"):
        tags = {}
        for name, order in LABEL_TAG_ORDER.items():
            tags[name], _ = Tag.objects.get_or_create(
                church=church,
                name=name,
                defaults={"sort_order": order, "is_team_slot": False},
            )
        # Work out every move before the old roles go.
        moves = []
        for membership in Membership.objects.filter(church=church).select_related(
            "user"
        ):
            held = list(membership.roles.order_by("title"))
            keys = [role.key for role in held]
            moves.append(
                (
                    membership,
                    [role.title for role in held],
                    level_for(keys),
                    tags_for(keys),
                    any(key not in MOVES for key in keys),
                )
            )
        # Delete the old roles (the parent groups take their rows with
        # them); the Administrator stays, with its fixed name.
        old = Role.objects.filter(church=church).exclude(key="administrator")
        Group.objects.filter(pk__in=list(old.values_list("pk", flat=True))).delete()
        for key, title in LEVELS:
            role = Role.objects.filter(church=church, key=key).first() or Role(
                church=church, key=key
            )
            role.title, role.rank = title, RANK[key]
            role.name = f"{church.pk}:{title}"
            role.save()
        levels = {role.key: role for role in Role.objects.filter(church=church)}
        for membership, before, level, tag_names, custom in moves:
            membership.role = levels[level] if level else None
            membership.save(update_fields=["role"])
            membership.tags.add(*[tags[name] for name in tag_names])
            if not before:
                continue
            changes = {
                "Roles": [before, []],
                "System Role": ["", TITLE[level] if level else ""],
            }
            if tag_names:
                changes["Tags"] = [[], tag_names]
            if custom:
                changes["Check"] = ["", CHECK_NOTE]
                to_check.append((church.name, membership.user.username, before))
            AuditEvent.objects.create(
                church=church,
                actor=None,
                action="changed",
                content_type=user_type,
                object_id=str(membership.user.pk),
                object_repr=membership.user.username[:200],
                changes=changes,
            )
    if to_check:
        print("\n  Moved to Viewer from roles a church made; check these people:")
        for church_name, username, before in to_check:
            print(f"    {church_name}: {username} (held {', '.join(before)})")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0014_system_roles_schema"),
        ("audit", "0003_church_platform"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]

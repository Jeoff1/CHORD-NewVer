"""Phase 9B (decision 0014): moving to many churches loses nothing.

Migrates back to before Phase 9B, builds data the old way, migrates
forward, and checks that the first church holds every record, and that
System Roles and Tags (decision 0016) moved every user's roles and team
parts.
"""

import datetime

from django.contrib.contenttypes.models import ContentType
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase
from django.utils import timezone

BEFORE_9B = [
    ("accounts", "0007_user_theme"),
    ("announcements", "0001_initial"),
    ("audit", "0002_signinevent"),
    ("church", "0002_rescope_modules_and_labels"),
    ("notifications", "0001_initial"),
    ("occasions", "0002_seed_occasion_types"),
    ("songs", "0007_churchspotifyaccount"),
    ("worship", "0012_template_length"),
]

# The default roles an installation had before Phase 9B. Migrating back
# can't bring them back (System Roles, accounts 0015, is one-way), so the
# test puts them back as such an installation had them.
OLD_DEFAULT_ROLES = [
    ("administrator", "Administrator"),
    ("office_staff", "Office Staff"),
    ("pastoral_staff", "Pastoral Staff"),
    ("worship_leader", "Worship Leader"),
    ("team_member", "Team Member"),
    ("church_member", "Church Member"),
]

OLD_TEAM_PARTS = [
    "Vocals",
    "Acoustic guitar",
    "Electric guitar",
    "Bass",
    "Keys",
    "Drums",
]

# Named like the label tags accounts 0015 makes, which must stay labels.
NAME_CLASH_PARTS = ["Worship Leader", "pastor", "Worship Leader (team part)"]

# Records that belong to one church, by model; their counts must not change.
# (Roles are counted apart: System Roles replaced them.)
SCOPED = [
    ("announcements", "Announcement"),
    ("audit", "AuditEvent"),
    ("notifications", "Notification"),
    ("occasions", "OccasionType"),
    ("occasions", "Occasion"),
    ("occasions", "OccasionRequest"),
    ("songs", "Song"),
    ("songs", "ThemeTag"),
    ("songs", "TrustedArtist"),
    ("songs", "WorshipCheckSettings"),
    ("songs", "ChurchSpotifyAccount"),
    ("worship", "ServiceTemplate"),
    ("worship", "SermonSeries"),
    ("worship", "Season"),
    ("worship", "WorshipService"),
    ("worship", "SuggestionSettings"),
]


class ChurchPlatformMigrationTests(TransactionTestCase):
    # The seeded rows (roles, tags, the default template) are put back
    # after this test, for the tests that run after it.
    serialized_rollback = True

    def migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def build_old_data(self, apps):
        get = apps.get_model
        church = get("church", "ChurchProfile").objects.get_or_create(pk=1)[0]
        Role = get("accounts", "Role")
        keys = [key for key, _ in OLD_DEFAULT_ROLES]
        get("auth", "Group").objects.filter(
            pk__in=Role.objects.exclude(key__in=keys).values("pk")
        ).delete()
        for key, name in OLD_DEFAULT_ROLES:
            Role.objects.update_or_create(key=key, defaults={"name": name})
        roles = {r.key: r for r in Role.objects.all()}
        User = get("accounts", "User")
        leader = User.objects.create(username="leader")
        leader.groups.add(roles["worship_leader"], roles["team_member"])
        gone = User.objects.create(username="gone", is_active=False)
        gone.groups.add(roles["administrator"])
        User.objects.create(username="no-roles")
        pastor = User.objects.create(username="pastor")
        pastor.groups.add(roles["pastoral_staff"], roles["church_member"])
        office = User.objects.create(username="office")
        office.groups.add(roles["office_staff"])
        usher = User.objects.create(username="usher")
        usher.groups.add(Role.objects.create(name="Ushers"))

        soon = timezone.now() + datetime.timedelta(days=7)
        template = get("worship", "ServiceTemplate").objects.first()
        get("worship", "SermonSeries").objects.create(name="Psalms")
        get("worship", "Season").objects.create(
            name="Harvest",
            starts_on=datetime.date(2026, 9, 1),
            ends_on=datetime.date(2026, 9, 30),
        )
        service = get("worship", "WorshipService").objects.create(
            name="Sunday", template=template, starts_at=soon
        )
        # The default Team Parts, as before (migrating back leaves the table
        # empty: accounts 0015 and teams 0009 moved them into Tags).
        TeamPart = get("teams", "TeamPart")
        for order, name in enumerate(OLD_TEAM_PARTS, start=1):
            TeamPart.objects.get_or_create(name=name, defaults={"sort_order": order})
        bass = TeamPart.objects.get(name="Bass")
        get("teams", "TeamProfile").objects.create(user=leader).parts.add(bass)
        get("teams", "Assignment").objects.create(
            service=service, part=bass, person=leader
        )
        # Parts named like the new labels (in any case), and one that already
        # has the name such a part would be given.
        for name in NAME_CLASH_PARTS:
            TeamPart.objects.create(name=name, sort_order=90)
        leading = TeamPart.objects.get(name="Worship Leader")
        get("teams", "TeamProfile").objects.create(user=usher).parts.add(leading)
        singing = get("teams", "Assignment").objects.create(
            service=service, part=leading, person=usher, reply="accepted"
        )
        get("teams", "SwapRequest").objects.create(
            assignment=singing, service=service, part=leading, requested_by=usher
        )
        get("worship", "SuggestionSettings").objects.create(pk=1)
        get("songs", "WorshipCheckSettings").objects.create(pk=1)
        get("songs", "Song").objects.create(
            title="Hymn", artist="Choir", spotify_id="t1"
        )
        get("songs", "TrustedArtist").objects.create(name="Choir")
        occasion_type = get("occasions", "OccasionType").objects.first()
        get("occasions", "Occasion").objects.create(
            occasion_type=occasion_type,
            starts_at=soon + datetime.timedelta(days=1),
            occasion_for="A and B",
            length_minutes=90,
        )
        get("occasions", "OccasionRequest").objects.create(
            requester=leader,
            occasion_type=occasion_type,
            starts_at=soon + datetime.timedelta(days=2),
            occasion_for="C",
        )
        get("announcements", "Announcement").objects.create(
            title="Hello", body="Welcome.", author=leader, service=None
        )
        get("notifications", "Notification").objects.create(
            recipient=leader, text="You're on the team."
        )
        get("audit", "AuditEvent").objects.create(
            actor=leader,
            action="created",
            content_type_id=ContentType.objects.get_for_model(
                get("worship", "WorshipService")
            ).pk,
            object_id=str(service.pk),
            object_repr=str(service),
        )
        old_roles = {
            user.username: {g.name for g in user.groups.all()}
            for user in User.objects.all()
        }
        counts = {
            f"{app}.{model}": get(app, model).objects.count() for app, model in SCOPED
        }
        return church.pk, old_roles, counts

    def test_the_first_church_keeps_everything(self):
        old_apps = self.migrate(BEFORE_9B)
        church_pk, old_roles, counts = self.build_old_data(old_apps)

        latest = MigrationExecutor(connection).loader.graph.leaf_nodes()
        apps = self.migrate(latest)
        get = apps.get_model

        # System Roles adds one Audit Trail entry for each person whose roles
        # it moved: leader, gone, pastor, office and usher (accounts 0015), and
        # another for office, whose Schedule Viewer became Viewer (0018).
        added = {"audit.AuditEvent": 6}
        for app, model in SCOPED:
            rows = get(app, model).objects.all()
            name = f"{app}.{model}"
            self.assertEqual(rows.count(), counts[name] + added.get(name, 0), model)
            self.assertFalse(rows.exclude(church_id=church_pk).exists(), model)

        church = get("church", "ChurchProfile").objects.get(pk=church_pk)
        self.assertTrue(church.members_teams_unlocked)
        self.assertTrue(church.slug)
        # Nothing about it is public until its Administrator chooses.
        self.assertFalse(church.show_in_directory)
        self.assertFalse(church.show_upcoming_services)
        self.assertFalse(
            get("occasions", "OccasionType")
            .objects.filter(offered_publicly=True)
            .exists()
        )

        # Every user, active or not, has a Membership there, with the
        # System Role and Tags their old roles became (decision 0016): the
        # highest level among them, a tag for each pastoral and worship
        # leader role, and Viewer for a role the church made.
        expected = {
            "leader": ("scheduler", {"Worship Leader", "Bass"}),
            "gone": ("administrator", set()),
            "no-roles": (None, set()),
            "pastor": ("editor", {"Pastor"}),
            "office": ("viewer", set()),
            "usher": ("viewer", {"Worship Leader (team part 2)"}),
        }
        self.assertEqual(set(old_roles), set(expected))
        for user in get("accounts", "User").objects.all():
            membership = get("accounts", "Membership").objects.get(user=user)
            self.assertEqual(membership.church_id, church_pk)
            key, tags = expected[user.username]
            self.assertEqual(
                membership.role.key if membership.role else None, key, user.username
            )
            self.assertEqual(
                {tag.name for tag in membership.tags.all()}, tags, user.username
            )
        roles = get("accounts", "Role").objects.filter(church_id=church_pk)
        self.assertEqual(
            sorted(roles.values_list("key", flat=True)),
            ["administrator", "editor", "scheduler", "viewer"],
        )
        office = get("accounts", "User").objects.get(username="office")
        self.assertTrue(
            get("audit", "AuditEvent")
            .objects.filter(
                object_id=str(office.pk),
                changes={"System Role": ["Schedule Viewer", "Viewer"]},
            )
            .exists()
        )
        # The move is in the Audit Trail, and a church-made role is marked.
        usher = get("accounts", "User").objects.get(username="usher")
        event = get("audit", "AuditEvent").objects.get(
            object_id=str(usher.pk), changes__has_key="System Role"
        )
        self.assertEqual(event.changes["Roles"], [["Ushers"], []])
        self.assertIn("Check", event.changes)

        # Team Parts became Praise Team tags; the assignment kept its part.
        tags = get("accounts", "Tag").objects.filter(church_id=church_pk)
        self.assertEqual(
            set(tags.filter(is_team_slot=True).values_list("name", flat=True)),
            {
                *OLD_TEAM_PARTS,
                "Worship Leader (team part 2)",
                "pastor (team part)",
                "Worship Leader (team part)",
            },
        )
        assignments = get("teams", "Assignment").objects
        part = assignments.get(person__username="leader").part
        self.assertEqual((part.name, part.is_team_slot), ("Bass", True))

        # A part named like a label is a tag of its own: the label stays a
        # label, so people on the team can't give it to themselves, and the
        # part's assignment and swap request keep the part.
        self.assertEqual(
            set(tags.filter(is_team_slot=False).values_list("name", flat=True)),
            {"Pastor", "Worship Leader"},
        )
        part = assignments.get(person__username="usher").part
        self.assertEqual(
            (part.name, part.is_team_slot), ("Worship Leader (team part 2)", True)
        )
        self.assertEqual(get("teams", "SwapRequest").objects.get().part, part)

        # New rows get fresh ids: the old pk=1 rows didn't block the sequences.
        other = get("church", "ChurchProfile").objects.create(name="New", slug="new")
        get("worship", "SuggestionSettings").objects.create(church=other)
        get("songs", "WorshipCheckSettings").objects.create(church=other)

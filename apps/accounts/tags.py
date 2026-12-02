"""Tags: the labels a church gives its people (decision 0016).

A new church starts with neutral Tags that it renames, switches off or adds
to: the voices and instruments that were the Team Parts (Praise Team ministries)
and two labels. The Administrator gives labels on the user's page; people
on the team choose their own Praise Team ministries, and a Scheduler or Editor can set them
too (``apps/teams/rostering.py``).
"""

TEAM_TAGS = [
    "Vocals",
    "Acoustic guitar",
    "Electric guitar",
    "Bass",
    "Keys",
    "Drums",
]
LABEL_TAGS = ["Pastor", "Worship Leader"]


def seed(church):
    from .models import Tag

    order = 0
    for names, is_team_slot in ((TEAM_TAGS, True), (LABEL_TAGS, False)):
        for name in names:
            order += 10
            Tag.objects.get_or_create(
                church=church,
                name=name,
                defaults={"sort_order": order, "is_team_slot": is_team_slot},
            )


def grouped(tags, church):
    """``tags`` as ``(heading, tags)`` pairs for a dropdown: the Praise Team's,
    then the others; one pair with no heading when all are of one kind."""
    tags = list(tags)
    team = [tag for tag in tags if tag.is_team_slot]
    others = [tag for tag in tags if not tag.is_team_slot]
    if not (team and others):
        return [("", tags)] if tags else []
    return [(church.label_set.get("team"), team), ("Other", others)]


def label_tags(user, church):
    """The names of ``user``'s Tags in ``church`` that aren't Praise Team
    ministries, such as "Pastor", in the list's order."""
    return [tag.name for tag in user.tags_in(church).filter(is_team_slot=False)]

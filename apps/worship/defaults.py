"""What a new church's worship schedule starts with (Phase 9B, decision
0014): the same neutral service template the first church got from
migration 0002, and suggestion settings with their defaults."""

from dataclasses import dataclass

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot

TEMPLATE_NAME = "Worship Service"
TEMPLATE_DESCRIPTION = "The church's regular gathering for worship."
SLOTS = [
    # name, feel
    ("Opening", "upbeat"),
    ("Praise", "mid"),
    ("Worship", "slow"),
    ("Response", "slow"),
]


def seed(church):
    from .models import ServiceTemplate, SuggestionSettings, TemplateSlot

    if not ServiceTemplate.objects.filter(church=church).exists():
        template = ServiceTemplate.objects.create(
            church=church,
            name=TEMPLATE_NAME,
            description=TEMPLATE_DESCRIPTION,
            sort_order=10,
        )
        TemplateSlot.objects.bulk_create(
            TemplateSlot(template=template, name=name, feel=feel, position=n * 10)
            for n, (name, feel) in enumerate(SLOTS, start=1)
        )
    SuggestionSettings.load(church)


@dataclass(frozen=True)
class PremadeTemplate:
    """A ready-made service template, named so it fits any church. Choosing
    one makes the church's own template, which it edits like any other."""

    key: str
    name: str
    description: str
    length_minutes: int
    slots: tuple


PREMADE = (
    PremadeTemplate(
        "sunday",
        "Sunday Service",
        "A main service with four songs.",
        90,
        tuple(SLOTS),
    ),
    PremadeTemplate(
        "midweek",
        "Midweek Service",
        "A shorter gathering during the week.",
        60,
        (("Opening", "mid"), ("Worship", "slow"), ("Closing", "")),
    ),
    PremadeTemplate(
        "prayer",
        "Prayer Meeting",
        "A quiet gathering for prayer.",
        60,
        (("Opening", "slow"), ("Prayer song", "slow"), ("Closing", "slow")),
    ),
    PremadeTemplate(
        "youth",
        "Youth Service",
        "A lively service for young people.",
        90,
        (
            ("Opening", "upbeat"),
            ("Praise", "upbeat"),
            ("Praise", "mid"),
            ("Worship", "slow"),
            ("Closing", "upbeat"),
        ),
    ),
    PremadeTemplate(
        "special",
        "Special Service",
        "For a celebration or a day of thanks.",
        120,
        (
            ("Opening", "upbeat"),
            ("Praise", "upbeat"),
            ("Worship", "slow"),
            ("Special song", ""),
            ("Closing", "upbeat"),
        ),
    ),
)


def available_premade(church):
    """The premade templates whose names the church doesn't use yet."""
    from .models import ServiceTemplate

    used = {
        name.lower()
        for name in ServiceTemplate.objects.for_church(church).values_list(
            "name", flat=True
        )
    }
    return [premade for premade in PREMADE if premade.name.lower() not in used]


def make_from_premade(church, key, user):
    """The church's own template from the premade one ``key``, recorded in
    the audit trail; None when it isn't available."""
    from .models import ServiceTemplate, TemplateSlot
    from .scheduling import TEMPLATE_AUDIT_FIELDS

    premade = next((p for p in available_premade(church) if p.key == key), None)
    if premade is None:
        return None
    template = ServiceTemplate.objects.create(
        church=church,
        name=premade.name,
        description=premade.description,
        length_minutes=premade.length_minutes,
        sort_order=100,
    )
    TemplateSlot.objects.bulk_create(
        TemplateSlot(template=template, name=name, feel=feel, position=n * 10)
        for n, (name, feel) in enumerate(premade.slots, start=1)
    )
    record_change(
        user,
        template,
        AuditEvent.Action.CREATED,
        diff({}, snapshot(template, TEMPLATE_AUDIT_FIELDS)),
    )
    return template

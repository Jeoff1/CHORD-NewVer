"""Praise Team tags replace Team Parts (decision 0016), step 2 of 3.

Every Team Part becomes a Praise Team tag of its church, with its name,
description, order and Active switch. A part named like a label tag there
(Pastor or Worship Leader, in any case) becomes a tag of its own, such as
"Worship Leader (team part)": the label must stay a label, which only an
Administrator gives. Each Team Profile's parts become Praise Team tags on
the person's Membership in that church (the parts of someone with no
Membership there are dropped), and every Assignment and Swap Request points
at the tag of its part.
"""

from django.db import migrations


def tag_name(part, label_names, taken):
    """The name of ``part``'s tag: its own, unless a label tag has it. Names
    are unique within a church, so ``taken`` (lower case) is avoided."""
    if part.name.lower() not in label_names:
        return part.name
    name, number = f"{part.name} (team part)", 1
    while name.lower() in taken:
        number += 1
        name = f"{part.name} (team part {number})"
    return name


def forwards(apps, schema_editor):
    TeamPart = apps.get_model("teams", "TeamPart")
    TeamProfile = apps.get_model("teams", "TeamProfile")
    Assignment = apps.get_model("teams", "Assignment")
    SwapRequest = apps.get_model("teams", "SwapRequest")
    Tag = apps.get_model("accounts", "Tag")
    Membership = apps.get_model("accounts", "Membership")

    label_names, taken = {}, {}
    for tag in Tag.objects.filter(is_team_slot=False):
        label_names.setdefault(tag.church_id, set()).add(tag.name.lower())
    for named in (*Tag.objects.all(), *TeamPart.objects.all()):
        taken.setdefault(named.church_id, set()).add(named.name.lower())

    tag_of = {}
    for part in TeamPart.objects.order_by("pk"):
        church_names = taken[part.church_id]
        name = tag_name(part, label_names.get(part.church_id, set()), church_names)
        church_names.add(name.lower())
        tag_of[part.pk], _ = Tag.objects.get_or_create(
            church_id=part.church_id,
            name=name,
            defaults={
                "description": part.description,
                "sort_order": part.sort_order,
                "is_active": part.is_active,
                "is_team_slot": True,
            },
        )

    for profile in TeamProfile.objects.prefetch_related("parts"):
        membership = Membership.objects.filter(
            user_id=profile.user_id, church_id=profile.church_id
        ).first()
        if membership is not None:
            membership.tags.add(*[tag_of[part.pk] for part in profile.parts.all()])

    for model in (Assignment, SwapRequest):
        for part_id, tag in tag_of.items():
            model.objects.filter(part_id=part_id).update(tag=tag)


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0008_tags_replace_parts_schema"),
        ("accounts", "0015_system_roles_data"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]

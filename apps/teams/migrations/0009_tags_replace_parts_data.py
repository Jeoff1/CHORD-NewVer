"""Praise Team tags replace Team Parts (decision 0016), step 2 of 3.

Every Team Part becomes a Praise Team tag of its church, with its name,
description, order and Active switch (a Tag of that name already there,
such as one a church named after a label, becomes a Praise Team tag). Each
Team Profile's parts become Praise Team tags on the person's Membership in
that church, and every Assignment and Swap Request points at the tag of
its part. Nothing is lost.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    TeamPart = apps.get_model("teams", "TeamPart")
    TeamProfile = apps.get_model("teams", "TeamProfile")
    Assignment = apps.get_model("teams", "Assignment")
    SwapRequest = apps.get_model("teams", "SwapRequest")
    Tag = apps.get_model("accounts", "Tag")
    Membership = apps.get_model("accounts", "Membership")

    tag_of = {}
    for part in TeamPart.objects.order_by("pk"):
        tag, created = Tag.objects.get_or_create(
            church_id=part.church_id,
            name=part.name,
            defaults={
                "description": part.description,
                "sort_order": part.sort_order,
                "is_active": part.is_active,
                "is_team_slot": True,
            },
        )
        if not created and not tag.is_team_slot:
            tag.is_team_slot = True
            tag.save(update_fields=["is_team_slot"])
        tag_of[part.pk] = tag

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

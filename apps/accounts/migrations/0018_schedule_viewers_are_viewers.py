"""Schedule Viewer is merged into Viewer (decision 0019): without attendance
the two were the same. Everyone who held it, active or not, becomes a Viewer
in that church, written to the Audit Trail, and the role is deleted.
``roles.sync_levels`` sets the Viewer's permissions after migrating."""

from django.db import migrations


def forwards(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    Group = apps.get_model("auth", "Group")
    Membership = apps.get_model("accounts", "Membership")
    AuditEvent = apps.get_model("audit", "AuditEvent")
    ContentType = apps.get_model("contenttypes", "ContentType")
    user_type, _ = ContentType.objects.get_or_create(app_label="accounts", model="user")

    for old in Role.objects.filter(key="schedule_viewer"):
        viewer = Role.objects.filter(church_id=old.church_id, key="viewer").first()
        if viewer is None:
            viewer = Role.objects.create(
                church_id=old.church_id,
                key="viewer",
                title="Viewer",
                name=f"{old.church_id}:Viewer",
            )
        for membership in Membership.objects.filter(role=old).select_related("user"):
            membership.role = viewer
            membership.save(update_fields=["role"])
            AuditEvent.objects.create(
                church_id=old.church_id,
                actor=None,
                action="changed",
                content_type=user_type,
                object_id=str(membership.user.pk),
                object_repr=membership.user.username[:200],
                changes={"System Role": ["Schedule Viewer", "Viewer"]},
            )
        # The parent group takes the role's row with it.
        Group.objects.filter(pk=old.pk).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0017_tags_are_ministries"),
        ("audit", "0003_church_platform"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]

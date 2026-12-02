"""Temporary Admin Access (decision 0020): nobody has it until an
Administrator turns it on, and at most one person per church."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0018_schedule_viewers_are_viewers"),
        ("church", "0007_church_page_permission"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="membership",
            options={
                "default_permissions": (),
                "ordering": ["created_at", "pk"],
                "permissions": [
                    ("hold_admin_access", "Can be given temporary Admin access")
                ],
            },
        ),
        migrations.AddField(
            model_name="membership",
            name="admin_access_since",
            field=models.DateTimeField(blank=True, editable=False, null=True),
        ),
        migrations.AddConstraint(
            model_name="membership",
            constraint=models.UniqueConstraint(
                condition=models.Q(("admin_access_since__isnull", False)),
                fields=("church",),
                name="one_admin_access_per_church",
            ),
        ),
    ]

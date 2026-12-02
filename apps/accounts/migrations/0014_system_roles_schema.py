"""System Roles and Tags (decision 0016), step 1 of 3: the new fields and
the Tag model. Step 2 (0015) moves everyone; step 3 (0016) removes the old
roles field."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0013_user_must_verify_email"),
        ("church", "0006_booking_wording"),
    ]

    operations = [
        migrations.AddField(
            model_name="role",
            name="rank",
            field=models.PositiveSmallIntegerField(default=0, editable=False),
        ),
        migrations.CreateModel(
            name="Tag",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("description", models.CharField(blank=True, max_length=250)),
                (
                    "sort_order",
                    models.PositiveSmallIntegerField(
                        default=0, help_text="Lower numbers come first."
                    ),
                ),
                (
                    "is_active",
                    models.BooleanField(
                        default=True,
                        help_text="Inactive items stay on existing records but "
                        "can't be chosen for new ones.",
                        verbose_name="Active",
                    ),
                ),
                ("name", models.CharField(max_length=100)),
                (
                    "is_team_slot",
                    models.BooleanField(
                        default=False,
                        help_text="A voice or instrument. Only people with this "
                        "tag can be assigned to it at a service, and people on "
                        "the team choose it themselves.",
                        verbose_name="Praise Team tag",
                    ),
                ),
                (
                    "church",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to="church.churchprofile",
                    ),
                ),
            ],
            options={
                "ordering": ["sort_order", "name"],
                "permissions": [("set_team_tags", "Can set people's Praise Team tags")],
                "abstract": False,
                "default_permissions": ("add", "change", "view"),
            },
        ),
        migrations.AddConstraint(
            model_name="tag",
            constraint=models.UniqueConstraint(
                fields=("church", "name"),
                name="accounts_tag_name_per_church",
                violation_error_message="An item with this name already exists.",
            ),
        ),
        migrations.AddField(
            model_name="membership",
            name="role",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="memberships",
                to="accounts.role",
            ),
        ),
        migrations.AddField(
            model_name="membership",
            name="tags",
            field=models.ManyToManyField(
                blank=True, related_name="memberships", to="accounts.tag"
            ),
        ),
    ]

"""Praise Team tags replace Team Parts (decision 0016), step 3 of 3: the
tag becomes each Assignment's and Swap Request's ``part``, and Team Parts
and Team Profiles go."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0009_tags_replace_parts_data"),
        ("accounts", "0014_system_roles_schema"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="assignment",
            name="one_assignment_per_person_part_service",
        ),
        migrations.RemoveField(model_name="assignment", name="part"),
        migrations.RemoveField(model_name="swaprequest", name="part"),
        migrations.RenameField(
            model_name="assignment", old_name="tag", new_name="part"
        ),
        migrations.RenameField(
            model_name="swaprequest", old_name="tag", new_name="part"
        ),
        migrations.AlterField(
            model_name="assignment",
            name="part",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="assignments",
                to="accounts.tag",
            ),
        ),
        migrations.AlterField(
            model_name="swaprequest",
            name="part",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="accounts.tag",
            ),
        ),
        migrations.AddConstraint(
            model_name="assignment",
            constraint=models.UniqueConstraint(
                fields=("service", "part", "person"),
                name="one_assignment_per_person_part_service",
            ),
        ),
        migrations.DeleteModel(name="TeamProfile"),
        migrations.DeleteModel(name="TeamPart"),
    ]

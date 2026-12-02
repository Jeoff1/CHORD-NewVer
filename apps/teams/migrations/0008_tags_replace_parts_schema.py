"""Praise Team tags replace Team Parts (decision 0016), step 1 of 3: each
Assignment and Swap Request gets a field for its tag beside its part."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("teams", "0007_switch_on_where_it_was_locked"),
        ("accounts", "0014_system_roles_schema"),
    ]

    operations = [
        migrations.AddField(
            model_name="assignment",
            name="tag",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="accounts.tag",
            ),
        ),
        migrations.AddField(
            model_name="swaprequest",
            name="tag",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="accounts.tag",
            ),
        ),
    ]

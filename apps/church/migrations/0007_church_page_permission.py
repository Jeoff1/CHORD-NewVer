"""Editing the church page is its own permission (decision 0020), apart from
changing the church's settings. ``roles.sync_levels`` gives it to every
Administrator after migrating."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("church", "0006_booking_wording")]

    operations = [
        migrations.AlterModelOptions(
            name="churchprofile",
            options={
                "default_permissions": ("change",),
                "ordering": ["pk"],
                "permissions": [("change_church_page", "Can edit the church page")],
            },
        ),
    ]

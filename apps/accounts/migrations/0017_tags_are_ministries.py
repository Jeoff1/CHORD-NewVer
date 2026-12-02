"""People see a Tag as a Ministry (the owner's word, 2 Dec 2026). Only wording:
no table or column changes. Django never renames a permission it has already
made, so the names the permission matrix shows are renamed here; an
installation without them yet gets the new names when they are made."""

from django.db import migrations, models

# codename: (name before, name now)
NAMES = {
    "add_tag": ("Can add tag", "Can add ministry"),
    "change_tag": ("Can change tag", "Can change ministry"),
    "view_tag": ("Can view tag", "Can view ministry"),
    "set_team_tags": (
        "Can set people's Praise Team tags",
        "Can set people's Praise Team ministries",
    ),
}


def rename(apps, new):
    Permission = apps.get_model("auth", "Permission")
    for codename, names in NAMES.items():
        Permission.objects.filter(
            content_type__app_label="accounts",
            content_type__model="tag",
            codename=codename,
        ).update(name=names[new])


def forwards(apps, schema_editor):
    rename(apps, 1)


def backwards(apps, schema_editor):
    rename(apps, 0)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0016_system_roles_cleanup"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="tag",
            options={
                "default_permissions": ("add", "change", "view"),
                "ordering": ["sort_order", "name"],
                "permissions": [
                    ("set_team_tags", "Can set people's Praise Team ministries")
                ],
                "verbose_name": "ministry",
                "verbose_name_plural": "ministries",
            },
        ),
        migrations.AlterField(
            model_name="tag",
            name="is_team_slot",
            field=models.BooleanField(
                default=False,
                help_text="A voice or instrument. Only people in this ministry can "
                "be assigned to it at a service, and people on the team choose it "
                "themselves.",
                verbose_name="Praise Team ministry",
            ),
        ),
        migrations.RunPython(forwards, backwards),
    ]

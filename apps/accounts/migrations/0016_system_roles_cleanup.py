"""System Roles and Tags (decision 0016), step 3 of 3: one role per
Membership now, and the levels' permissions are fixed in code."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("accounts", "0015_system_roles_data")]

    operations = [
        migrations.RemoveField(model_name="membership", name="roles"),
        migrations.RemoveField(model_name="role", name="granted_defaults"),
        migrations.AlterModelOptions(
            name="role",
            options={"default_permissions": ("view",), "ordering": ["rank", "title"]},
        ),
    ]

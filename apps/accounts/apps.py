from django.apps import AppConfig
from django.db import connections
from django.db.models.signals import post_migrate


def _sync_roles(sender, using="default", **kwargs):
    # Permissions are created after migrations run, so the System Roles get
    # theirs here rather than in a migration.
    if "accounts_role" not in connections[using].introspection.table_names():
        return
    from .roles import sync_levels

    sync_levels()


class AccountsConfig(AppConfig):
    """Users, System Roles, Tags and permissions."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Users, Roles and Ministries"

    def ready(self):
        from apps.church import seeding

        from . import tags
        from .roles import seed_roles

        # What a new church starts with (Phase 9B; Tags since 2 Dec 2026).
        seeding.register(seed_roles)
        seeding.register(tags.seed)
        from apps.core.settings_menu import SettingsPage, register

        post_migrate.connect(_sync_roles, dispatch_uid="chord_sync_default_roles")
        register(
            # System Roles and their permission matrix (UI/UX owner, 3 Dec
            # 2026): in Settings only, for holders of view_role. Users and Tags
            # are pages of their own, under Members in the sidebar
            # (apps/church/navigation.py), not settings.
            SettingsPage(
                "members",
                "System Roles",
                "accounts:role_list",
                "accounts.view_role",
            ),
            # Everyone's own light or dark mode (Phase 9A, A7).
            SettingsPage("personal", "Account", "accounts:profile", None, order=-1),
            SettingsPage("personal", "Appearance", "accounts:appearance", None),
        )

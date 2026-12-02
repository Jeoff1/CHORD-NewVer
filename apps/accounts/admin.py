from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Role, User

admin.site.register(User, UserAdmin)


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    """Read-only: the System Roles are fixed in code (decision 0016)."""

    list_display = ["title", "church", "key", "rank"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

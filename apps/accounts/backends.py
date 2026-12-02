"""Permissions per church (decisions 0014 and 0016).

A user's permissions come from their active Membership in the **Current
Church**, and nothing else: not ``user.groups``, and not permissions given
straight to a user. Every church member holds ``MEMBER_PERMISSIONS``; their
System Role, if any, adds its own, and so does Temporary Admin Access while
an Administrator has it turned on for them (decision 0020). Every ``has_perm``,
``PermissionRequiredMixin`` and template ``perms`` check stays Django's
own, and now answers for the Current Church. Active superusers hold every
permission (Django checks that before asking any backend).

``CurrentChurchMiddleware`` sets ``user.current_church`` on each request.
A user object loaded outside a request has none, so it holds no
permissions: code without a request asks ``users_with_perm(church, ...)``.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import Permission


def church_of(user):
    return getattr(user, "current_church", None)


class ChurchRoleBackend(ModelBackend):
    """Signs people in like ModelBackend, by username or by email (owner,
    27 Nov 2026); permissions come from their Membership in the Current
    Church: a church member's, plus their System Role's."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        # An email that is no account's username finds the one account with
        # that email (ignoring case). An email two accounts share finds
        # none, so the sign-in fails as for a wrong password.
        if username and "@" in username:
            User = get_user_model()
            text = username.strip()
            if not User._default_manager.filter(username=text).exists():
                found = list(User._default_manager.filter(email__iexact=text)[:2])
                if len(found) == 1:
                    username = found[0].get_username()
        return super().authenticate(
            request, username=username, password=password, **kwargs
        )

    def get_user_permissions(self, user_obj, obj=None):
        return set()

    def get_group_permissions(self, user_obj, obj=None):
        return self.get_all_permissions(user_obj, obj)

    def get_all_permissions(self, user_obj, obj=None):
        if not user_obj.is_active or user_obj.is_anonymous or obj is not None:
            return set()
        church = church_of(user_obj)
        if church is None:
            return set()
        cache = user_obj.__dict__.setdefault("_church_perm_cache", {})
        if church.pk not in cache:
            cache[church.pk] = membership_permissions(user_obj, church)
        return cache[church.pk]


def membership_permissions(user, church):
    """The "app_label.codename" permissions ``user`` holds through their
    active Membership in ``church``: none without one."""
    from .models import Membership
    from .roles import ADMIN_ACCESS, MEMBER_PERMISSIONS, lent_permission_names

    membership = (
        Membership.objects.filter(user=user, church=church, is_active=True)
        .only("role_id", "admin_access_since")
        .first()
    )
    if membership is None:
        return set()
    held = set(MEMBER_PERMISSIONS)
    if membership.role_id is not None:
        held |= {
            f"{app}.{codename}"
            for app, codename in Permission.objects.filter(
                group=membership.role_id
            ).values_list("content_type__app_label", "codename")
        }
    if membership.admin_access_since is not None and ADMIN_ACCESS in held:
        held |= lent_permission_names()
    return held

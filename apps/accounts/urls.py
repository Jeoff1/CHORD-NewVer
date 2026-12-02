from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from apps.core.setting_lists import SettingList, setting_list_urls

from . import views
from .forms import EmailOrUsernameAuthenticationForm
from .models import Tag

TAGS_LIST = SettingList(
    model=Tag,
    url_prefix="tags",
    title="Ministries",
    item_name="Ministry",
    intro="Where people serve in the church, such as Pastor, Vocals or Guitar. "
    "A person can have many, and ministries give no access. People on the team "
    "choose their own Praise Team ministries (voices and instruments), and only "
    "those people can be assigned to them; an Administrator gives the others "
    "on the user's page.",
    fields=["name", "description", "is_team_slot", "sort_order", "is_active"],
    # A label stays a label: only people who give labels, on the user's
    # page, may change a tag's kind once it is added (owner, 2 Dec 2026).
    locked_fields={"is_team_slot": "accounts.change_user"},
    searchable=True,
    # A page of its own under Members in the sidebar, not a settings page.
    heading_level=1,
    columns=[
        ("Name", "name"),
        ("Description", "description"),
        ("Praise Team ministry", "is_team_slot"),
        ("Order", "sort_order"),
        ("Active", "is_active"),
    ],
)

app_name = "accounts"


def notice(title, message, link_label=None, link_url=None):
    return TemplateView.as_view(
        template_name="accounts/notice.html",
        extra_context={
            "title": title,
            "message": message,
            "link_label": link_label,
            "link_url": link_url,
        },
    )


urlpatterns = [
    # Signing in and own account
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html",
            authentication_form=EmailOrUsernameAuthenticationForm,
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Signing up is registering a church; the old address goes there.
    path("signup/", views.SignUpRedirectView.as_view(), name="signup"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("profile/edit/", views.PersonalInfoView.as_view(), name="profile_edit"),
    path("appearance/", views.AppearanceView.as_view(), name="appearance"),
    path(
        "password/change/",
        views.PasswordChangeView.as_view(),
        name="password_change",
    ),
    path("verify-email/", views.EmailVerifyView.as_view(), name="verify_email"),
    path("password/reset/", views.PasswordResetView.as_view(), name="password_reset"),
    path(
        "password/reset/sent/",
        notice(
            "Check your email",
            "If the address matches an account, a link to set a new password "
            "is on its way. The link works once and expires after a few days.",
            "Back to sign in",
            reverse_lazy("accounts:login"),
        ),
        name="password_reset_done",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "password/reset/complete/",
        notice(
            "Password set",
            "Your new password is ready to use.",
            "Sign in",
            reverse_lazy("accounts:login"),
        ),
        name="password_reset_complete",
    ),
    # Users
    path("users/", views.UserListView.as_view(), name="user_list"),
    path("users/new/", views.UserCreateView.as_view(), name="user_create"),
    path("users/batch/", views.BatchAccountsView.as_view(), name="user_batch"),
    path(
        "users/add-existing/",
        views.AddExistingAccountView.as_view(),
        name="user_add_existing",
    ),
    path(
        "users/<int:pk>/remove/",
        views.RemoveMembershipView.as_view(),
        name="user_remove",
    ),
    path("users/<int:pk>/", views.UserUpdateView.as_view(), name="user_update"),
    path(
        "users/<int:pk>/history/",
        views.UserHistoryView.as_view(),
        name="user_history",
    ),
    path(
        "users/<int:pk>/password/",
        views.UserSetPasswordView.as_view(),
        name="user_password",
    ),
    path(
        "users/<int:pk>/admin-access/",
        views.AdminAccessView.as_view(),
        name="user_admin_access",
    ),
    path(
        "users/<int:pk>/welcome/",
        views.UserResendWelcomeView.as_view(),
        name="user_welcome",
    ),
    # System Roles: fixed, so only seen (decision 0016)
    path("roles/", views.RoleListView.as_view(), name="role_list"),
    path(
        "roles/permissions/",
        views.PermissionMatrixView.as_view(),
        name="permission_matrix",
    ),
    # Tags: the church's own list (decision 0016)
    *setting_list_urls(TAGS_LIST),
]

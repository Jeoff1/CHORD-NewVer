from django.contrib.auth.models import AbstractUser, Group
from django.db import models


class User(AbstractUser):
    """Project user model; extend with CHORD-specific fields as needed.

    Users are deactivated, never deleted, so the audit trail keeps its actors.
    """

    # Set on accounts made in a batch with a Temporary Password (Phase 9A,
    # A4): until the person chooses their own password, every page sends
    # them to Change password (``middleware.PasswordChangeRequiredMiddleware``).
    must_change_password = models.BooleanField(default=False, editable=False)
    # Set with a Temporary Password on an account that has an email (29 Nov
    # 2026): at first sign-in the person types a code emailed to that
    # address before choosing their password, proving the address is
    # theirs. Accounts that never had a Temporary Password are never asked.
    must_verify_email = models.BooleanField(default=False, editable=False)

    # Optional parts of the person's name (owner, 27 Nov 2026), asked when
    # they register a church; the same lengths as a Member's.
    middle_name = models.CharField(max_length=100, blank=True)
    suffix = models.CharField(max_length=20, blank=True, help_text="Jr., Sr., III")

    class Theme(models.TextChoices):
        DEVICE = "device", "Match my device"
        LIGHT = "light", "Light"
        DARK = "dark", "Dark"

    # The person's own choice of light or dark mode (Phase 9A, A7; the
    # Settings hub's Personal category). By default the page follows the
    # device's setting.
    theme = models.CharField(
        "Appearance", max_length=6, choices=Theme.choices, default=Theme.DEVICE
    )

    class Meta(AbstractUser.Meta):
        default_permissions = ("add", "change", "view")

    @property
    def display_name(self):
        """The whole name as the account popover shows it: first, middle,
        last and suffix (UI/UX Phase 2), else the username."""
        parts = [self.first_name, self.middle_name, self.last_name, self.suffix]
        return " ".join(p.strip() for p in parts if p.strip()) or self.get_username()

    @property
    def initials(self):
        """Up to two letters for the initials avatar: first and last name,
        else the start of the username. There is no profile picture (the
        lead developer's decision, 28 Nov 2026)."""
        letters = "".join(
            name.strip()[0]
            for name in (self.first_name, self.last_name)
            if name.strip()
        )
        return (letters or self.get_username()[:1]).upper()

    def roles_in(self, church):
        """The roles this user holds in ``church`` (none without an active
        Membership there)."""
        return Role.objects.filter(
            memberships__user=self,
            memberships__church=church,
            memberships__is_active=True,
        )


class Role(Group):
    """A named set of permissions given to users in one church; each church
    edits its own roles (decisions 0003 and 0014).

    Built on Django's Group, whose ``name`` must be unique across the whole
    installation, so the name people see is ``title`` (unique per church)
    and ``name`` holds a hidden internal name. Permissions come through a
    ``Membership``, never through ``user.groups`` (see ``backends.py``).
    Seeded default roles carry a ``key`` so later phases can grant them new
    permissions; roles the church creates have no key.
    """

    church = models.ForeignKey(
        "church.ChurchProfile", on_delete=models.CASCADE, related_name="roles"
    )
    title = models.CharField("Name", max_length=150)
    key = models.SlugField(max_length=50, null=True, blank=True, editable=False)
    description = models.CharField(max_length=250, blank=True)
    # Default permissions already granted once (see roles.py), so a
    # permission the church removes is never granted again.
    granted_defaults = models.JSONField(default=list, blank=True, editable=False)

    class Meta:
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(
                fields=["church", "title"],
                name="role_title_unique_per_church",
                violation_error_message="This church already has a role with "
                "that name.",
            ),
            models.UniqueConstraint(
                fields=["church", "key"], name="role_key_unique_per_church"
            ),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.name = f"{self.church_id}:{self.title}"
        super().save(*args, **kwargs)

    @property
    def is_administrator(self):
        from .roles import ADMINISTRATOR

        return self.key == ADMINISTRATOR


class Membership(models.Model):
    """A user's place in one church: their roles there, and whether it is
    active (decision 0014). A user has at most one per church, and may
    belong to several churches or none."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    church = models.ForeignKey(
        "church.ChurchProfile", on_delete=models.CASCADE, related_name="memberships"
    )
    roles = models.ManyToManyField(Role, blank=True, related_name="memberships")
    is_active = models.BooleanField("Active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["user", "church"], name="one_membership_per_church"
            )
        ]

    def __str__(self):
        return f"{self.user} in {self.church}"


class EmailCode(models.Model):
    """A 6-digit code emailed to prove an address is the person's, before
    their account is made (signing up while requesting a service, 28 Nov
    2026; ``verification.py``). Only a keyed hash of the code is kept, and
    ``pending`` holds what the account will need (the name and a hashed
    password, never the password itself)."""

    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=128)
    pending = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        default_permissions = ()

    def __str__(self):
        return f"Code for {self.email}"

from django.contrib.auth.models import AbstractUser, Group
from django.db import models

from apps.core.choice_items import ChurchChoiceItem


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

    def role_in(self, church):
        """The System Role this user holds in ``church``, or None: without a
        role, or without an active Membership there."""
        return Role.objects.filter(
            memberships__user=self,
            memberships__church=church,
            memberships__is_active=True,
        ).first()

    def tags_in(self, church):
        """The Tags this user has in ``church``, in the list's order."""
        return Tag.objects.filter(
            memberships__user=self, memberships__church=church
        ).order_by("sort_order", "name")


class Role(Group):
    """One of CHORD's fixed **System Roles** in one church (decision 0016):
    Administrator, Scheduler and Editor, Scheduler, Editor or Viewer
    (decision 0019).

    Churches can't add, rename or delete them or change their permissions:
    ``roles.sync_levels`` keeps each church's rows matching ``roles.LEVELS``.
    Built on Django's Group, so Django's own permission checks apply; its
    ``name`` must be unique across the installation, so the name people see
    is ``title`` and ``name`` holds a hidden internal name. A person holds a
    role through their ``Membership`` in a church, never ``user.groups``
    (see ``backends.py``).
    """

    church = models.ForeignKey(
        "church.ChurchProfile", on_delete=models.CASCADE, related_name="roles"
    )
    title = models.CharField("Name", max_length=150)
    key = models.SlugField(max_length=50, null=True, blank=True, editable=False)
    description = models.CharField(max_length=250, blank=True)
    # Place in the list: 0 for the Administrator, rising downwards.
    rank = models.PositiveSmallIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["rank", "title"]
        # Fixed levels: people only see them (decision 0016).
        default_permissions = ("view",)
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


class Tag(ChurchChoiceItem):
    """A label a church gives its people, such as Pastor, Vocals or Guitar
    (decision 0016). A person may have many; they give no access. People
    see it as a **Ministry** (the owner's word, 2 Dec 2026); the code keeps
    the name Tag.

    A **Praise Team ministry** (``is_team_slot``) is a voice or instrument: only
    people with it can be assigned to it at a service, and people on the
    team choose their own. Other tags, such as Pastor, are labels only, and
    only an Administrator gives them.
    """

    is_team_slot = models.BooleanField(
        "Praise Team ministry",
        default=False,
        help_text="A voice or instrument. Only people in this ministry can be "
        "assigned to it at a service, and people on the team choose it "
        "themselves.",
    )

    class Meta(ChurchChoiceItem.Meta):
        verbose_name = "ministry"
        verbose_name_plural = "ministries"
        permissions = [("set_team_tags", "Can set people's Praise Team ministries")]


class Membership(models.Model):
    """A user's place in one church (decision 0014): their System Role there
    (one or none; decision 0016), their Tags, and whether it is active. A
    user has at most one per church, and may belong to several churches or
    none. Everyone with an active Membership is a church member."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    church = models.ForeignKey(
        "church.ChurchProfile", on_delete=models.CASCADE, related_name="memberships"
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="memberships",
    )
    tags = models.ManyToManyField(Tag, blank=True, related_name="memberships")
    is_active = models.BooleanField("Active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # Temporary Admin Access (decision 0020): when an Administrator turned it
    # on for this person, or empty. Use ``admin_access.lend`` and ``end``.
    admin_access_since = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["created_at", "pk"]
        default_permissions = ()
        permissions = [
            ("hold_admin_access", "Can be given temporary Admin access"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "church"], name="one_membership_per_church"
            ),
            models.UniqueConstraint(
                fields=["church"],
                condition=models.Q(admin_access_since__isnull=False),
                name="one_admin_access_per_church",
            ),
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

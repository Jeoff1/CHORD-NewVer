import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import models

from apps.core.widgets import NotedSelect, PickMany

from . import admin_access
from .memberships import (
    AccountNotFound,
    find_account,
    is_last_administrator,
    may_manage_account,
)
from .models import Membership, Role, Tag, User
from .tags import grouped

NO_ROLE = "No role: a church member"


def role_field(help_text=None):
    """One System Role, or none (decision 0016)."""
    return forms.ModelChoiceField(
        queryset=Role.objects.none(),
        required=False,
        widget=NotedSelect(
            empty_note="Sees the calendar and announcements, and can request bookings."
        ),
        empty_label=NO_ROLE,
        label="System Role",
        help_text=help_text
        or "What the person's job in CHORD is. Someone who schedules and edits "
        "gets Scheduler and Editor.",
    )


class MinistryIterator(forms.models.ModelChoiceIterator):
    """The ministries under their headings (``tags.grouped``)."""

    def __iter__(self):
        for heading, tags in grouped(self.queryset, self.field.church):
            choices = [self.choice(tag) for tag in tags]
            if heading:
                yield heading, choices
            else:
                yield from choices


class MinistriesField(forms.ModelMultipleChoiceField):
    """Any of a church's ministries. Set ``church`` before it is shown."""

    iterator = MinistryIterator
    widget = PickMany("Choose ministries", "Search ministries")
    church = None


def tags_field():
    return MinistriesField(
        queryset=Tag.objects.none(),
        required=False,
        label="Ministries",
        help_text="Where the person serves in the church, such as Pastor or "
        "Guitar. Ministries give no access.",
    )


def church_roles(church):
    """``church``'s System Roles, in the Roles page's order."""
    return Role.objects.filter(church=church).exclude(key=None).order_by("rank")


def usable_tags(church, current=()):
    """``church``'s active Tags, plus ``current`` ones so editing keeps them."""
    ids = [tag.pk for tag in current]
    return Tag.objects.for_church(church).filter(
        models.Q(is_active=True) | models.Q(pk__in=ids)
    )


class RolesMixin:
    """The ``role`` field lists the church's System Roles and the ``tags``
    field its Tags; saving puts them on the user's Membership in that
    church (decisions 0014 and 0016)."""

    def setup_roles(self, church, membership=None):
        self.church = church
        self.fields["role"].queryset = church_roles(church)
        current = list(membership.tags.all()) if membership else []
        self.fields["tags"].church = church
        self.fields["tags"].queryset = usable_tags(church, current)
        if membership is not None:
            self.fields["role"].initial = membership.role_id
            self.fields["tags"].initial = [tag.pk for tag in current]

    def save_roles(self, user):
        membership, _ = Membership.objects.get_or_create(user=user, church=self.church)
        membership.role = self.cleaned_data["role"]
        # Someone who can't be lent Admin access any more loses it for good,
        # so going back to their old role doesn't bring it back (0020). The
        # view records it with the rest of the change.
        if not admin_access.may_be_lent(membership):
            membership.admin_access_since = None
        membership.save(update_fields=["role", "admin_access_since"])
        membership.tags.set(self.cleaned_data["tags"])


def username_from_email(email):
    """A username no account has, made from ``email`` (Django's username
    characters only: letters, digits and @ . + - _), for accounts that sign
    in with their email."""
    base = re.sub(r"[^\w.@+-]", "", email.strip().lower())[:140] or "member"
    username, number = base, 1
    while User.objects.filter(username__iexact=username).exists():
        number += 1
        username = f"{base}-{number}"
    return username


class EmailOrUsernameAuthenticationForm(AuthenticationForm):
    """Django's sign-in form, for an email or a username (owner, 27 Nov
    2026): accounts made by registering a church sign in with their email;
    older ones and those an administrator made keep their username.
    ``ChurchRoleBackend`` finds the account."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": (
            "Please enter a correct email or username and password. Note that "
            "the password is case-sensitive."
        ),
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email or username"


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "middle_name", "last_name", "suffix", "email"]


class PersonalInfoForm(forms.ModelForm):
    """Edit Profile (UI/UX Phase 2): only the name fields the account already
    has. No picture or bio (the lead developer's decision, 28 Nov 2026)."""

    class Meta:
        model = User
        fields = ["first_name", "middle_name", "last_name", "suffix"]
        help_texts = {"suffix": "Optional, such as Jr., Sr. or III."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # A full name, as registering asks for one.
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["middle_name"].help_text = "Optional."

    def clean(self):
        cleaned = super().clean()
        for name in self.Meta.fields:
            if isinstance(cleaned.get(name), str):
                cleaned[name] = " ".join(cleaned[name].split())
        return cleaned


class AppearanceForm(forms.ModelForm):
    """The person's own light or dark mode (Phase 9A, A7)."""

    class Meta:
        model = User
        fields = ["theme"]
        widgets = {"theme": forms.RadioSelect}
        labels = {"theme": "Light or dark mode"}
        help_texts = {
            "theme": "Only for you, on every device you sign in on. Match my "
            "device follows your phone's or computer's own setting."
        }


class UserCreateForm(RolesMixin, UserCreationForm):
    role = role_field()
    tags = tags_field()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, church, **kwargs):
        super().__init__(*args, **kwargs)
        self.setup_roles(church)

    def save(self, commit=True):
        user = super().save(commit=True)
        self.save_roles(user)
        return user


class UserEditForm(RolesMixin, forms.ModelForm):
    role = role_field()
    tags = tags_field()

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = {"is_active": "Active"}
        help_texts = {
            "is_active": "Inactive users can't sign in. Users are deactivated, "
            "never deleted, so their history stays.",
        }

    ACCOUNT_FIELDS = ("username", "first_name", "last_name", "email", "is_active")

    def __init__(self, *args, editor, church, **kwargs):
        super().__init__(*args, **kwargs)
        self.editor = editor
        self.setup_roles(
            church,
            Membership.objects.filter(user=self.instance, church=church).first(),
        )
        # Phase 9B: an account that also belongs to another church (or a
        # superuser's) is its owner's; this church manages only its role and
        # tags here.
        self.manages_account = may_manage_account(self.instance, church)
        if not self.manages_account:
            for name in self.ACCOUNT_FIELDS:
                self.fields[name].disabled = True
            self.fields["username"].help_text = (
                "This account also belongs to another church, so only its owner "
                "changes these details."
            )

    def clean(self):
        cleaned = super().clean()
        user = self.instance
        is_active = cleaned.get("is_active", user.is_active)
        role = cleaned.get("role")
        if user.pk == self.editor.pk and not is_active:
            raise forms.ValidationError("You can't deactivate your own account.")
        stays_administrator = is_active and (
            user.is_superuser or (role is not None and role.is_administrator)
        )
        if is_last_administrator(user, self.church) and not stays_administrator:
            raise forms.ValidationError(
                "This is the only active administrator. Make someone else an "
                "administrator first."
            )
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=True)
        self.save_roles(user)
        return user


class SignUpForm(UserCreationForm):
    """A person's own account, made in the first step of registering a
    church (Phase 9B; owner, 27 Nov 2026). It asks no username: the person
    signs in with their email (``EmailOrUsernameAuthenticationForm``), so
    the email must be no other account's, and the username Django still
    needs is made from it behind the scenes."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["first_name", "last_name", "middle_name", "suffix", "email"]
        labels = {"email": "Email address"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        # The name shows wherever the account does, now that it has no
        # username of its own choosing (owner, 27 Nov 2026).
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["email"].help_text = "You sign in with it, and reset your password."
        # Wording approved with the sign-up page redesign (27 Nov 2026); the
        # rules themselves stay Django's: the field and its validators are
        # unchanged.
        self.fields["password2"].label = "Confirm password"
        self.fields["password2"].help_text = "Enter the same password again."

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account already uses this email. Sign in with it instead."
            )
        return email

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        if email:
            # Before the password checks, which compare it with the username.
            self.instance.username = username_from_email(email)
        return cleaned


class AddExistingAccountForm(forms.Form):
    """Add someone who already has an account to this church (Phase 9B),
    found by their exact username or email, with their System Role here."""

    account = forms.CharField(
        label="Username or email",
        max_length=254,
        help_text="Exactly as the person gives it to you. Nothing is searched.",
    )
    role = role_field()

    def __init__(self, *args, church, **kwargs):
        super().__init__(*args, **kwargs)
        self.church = church
        self.fields["role"].queryset = church_roles(church)

    def clean_account(self):
        try:
            user = find_account(self.cleaned_data["account"])
        except AccountNotFound as problem:
            raise forms.ValidationError(str(problem)) from problem
        if Membership.objects.filter(user=user, church=self.church).exists():
            raise forms.ValidationError("That person is already in this church.")
        return user

    def save(self):
        return Membership.objects.create(
            user=self.cleaned_data["account"],
            church=self.church,
            role=self.cleaned_data["role"],
        )


class BatchAccountsForm(forms.Form):
    """Accounts for a list of people, with one System Role or none (29 Nov 2026;
    ``batch.py``), pasted in the box or uploaded as a CSV file, never both.
    A list with any line that can't be used is refused whole, naming each
    such line. ``cleaned_data["people"]`` is the list of people."""

    people = forms.CharField(
        label="People",
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 10,
                "placeholder": "rosa.lim@gmail.com, Rosa, Lim\nben@example.com",
                "spellcheck": "false",
            }
        ),
        help_text="One person per line: email, first name, last name. The names "
        "are optional. You can paste columns from a spreadsheet.",
    )
    csv_file = forms.FileField(
        label="Or upload a CSV file",
        required=False,
        widget=forms.ClearableFileInput(attrs={"accept": ".csv,.txt,text/csv"}),
        help_text="The same columns: email, first name, last name. A first row "
        "with the column names is fine. Up to 1 MB.",
    )
    role = role_field(
        help_text="Everyone in this list gets this System Role here, or none: "
        "a church member. You can change it later on each user's page."
    )

    def __init__(self, *args, church, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["role"].queryset = church_roles(church)

    def clean(self):
        from .batch import ListProblems, parse, read_csv_file

        cleaned = super().clean()
        text, upload = cleaned.get("people", "").strip(), cleaned.get("csv_file")
        if text and upload:
            self.add_error(
                "csv_file", "Paste a list or upload a file, not both. Clear one."
            )
            return cleaned
        if not text and not upload:
            self.add_error("people", "Paste a list, or upload a CSV file.")
            return cleaned
        field = "csv_file" if upload else "people"
        try:
            cleaned["people"] = parse(read_csv_file(upload) if upload else text)
        except ListProblems as error:
            self.add_error(field, error.problems)
        return cleaned


class VisitorAccountForm(forms.Form):
    """A visitor's account, asked in the pop-up when they request a service
    without one (28 Nov 2026): their name, email and a password. Nothing is
    made until they type the code emailed to them (``verification.py``)."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField(label="Email address", max_length=254)
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="At least 8 characters, not only numbers, and unlike your "
        "name or email.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].widget.attrs["autocomplete"] = "given-name"
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"

    def clean_email(self):
        return self.cleaned_data["email"].strip()

    @property
    def has_account(self):
        """Whether the email (valid so far) is an account's already."""
        email = self.cleaned_data.get("email") if hasattr(self, "cleaned_data") else ""
        return bool(email) and User.objects.filter(email__iexact=email).exists()

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        email = cleaned.get("email")
        if password and email and not self.has_account:
            # The same rules as every other password in CHORD.
            from django.contrib.auth import password_validation

            person = User(
                username=username_from_email(email),
                email=email,
                first_name=cleaned.get("first_name", ""),
                last_name=cleaned.get("last_name", ""),
            )
            try:
                password_validation.validate_password(password, person)
            except forms.ValidationError as error:
                self.add_error("password", error)
        return cleaned


class EmailCodeForm(forms.Form):
    code = forms.CharField(
        label="Code",
        max_length=12,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "pattern": "[0-9 ]*",
            }
        ),
    )


class PasswordOnlyForm(forms.Form):
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

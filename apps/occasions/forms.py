from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from apps.church.scoping import ChurchFormMixin
from apps.worship.forms import moment_field

from . import rules
from .models import Occasion, OccasionRequest, OccasionType


def form_steps(form):
    """The form's ``STEPS`` as (title, bound fields) pairs. The New booking
    and Request a booking pop-ups show one step at a time (the owner, 1 Dec
    2026); their full pages, for browsers without JavaScript and for Edit,
    show them as sections. A field the form leaves out is skipped."""
    return [
        (title, [form[name] for name in names if name in form.fields])
        for title, names in form.STEPS
    ]


OFFICIANT_HELP = "Who leads it. Only people with a System Role can be chosen."


def officiants(church, current=None):
    """The church's active people with a System Role there, plus the one
    already chosen. A church member with no role can't be an officiant (the
    owner, 3 Dec 2026)."""
    people = Q(
        is_active=True,
        memberships__church=church,
        memberships__is_active=True,
        memberships__role__isnull=False,
    )
    return (
        get_user_model()
        .objects.filter(people | Q(pk=current))
        .distinct()
        .order_by("first_name", "last_name", "username")
    )


class OccasionForm(ChurchFormMixin, forms.ModelForm):
    """Add or edit an Occasion directly (Phase 9A, A5)."""

    STEPS = (
        ("The service", ("occasion_type", "occasion_for")),
        ("When", ("starts_at", "length_minutes")),
        ("Where and who", ("officiant", "venue")),
        ("Notes", ("notes", "is_cancelled")),
    )

    starts_at = moment_field(label="Date and time")

    class Meta:
        model = Occasion
        fields = [
            "occasion_type",
            "starts_at",
            "length_minutes",
            "occasion_for",
            "officiant",
            "venue",
            "notes",
            "is_cancelled",
        ]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["occasion_type"].queryset = OccasionType.objects.for_church(
            self.church
        ).usable(self.instance.occasion_type_id)
        self.fields["occasion_type"].empty_label = None
        self.fields["officiant"].queryset = officiants(
            self.church, self.instance.officiant_id
        )
        self.fields["officiant"].help_text = OFFICIANT_HELP
        if not self.instance.pk:
            del self.fields["is_cancelled"]

    def clean(self):
        cleaned = super().clean()
        occasion_type = cleaned.get("occasion_type")
        if cleaned.get("length_minutes") is None and occasion_type:
            cleaned["length_minutes"] = occasion_type.length_minutes
            self.instance.length_minutes = occasion_type.length_minutes
        return cleaned

    def time_problem(self, user):
        """Why the chosen time can't be booked, or "" (after validation)."""
        data = self.cleaned_data
        if not (data.get("starts_at") and data.get("length_minutes")):
            return ""
        if data.get("is_cancelled"):
            return ""
        return rules.why_not_free(
            self.church,
            data["starts_at"],
            data["length_minutes"],
            user,
            exclude=self.instance,
        )


class OccasionRequestForm(ChurchFormMixin, forms.ModelForm):
    STEPS = (
        ("The service", ("occasion_type", "occasion_for")),
        ("When", ("starts_at",)),
        ("Note", ("note",)),
    )

    starts_at = moment_field(label="Preferred date and start time")

    class Meta:
        model = OccasionRequest
        fields = ["occasion_type", "starts_at", "occasion_for", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["occasion_type"].queryset = rules.requestable_types(self.church)
        self.fields["occasion_type"].empty_label = None
        self.fields[
            "occasion_type"
        ].help_text = "Each takes its usual length on the calendar."

    def time_problem(self, user):
        """Why the chosen time can't be requested, or "" (after validation)."""
        data = self.cleaned_data
        if not (data.get("starts_at") and data.get("occasion_type")):
            return ""
        return rules.why_not_requestable(data["occasion_type"], data["starts_at"], user)


class ApproveForm(ChurchFormMixin, forms.Form):
    """What approving sets on the new Occasion; the time may change."""

    starts_at = moment_field(label="Date and start time")
    officiant = forms.ModelChoiceField(
        queryset=None, required=False, help_text=OFFICIANT_HELP
    )
    venue = forms.CharField(max_length=200, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["officiant"].queryset = officiants(self.church)


class DeclineForm(forms.Form):
    reason = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}),
        max_length=1000,
        help_text="The person who asked reads this.",
    )

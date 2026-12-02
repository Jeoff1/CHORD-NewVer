"""Shared form widgets and fields."""

import re

from django import forms
from django.core.exceptions import ValidationError

BOTH = "Enter both a date and a time."
HAS_TIME = re.compile(r"[ T]\d{1,2}:\d{2}")


class _Pick:
    """A dropdown with a search box for a list that may grow long (owner,
    2 Dec 2026; static/js/pick.js). The choices stay real checkboxes or radio
    buttons inside a ``<details>``, so the form posts what it always did and
    works without JavaScript, only without the search."""

    template_name = "core/widgets/pick.html"
    many = False

    def __init__(self, placeholder, search, attrs=None, choices=()):
        super().__init__(attrs, choices)
        self.placeholder, self.search = placeholder, search

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        options = [
            option for _, group, _ in context["widget"]["optgroups"] for option in group
        ]
        context["pick"] = {
            "many": self.many,
            "placeholder": self.placeholder,
            "search": self.search,
            "chosen": [o["label"] for o in options if o["selected"]],
        }
        return context


class PickMany(_Pick, forms.CheckboxSelectMultiple):
    """Any number of choices; the chosen ones show as removable chips."""

    many = True


class PickOne(_Pick, forms.RadioSelect):
    """One choice."""

    def use_required_attribute(self, initial):
        # The browser can't point at a required box in a closed dropdown, and
        # would silently refuse to send the form. The server still asks.
        return False


class NotedSelect(forms.Select):
    """An ordinary dropdown that shows a line about the chosen option: its
    record's ``description``, or ``empty_note`` for the empty choice."""

    template_name = "core/widgets/noted_select.html"

    def __init__(self, empty_note="", attrs=None, choices=()):
        super().__init__(attrs, choices)
        self.empty_note = empty_note

    def create_option(self, name, value, *args, **kwargs):
        option = super().create_option(name, value, *args, **kwargs)
        record = getattr(value, "instance", None)
        note = record.description if record is not None else self.empty_note
        option["attrs"]["data-note"] = note
        return option

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        options = [o for _, group, _ in context["widget"]["optgroups"] for o in group]
        chosen = [o for o in options if o["selected"]] or options[:1]
        context["note"] = chosen[0]["attrs"]["data-note"] if chosen else ""
        return context


class MomentInput(forms.SplitDateTimeWidget):
    """A date and a time, side by side, each with its icon (the owner, 28 Nov
    2026): the browser's own date and time pickers, opened by a click
    anywhere in the box (core/moment_input.js).

    It posts ``<name>_0`` (the date) and ``<name>_1`` (the time) and gives
    the field one "YYYY-MM-DD HH:MM" value, so a ``DateTimeField`` reads it
    as before. A post with one combined ``<name>`` value (an older page, a
    script) still works.
    """

    template_name = "core/widgets/moment.html"

    def __init__(self, attrs=None):
        super().__init__(
            attrs=attrs,
            date_attrs={"type": "date"},
            time_attrs={"type": "time"},
            date_format="%Y-%m-%d",
            time_format="%H:%M",
        )

    def decompress(self, value):
        # A value sent back after an error is the combined text.
        if isinstance(value, str):
            date, _, time = value.strip().replace("T", " ").partition(" ")
            return [date or None, time[:5] or None]
        return super().decompress(value)

    def value_from_datadict(self, data, files, name):
        if name in data:
            return data.get(name)
        date, time = super().value_from_datadict(data, files, name)
        date, time = (date or "").strip(), (time or "").strip()
        return f"{date} {time}".strip()

    def value_omitted_from_data(self, data, files, name):
        return name not in data and super().value_omitted_from_data(data, files, name)


class MomentField(forms.DateTimeField):
    """A date and a time from ``MomentInput``. A date alone is refused,
    never read as midnight (Python reads "2031-03-02" as a date and time)."""

    widget = MomentInput
    default_error_messages = {"invalid": BOTH}

    def to_python(self, value):
        if isinstance(value, str) and value.strip() and not HAS_TIME.search(value):
            raise ValidationError(BOTH, code="invalid")
        return super().to_python(value)

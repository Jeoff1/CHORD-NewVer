import re

from django import forms
from django.db.models import Q
from django.forms import inlineformset_factory

from apps.church.scoping import ChurchFormMixin
from apps.core.storage import PrivateFileInput
from apps.core.widgets import MomentField
from apps.songs.forms import OwnSongForm
from apps.songs.models import ThemeTag

from . import bible, editions, sermons
from .bible import files as bible_files
from .defaults import available_premade
from .models import (
    Bible,
    BibleSettings,
    LineupItem,
    Season,
    ServiceTemplate,
    SuggestionSettings,
    TemplateSlot,
    Theme,
    WorshipService,
)
from .scheduling import MAX_WEEKS_AHEAD, church_time_zone, suggested_start

MOMENT_FORMAT = "%Y-%m-%dT%H:%M"
# Starts the value of a premade template in the template choice.
PREMADE_PREFIX = "premade:"


def moment_field(**kwargs):
    """A date-and-time field: a date box and a time box side by side, each
    opening the browser's own picker (``MomentInput``; the owner, 28 Nov
    2026). Every date-and-time field in CHORD is made here."""
    return MomentField(
        input_formats=[MOMENT_FORMAT, "%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"],
        **kwargs,
    )


class TemplateSelect(forms.Select):
    """The template choice; each option carries when that template's next
    service would start (``data-next-start``), so the form can fill in the
    date when the template changes (worship/service_form.js)."""

    next_starts = {}
    # Premade templates, as a group of their own for people who may add
    # templates: choosing one makes the church's own (3 Dec 2026).
    premade = ()

    def optgroups(self, name, value, attrs=None):
        groups = super().optgroups(name, value, attrs)
        if self.premade:
            index = len(groups)
            options = [
                self.create_option(
                    name,
                    f"{PREMADE_PREFIX}{each.key}",
                    each.name,
                    f"{PREMADE_PREFIX}{each.key}" in value,
                    index,
                    subindex=n,
                    attrs=attrs,
                )
                for n, each in enumerate(self.premade)
            ]
            groups.append(("Premade templates", options, index))
        return groups

    def create_option(self, name, value, *args, **kwargs):
        option = super().create_option(name, value, *args, **kwargs)
        key = getattr(value, "value", value)
        if key in self.next_starts:
            option["attrs"]["data-next-start"] = self.next_starts[key]
        return option


class ServiceForm(ChurchFormMixin, forms.ModelForm):
    starts_at = moment_field(label="Date and time")
    rehearsal_at = moment_field(label="Rehearsal", required=False)

    class Meta:
        model = WorshipService
        fields = [
            "template",
            "name",
            "starts_at",
            "rehearsal_at",
            "notes",
            "is_cancelled",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "template": TemplateSelect,
        }
        help_texts = {
            "name": "Leave blank to use the template's name.",
            "is_cancelled": "A cancelled service stays on the schedule, crossed out.",
        }

    def __init__(self, *args, offer_premade=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].required = False
        if offer_premade:
            self.fields["template"].widget.premade = available_premade(self.church)
        self.fields["template"].queryset = ServiceTemplate.objects.for_church(
            self.church
        ).usable(self.instance.template_id)
        if not self.instance.pk:
            del self.fields["is_cancelled"]
            templates = list(self.fields["template"].queryset[:2])
            if len(templates) == 1:
                self.initial.setdefault("template", templates[0].pk)
            self.suggest_start()

    def suggest_start(self):
        """A new service's date and time start filled in, still editable
        (the owner, 28 Nov 2026): from the chosen template, and again by
        the script when another template is chosen."""
        zone = church_time_zone(self.church)
        templates = list(self.fields["template"].queryset)
        self.fields["template"].widget.next_starts = {
            template.pk: suggested_start(self.church, template)
            .astimezone(zone)
            .strftime(MOMENT_FORMAT)
            for template in templates
        }
        chosen = next(
            (t for t in templates if t.pk == self.initial.get("template")), None
        )
        self.initial.setdefault("starts_at", suggested_start(self.church, chosen))

    class Media:
        js = ("worship/service_form.js",)

    def clean(self):
        cleaned = super().clean()
        template = cleaned.get("template")
        if not cleaned.get("name") and template:
            cleaned["name"] = template.name
        starts_at, rehearsal_at = cleaned.get("starts_at"), cleaned.get("rehearsal_at")
        if starts_at and rehearsal_at and rehearsal_at > starts_at:
            self.add_error("rehearsal_at", "The rehearsal must be before the service.")
        return cleaned


class ScriptureInput(forms.TextInput):
    """The Main scripture field (Phase 9C): suggests passages from the Bible
    while the pastor types, and shows the chosen passage below. Any text is
    still accepted."""

    template_name = "worship/widgets/scripture_input.html"

    def __init__(self, *, suggest_url, passage_url, attrs=None):
        super().__init__(attrs)
        self.suggest_url, self.passage_url = suggest_url, passage_url

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget = context["widget"]
        list_id = f"{widget['attrs']['id']}-suggestions"
        widget["attrs"].update(
            {
                "role": "combobox",
                "aria-autocomplete": "list",
                "aria-expanded": "false",
                "aria-controls": list_id,
                "autocomplete": "off",
                "hx-get": self.suggest_url,
                # Typing filters; clicking the field opens the list (every
                # book when it is empty) to browse.
                "hx-trigger": "input changed delay:200ms, focus, click",
                "hx-target": f"#{list_id}",
                "hx-swap": "innerHTML",
                "data-scripture-input": "",
            }
        )
        # The Bible picked in the same form, when there is a choice.
        widget["attrs"]["hx-include"] = "#id_bible"
        widget.update(list_id=list_id, passage_url=self.passage_url)
        return context


class ThemeForm(ChurchFormMixin, forms.ModelForm):
    # No sermon series (the owner, 28 Nov 2026): a theme's series, if one was
    # chosen before, stays saved but isn't asked for or shown.
    class Meta:
        model = Theme
        fields = ["title", "scripture", "notes", "document"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 10})}

    def __init__(
        self,
        *args,
        labels,
        document_url="#",
        scripture_urls=("#", "#"),
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        sermon = labels.get("sermon")
        suggest_url, passage_url = scripture_urls
        scripture = self.fields["scripture"]
        bibles = editions.available(self.church)
        if bibles:
            scripture.widget = ScriptureInput(
                suggest_url=suggest_url, passage_url=passage_url
            )
            scripture.help_text = (
                "Click to browse the books, then a chapter and a verse, or type "
                "one, such as Jn 3:16 or Ps 23. The passage's text helps song "
                "suggestions match."
            )
        # Which Bible, only when there is a choice (decision 0021).
        if len(bibles) > 1:
            now = editions.pick(bibles, editions.value_of(self.instance.bible_id))
            self.fields["bible"] = forms.ChoiceField(
                label="Bible",
                choices=[(each.value, each.name) for each in bibles],
                initial=now.value,
                required=False,
                help_text="The Bible the Main scripture is read from.",
            )
            self.order_fields(["title", "bible", "scripture"])
        self.fields["notes"].label = f"{sermon} notes"
        document = self.fields["document"]
        document.label = f"{sermon} PDF"
        document.help_text = (
            f"Optional. Attach the {sermon.lower()} you'll preach from. Only "
            "people who plan can open it, and song suggestions read all of it "
            "to match the theme better. Up to 15 MB."
        )
        document.widget = PrivateFileInput(
            attrs={"accept": "application/pdf,.pdf"}, url=document_url
        )
        self.document_text = None  # unchanged unless a file is attached or cleared

    def clean_scripture(self):
        # Browsing leaves "John 3:" or "John " while choosing; save "John 3"
        # or "John".
        return self.cleaned_data.get("scripture", "").strip().rstrip(":").strip()

    def clean_document(self):
        upload = self.cleaned_data.get("document")
        if upload is False:  # "Clear" was ticked
            self.document_text = ""
        elif upload and upload is not self.initial.get("document"):
            sermons.check(upload)
            self.document_text = sermons.read_text(upload)
        return upload

    def save(self, commit=True):
        if self.document_text is not None:
            self.instance.document_text = self.document_text
        picked = self.cleaned_data.get("bible")
        if picked:
            own = picked != bible.WEB.value
            self.instance.bible_id = int(picked) if own else None
        return super().save(commit)


class BibleSettingsForm(forms.ModelForm):
    class Meta:
        model = BibleSettings
        fields = ["include_deuterocanon"]


class BibleUploadForm(forms.Form):
    """A Bible of the church's own (decision 0021). ``contents`` is what was
    read from the file."""

    name = forms.CharField(
        max_length=100,
        label="Name of the Bible",
        help_text="It shows beside each passage, such as Ang Biblia 1905.",
    )
    file = forms.FileField(
        label="Bible file",
        help_text=f"Accepted files: {bible_files.ACCEPTED}. Up to 15 MB.",
        widget=forms.FileInput(attrs={"accept": ",".join(bible_files.EXTENSIONS)}),
    )
    free_to_use = forms.BooleanField(
        label="I know this Bible is free to use",
        help_text="We recommend a public domain Bible, or one whose license lets "
        "churches use it. Many modern Bibles, such as the NIV and ESV, are "
        "copyrighted. CHORD can't check this for you.",
        error_messages={
            "required": "Only upload a Bible that is free to use, then tick this."
        },
    )
    contents = None

    def __init__(self, *args, church, **kwargs):
        super().__init__(*args, **kwargs)
        self.church = church

    def clean_name(self):
        name = " ".join(self.cleaned_data["name"].split())
        taken = Bible.objects.for_church(self.church).filter(name__iexact=name)
        if name.lower() == bible.SOURCE.lower() or taken.exists():
            raise forms.ValidationError("There is already a Bible with this name.")
        return name

    def clean_file(self):
        upload = self.cleaned_data["file"]
        self.contents = bible_files.read(upload)
        return upload

    def clean(self):
        if Bible.objects.for_church(self.church).count() >= editions.MAX_BIBLES:
            raise forms.ValidationError(
                f"A church can keep {editions.MAX_BIBLES} Bibles of its own. Delete "
                "one to upload another."
            )
        return super().clean()


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = WorshipService
        fields = ["attendance"]


class TemplateForm(ChurchFormMixin, forms.ModelForm):
    class Meta:
        model = ServiceTemplate
        fields = [
            "name",
            "description",
            "weekday",
            "start_time",
            "length_minutes",
            "sort_order",
            "is_active",
        ]
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M")
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["length_minutes"].required = False

    def clean_length_minutes(self):
        """Left blank, a template keeps its length (90 minutes when new)."""
        value = self.cleaned_data.get("length_minutes")
        if value is None:
            return self.instance.length_minutes
        return value

    def clean(self):
        cleaned = super().clean()
        if (cleaned.get("weekday") is None) != (cleaned.get("start_time") is None):
            raise forms.ValidationError(
                "Give both the usual day and the usual start time, or neither."
            )
        return cleaned


class SlotForm(forms.ModelForm):
    class Meta:
        model = TemplateSlot
        fields = ["name", "feel", "position"]
        widgets = {"position": forms.NumberInput(attrs={"style": "max-width: 6rem"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["feel"].choices = [
            ("", "Any feel"),
            *self.fields["feel"].choices[1:],
        ]


SlotFormSet = inlineformset_factory(
    ServiceTemplate, TemplateSlot, form=SlotForm, extra=3, can_delete=True
)


class ScheduleAheadForm(ChurchFormMixin, forms.Form):
    template = forms.ModelChoiceField(queryset=ServiceTemplate.objects.none())
    weeks = forms.IntegerField(
        min_value=1,
        max_value=MAX_WEEKS_AHEAD,
        initial=8,
        label="How many weeks ahead",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["template"].queryset = (
            ServiceTemplate.objects.for_church(self.church)
            .active()
            .filter(weekday__isnull=False, start_time__isnull=False)
        )


# --- Song suggestions --------------------------------------------------------


class SuggestionSettingsForm(forms.ModelForm):
    class Meta:
        model = SuggestionSettings
        fields = [
            "search_genres",
            "phrases_per_theme",
            "pages_per_phrase",
            "market",
            "weight_relevance",
            "weight_familiarity",
            "weight_season",
            "weight_recency",
            "weight_feel",
            "repeat_window_weeks",
            "suggestions_kept",
        ]

    def clean_market(self):
        market = self.cleaned_data["market"].strip().upper()
        if market and not re.fullmatch(r"[A-Z]{2}", market):
            raise forms.ValidationError("Use a two-letter country code, such as PH.")
        return market

    def clean_search_genres(self):
        genres = [g.strip() for g in self.cleaned_data["search_genres"].split(",")]
        return ", ".join(g for g in genres if g)


class SeasonForm(ChurchFormMixin, forms.ModelForm):
    class Meta:
        model = Season
        fields = [
            "name",
            "starts_on",
            "ends_on",
            "repeats_yearly",
            "tags",
            "description",
            "sort_order",
            "is_active",
        ]
        widgets = {
            "starts_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "ends_on": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "tags": forms.CheckboxSelectMultiple,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = (
            list(self.instance.tags.values_list("pk", flat=True))
            if self.instance.pk
            else []
        )
        self.fields["tags"].queryset = ThemeTag.objects.for_church(self.church).filter(
            Q(is_active=True) | Q(pk__in=current)
        )

    def clean(self):
        cleaned = super().clean()
        starts, ends = cleaned.get("starts_on"), cleaned.get("ends_on")
        if starts and ends and ends < starts and not cleaned.get("repeats_yearly"):
            self.add_error(
                "ends_on",
                "The season must end on or after its start. A yearly season may "
                "run over the new year.",
            )
        return cleaned


class LineupOwnSongForm(OwnSongForm):
    """A song that isn't on Spotify, and the empty slot it goes in."""

    slot = forms.ModelChoiceField(
        queryset=None, required=False, empty_label="At the end, without a slot"
    )

    def __init__(self, *args, slots, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["slot"].queryset = TemplateSlot.objects.filter(
            pk__in=[slot.pk for slot in slots]
        )


class LineupItemForm(forms.ModelForm):
    """A lineup song's service key and notes."""

    class Meta:
        model = LineupItem
        fields = ["key", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"notes": "For the team, e.g. who starts it or a repeat."}

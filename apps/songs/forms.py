import re

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.db.models import Q

from apps.church.scoping import ChurchFormMixin
from apps.core.music import KEY_CHOICES
from apps.core.storage import PrivateFileInput

from . import pool, recordings, youtube
from .chords import MAX_LENGTH
from .models import Song, ThemeTag, WorshipCheckSettings

SPOTIFY_ID = re.compile(r"^[A-Za-z0-9]{22}$")


class SongForm(ChurchFormMixin, forms.ModelForm):
    """A person's corrections to a song's analysis."""

    class Meta:
        model = Song
        fields = ["worship_check", "tags", "feel", "team_knows", "recording_key"]
        widgets = {
            "worship_check": forms.RadioSelect,
            "tags": forms.CheckboxSelectMultiple,
        }
        labels = {"tags": "Theme tags"}
        help_texts = {
            "worship_check": "Only worship songs are suggested for services.",
            "feel": "Song slots ask for a feel, so set the one the team plays.",
            "team_knows": "Songs the team knows rank higher in suggestions.",
            "recording_key": "The key the recording is in, so musicians can "
            "practise along with it. Spotify doesn't say; leave blank when you "
            "don't know it.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current = list(self.instance.tags.values_list("pk", flat=True))
        self.fields["tags"].queryset = ThemeTag.objects.for_church(self.church).filter(
            Q(is_active=True) | Q(pk__in=current)
        )
        self.fields["feel"].choices = [
            ("", "Not set"),
            *self.fields["feel"].choices[1:],
        ]


class OwnSongForm(ChurchFormMixin, forms.ModelForm):
    """A song that isn't on Spotify, typed by hand (decision 0017): what it
    is and, if it has them, its MP3 (decision 0018) and YouTube video."""

    youtube_link = forms.CharField(
        label="YouTube link",
        required=False,
        max_length=300,
        widget=forms.URLInput(attrs={"placeholder": "https://youtu.be/…"}),
        help_text="Optional. The video plays on the song's page when there is no MP3.",
    )

    class Meta:
        model = Song
        fields = ["title", "artist", "audio"]
        labels = {"artist": "Artist or writer", "audio": "MP3 file"}

    def __init__(self, *args, audio_url="#", **kwargs):
        super().__init__(*args, **kwargs)
        audio = self.fields["audio"]
        audio.help_text = "Optional, up to 15 MB. It plays on the song's page."
        audio.widget = PrivateFileInput(
            attrs={"accept": "audio/mpeg,.mp3"}, url=audio_url
        )
        self.fields["youtube_link"].initial = self.instance.youtube_url

    def clean_title(self):
        return " ".join(self.cleaned_data["title"].split())

    def clean_artist(self):
        return " ".join(self.cleaned_data["artist"].split())

    def clean_audio(self):
        upload = self.cleaned_data.get("audio")
        if isinstance(upload, UploadedFile):
            recordings.check(upload)
        return upload

    def clean_youtube_link(self):
        link = self.cleaned_data["youtube_link"].strip()
        if not link:
            return ""
        video = youtube.video_id(link)
        if not video:
            raise forms.ValidationError(
                "That isn't a link to a YouTube video. Copy the link from the "
                "video's Share button."
            )
        return video

    def clean(self):
        cleaned = super().clean()
        title, artist = cleaned.get("title"), cleaned.get("artist")
        if title and artist:
            known = pool.same_song(self.church, title, artist, besides=self.instance)
            if known is not None:
                self.add_error("title", f"{known} is already in the song pool.")
        return cleaned

    def save(self, commit=True):
        self.instance.youtube_id = self.cleaned_data["youtube_link"]
        return super().save(commit)


class SpotifyTrackForm(forms.Form):
    spotify_id = forms.RegexField(regex=SPOTIFY_ID)


class WorshipCheckSettingsForm(forms.ModelForm):
    class Meta:
        model = WorshipCheckSettings
        fields = ["pass_mark", "unlisted_rule", "unlisted_pass_mark"]
        widgets = {"unlisted_rule": forms.RadioSelect}

    def clean(self):
        cleaned = super().clean()
        mark, stricter = cleaned.get("pass_mark"), cleaned.get("unlisted_pass_mark")
        rule = cleaned.get("unlisted_rule")
        if (
            rule == WorshipCheckSettings.UnlistedRule.STRICTER
            and mark is not None
            and stricter is not None
            and stricter <= mark
        ):
            self.add_error(
                "unlisted_pass_mark", "The stricter mark must be above the pass mark."
            )
        return cleaned


class ChordSheetForm(forms.Form):
    """A chord sheet, typed or pasted: ChordPro, or chords over words as on
    Ultimate Guitar (converted on the server)."""

    key = forms.ChoiceField(
        label="Key it is written in",
        choices=[("", "Take it from the sheet's {key: …} line")] + KEY_CHOICES,
        required=False,
    )
    import_file = forms.FileField(
        label="Import a ChordPro file",
        required=False,
        widget=forms.FileInput(attrs={"accept": ".cho,.chopro,.chordpro,.pro,.txt"}),
        help_text="A .cho, .chopro, .chordpro, .pro or .txt file, up to 200 KB, "
        "in UTF-8. Import puts its text in the box below for you to check; the "
        "file itself isn't kept.",
    )
    chordpro = forms.CharField(
        label="Chord sheet",
        max_length=MAX_LENGTH,
        widget=forms.Textarea(
            attrs={"rows": 18, "class": "font-monospace", "spellcheck": "false"}
        ),
        help_text="Paste ChordPro ([G]Amazing [C]grace), or a chart with the "
        "chords on the line above the words. Convert shows the ChordPro before "
        "you save.",
    )

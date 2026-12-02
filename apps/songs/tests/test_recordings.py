"""The MP3 a church uploads for a song that isn't on Spotify (decision
0018): checking the file, who may listen, playing it, and the notice. Every
sound here is made-up silence."""

import io
import os
import shutil
import tempfile

from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Membership
from apps.audit.models import AuditEvent
from apps.core.storage import private_storage
from apps.core.testing import (
    complete_setup,
    make_administrator,
    make_assignment,
    make_church,
    make_lineup,
    make_service,
    make_song,
    make_user,
)
from apps.songs import recordings, youtube
from apps.songs.models import Song
from apps.worship.models import Lineup

TEMP_PRIVATE = tempfile.mkdtemp()
VIDEO = "dQw4w9WgXcQ"
NOTICE = "This recording was uploaded by"


def make_mp3(frames=20):
    """Silence: MPEG 1 Layer III frames of 128 kbit/s at 44.1 kHz."""
    return (b"\xff\xfb\x90\x00" + bytes(413)) * frames


def tagged(sound, size=300):
    """``sound`` behind an ID3 tag of ``size`` bytes."""
    length = bytes((size >> shift) & 0x7F for shift in (21, 14, 7, 0))
    return b"ID3\x04\x00\x00" + length + bytes(size) + sound


def mp3_upload(content=None, name="Our Song.mp3"):
    return SimpleUploadedFile(
        name, make_mp3() if content is None else content, content_type="audio/mpeg"
    )


class CheckTests(SimpleTestCase):
    def test_mp3_sound_is_recognised(self):
        # MPEG 2 at 22.05 kHz, 64 kbit/s: 208 bytes a frame.
        slow = (b"\xff\xf3\x80\x00" + bytes(204)) * 5
        for name, content in (
            ("plain", make_mp3()),
            ("with a tag", tagged(make_mp3())),
            ("with a big tag, such as a cover", tagged(make_mp3(), 200_000)),
            ("with a gap before the sound", bytes(2000) + make_mp3()),
            ("lower quality", slow),
        ):
            with self.subTest(name):
                self.assertTrue(recordings.is_mp3(io.BytesIO(content)))

    def test_anything_else_is_not(self):
        for name, content in (
            ("empty", b""),
            ("text", b"This is not a song. " * 500),
            ("a web page", b"<script>alert(1)</script>" * 200),
            ("a PDF", b"%PDF-1.4\n" + bytes(2000)),
            ("a program", b"MZ" + bytes(4000)),
            ("a WAV", b"RIFF\x00\x00\x00\x00WAVEfmt " + bytes(4000)),
            ("a tag with no sound", tagged(bytes(3000))),
            ("one lucky frame", make_mp3(1) + b"words " * 500),
            ("all 0xFF", b"\xff" * 5000),
        ):
            with self.subTest(name):
                self.assertFalse(recordings.is_mp3(io.BytesIO(content)))


@override_settings(PRIVATE_MEDIA_ROOT=TEMP_PRIVATE)
class RecordingTestCase(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_PRIVATE, ignore_errors=True)

    def setUp(self):
        self.church = complete_setup(name="Hope Chapel")
        self.editor = make_user(role="editor")
        self.client.force_login(self.editor)

    def files(self):
        return [
            os.path.join(folder, name)
            for folder, _, names in os.walk(TEMP_PRIVATE)
            for name in names
        ]

    def tearDown(self):
        shutil.rmtree(TEMP_PRIVATE, ignore_errors=True)

    def song_with_mp3(self, content=None, **fields):
        fields.setdefault("title", "Our Song")
        song = make_song(spotify_id="", **fields)
        song.audio.save("ours.mp3", ContentFile(content or make_mp3()))
        return song

    def url(self, name, song):
        return reverse(f"songs:{name}", kwargs={"public_id": song.public_id})


class UploadTests(RecordingTestCase):
    def add(self, **data):
        data = {"title": "Our Song", "artist": "Our Choir", **data}
        return self.client.post(reverse("songs:create"), data)

    def test_a_song_is_added_with_its_mp3(self):
        self.add(audio=mp3_upload())
        song = Song.objects.get()
        self.assertEqual(song.audio_name, "Our_Song.mp3")
        self.assertEqual(len(self.files()), 1)
        event = AuditEvent.objects.get(object_id=str(song.pk))
        self.assertEqual(event.changes["MP3"][1], "Our_Song.mp3")

    def test_the_file_has_no_public_address(self):
        self.add(audio=mp3_upload())
        with self.assertRaises(ValueError):
            Song.objects.get().audio.url  # noqa: B018

    def test_administrators_may_upload_too(self):
        self.client.force_login(make_administrator())
        self.add(audio=mp3_upload())
        self.assertTrue(Song.objects.get().audio)

    def test_the_wrong_file_is_refused_and_nothing_is_kept(self):
        for name, upload, error in (
            ("another ending", mp3_upload(name="song.wav"), "Choose an MP3 file."),
            ("renamed", mp3_upload(b"<script>" * 500), recordings.NOT_MP3),
        ):
            with self.subTest(name):
                response = self.add(audio=upload)
                self.assertEqual(response.context["form"].errors["audio"], [error])
        self.assertFalse(Song.objects.exists())
        self.assertEqual(self.files(), [])

    def test_a_file_over_15_mb_is_refused(self):
        big = make_mp3() + bytes(recordings.MAX_BYTES)
        response = self.add(audio=mp3_upload(big))
        self.assertContains(response, "15 MB or smaller")
        self.assertFalse(Song.objects.exists())

    def test_replacing_and_removing_take_the_old_file_away(self):
        song = self.song_with_mp3()
        fields = {"title": song.title, "artist": song.artist}
        self.client.post(
            self.url("own_update", song),
            {**fields, "audio": mp3_upload(name="new.mp3")},
        )
        song.refresh_from_db()
        self.assertEqual(song.audio_name, "new.mp3")
        self.assertEqual(len(self.files()), 1)
        self.client.post(self.url("own_update", song), {**fields, "audio-clear": "on"})
        song.refresh_from_db()
        self.assertFalse(song.audio)
        self.assertEqual(self.files(), [])

    def test_saving_without_a_new_file_keeps_the_mp3(self):
        song = self.song_with_mp3()
        self.client.post(
            self.url("own_update", song),
            {"title": "New title", "artist": song.artist},
        )
        song.refresh_from_db()
        self.assertEqual(song.title, "New title")
        self.assertTrue(private_storage.exists(song.audio.name))

    def test_people_who_dont_add_songs_cant_upload(self):
        for role in ("scheduler", "schedule_viewer", "viewer", None):
            self.client.force_login(make_user(role=role))
            with self.subTest(role=role):
                self.assertEqual(self.add(audio=mp3_upload()).status_code, 403)
        self.assertEqual(self.files(), [])


class LineupTests(RecordingTestCase):
    def setUp(self):
        super().setUp()
        self.service = make_service()

    def add(self, **data):
        url = reverse(
            "worship:lineup_add_own", kwargs={"public_id": self.service.public_id}
        )
        data = {"title": "Our Song", "artist": "Our Choir", **data}
        return self.client.post(url, {**data, "audio": mp3_upload()}, follow=True)

    def test_the_song_goes_in_the_slot_with_its_mp3(self):
        slot = self.service.template.slots.first()
        self.add(slot=slot.pk)
        item = Lineup.objects.get().items.get()
        self.assertEqual(item.slot, slot)
        self.assertEqual(item.song.audio_name, "Our_Song.mp3")

    def test_a_song_the_lineup_refuses_leaves_no_file(self):
        make_lineup(
            self.service,
            [make_song(title="Our Song", artist="Someone Else")],
            confirmed=False,
        )
        self.add()
        self.assertEqual(Song.objects.count(), 1)
        self.assertEqual(self.files(), [])


class ListeningTests(RecordingTestCase):
    def setUp(self):
        super().setUp()
        self.song = self.song_with_mp3()
        self.service = make_service()
        self.audio = self.url("audio", self.song)

    def status(self, user):
        self.client.force_login(user)
        return self.client.get(self.audio).status_code

    def lineup(self, *, confirmed):
        return make_lineup(self.service, [self.song], confirmed=confirmed)

    def assigned(self):
        member = make_user(role="viewer")
        make_assignment(self.service, member)
        return member

    def test_editors_and_administrators_always_may(self):
        for user in (self.editor, make_administrator()):
            self.assertEqual(self.status(user), 200)

    def test_the_team_may_once_the_lineup_is_confirmed(self):
        member, elsewhere = self.assigned(), make_user(role="viewer")
        scheduler = make_user(role="scheduler")
        lineup = self.lineup(confirmed=False)
        for user in (member, elsewhere, scheduler):
            self.assertEqual(self.status(user), 404)
        lineup.status = Lineup.Status.CONFIRMED
        lineup.save()
        self.assertEqual(self.status(member), 200)
        self.assertEqual(self.status(scheduler), 200)
        # Not on that service's team.
        self.assertEqual(self.status(elsewhere), 404)

    def test_others_never_may(self):
        self.lineup(confirmed=True)
        for user in (make_user(role="schedule_viewer"), make_user()):
            self.assertEqual(self.status(user), 404)

    def test_a_person_who_left_the_church_may_not(self):
        self.lineup(confirmed=True)
        member = self.assigned()
        Membership.objects.filter(user=member).update(is_active=False)
        self.client.force_login(member)
        response = self.client.get(self.audio)
        # The page saying they have no church, never the sound.
        self.assertTemplateUsed(response, "church/no_church.html")
        self.assertFalse(response.streaming)

    def test_another_churchs_editor_may_not(self):
        other = make_church("Other")
        complete_setup(other)
        self.assertEqual(self.status(make_administrator(church=other)), 404)

    def test_signing_in_is_needed(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.audio).status_code, 302)

    def test_a_song_without_an_mp3_has_nothing_to_play(self):
        self.assertEqual(
            self.client.get(self.url("audio", make_song())).status_code, 404
        )

    def test_a_lost_file_is_a_404(self):
        private_storage.delete(self.song.audio.name)
        self.assertEqual(self.client.get(self.audio).status_code, 404)


class StreamingTests(RecordingTestCase):
    """Playing part of the file, which a player needs to skip ahead."""

    def setUp(self):
        super().setUp()
        self.content = make_mp3(400)  # more than one chunk
        self.song = self.song_with_mp3(self.content)

    def get(self, part=None):
        headers = {"range": part} if part else {}
        response = self.client.get(self.url("audio", self.song), headers=headers)
        body = b"".join(response.streaming_content) if response.streaming else b""
        return response, body

    def test_the_whole_file(self):
        response, body = self.get()
        self.assertEqual((response.status_code, body), (200, self.content))
        self.assertEqual(response["Content-Type"], "audio/mpeg")
        self.assertEqual(response["Accept-Ranges"], "bytes")
        self.assertEqual(response["Content-Length"], str(len(self.content)))
        self.assertEqual(response["Cache-Control"], "private, no-store")
        self.assertEqual(response["Content-Disposition"], "inline")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_a_part_of_it(self):
        size = len(self.content)
        for part, start, end in (
            ("bytes=0-99", 0, 99),
            ("bytes=100-", 100, size - 1),
            (f"bytes=70000-{size + 500}", 70000, size - 1),
            ("bytes=-50", size - 50, size - 1),
            (f"bytes=-{size + 10}", 0, size - 1),
        ):
            with self.subTest(part):
                response, body = self.get(part)
                self.assertEqual(response.status_code, 206)
                self.assertEqual(body, self.content[start : end + 1])
                self.assertEqual(
                    response["Content-Range"], f"bytes {start}-{end}/{size}"
                )
                self.assertEqual(response["Content-Length"], str(end - start + 1))

    def test_a_part_outside_it_is_refused(self):
        for part in (f"bytes={len(self.content)}-", "bytes=-0"):
            with self.subTest(part):
                response, _ = self.get(part)
                self.assertEqual(response.status_code, 416)
                self.assertEqual(
                    response["Content-Range"], f"bytes */{len(self.content)}"
                )

    def test_anything_not_understood_gets_the_whole_file(self):
        for part in ("bytes=-", "bytes=9-3", "bytes=0-1,5-6", "words=1-2", "x" * 50):
            with self.subTest(part):
                response, body = self.get(part)
                self.assertEqual((response.status_code, body), (200, self.content))


class PagesTests(RecordingTestCase):
    def setUp(self):
        super().setUp()
        self.song = self.song_with_mp3(youtube_id=VIDEO)
        self.service = make_service()
        lineup = make_lineup(self.service, [self.song])
        self.lineup_page = reverse(
            "worship:lineup_song",
            kwargs={"public_id": self.service.public_id, "pk": lineup.items.get().pk},
        )
        self.member = make_user(role="viewer")
        make_assignment(self.service, self.member)
        self.player = f'src="{self.url("audio", self.song)}"'

    def test_the_song_pool_page_plays_it_with_the_notice(self):
        page = self.client.get(self.url("detail", self.song))
        self.assertContains(page, self.player)
        self.assertContains(page, f"{NOTICE} Hope Chapel for its own worship use.")
        self.assertContains(page, "chord-song-head__notice")

    def test_the_lineups_song_page_plays_it_without_the_notice(self):
        self.client.force_login(self.member)
        page = self.client.get(self.lineup_page)
        self.assertContains(page, self.player)
        self.assertNotContains(page, NOTICE)

    def test_the_mp3_and_the_video_both_show_the_mp3_first(self):
        for url in (self.url("detail", self.song), self.lineup_page):
            with self.subTest(url):
                page = self.client.get(url)
                html = page.content.decode()
                video = f'src="{youtube.embed_url(VIDEO)}"'
                self.assertContains(page, self.player, count=1)
                self.assertContains(page, video, count=1)
                self.assertLess(html.index(self.player), html.index(video))
                self.assertContains(page, "Open on YouTube", count=1)
                self.assertContains(page, ">MP3 and YouTube</span>")

    def test_each_shows_alone_when_it_is_the_only_one(self):
        Song.objects.update(youtube_id="")
        page = self.client.get(self.url("detail", self.song))
        self.assertContains(page, self.player)
        self.assertContains(page, ">MP3</span>")
        self.assertNotContains(page, "youtube")
        self.song.audio.delete()
        Song.objects.update(youtube_id=VIDEO)
        page = self.client.get(self.url("detail", self.song))
        self.assertContains(page, "youtube-nocookie.com")
        self.assertContains(page, ">YouTube</span>")
        self.assertNotContains(page, "<audio")
        self.assertNotContains(page, NOTICE)

    def test_there_is_no_download_button(self):
        page = self.client.get(self.url("detail", self.song))
        self.assertContains(page, 'controlslist="nodownload"')
        self.assertNotContains(page, " download")

    def test_a_scheduler_without_the_lineup_gets_no_player_or_notice(self):
        Lineup.objects.update(status=Lineup.Status.DRAFT)
        self.client.force_login(make_user(role="scheduler"))
        page = self.client.get(self.url("detail", self.song))
        self.assertEqual(page.status_code, 200)
        self.assertNotContains(page, self.player)
        self.assertNotContains(page, NOTICE)
        # The video isn't private, so it still shows.
        self.assertContains(page, "youtube-nocookie.com")

    def test_songs_without_an_mp3_show_no_notice(self):
        for song in (make_song(), make_song(spotify_id="", youtube_id=VIDEO)):
            page = self.client.get(self.url("detail", song))
            self.assertNotContains(page, NOTICE)
            self.assertNotContains(page, "<audio")

    def test_a_chord_sheet_is_added_as_usual(self):
        page = self.client.get(self.url("detail", self.song))
        self.assertContains(page, self.url("chordsheet", self.song))
        self.client.post(
            self.url("chordsheet", self.song),
            {"key": "G", "chordpro": "[G]Made up [C]words", "action": "save"},
        )
        sheet = self.song.chord_sheets.get()
        self.assertEqual((sheet.key, sheet.status), ("G", "approved"))
        self.client.force_login(self.member)
        self.assertContains(self.client.get(self.lineup_page), "Made up")

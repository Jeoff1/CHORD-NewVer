"""Songs that aren't on Spotify (decision 0017): reading a YouTube link,
adding a song by hand, correcting it, and playing its video."""

from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.audit.models import AuditEvent
from apps.core.testing import (
    complete_setup,
    make_assignment,
    make_church,
    make_lineup,
    make_service,
    make_song,
    make_user,
)
from apps.songs import youtube
from apps.songs.models import Song

VIDEO = "dQw4w9WgXcQ"
CREATE = reverse("songs:create")


class YouTubeLinkTests(SimpleTestCase):
    def test_every_kind_of_video_link_gives_its_id(self):
        for link in (
            f"https://www.youtube.com/watch?v={VIDEO}",
            f"https://www.youtube.com/watch?list=PL123&v={VIDEO}&t=30s",
            f"http://youtube.com/watch?v={VIDEO}",
            f"https://m.youtube.com/watch?v={VIDEO}",
            f"https://music.youtube.com/watch?v={VIDEO}",
            f"https://youtu.be/{VIDEO}?si=abc",
            f"youtu.be/{VIDEO}",
            f"https://www.youtube.com/shorts/{VIDEO}",
            f"https://www.youtube.com/live/{VIDEO}?feature=share",
            f"https://www.youtube.com/embed/{VIDEO}",
            f"  https://youtu.be/{VIDEO}  ",
        ):
            with self.subTest(link=link):
                self.assertEqual(youtube.video_id(link), VIDEO)

    def test_anything_else_gives_nothing(self):
        for link in (
            "",
            "Amazing Grace",
            VIDEO,
            "https://www.youtube.com/",
            "https://www.youtube.com/@ourchurch",
            "https://www.youtube.com/playlist?list=PL123",
            "https://www.youtube.com/watch?v=short",
            f"https://www.youtube.com/watch?v={VIDEO}extra",
            f"https://youtube.com.evil.example/watch?v={VIDEO}",
            f"https://evil.example/youtu.be/{VIDEO}",
            f"https://evil.example/?u=https://youtu.be/{VIDEO}",
            f"javascript://youtu.be/{VIDEO}",
            'https://youtu.be/"><script>',
            "https://[broken",
        ):
            with self.subTest(link=link):
                self.assertEqual(youtube.video_id(link), "")


class AddByHandTests(TestCase):
    def setUp(self):
        self.church = complete_setup()
        self.editor = make_user(role="editor")
        self.client.force_login(self.editor)

    def post(self, **data):
        data = {"title": "Our Song", "artist": "Our Choir", **data}
        return self.client.post(CREATE, data)

    def test_a_song_is_added_to_the_churchs_pool(self):
        response = self.post(youtube_link=f"https://youtu.be/{VIDEO}")
        song = Song.objects.get()
        self.assertRedirects(
            response, reverse("songs:detail", kwargs={"public_id": song.public_id})
        )
        self.assertEqual(
            (song.title, song.artist, song.spotify_id, song.youtube_id),
            ("Our Song", "Our Choir", "", VIDEO),
        )
        self.assertEqual(song.church, self.church)
        # Treated like any new song: nobody has checked it yet, and its lyrics
        # are still to be looked up.
        self.assertEqual(song.worship_check, Song.WorshipCheck.UNCHECKED)
        self.assertEqual(song.lyrics_status, Song.LyricsStatus.PENDING)
        event = AuditEvent.objects.get(object_id=str(song.pk))
        self.assertEqual(event.action, AuditEvent.Action.CREATED)
        self.assertEqual(event.actor, self.editor)
        self.assertEqual(event.changes["YouTube video"][1], youtube.watch_url(VIDEO))

    def test_the_link_is_optional_and_spaces_are_tidied(self):
        self.post(title="  Our   Song ", artist=" Our Choir")
        song = Song.objects.get()
        self.assertEqual((song.title, song.artist), ("Our Song", "Our Choir"))
        self.assertEqual(song.youtube_id, "")

    def test_a_link_that_isnt_a_video_is_refused(self):
        response = self.post(youtube_link="https://example.com/song")
        self.assertContains(response, "a link to a YouTube video")
        self.assertFalse(Song.objects.exists())

    def test_title_and_artist_are_needed(self):
        response = self.post(title=" ", artist="")
        self.assertEqual(set(response.context["form"].errors), {"title", "artist"})

    def test_a_song_already_in_the_pool_is_refused(self):
        make_song(title="Our Song", artist="Our Choir")
        response = self.post(title="our song", artist="OUR CHOIR")
        self.assertContains(response, "is already in the song pool")
        self.assertEqual(Song.objects.count(), 1)
        # The same title by someone else is another song.
        self.post(artist="Another Choir")
        self.assertEqual(Song.objects.count(), 2)

    def test_another_churchs_song_is_no_double(self):
        make_song(title="Our Song", artist="Our Choir", church=make_church())
        self.post()
        self.assertEqual(Song.objects.for_church(self.church).count(), 1)

    def test_only_people_who_add_songs_may(self):
        for role in ("viewer", None):
            self.client.force_login(make_user(role=role))
            with self.subTest(role=role):
                self.assertEqual(self.client.get(CREATE).status_code, 403)
                self.assertEqual(self.post().status_code, 403)
        self.assertFalse(Song.objects.exists())

    def test_the_song_pool_offers_it_in_a_pop_up(self):
        page = self.client.get(reverse("songs:list")).content.decode()
        link = page.split(f'href="{CREATE}"', 1)[1].split(">", 1)[0]
        self.assertIn("data-form-modal", link)
        self.assertContains(self.client.get(CREATE), "data-modal-form")


class TitleAndVideoTests(TestCase):
    def setUp(self):
        complete_setup()
        self.client.force_login(make_user(role="editor"))
        self.song = make_song(
            title="Our Sonng", artist="Our Choir", spotify_id="", youtube_id=VIDEO
        )
        self.url = reverse(
            "songs:own_update", kwargs={"public_id": self.song.public_id}
        )

    def post(self, **data):
        return self.client.post(
            self.url, {"title": self.song.title, "artist": "Our Choir", **data}
        )

    def test_the_form_shows_the_video_as_a_link(self):
        self.assertContains(self.client.get(self.url), youtube.watch_url(VIDEO))

    def test_the_title_is_corrected_and_the_video_removed(self):
        self.post(title="Our Song", youtube_link="")
        self.song.refresh_from_db()
        self.assertEqual((self.song.title, self.song.youtube_id), ("Our Song", ""))
        event = AuditEvent.objects.get(object_id=str(self.song.pk))
        self.assertEqual(event.changes["Title"], ["Our Sonng", "Our Song"])

    def test_it_isnt_its_own_double(self):
        response = self.post(youtube_link=f"https://youtu.be/{VIDEO}")
        self.assertEqual(response.status_code, 302)

    def test_saving_it_is_no_review_of_the_worship_check(self):
        self.post(title="Our Song")
        self.song.refresh_from_db()
        self.assertIsNone(self.song.reviewed_at)

    def test_a_corrected_title_is_looked_up_again_only_when_lyrics_were_missing(self):
        for status, after in (
            (Song.LyricsStatus.MISSING, Song.LyricsStatus.PENDING),
            (Song.LyricsStatus.FAILED, Song.LyricsStatus.PENDING),
            (Song.LyricsStatus.FOUND, Song.LyricsStatus.FOUND),
        ):
            with self.subTest(status=status):
                Song.objects.update(title="Typo", lyrics_status=status)
                self.post(title="Our Song")
                self.song.refresh_from_db()
                self.assertEqual(self.song.lyrics_status, after)

    def test_changing_only_the_video_looks_nothing_up(self):
        Song.objects.update(lyrics_status=Song.LyricsStatus.MISSING)
        self.post(youtube_link="")
        self.song.refresh_from_db()
        self.assertEqual(self.song.lyrics_status, Song.LyricsStatus.MISSING)

    def test_a_spotify_song_keeps_what_spotify_says(self):
        song = make_song()
        url = reverse("songs:own_update", kwargs={"public_id": song.public_id})
        self.assertEqual(self.client.get(url).status_code, 404)
        page = self.client.get(
            reverse("songs:detail", kwargs={"public_id": song.public_id})
        )
        self.assertNotContains(page, url)
        self.assertNotContains(page, "Not on Spotify")

    def test_the_songs_page_plays_the_video_and_links_the_form(self):
        page = self.client.get(
            reverse("songs:detail", kwargs={"public_id": self.song.public_id})
        )
        self.assertContains(page, "Not on Spotify")
        self.assertContains(page, f'src="{youtube.embed_url(VIDEO)}"')
        self.assertContains(page, 'referrerpolicy="strict-origin-when-cross-origin"')
        # Once, in the player's card.
        self.assertContains(page, f'href="{youtube.watch_url(VIDEO)}"', count=1)
        self.assertContains(page, self.url)

    def test_the_songs_page_has_no_player_without_a_video(self):
        for song in (make_song(), make_song(spotify_id="")):
            page = self.client.get(
                reverse("songs:detail", kwargs={"public_id": song.public_id})
            )
            self.assertNotContains(page, 'class="chord-player"')
            self.assertNotContains(page, "youtube")

    def test_a_scheduler_corrects_a_song(self):
        self.client.force_login(make_user(role="scheduler"))
        self.post(title="Our Song")
        self.song.refresh_from_db()
        self.assertEqual(self.song.title, "Our Song")

    def test_people_who_dont_edit_songs_are_refused(self):
        self.client.force_login(make_user(perms=["songs.view_song"]))
        self.assertEqual(self.client.get(self.url).status_code, 403)


class PlayingTests(TestCase):
    """The "Listen" card of a song that isn't on Spotify."""

    def setUp(self):
        complete_setup()
        self.song = make_song(title="Our Song", spotify_id="", youtube_id=VIDEO)
        service = make_service()
        lineup = make_lineup(service, [self.song])
        self.url = reverse(
            "worship:lineup_song",
            kwargs={"public_id": service.public_id, "pk": lineup.items.get().pk},
        )
        self.member = make_user(role="viewer")
        make_assignment(service, self.member)
        self.fix_url = reverse(
            "songs:own_update", kwargs={"public_id": self.song.public_id}
        )

    def page(self, user=None):
        self.client.force_login(user or self.member)
        return self.client.get(self.url)

    def test_the_team_plays_the_video(self):
        page = self.page()
        self.assertContains(
            page, f'src="https://www.youtube-nocookie.com/embed/{VIDEO}"'
        )
        # YouTube refuses to play without knowing the site (Error 153).
        self.assertContains(page, 'referrerpolicy="strict-origin-when-cross-origin"')
        self.assertContains(page, "Open on YouTube")
        self.assertContains(page, '<span class="chord-player__brand">YouTube</span>')
        self.assertNotContains(page, "open.spotify.com")
        self.assertNotContains(page, "No playback for this song")

    def test_a_spotify_track_comes_first(self):
        self.song.spotify_id = "trackEEEEEEEEEEEEEEEEE"
        self.song.save()
        page = self.page()
        self.assertContains(page, "open.spotify.com/embed")
        self.assertNotContains(page, "youtube")

    def test_without_a_video_only_people_who_edit_songs_may_add_one(self):
        self.song.youtube_id = ""
        self.song.save()
        page = self.page()
        self.assertContains(page, "No playback for this song")
        self.assertNotContains(page, self.fix_url)
        page = self.page(make_user(role="editor"))
        self.assertContains(page, self.fix_url)
        self.assertContains(page, "Add an MP3 or YouTube video")

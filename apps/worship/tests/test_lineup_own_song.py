"""Putting a song that isn't on Spotify straight into a lineup (decision
0017): into the pool and the lineup at once, or not at all."""

from django.test import TestCase, override_settings
from django.urls import reverse

from apps.audit.models import AuditEvent
from apps.core.testing import (
    SPOTIFY_TEST_SETTINGS,
    complete_setup,
    make_lineup,
    make_service,
    make_song,
    make_user,
)
from apps.songs.models import Song
from apps.worship.models import Lineup

VIDEO = "dQw4w9WgXcQ"


class OwnSongInLineupTests(TestCase):
    def setUp(self):
        complete_setup()
        self.service = make_service()
        self.slots = list(self.service.template.slots.all())
        self.editor = make_user(role="editor")
        self.client.force_login(self.editor)
        self.url = self.page_url("lineup_add_own")

    def page_url(self, name):
        return reverse(f"worship:{name}", kwargs={"public_id": self.service.public_id})

    def post(self, **data):
        data = {"title": "Our Song", "artist": "Our Choir", **data}
        return self.client.post(self.url, data, follow=True)

    def test_it_goes_into_the_pool_and_the_chosen_slot(self):
        page = self.post(
            youtube_link=f"https://youtu.be/{VIDEO}", slot=self.slots[1].pk
        )
        self.assertRedirects(page, self.page_url("lineup"))
        self.assertContains(page, "Our Song was added.")
        item = Lineup.objects.get(service=self.service).items.get()
        self.assertEqual(item.slot, self.slots[1])
        self.assertEqual(item.song.youtube_id, VIDEO)
        self.assertEqual(item.song.spotify_id, "")
        created = AuditEvent.objects.filter(action=AuditEvent.Action.CREATED)
        self.assertEqual({e.content_type.model for e in created}, {"song", "lineup"})

    def test_without_a_slot_it_goes_at_the_end(self):
        make_lineup(self.service, [make_song()], confirmed=False)
        self.post()
        items = Lineup.objects.get(service=self.service).items.order_by("position")
        self.assertEqual(items.last().song.title, "Our Song")
        self.assertIsNone(items.last().slot)

    def test_when_the_lineup_refuses_it_nothing_is_added(self):
        # The same title by another artist: the lineup holds one version.
        make_lineup(
            self.service,
            [make_song(title="Our Song", artist="Someone Else")],
            confirmed=False,
        )
        page = self.post()
        self.assertNotContains(page, "Our Song was added.")
        self.assertEqual(Song.objects.count(), 1)
        self.assertEqual(Lineup.objects.get().items.count(), 1)

    def test_a_refused_first_song_leaves_no_lineup(self):
        response = self.post(youtube_link="not a link")
        self.assertContains(response, "a link to a YouTube video")
        self.assertFalse(Song.objects.exists())
        self.assertFalse(Lineup.objects.exists())

    def test_a_taken_slot_isnt_offered_or_accepted(self):
        self.post(slot=self.slots[0].pk)
        form = self.client.get(self.url).context["form"]
        self.assertNotIn(self.slots[0], form.fields["slot"].queryset)
        self.post(title="Second", slot=self.slots[0].pk)
        self.assertFalse(Song.objects.filter(title="Second").exists())

    def test_another_services_slot_isnt_accepted(self):
        other = make_service(name="Other")
        template = other.template
        template.pk = None
        template.name = "Another template"
        template.save()
        slot = template.slots.create(name="Elsewhere", position=1)
        self.post(slot=slot.pk)
        self.assertFalse(Song.objects.exists())

    def test_only_people_who_change_lineups_and_add_songs_may(self):
        cases = (
            make_user(role="schedule_viewer"),
            make_user(role="viewer"),
            make_user(),
            make_user(perms=["worship.change_lineup", "worship.add_lineup"]),
            make_user(perms=["songs.add_song"]),
        )
        for person in cases:
            self.client.force_login(person)
            with self.subTest(person=person.username):
                self.assertEqual(self.client.get(self.url).status_code, 403)
                self.assertEqual(self.post().status_code, 403)
        self.assertFalse(Song.objects.exists())

    def test_add_a_song_links_to_it_with_the_search_and_slot(self):
        page = self.client.get(
            self.page_url("lineup_add"), {"q": "Our Song", "slot": self.slots[2].pk}
        )
        link = f"{self.url}?title=Our+Song&amp;slot={self.slots[2].pk}"
        self.assertContains(page, f'href="{link}"')
        form = self.client.get(link.replace("&amp;", "&")).context["form"]
        self.assertEqual(form["title"].value(), "Our Song")
        self.assertEqual(str(form["slot"].value()), str(self.slots[2].pk))

    def test_people_who_cant_add_songs_dont_see_the_link(self):
        self.client.force_login(
            make_user(perms=["worship.change_lineup", "worship.add_lineup"])
        )
        page = self.client.get(self.page_url("lineup_add"))
        self.assertNotContains(page, self.url)

    @override_settings(**SPOTIFY_TEST_SETTINGS)
    def test_the_confirm_step_says_it_isnt_on_spotify(self):
        self.post()
        page = self.client.get(self.page_url("lineup_confirm"))
        self.assertContains(page, "Not on Spotify")
        self.assertContains(page, "No Spotify track, so not in the playlist")

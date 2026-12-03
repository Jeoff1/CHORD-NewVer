"""The suggestions panel on the Song Lineup page (Phase 9C), its settings pages, and who
may see them. Suggestions are an unconfirmed lineup: team members never see
them (Design-Decisions, Phase 5)."""

import datetime

from django.test import RequestFactory, TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

from apps.accounts.models import Role
from apps.audit.models import AuditEvent
from apps.core.settings_menu import SettingsMenu
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_assignment,
    make_service,
    make_song,
    make_theme,
    make_user,
)
from apps.songs.models import Song, SpotifyLimit, ThemeTag
from apps.worship.forms import SuggestionSettingsForm
from apps.worship.models import (
    SearchRun,
    Season,
    Suggestion,
    SuggestionFeedback,
    SuggestionSettings,
)

Status = SearchRun.Status
SPOTIFY_KEYS = {"SPOTIFY_CLIENT_ID": "id", "SPOTIFY_CLIENT_SECRET": "secret"}
SETTINGS = reverse("worship:suggestion_settings")


def url(service, name):
    return reverse(f"worship:{name}", kwargs={"public_id": service.public_id})


def finished_run(service, **fields):
    """A finished run with one song placed in the first slot and one other."""
    run = SearchRun.objects.create(
        service=service,
        status=fields.pop("status", Status.DONE),
        message=fields.pop("message", "Ranked 2 worship songs from the pool."),
        finished_at=timezone.now(),
        **fields,
    )
    first_slot = service.template.slots.first()
    placed = make_song(title="Placed Song", worship_check=Song.WorshipCheck.ACCEPTED)
    other = make_song(title="Other Song", worship_check=Song.WorshipCheck.ACCEPTED)
    for rank, (song, slot) in enumerate([(placed, first_slot), (other, None)], 1):
        Suggestion.objects.create(
            run=run,
            song=song,
            rank=rank,
            score=1.0 / rank,
            relevance=1.0,
            familiarity=0,
            recency=0,
            slot=slot,
            reasons=[f"Its lyrics match the theme closely (song {rank})."],
        )
    return run


class SuggestionViewTestCase(TestCase):
    def setUp(self):
        complete_setup()
        self.service = make_service()
        make_theme(self.service)
        self.leader = make_user(role="editor")
        # Someone who plans and suggests but keeps neither the song pool nor
        # the suggestion settings: a test-only role, since every Editor now
        # holds both (decision 0016).
        self.pastor = make_user(
            perms=[
                "worship.view_worshipservice",
                "worship.change_theme",
                "worship.suggest_songs",
                "worship.view_searchrun",
                "worship.view_lineup",
                "worship.add_lineup",
                "worship.change_lineup",
                "worship.finalize_lineup",
                "songs.view_song",
                "songs.add_song",
            ]
        )
        self.team_member = make_user(role="viewer")


class PanelTests(SuggestionViewTestCase):
    def test_the_worship_leader_and_the_pastor_see_the_panel(self):
        finished_run(self.service)
        for user in (self.leader, self.pastor):
            self.client.force_login(user)
            response = self.client.get(url(self.service, "lineup"))
            self.assertContains(response, "Suggested songs")
            self.assertContains(response, "Placed Song")
            self.assertContains(
                response, "Its lyrics match the theme closely (song 1)."
            )
            self.assertContains(response, "Other choices (1)")
            self.assertContains(response, "Rank the song pool only")

    def test_a_team_member_sees_no_suggestions_and_reaches_no_suggestion_url(self):
        # Design-Decisions, Phase 5: suggestions are hidden from team members.
        finished_run(self.service)
        make_assignment(self.service, self.team_member)
        self.client.force_login(self.team_member)
        response = self.client.get(url(self.service, "service"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Suggested lineup")
        self.assertNotContains(response, "Placed Song")
        self.assertNotIn("placed", response.context)
        # The Song Lineup page doesn't exist for them before a lineup does.
        self.assertEqual(self.client.get(url(self.service, "lineup")).status_code, 404)
        self.assertEqual(
            self.client.get(url(self.service, "suggestions")).status_code, 403
        )
        self.assertEqual(
            self.client.post(url(self.service, "suggest")).status_code, 403
        )
        self.assertFalse(
            SearchRun.objects.filter(requested_by=self.team_member).exists()
        )

    def test_the_label_names_the_lineup(self):
        complete_setup(
            labels={"lineup": {"singular": "Set list", "plural": "Set lists"}}
        )
        self.client.force_login(self.leader)
        finished_run(self.service)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "Songs already in the set list stay.")

    def test_without_a_theme_the_panel_says_to_post_it(self):
        service = make_service()
        self.client.force_login(self.leader)
        response = self.client.get(url(service, "lineup"))
        self.assertContains(response, "Post the theme first")
        self.assertNotContains(response, "Rank the song pool only")

    def test_spotify_search_is_offered_only_when_spotify_is_set_up(self):
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertNotContains(response, "Find songs")
        self.assertContains(response, "Spotify isn't set up")
        with override_settings(**SPOTIFY_KEYS):
            response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "Find songs")

    @override_settings(**SPOTIFY_KEYS)
    def test_a_spotify_pause_is_shown_and_only_the_pool_is_offered(self):
        now = timezone.now()
        SpotifyLimit.objects.create(
            occurred_at=now,
            reason=SpotifyLimit.Reason.QUOTA,
            blocked_until=now + datetime.timedelta(hours=24),
        )
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "CHORD has paused Spotify until")
        self.assertNotContains(response, "Find songs")
        self.assertContains(response, "Rank the song pool only")

    def test_an_active_run_shows_progress_and_reloads_itself(self):
        SearchRun.objects.create(
            service=self.service,
            status=Status.RUNNING,
            progress=40,
            stage="Looking up lyrics: Morning Song",
        )
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "suggestions"))
        self.assertContains(response, 'id="suggestions"')
        self.assertContains(response, 'hx-trigger="every 2s"')
        self.assertContains(response, "Looking up lyrics: Morning Song")
        self.assertNotContains(response, "Rank the song pool only")
        self.assertNotContains(response, "<html")

    def test_a_finished_run_stops_reloading(self):
        finished_run(self.service)
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "suggestions"))
        self.assertNotContains(response, "hx-trigger")
        self.assertContains(response, "Placed Song")

    def test_a_long_wait_says_how_to_start_the_worker(self):
        run = SearchRun.objects.create(service=self.service)
        SearchRun.objects.filter(pk=run.pk).update(
            created_at=timezone.now() - datetime.timedelta(minutes=5)
        )
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "suggestions"))
        self.assertContains(response, "manage.py run_worker")

    def test_a_failed_run_shows_its_message(self):
        SearchRun.objects.create(
            service=self.service, status=Status.FAILED, message="Spotify answered 503."
        )
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "Spotify answered 503.")

    def test_run_details_need_the_view_search_run_permission(self):
        finished_run(self.service, phrases=["holy"], spotify_calls=5)
        only_suggest = make_user(
            perms=["worship.view_worshipservice", "worship.suggest_songs"]
        )
        self.client.force_login(only_suggest)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "Placed Song")
        self.assertNotContains(response, "About this search")
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "About this search")
        self.assertContains(response, "5 requests")

    def test_song_links_need_the_view_song_permission(self):
        run = finished_run(self.service)
        song = run.suggestions.first().song
        song_url = reverse("songs:detail", kwargs={"public_id": song.public_id})
        no_songs = make_user(
            perms=["worship.view_worshipservice", "worship.suggest_songs"]
        )
        self.client.force_login(no_songs)
        self.assertNotContains(self.client.get(url(self.service, "lineup")), song_url)
        self.client.force_login(self.leader)
        self.assertContains(self.client.get(url(self.service, "lineup")), song_url)


class SuggestTests(SuggestionViewTestCase):
    def test_asking_for_suggestions_queues_a_run(self):
        self.client.force_login(self.leader)
        response = self.client.post(url(self.service, "suggest"), {"source": "spotify"})
        self.assertRedirects(response, url(self.service, "lineup") + "#suggestions")
        run = SearchRun.objects.get()
        self.assertEqual(run.status, Status.QUEUED)
        self.assertTrue(run.use_spotify)
        self.assertEqual(run.requested_by, self.leader)

    def test_the_pool_only_choice(self):
        self.client.force_login(self.pastor)
        self.client.post(url(self.service, "suggest"), {"source": "pool"})
        self.assertFalse(SearchRun.objects.get().use_spotify)

    def test_a_second_request_while_one_runs_is_refused(self):
        self.client.force_login(self.leader)
        self.client.post(url(self.service, "suggest"))
        response = self.client.post(url(self.service, "suggest"), follow=True)
        self.assertContains(response, "already being found")
        self.assertEqual(SearchRun.objects.count(), 1)

    def test_no_theme_no_run(self):
        service = make_service()
        self.client.force_login(self.leader)
        response = self.client.post(url(service, "suggest"), follow=True)
        self.assertContains(response, "Post the service&#x27;s theme first")
        self.assertFalse(SearchRun.objects.exists())

    def test_only_post(self):
        self.client.force_login(self.leader)
        self.assertEqual(self.client.get(url(self.service, "suggest")).status_code, 405)

    def test_switched_off_module_is_404(self):
        complete_setup(disabled_modules=["worship"])
        self.client.force_login(make_administrator())
        for page in ("suggest", "suggestions"):
            self.assertEqual(self.client.get(url(self.service, page)).status_code, 404)
        self.assertEqual(self.client.get(SETTINGS).status_code, 404)


class SuggestionSettingsTests(SuggestionViewTestCase):
    def data(self, **overrides):
        data = {
            "search_genres": " worship , gospel,, ",
            "phrases_per_theme": 3,
            "pages_per_phrase": 2,
            "market": "ph",
            "weight_relevance": 1.0,
            "weight_familiarity": 0.5,
            "weight_recency": 0.4,
            "weight_feel": 0.2,
            "repeat_window_weeks": 6,
            "suggestions_kept": 20,
        }
        data.update(overrides)
        return data

    def test_the_recalibrated_defaults(self):
        options = SuggestionSettings.load(first_church())
        self.assertEqual(
            options.weights(),
            {
                "relevance": 1.0,
                "familiarity": 0.2,
                "recency": 0.3,
                "feel": 0.15,
            },
        )

    def test_the_worship_leader_changes_the_settings_and_it_is_audited(self):
        self.client.force_login(self.leader)
        self.assertEqual(self.client.get(SETTINGS).status_code, 200)
        response = self.client.post(SETTINGS, self.data())
        self.assertRedirects(response, SETTINGS)
        options = SuggestionSettings.load(first_church())
        self.assertEqual(options.search_genres, "worship, gospel")
        self.assertEqual(options.genres(), ["worship", "gospel"])
        self.assertEqual(options.market, "PH")
        self.assertEqual(options.weight_familiarity, 0.5)
        self.assertEqual(options.weight_feel, 0.2)
        event = AuditEvent.objects.get(action=AuditEvent.Action.CHANGED)
        self.assertEqual(event.changes["Familiarity weight"], ["0.2", "0.5"])
        self.assertEqual(event.changes["Feel mismatch weight"], ["0.15", "0.2"])

    def test_bad_values_are_refused(self):
        self.client.force_login(self.leader)
        response = self.client.post(SETTINGS, self.data(market="P1", weight_recency=11))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "two-letter country code")
        self.assertEqual(SuggestionSettings.load(first_church()).market, "")

    def test_others_may_not_change_them(self):
        for user in (make_user(role="scheduler"), self.team_member):
            self.client.force_login(user)
            self.assertEqual(self.client.get(SETTINGS).status_code, 403)


class SeasonsRetiredTests(SuggestionViewTestCase):
    """Seasons are gone from the interface and the ranking (the owner, 3 Dec
    2026); the model and its table stay."""

    def setUp(self):
        super().setUp()
        thanksgiving = ThemeTag.objects.get(name="Thanksgiving")
        today = self.service.local_date
        self.season = Season.objects.create(
            church=first_church(), name="Harvest time", starts_on=today, ends_on=today
        )
        self.season.tags.set([thanksgiving])

    def test_no_page_mentions_seasons(self):
        finished_run(self.service)
        admin = make_administrator()
        self.client.force_login(admin)
        request = RequestFactory().get("/")
        request.user, request.church = admin, admin.current_church
        pages = [
            page.url
            for category in SettingsMenu(request).categories
            for page in category.pages
        ]
        self.assertIn(SETTINGS, pages)
        pages += [
            reverse("landing"),
            reverse("accounts:permission_matrix"),
            reverse("audit:log"),
            url(self.service, "lineup"),
        ]
        for page in pages:
            with self.subTest(page):
                response = self.client.get(page, follow=True)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("season", response.content.decode().lower())
                self.assertNotContains(response, "Harvest time")

    def test_the_old_address_is_gone(self):
        self.client.force_login(make_administrator())
        for page in ("", "new/", f"{self.season.pk}/"):
            response = self.client.get(f"/worship/settings/seasons/{page}")
            self.assertEqual(response.status_code, 404, page)
        with self.assertRaises(NoReverseMatch):
            reverse("worship:seasons_list")

    def test_nobody_holds_a_permission_for_them(self):
        for key in ("administrator", "scheduler_editor", "editor"):
            user = make_user(role=key)
            for action in ("view", "add", "change"):
                self.assertFalse(user.has_perm(f"worship.{action}_season"), key)

    def test_the_weight_is_not_a_setting_and_not_in_the_ranking(self):
        self.assertNotIn("weight_season", SuggestionSettingsForm().fields)
        options = SuggestionSettings.load(first_church())
        self.assertNotIn("season", options.weights())
        self.assertNotIn("season", SuggestionFeedback.FEATURES)


class DefaultRoleTests(TestCase):
    def permissions(self, key):
        role = Role.objects.get(church=first_church(), key=key)
        return {
            f"{p.content_type.app_label}.{p.codename}" for p in role.permissions.all()
        }

    def test_only_the_planning_roles_may_suggest_songs(self):
        for key in ("editor", "scheduler", "administrator"):
            granted = self.permissions(key)
            self.assertIn("worship.suggest_songs", granted, key)
            self.assertIn("worship.view_searchrun", granted, key)
        for key in ("viewer",):
            granted = self.permissions(key)
            self.assertNotIn("worship.suggest_songs", granted, key)
            self.assertNotIn("worship.view_searchrun", granted, key)

    def test_the_editor_owns_the_suggestion_settings(self):
        granted = self.permissions("editor")
        self.assertIn("worship.change_suggestionsettings", granted)
        self.assertNotIn(
            "worship.change_suggestionsettings", self.permissions("scheduler")
        )


class CorrectionTests(SuggestionViewTestCase):
    """One-click corrections from the suggestions panel (smoke test fixes)."""

    def setUp(self):
        super().setUp()
        self.run = finished_run(self.service)
        self.placed = self.run.suggestions.get(rank=1)
        self.other = self.run.suggestions.get(rank=2)

    def feel_url(self, suggestion):
        return reverse(
            "worship:suggestion_feel",
            kwargs={"public_id": self.service.public_id, "pk": suggestion.pk},
        )

    def reject_url(self, suggestion):
        return reverse(
            "worship:suggestion_not_worship",
            kwargs={"public_id": self.service.public_id, "pk": suggestion.pk},
        )

    def test_the_panel_offers_corrections_to_people_who_may_correct_songs(self):
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, self.feel_url(self.placed))
        self.assertContains(response, "Not a worship song")
        self.client.force_login(self.pastor)  # may suggest, not edit songs
        response = self.client.get(url(self.service, "lineup"))
        self.assertNotContains(response, self.feel_url(self.placed))

    def test_setting_a_feel_keeps_it_places_again_and_is_audited(self):
        self.client.force_login(self.leader)
        response = self.client.post(
            self.feel_url(self.other), {"feel": "upbeat"}, HTTP_HX_REQUEST="true"
        )
        self.assertContains(response, 'id="suggestions"')
        self.assertNotContains(response, "<html")
        song = self.other.song
        song.refresh_from_db()
        self.assertEqual(song.feel, "upbeat")
        self.assertTrue(song.feel_reviewed)
        self.assertFalse(song.is_reviewed)
        self.other.refresh_from_db()
        self.assertIsNotNone(self.other.slot)  # placed now
        event = AuditEvent.objects.get(object_id=str(song.pk))
        self.assertEqual(event.changes["Feel"], ["", "Upbeat"])

    def test_without_htmx_the_page_reloads(self):
        self.client.force_login(self.leader)
        response = self.client.post(self.feel_url(self.other), {"feel": "slow"})
        self.assertRedirects(response, url(self.service, "lineup") + "#suggestions")

    def test_a_feel_must_be_one_of_the_three(self):
        self.client.force_login(self.leader)
        response = self.client.post(self.feel_url(self.other), {"feel": "fast"})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(AuditEvent.objects.exists())

    def test_not_a_worship_song_leaves_the_lineup_and_is_reviewed(self):
        self.client.force_login(self.leader)
        self.client.post(self.reject_url(self.placed), HTTP_HX_REQUEST="true")
        song = self.placed.song
        song.refresh_from_db()
        self.assertEqual(song.worship_check, Song.WorshipCheck.REJECTED)
        self.assertEqual(song.reviewed_by, self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertNotContains(response, "Placed Song")
        self.other.refresh_from_db()
        self.assertIsNotNone(self.other.slot)  # took the free slot

    def test_corrections_need_both_permissions_and_this_service(self):
        for user in (self.pastor, self.team_member):
            self.client.force_login(user)
            response = self.client.post(self.feel_url(self.other), {"feel": "slow"})
            self.assertEqual(response.status_code, 403)
        elsewhere = make_service()
        self.client.force_login(self.leader)
        response = self.client.post(
            reverse(
                "worship:suggestion_feel",
                kwargs={"public_id": elsewhere.public_id, "pk": self.other.pk},
            ),
            {"feel": "slow"},
        )
        self.assertEqual(response.status_code, 404)


class ThemeNotesHintTests(SuggestionViewTestCase):
    def test_a_theme_without_notes_gets_a_hint(self):
        self.client.force_login(self.pastor)
        response = self.client.get(url(self.service, "lineup"))
        self.assertContains(response, "The theme has no sermon notes yet")
        self.assertContains(response, url(self.service, "theme"))

    def test_notes_are_not_required_and_the_hint_goes_with_them(self):
        theme = self.service.theme
        theme.notes = "The grace that forgives and restores."
        theme.save()
        self.client.force_login(self.leader)
        response = self.client.get(url(self.service, "lineup"))
        self.assertNotContains(response, "has no sermon notes")

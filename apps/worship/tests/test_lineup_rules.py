"""Lineup rules (``apps/worship/lineups.py``): making a lineup from
suggestions, each review action, and the final say (Design-Decisions,
Phase 6; decisions 0008 and 0016; workflow review F4, F5, F7)."""

import datetime
import importlib

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.accounts.models import Membership, Role, Tag
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_assignment,
    make_search_run,
    make_service,
    make_song,
    make_tag,
    make_theme,
    make_user,
)
from apps.songs.analysis import apply_check_rules
from apps.songs.models import Song, WorshipCheckSettings
from apps.worship import lineups, suggesting
from apps.worship.lineups import LineupRefused
from apps.worship.models import Lineup

ACCEPTED = Song.WorshipCheck.ACCEPTED


def accepted_song(title, **fields):
    fields.setdefault("worship_check", ACCEPTED)
    fields.setdefault("worship_model_score", 0.9)
    fields.setdefault("worship_score", 0.9)
    fields.setdefault("analysed_at", timezone.now())
    return make_song(title=title, **fields)


def fresh(user):
    """The user again, without cached permissions, working in the church
    they were in."""
    again = get_user_model().objects.get(pk=user.pk)
    again.current_church = user.current_church
    return again


class LineupTestCase(TestCase):
    """A service with a theme, and a run that ranked six songs: the first
    four placed in the default template's four slots."""

    def setUp(self):
        complete_setup()
        self.service = make_service()
        make_theme(self.service)
        self.slots = list(self.service.template.slots.all())
        self.songs = [accepted_song(f"Song {letter}") for letter in "ABCDEF"]
        self.run = make_search_run(self.service, self.songs)
        # Both plan as Editors (decision 0016).
        self.leader = make_user(role="editor")
        self.pastor = make_user(role="editor", first_name="Ana", last_name="Cruz")
        self.team_member = make_user(role="viewer")
        self.office = make_user(role="schedule_viewer")

    def make_lineup(self):
        return lineups.create_from_run(self.service, self.leader)

    def items(self, lineup):
        return list(lineup.items.order_by("position"))

    def titles(self, lineup):
        return [item.song.title for item in self.items(lineup)]

    def reload(self, lineup):
        return Lineup.objects.get(pk=lineup.pk)


class CreateTests(LineupTestCase):
    def test_the_placed_suggestions_become_the_lineup_in_slot_order(self):
        lineup = self.make_lineup()
        items = self.items(lineup)
        self.assertEqual(self.titles(lineup), ["Song A", "Song B", "Song C", "Song D"])
        self.assertEqual([i.slot for i in items], self.slots)
        self.assertEqual([i.position for i in items], [0, 1, 2, 3])
        self.assertEqual(items[0].reasons, ["Reason for Song A."])
        self.assertEqual(lineup.status, Lineup.Status.DRAFT)
        self.assertEqual(lineup.run, self.run)

    def test_only_the_theme_reasons_are_kept_the_feel_reason_follows_the_slot(
        self,
    ):
        suggestion = self.run.suggestions.get(rank=1)
        suggestion.slot_reason = "Its feel isn't known yet; this slot asks for slow."
        suggestion.save()
        item = self.items(self.make_lineup())[0]
        self.assertEqual(item.reasons, ["Reason for Song A."])
        # Worked out for the slot it's in now: Opening, upbeat.
        self.assertEqual(
            item.slot_reason, "Its feel isn't known yet; this slot asks for upbeat."
        )

    def test_one_lineup_per_service(self):
        self.make_lineup()
        with self.assertRaisesMessage(LineupRefused, "already has a lineup"):
            self.make_lineup()

    def test_no_suggestions_no_lineup(self):
        service = make_service()
        with self.assertRaisesMessage(LineupRefused, "no suggested songs"):
            lineups.create_from_run(service, self.leader)


class ClosedServiceTests(LineupTestCase):
    """Workflow review F7: a cancelled or past service gets no suggestions
    and no new lineup."""

    def test_a_cancelled_service_gets_no_lineup(self):
        self.service.is_cancelled = True
        self.service.save()
        with self.assertRaisesMessage(LineupRefused, "is cancelled"):
            self.make_lineup()
        self.assertFalse(Lineup.objects.exists())

    def test_a_past_service_gets_no_lineup(self):
        self.service.starts_at = timezone.now() - datetime.timedelta(days=1)
        self.service.save()
        with self.assertRaisesMessage(LineupRefused, "already taken place"):
            self.make_lineup()

    def test_a_cancelled_or_past_service_gets_no_suggestions(self):
        cancelled = make_service(is_cancelled=True)
        make_theme(cancelled)
        past = make_service(starts_at=timezone.now() - datetime.timedelta(hours=1))
        make_theme(past)
        for service, words in ((cancelled, "is cancelled"), (past, "taken place")):
            with self.assertRaisesMessage(suggesting.RunRefused, words):
                suggesting.request_run(service, self.leader)
        self.assertFalse(cancelled.search_runs.exists() or past.search_runs.exists())

    def test_the_message_uses_the_church_label(self):
        complete_setup(
            labels={"worship_service": {"singular": "Gathering", "plural": "x"}}
        )
        self.service.refresh_from_db()
        self.service.is_cancelled = True
        self.assertEqual(
            suggesting.planning_closed(self.service),
            "This gathering is cancelled, so no songs are planned for it.",
        )

    def test_a_cancelled_service_lineup_cant_be_confirmed(self):
        lineup = self.make_lineup()
        self.service.is_cancelled = True
        self.service.save()
        with self.assertRaisesMessage(LineupRefused, "is cancelled"):
            lineups.confirm(lineup, self.leader)


class StoredCopyTests(LineupTestCase):
    """Workflow review F4: corrections to the suggestion run never
    rearrange the lineup or remove its songs."""

    def snapshot(self, lineup):
        return [(i.song_id, i.slot_id, i.position) for i in self.items(lineup)]

    def test_one_click_corrections_to_the_run_leave_the_lineup_alone(self):
        lineup = self.make_lineup()
        before = self.snapshot(lineup)
        first = self.songs[0]
        first.worship_check = Song.WorshipCheck.REJECTED
        first.save()
        second = self.songs[1]
        second.feel = "slow"
        second.save()
        suggesting.place_again(self.run)
        self.assertNotEqual(  # the run itself was placed again
            self.run.suggestions.get(song=first).slot, self.slots[0]
        )
        self.assertEqual(self.snapshot(lineup), before)

    def test_a_new_worship_check_leaves_the_lineup_alone(self):
        lineup = self.make_lineup()
        before = self.snapshot(lineup)
        Song.objects.update(reviewed_at=None)
        check = WorshipCheckSettings.load(first_church())
        check.pass_mark = 0.95  # every song now fails
        check.save()
        self.assertTrue(apply_check_rules(first_church()))
        self.assertFalse(Song.objects.accepted().exists())
        self.assertEqual(self.snapshot(lineup), before)


class ReviewActionTests(LineupTestCase):
    def setUp(self):
        super().setUp()
        self.lineup = self.make_lineup()

    def item(self, title):
        return self.lineup.items.get(song__title=title)

    # Swap

    def test_swap_puts_a_ranked_alternative_in_the_same_place(self):
        item = self.item("Song B")
        item.key, item.notes = "G", "Start soft"
        item.save()
        lineups.swap(self.lineup, item, self.songs[4], self.leader)
        item.refresh_from_db()
        self.assertEqual(item.song.title, "Song E")
        self.assertEqual((item.slot, item.position), (self.slots[1], 1))
        self.assertEqual((item.key, item.notes), ("", ""))
        self.assertEqual(item.reasons, ["Reason for Song E."])

    def test_alternatives_leave_out_songs_in_the_lineup_and_same_titles(self):
        accepted_song("Song A (Live)")
        same = accepted_song("Song A (Live)")
        make_search_run(self.service, [*self.songs, same])
        offered = [s.song.title for s in lineups.alternatives(self.lineup)]
        self.assertEqual(offered, ["Song E", "Song F"])

    def test_swap_refuses_a_song_that_isnt_ranked(self):
        outsider = accepted_song("Outsider")
        with self.assertRaisesMessage(LineupRefused, "isn't one of the ranked"):
            lineups.swap(self.lineup, self.item("Song A"), outsider, self.leader)

    def test_swap_refuses_a_song_with_a_title_already_in_the_lineup(self):
        live = accepted_song("Song C (Live)")
        make_search_run(self.service, [*self.songs, live])
        with self.assertRaises(LineupRefused):
            lineups.swap(self.lineup, self.item("Song A"), live, self.leader)

    # Lock

    def test_a_locked_song_isnt_swapped_moved_or_removed(self):
        item = self.item("Song B")
        lineups.set_locked(self.lineup, item, True, self.leader)
        item.refresh_from_db()
        self.assertTrue(item.locked)
        with self.assertRaisesMessage(LineupRefused, "is locked"):
            lineups.swap(self.lineup, item, self.songs[4], self.leader)
        with self.assertRaisesMessage(LineupRefused, "is locked"):
            lineups.move(self.lineup, item, 1, self.leader)
        with self.assertRaisesMessage(
            LineupRefused, "Song A can't move into a locked song's place."
        ):
            lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        with self.assertRaisesMessage(
            LineupRefused, "Song C can't move into a locked song's place."
        ):
            lineups.move(self.lineup, self.item("Song C"), -1, self.leader)
        with self.assertRaisesMessage(LineupRefused, "is locked"):
            lineups.remove(self.lineup, item, self.leader)
        lineups.set_locked(self.lineup, item, False, self.leader)
        lineups.remove(self.lineup, self.item("Song B"), self.leader)

    # Reorder

    def test_moving_a_song_trades_places_and_slots(self):
        lineups.move(self.lineup, self.item("Song B"), -1, self.leader)
        items = self.items(self.lineup)
        self.assertEqual(self.titles(self.lineup)[:2], ["Song B", "Song A"])
        self.assertEqual([i.slot for i in items[:2]], self.slots[:2])
        lineups.move(self.lineup, self.item("Song B"), 1, self.leader)
        self.assertEqual(self.titles(self.lineup)[:2], ["Song A", "Song B"])

    def test_allowed_moves_match_what_move_refuses(self):
        lineups.set_locked(self.lineup, self.item("Song B"), True, self.leader)
        moves = lineups.allowed_moves(self.items(self.lineup))
        by_title = {
            self.lineup.items.get(pk=pk).song.title: allowed
            for pk, allowed in moves.items()
        }
        self.assertEqual(
            by_title,
            {
                "Song A": (False, False),  # first; below is locked
                "Song B": (False, False),  # locked
                "Song C": (False, True),  # above is locked
                "Song D": (True, False),  # last
            },
        )

    def test_a_moved_songs_feel_reason_names_its_new_slot(self):
        # Opening (upbeat), Praise (mid-tempo), Worship (slow), Response (slow).
        song = self.songs[0]
        song.feel = "mid"
        song.save()
        self.assertEqual(
            self.item("Song A").slot_reason,
            "Its feel (mid-tempo) doesn't match this slot, which asks for upbeat, "
            "but it fit best.",
        )
        lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        self.assertEqual(self.item("Song A").slot, self.slots[1])
        self.assertEqual(self.item("Song A").slot_reason, "")  # mid in mid
        lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        moved = self.item("Song A")
        self.assertEqual(moved.slot, self.slots[2])
        self.assertEqual(
            moved.slot_reason,
            "Its feel (mid-tempo) doesn't match this slot, which asks for slow, but "
            "it fit best.",
        )
        self.assertEqual(moved.reasons, ["Reason for Song A."])  # theme kept

    def test_swapped_added_and_regenerated_songs_get_their_slots_reason(self):
        # A swapped-in song brings its theme reasons, not the slot reason it
        # had in the run.
        choice = self.run.suggestions.get(song=self.songs[4])
        choice.slot_reason = "Its feel isn't known yet; this slot asks for slow."
        choice.save()
        lineups.swap(self.lineup, self.item("Song A"), self.songs[4], self.leader)
        swapped = self.item("Song E")
        self.assertEqual(swapped.reasons, ["Reason for Song E."])
        self.assertEqual(
            swapped.slot_reason, "Its feel isn't known yet; this slot asks for upbeat."
        )
        # Added into a slot.
        lineups.remove(self.lineup, self.item("Song C"), self.leader)
        slow = accepted_song("Quiet Song", feel="slow")
        lineups.add_from_pool(self.lineup, slow, self.slots[2], self.leader)
        self.assertEqual(self.item("Quiet Song").slot_reason, "")
        # Regenerated: every reason is for the slot the song is in.
        lineups.regenerate(self.lineup, self.leader)
        for item in self.items(self.lineup):
            self.assertNotIn("Its feel", " ".join(item.reasons))
            if item.slot.feel and not item.song.feel:
                self.assertIn(item.slot.get_feel_display().lower(), item.slot_reason)

    def test_a_song_cant_move_past_either_end(self):
        with self.assertRaisesMessage(LineupRefused, "can't move further"):
            lineups.move(self.lineup, self.item("Song A"), -1, self.leader)
        with self.assertRaisesMessage(LineupRefused, "can't move further"):
            lineups.move(self.lineup, self.item("Song D"), 1, self.leader)

    # Remove

    def test_removing_a_song_leaves_its_slot_empty(self):
        lineups.remove(self.lineup, self.item("Song B"), self.leader)
        self.assertEqual(self.titles(self.lineup), ["Song A", "Song C", "Song D"])
        self.assertEqual([i.position for i in self.items(self.lineup)], [0, 1, 2])
        self.assertEqual(lineups.open_slots(self.lineup), [self.slots[1]])

    # Add from the pool

    def test_adding_into_an_empty_slot_keeps_the_service_order(self):
        lineups.remove(self.lineup, self.item("Song B"), self.leader)
        pool_song = accepted_song("From the Pool")
        item = lineups.add_from_pool(self.lineup, pool_song, self.slots[1], self.leader)
        self.assertEqual(
            self.titles(self.lineup), ["Song A", "From the Pool", "Song C", "Song D"]
        )
        self.assertEqual(item.reasons, [lineups.ADDED_FROM_POOL])

    def test_adding_without_a_slot_goes_at_the_end(self):
        lineups.add_from_pool(self.lineup, accepted_song("Extra"), None, self.leader)
        self.assertEqual(self.titles(self.lineup)[-1], "Extra")
        self.assertIsNone(self.items(self.lineup)[-1].slot)

    def test_adding_refuses_a_filled_slot_and_a_same_title(self):
        with self.assertRaisesMessage(LineupRefused, "already has a song"):
            lineups.add_from_pool(
                self.lineup, accepted_song("New"), self.slots[0], self.leader
            )
        with self.assertRaisesMessage(LineupRefused, "already in the lineup"):
            lineups.add_from_pool(
                self.lineup, accepted_song("Song A (Live)"), None, self.leader
            )
        with self.assertRaisesMessage(LineupRefused, "already in it"):
            lineups.add_from_pool(self.lineup, self.songs[0], None, self.leader)

    def test_unchecked_and_failed_songs_can_be_added_with_a_warning(self):
        # The person's choice wins over the model: a song never checked (no
        # lyrics from LRCLIB) or failed by the model may be added.
        unchecked = make_song(
            title="No Lyrics Found", lyrics_status=Song.LyricsStatus.MISSING
        )
        failed = make_song(
            title="Failed By The Model", worship_check=Song.WorshipCheck.REJECTED
        )
        for song in (unchecked, failed):
            lineups.add_from_pool(self.lineup, song, None, self.leader)
        self.assertEqual(self.titles(self.lineup)[-2:], [unchecked.title, failed.title])
        self.assertEqual(
            lineups.check_warning(unchecked), "Not checked as a worship song yet."
        )
        self.assertEqual(
            lineups.check_warning(failed), "Didn't pass the worship check."
        )
        self.assertEqual(lineups.check_warning(self.songs[0]), "")

    def test_a_song_a_person_marked_not_worship_cant_be_added(self):
        marked = make_song(
            title="Marked By A Person",
            worship_check=Song.WorshipCheck.REJECTED,
            reviewed_at=timezone.now(),
            reviewed_by=self.leader,
        )
        with self.assertRaisesMessage(LineupRefused, "marked as not a worship song"):
            lineups.add_from_pool(self.lineup, marked, None, self.leader)
        self.assertNotIn("Marked By A Person", self.titles(self.lineup))
        self.assertEqual(lineups.check_warning(marked), "Marked as not a worship song.")

    def test_the_pool_search_offers_only_songs_that_could_be_added(self):
        accepted_song("Song A (Live)")
        accepted_song("Fresh Song")
        make_song(title="Fresh Unchecked")
        make_song(title="Fresh Failed", worship_check=Song.WorshipCheck.REJECTED)
        make_song(
            title="Fresh Marked",
            worship_check=Song.WorshipCheck.REJECTED,
            reviewed_at=timezone.now(),
        )
        service = self.lineup.service
        found = sorted(
            s.title for s in lineups.addable_songs(service, self.lineup, "fresh")
        )
        self.assertEqual(found, ["Fresh Failed", "Fresh Song", "Fresh Unchecked"])
        everything = [s.title for s in lineups.addable_songs(service, self.lineup)]
        self.assertNotIn("Song A (Live)", everything)
        self.assertNotIn("Song A", everything)

    # Key and notes

    def test_key_and_notes(self):
        item = lineups.set_details(
            self.lineup, self.item("Song A"), "Eb", "Two choruses", self.leader
        )
        item.refresh_from_db()
        self.assertEqual((item.key, item.notes), ("Eb", "Two choruses"))

    # Regenerate

    def test_regenerating_keeps_locked_songs_and_refills_the_rest(self):
        locked = self.item("Song B")
        lineups.set_locked(self.lineup, locked, True, self.leader)
        lineups.remove(self.lineup, self.item("Song C"), self.leader)
        lineups.add_from_pool(self.lineup, accepted_song("Extra"), None, self.leader)
        newer = [self.songs[5], self.songs[1], self.songs[4], self.songs[3]]
        newer_run = make_search_run(self.service, newer)
        lineups.regenerate(self.lineup, self.leader)
        items = self.items(self.lineup)
        self.assertEqual(len(items), 4)
        by_slot = {i.slot: i.song.title for i in items}
        self.assertEqual(by_slot[self.slots[1]], "Song B")  # locked, kept
        self.assertEqual(
            sorted(t for t in by_slot.values() if t != "Song B"),
            ["Song D", "Song E", "Song F"],
        )
        self.assertNotIn("Extra", self.titles(self.lineup))
        self.assertEqual([i.slot for i in items], self.slots)
        self.assertEqual(self.reload(self.lineup).run, newer_run)

    def test_regenerating_never_repeats_a_locked_title(self):
        lineups.set_locked(self.lineup, self.item("Song A"), True, self.leader)
        live = accepted_song("Song A (Live)")
        make_search_run(self.service, [live, *self.songs[1:]])
        lineups.regenerate(self.lineup, self.leader)
        self.assertNotIn("Song A (Live)", self.titles(self.lineup))
        self.assertEqual(self.titles(self.lineup).count("Song A"), 1)

    def test_regenerating_needs_suggestions(self):
        service = make_service()
        lineup = Lineup.objects.create(service=service)
        with self.assertRaisesMessage(LineupRefused, "Find songs first"):
            lineups.regenerate(lineup, self.leader)


class FinalSayTests(LineupTestCase):
    """Design-Decisions, Phase 6, as decision 0019 left it: the Scheduler and
    the Editor both build and confirm with the final say; the Pastor's Lock
    and Send back are retired; the mark names who edited and their label
    tags; reopening needs the final say."""

    def setUp(self):
        super().setUp()
        self.lineup = self.make_lineup()
        self.scheduler = make_user(role="scheduler")

    def item(self, title):
        return self.lineup.items.get(song__title=title)

    def test_an_editor_confirms(self):
        lineup = lineups.confirm(self.lineup, self.leader)
        self.assertTrue(lineup.is_confirmed)
        self.assertEqual(lineup.confirmed_by, self.leader)
        self.assertIsNone(lineup.edited_at)

    def test_another_editor_can_still_change_a_confirmed_lineup(self):
        # No Pastor's Lock: everyone who may change it has the final say.
        lineups.confirm(self.lineup, self.pastor)
        self.assertTrue(lineups.may_change(self.reload(self.lineup), self.leader))
        lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        self.assertEqual(self.reload(self.lineup).edited_by, self.leader)

    def test_an_edit_to_a_confirmed_lineup_keeps_it_confirmed_and_marks_it(self):
        lineups.confirm(self.lineup, self.leader)
        before = timezone.now()
        lineups.swap(self.lineup, self.item("Song D"), self.songs[5], self.pastor)
        lineup = self.reload(self.lineup)
        self.assertTrue(lineup.is_confirmed)
        self.assertEqual(lineup.edited_by, self.pastor)
        self.assertGreaterEqual(lineup.edited_at, before)
        self.assertEqual(lineup.edited_by_name, "Ana Cruz")

    def test_the_mark_names_the_editor_and_their_label_tags(self):
        pastor_tag = Tag.objects.get(church=first_church(), name="Pastor")
        elder = make_tag("Elder", sort_order=200)
        bass = make_tag("Bass guitar", is_team_slot=True)
        Membership.objects.get(user=self.pastor).tags.add(pastor_tag, elder, bass)
        lineups.confirm(self.lineup, self.leader)
        lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        self.assertEqual(
            self.reload(self.lineup).mark,
            "Edited by " + (self.leader.get_full_name() or self.leader.username),
        )
        lineups.move(self.lineup, self.item("Song C"), 1, self.pastor)
        # Only labels, not Praise Team tags, in the list's order.
        self.assertEqual(
            self.reload(self.lineup).mark, "Edited by Ana Cruz (Pastor, Elder)"
        )

    def test_the_mark_is_cleared_by_reopening(self):
        lineups.confirm(self.lineup, self.leader)
        lineups.move(self.lineup, self.item("Song A"), 1, self.leader)
        self.assertIsNotNone(self.reload(self.lineup).edited_at)
        lineup = lineups.reopen(self.lineup, self.pastor)
        self.assertIsNone(lineup.edited_at)
        self.assertIsNone(lineup.edited_by)
        self.assertEqual(lineup.mark, "")
        # Edits to the draft leave no mark.
        lineups.move(lineup, self.item("Song A"), -1, self.leader)
        self.assertIsNone(self.reload(lineup).edited_at)

    def test_locking_a_song_isnt_an_edit(self):
        lineups.confirm(self.lineup, self.leader)
        for user in (self.pastor, self.leader):
            lineups.set_locked(self.lineup, self.item("Song A"), True, user)
            lineups.set_locked(self.lineup, self.item("Song A"), False, user)
        self.assertIsNone(self.reload(self.lineup).edited_at)

    def test_reopening_makes_a_draft_the_team_cant_see(self):
        lineups.confirm(self.lineup, self.leader)
        lineup = lineups.reopen(self.lineup, self.pastor)
        self.assertEqual(lineup.status, Lineup.Status.DRAFT)
        self.assertTrue(lineup.is_being_revised)
        self.assertFalse(lineups.visible_to(lineup, self.team_member))
        # Planners see drafts.
        self.assertTrue(lineups.visible_to(lineup, self.scheduler))

    def test_only_the_final_say_reopens(self):
        lineups.confirm(self.lineup, self.leader)
        for user in (self.team_member, self.office):
            with self.assertRaisesMessage(LineupRefused, "final say"):
                lineups.reopen(self.lineup, user)
        self.assertTrue(self.reload(self.lineup).is_confirmed)

    def test_reopening_a_draft_is_refused(self):
        with self.assertRaisesMessage(LineupRefused, "isn't confirmed"):
            lineups.reopen(self.lineup, self.pastor)

    def test_only_schedulers_and_editors_change_or_confirm(self):
        for user in (self.scheduler, self.leader):
            self.assertTrue(lineups.may_change(self.lineup, user))
            self.assertTrue(lineups.may_confirm(self.lineup, user))
        for user in (self.team_member, self.office):
            self.assertFalse(lineups.may_change(self.lineup, user))
            self.assertFalse(lineups.may_confirm(self.lineup, user))
            with self.assertRaisesMessage(LineupRefused, "may not confirm"):
                lineups.confirm(self.lineup, user)
        lineups.confirm(self.lineup, self.leader)
        with self.assertRaisesMessage(LineupRefused, "already confirmed"):
            lineups.confirm(self.lineup, self.pastor)
        empty = Lineup.objects.create(service=make_service())
        with self.assertRaisesMessage(LineupRefused, "Add a song"):
            lineups.confirm(empty, self.leader)

    def test_the_team_sees_only_a_confirmed_lineup(self):
        make_assignment(self.service, self.team_member)
        for user in (self.team_member, self.office):
            self.assertFalse(lineups.visible_to(self.lineup, user))
        for planner in (self.leader, self.pastor, self.scheduler):
            self.assertTrue(lineups.visible_to(self.lineup, planner))
        lineup = lineups.confirm(self.lineup, self.leader)
        self.assertTrue(lineups.visible_to(lineup, self.team_member))
        self.assertTrue(lineups.visible_to(lineup, self.scheduler))

    def test_a_viewer_sees_only_the_services_they_are_assigned_to(self):
        lineup = lineups.confirm(self.lineup, self.leader)
        self.assertFalse(lineups.visible_to(lineup, self.team_member))
        assignment = make_assignment(self.service, self.team_member)
        self.assertTrue(lineups.visible_to(lineup, self.team_member))
        # Declining takes it away again; Accepted keeps it.
        assignment.reply = "declined"
        assignment.save()
        self.assertFalse(lineups.visible_to(lineup, self.team_member))
        assignment.reply = "accepted"
        assignment.save()
        self.assertTrue(lineups.visible_to(lineup, self.team_member))
        # Assigned to another service only: still not this one.
        other = make_user(role="viewer")
        make_assignment(make_service(), other)
        self.assertFalse(lineups.visible_to(lineup, other))

    def test_schedulers_see_every_confirmed_lineup(self):
        lineup = lineups.confirm(self.lineup, self.leader)
        self.assertTrue(lineups.visible_to(lineup, self.scheduler))
        self.assertTrue(lineups.sees_service(self.scheduler, self.service))

    def test_with_teams_switched_off_viewers_see_every_confirmed_lineup(self):
        lineup = lineups.confirm(self.lineup, self.leader)
        complete_setup(disabled_modules=["teams"])
        viewer = fresh(self.team_member)
        self.assertTrue(lineups.visible_to(self.reload(lineup), viewer))

    def test_church_members_and_schedule_viewers_never_see_one(self):
        lineup = lineups.confirm(self.lineup, self.leader)
        member = make_user()
        for user in (member, self.office):
            self.assertFalse(lineups.visible_to(lineup, user))

    def test_the_final_say_follows_the_permission_not_the_role(self):
        # A user with the permissions on a role of their own.
        elder = make_user(
            perms=[
                "worship.view_lineup",
                "worship.change_lineup",
                "worship.finalize_lineup",
            ]
        )
        lineup = lineups.confirm(self.lineup, elder)
        self.assertTrue(lineup.is_confirmed)
        lineups.reopen(lineup, elder)
        # Changing without the final say: may change, may not confirm.
        builder = make_user(perms=["worship.view_lineup", "worship.change_lineup"])
        self.assertTrue(lineups.may_change(self.reload(lineup), builder))
        self.assertFalse(lineups.may_confirm(self.reload(lineup), builder))

    def test_the_administrator_has_the_final_say_too(self):
        # Decision 0008: the Administrator holds every permission.
        admin = make_administrator()
        self.assertTrue(lineups.has_final_say(admin))
        self.assertTrue(lineups.confirm(self.lineup, admin).is_confirmed)


class DefaultRoleTests(TestCase):
    """The lineup permissions each System Role holds (decisions 0008, 0019)."""

    def holds(self, key, codename):
        return (
            Role.objects.get(church=first_church(), key=key)
            .permissions.filter(codename=codename)
            .exists()
        )

    def test_each_level(self):
        expected = {
            "administrator": {"view", "view_all", "add", "change", "finalize"},
            "scheduler_editor": {"view", "view_all", "add", "change", "finalize"},
            "scheduler": {"view", "view_all", "add", "change", "finalize"},
            "editor": {"view", "view_all", "add", "change", "finalize"},
            "schedule_viewer": {"view"},
            "viewer": {"view"},
        }
        codenames = {
            "view": "view_lineup",
            "view_all": "view_all_lineups",
            "add": "add_lineup",
            "change": "change_lineup",
            "finalize": "finalize_lineup",
        }
        for key, actions in expected.items():
            for action, codename in codenames.items():
                with self.subTest(role=key, action=action):
                    self.assertEqual(self.holds(key, codename), action in actions)


class SavedReasonTextTests(SimpleTestCase):
    """Migration 0007 tidies reasons saved before the click-through fixes."""

    tidy = importlib.import_module("apps.worship.migrations.0007_lineup_reason_text")

    def test_the_versions_reason_is_rewritten_without_nested_brackets(self):
        old = (
            "Other versions in the pool: Hark! the Herald Angels Sing (Charles "
            "Wesley (1739)), Hark! (Live) (A Choir)."
        )
        self.assertEqual(
            self.tidy.versions_reason(old),
            "Other versions in the pool: Hark! the Herald Angels Sing, Charles "
            "Wesley (1739); Hark! (Live), A Choir.",
        )

    def test_other_reasons_and_unreadable_ones_stay_as_they_are(self):
        for reason in (
            "Its lyrics match the theme closely.",
            "Other versions in the pool: something unexpected.",
            "Other versions in the pool: Hark!, A Choir.",  # already new
        ):
            self.assertEqual(self.tidy.versions_reason(reason), reason)

    def test_stored_feel_reasons_leave_lineup_songs(self):
        self.assertEqual(
            self.tidy.lineup_reasons(
                [
                    "Its lyrics match the theme a little.",
                    "Its feel (mid-tempo) isn't the upbeat this slot asks for, "
                    "but it fit best.",
                    "Its feel isn't known yet; this slot asks for slow.",
                    "Other versions in the pool: Hymn (Choir (1900)).",
                ]
            ),
            [
                "Its lyrics match the theme a little.",
                "Other versions in the pool: Hymn, Choir (1900).",
            ],
        )

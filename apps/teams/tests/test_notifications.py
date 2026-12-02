"""When Teams sends Notifications (Design-Decisions, Phase 8, decision 6).
The Notifications pages are tested in ``apps/notifications/tests``."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Tag
from apps.core.testing import (
    complete_setup,
    first_church,
    give_team_tags,
    make_assignment,
    make_lineup,
    make_service,
    make_song,
    make_team_tag,
    make_user,
)
from apps.notifications.models import Notification
from apps.notifications.services import mark_all_read
from apps.teams import rostering
from apps.worship import lineups
from apps.worship.models import Lineup


def texts(user):
    return list(
        Notification.objects.filter(recipient=user).values_list("text", flat=True)
    )


class NotificationTestCase(TestCase):
    def setUp(self):
        complete_setup()
        # Both are Editors; the pastor carries the Pastor tag (decision 0016).
        self.leader = make_user(role="editor", first_name="Lea", last_name="Lead")
        self.pastor = make_user(
            role="editor",
            first_name="Pat",
            last_name="Pastor",
            tags=[Tag.objects.get(church=first_church(), name="Pastor")],
        )
        self.part = make_team_tag("Bass guitar")
        self.service = make_service()
        self.pending = make_user(role="viewer")
        self.accepted = make_user(role="viewer")
        self.declined = make_user(role="viewer")
        self.elsewhere = make_user(role="viewer")
        self.outsider = make_user(role="viewer")
        make_assignment(self.service, self.pending, self.part)
        make_assignment(self.service, self.accepted, self.part, reply="accepted")
        make_assignment(self.service, self.declined, self.part, reply="declined")
        make_assignment(make_service(), self.elsewhere, self.part, reply="accepted")
        self.lineup = make_lineup(
            self.service,
            [make_song(title="Alpha"), make_song(title="Beta")],
            confirmed=False,
        )

    def item(self):
        return self.lineup.items.first()

    def assert_only_serving_people_told(self, text):
        self.assertEqual(texts(self.pending), [text])
        self.assertEqual(texts(self.accepted), [text])
        for person in (self.declined, self.elsewhere, self.outsider):
            self.assertEqual(texts(person), [], person)


class LineupNotificationTests(NotificationTestCase):
    def test_confirming_tells_the_pending_and_accepted_team(self):
        lineups.confirm(self.lineup, self.leader)
        self.assert_only_serving_people_told(
            f"The lineup for {self.service} was confirmed."
        )
        self.assertEqual(texts(self.leader), [])

    def test_an_edit_by_someone_without_label_tags_names_them(self):
        lineups.confirm(self.lineup, self.leader)
        Notification.objects.all().delete()
        lineups.set_details(self.lineup, self.item(), "G", "", self.leader)
        self.assert_only_serving_people_told(
            f"The confirmed lineup for {self.service} was edited by Lea Lead."
        )

    def test_an_edit_names_the_editor_with_their_label_tags(self):
        lineups.confirm(self.lineup, self.leader)
        Notification.objects.all().delete()
        lineups.set_details(self.lineup, self.item(), "A", "", self.pastor)
        self.assert_only_serving_people_told(
            f"The confirmed lineup for {self.service} was edited by Pat Pastor (Pastor)."
        )
        self.assertEqual(texts(self.pastor), [])

    def test_the_person_who_caused_it_isnt_told_even_when_assigned(self):
        make_assignment(self.service, self.leader, make_team_tag(), reply="accepted")
        lineups.confirm(self.lineup, self.leader)
        self.assertEqual(texts(self.leader), [])
        self.assertEqual(len(texts(self.accepted)), 1)

    def test_drafts_tell_nobody(self):
        """Team members see nothing of a lineup until it is confirmed."""
        lineups.set_details(self.lineup, self.item(), "G", "", self.leader)
        lineups.confirm(self.lineup, self.leader)
        lineups.reopen(Lineup.objects.get(pk=self.lineup.pk), self.pastor)
        Notification.objects.all().delete()
        lineups.set_details(self.lineup, self.item(), "D", "", self.leader)
        self.assertFalse(Notification.objects.exists())

    def test_repeated_edits_update_one_unread_note(self):
        lineups.confirm(self.lineup, self.leader)
        lineups.set_details(self.lineup, self.item(), "G", "", self.leader)
        lineups.set_details(self.lineup, self.item(), "A", "", self.pastor)
        notes = texts(self.accepted)
        self.assertEqual(len(notes), 2)  # the confirmation and one edit note
        self.assertIn("edited by Pat Pastor (Pastor)", notes[0])
        # Once read, a later edit is a new note.
        mark_all_read(self.accepted)
        lineups.set_details(self.lineup, self.item(), "B", "", self.pastor)
        self.assertEqual(len(texts(self.accepted)), 3)

    def test_nothing_for_a_past_or_cancelled_service(self):
        past = make_service(starts_at=timezone.now() - datetime.timedelta(hours=2))
        make_assignment(past, self.accepted, self.part, reply="accepted")
        old = make_lineup(past, [make_song()], confirmed=False)
        lineups.confirm(old, self.leader)
        self.service.is_cancelled = True
        self.service.save()
        Lineup.objects.filter(pk=self.lineup.pk).update(status=Lineup.Status.CONFIRMED)
        lineups.set_details(
            Lineup.objects.get(pk=self.lineup.pk), self.item(), "G", "", self.leader
        )
        self.assertFalse(Notification.objects.exists())

    def test_nothing_while_teams_is_off(self):
        complete_setup(disabled_modules=["teams"])
        lineups.confirm(self.lineup, self.leader)
        self.assertFalse(Notification.objects.exists())


class AssignedNotificationTests(NotificationTestCase):
    def test_a_person_is_told_when_assigned(self):
        newcomer = make_user(role="viewer")
        give_team_tags(newcomer, [self.part])
        rostering.assign(self.service, self.part, newcomer, self.leader)
        self.assertEqual(
            texts(newcomer), [f"You were assigned to Bass guitar at {self.service}."]
        )
        self.assertEqual(
            Notification.objects.get(recipient=newcomer).url,
            reverse("teams:my_schedule"),
        )

    def test_assigning_yourself_tells_nobody(self):
        give_team_tags(self.leader, [self.part])
        rostering.assign(self.service, self.part, self.leader, self.leader)
        self.assertFalse(Notification.objects.exists())

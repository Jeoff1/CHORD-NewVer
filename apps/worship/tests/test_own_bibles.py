"""Bibles a church uploads (decision 0021): who may, turning Bibles on and off,
and choosing one for a theme. Reading the file is in ``test_bible_files.py``."""

from django.test import TestCase
from django.urls import reverse

from apps.accounts import admin_access
from apps.accounts.models import Membership
from apps.audit.models import AuditEvent
from apps.core.testing import (
    complete_setup,
    first_church,
    make_administrator,
    make_assignment,
    make_church,
    make_service,
    make_theme,
    make_user,
)
from apps.worship import bible, editions
from apps.worship.forms import BibleUploadForm
from apps.worship.models import Bible, BibleBook, BibleSettings, Theme

from .test_bible_files import CSV, HEAD, TEXT, foreign_csv, read, upload

SETTINGS = reverse("worship:bible_settings")
UPLOAD = reverse("worship:bible_upload")
DEFAULT_SWITCH = reverse("worship:bible_default_switch")


def switch_url(record):
    return reverse("worship:bible_switch", kwargs={"pk": record.pk})


def delete_url(record):
    return reverse("worship:bible_delete", kwargs={"pk": record.pk})


class OwnBibleTestCase(TestCase):
    def setUp(self):
        complete_setup()
        self.church = first_church()
        self.admin = make_administrator()

    def add(self, name="Ang Biblia", content=None, church=None):
        return editions.add(
            church or self.church, name, read(content or foreign_csv()), self.admin
        )

    def post(self, content=CSV, filename="bible.csv", **data):
        data = {
            "name": "Ang Biblia",
            "free_to_use": "on",
            "file": upload(content, filename),
            **data,
        }
        return self.client.post(
            UPLOAD, {k: v for k, v in data.items() if v is not None}, follow=True
        )

    def switch(self, url, on):
        return self.client.post(url, {"is_active": "on"} if on else {})


class UploadTests(OwnBibleTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_the_admin_uploads_one_and_it_is_on(self):
        page = self.post()
        self.assertRedirects(page, SETTINGS)
        self.assertContains(page, "Ang Biblia was uploaded: 1 book, 3 verses.")
        record = Bible.objects.get()
        self.assertEqual(record.church, self.church)
        self.assertTrue(record.is_active)
        self.assertEqual(record.uploaded_by, self.admin)
        book = record.books.get()
        self.assertEqual((book.code, book.chapter_count), ("JOH", 1))

    def test_the_accepted_files_are_named_under_the_upload(self):
        page = self.client.get(UPLOAD)
        self.assertContains(
            page,
            "Accepted files: CSV, JSON, XML, or VPL (a .txt or .zip from eBible.org). "
            "Up to 15 MB.",
        )
        self.assertContains(page, 'accept=".csv,.json,.xml,.txt,.zip"')
        self.assertContains(page, "We recommend a public domain Bible")
        self.assertContains(page, "check this for you.")

    def test_it_must_be_confirmed_as_free_to_use(self):
        page = self.post(free_to_use=None)
        self.assertContains(page, "Only upload a Bible that is free to use")
        self.assertFalse(Bible.objects.exists())

    def test_a_file_that_cant_be_read_changes_nothing(self):
        self.add("First")
        page = self.post("a,b\n1,2")
        self.assertContains(page, "The first row must name the columns")
        self.assertEqual(Bible.objects.get().name, "First")

    def test_parts_left_out_are_named(self):
        page = self.post("JOH 3:16 x\nFRT 1:1 Preface", "x_vpl.txt")
        self.assertContains(page, "left out: FRT.")

    def test_names_are_unique_in_the_church(self):
        self.post()
        for name in ("ang biblia", " Ang  Biblia ", "world english bible"):
            self.assertContains(
                self.post(name=name), "There is already a Bible with this name."
            )
        self.assertEqual(Bible.objects.count(), 1)
        form = BibleUploadForm(
            {"name": "Ang Biblia", "free_to_use": "on"},
            {"file": upload(CSV)},
            church=make_church("Hope Chapel"),
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_a_church_may_have_several_up_to_a_limit(self):
        for n in range(editions.MAX_BIBLES):
            self.post(name=f"Bible {n}")
        self.assertEqual(Bible.objects.count(), editions.MAX_BIBLES)
        self.assertContains(self.post(name="One more"), "Delete one to upload another")
        self.assertEqual(Bible.objects.count(), editions.MAX_BIBLES)
        self.assertNotContains(self.client.get(SETTINGS), "Upload a Bible")

    def test_the_audit_trail_has_it_without_the_text(self):
        self.post()
        event = AuditEvent.objects.get()
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.changes["Name"], ["", "Ang Biblia"])
        self.assertEqual(event.changes["Confirmed free to use"], ["", "Yes"])
        self.assertNotIn("The verse", str(event.changes))

    def test_deleting_one(self):
        record = self.add()
        page = self.client.post(delete_url(record), follow=True)
        self.assertContains(page, "Ang Biblia was deleted.")
        self.assertFalse(Bible.objects.exists() or BibleBook.objects.exists())
        event = AuditEvent.objects.get(action=AuditEvent.Action.DELETED)
        self.assertEqual(event.changes["Name"], ["Ang Biblia", ""])


class WhoTests(OwnBibleTestCase):
    """Only the Administrator; Schedulers keep the books setting."""

    def test_nobody_else_uploads_switches_or_deletes(self):
        record = self.add()
        for key in ("scheduler_editor", "scheduler", "editor", "viewer", None):
            self.client.force_login(make_user(role=key))
            with self.subTest(key):
                self.assertEqual(self.client.get(UPLOAD).status_code, 403)
                for url in (
                    UPLOAD,
                    DEFAULT_SWITCH,
                    switch_url(record),
                    delete_url(record),
                ):
                    self.assertEqual(self.client.post(url).status_code, 403)
        record.refresh_from_db()
        self.assertTrue(record.is_active)
        self.assertTrue(BibleSettings.load(self.church).use_default)

    def test_a_scheduler_sees_the_bibles_and_keeps_the_books(self):
        self.add()
        self.client.force_login(make_user(role="scheduler"))
        page = self.client.get(SETTINGS)
        self.assertContains(page, "Ang Biblia")
        self.assertContains(page, "Include the deuterocanonical books")
        self.assertNotContains(page, "Upload a Bible")
        self.assertNotContains(page, DEFAULT_SWITCH)
        self.assertNotContains(page, "Delete")
        self.client.post(SETTINGS, {"include_deuterocanon": "on"})
        settings = BibleSettings.load(self.church)
        self.assertTrue(settings.include_deuterocanon)
        self.assertTrue(settings.use_default)

    def test_an_editor_with_admin_access_may(self):
        editor = make_user(role="editor")
        admin_access.lend(Membership.objects.get(user=editor), self.admin)
        self.client.force_login(editor)
        self.assertContains(self.client.get(SETTINGS), "Upload a Bible")
        self.post()
        self.assertEqual(Bible.objects.get().uploaded_by, editor)

    def test_another_churchs_bible_is_never_found_or_read(self):
        theirs = self.add("Theirs", church=make_church("Hope Chapel"))
        self.client.force_login(self.admin)
        for url in (switch_url(theirs), delete_url(theirs)):
            self.assertEqual(self.client.post(url).status_code, 404)
        self.assertNotContains(self.client.get(SETTINGS), "Theirs")
        self.assertEqual(
            [e.name for e in editions.available(self.church)], [bible.SOURCE]
        )
        answer = self.client.get(
            reverse("worship:scripture_passage"),
            {"scripture": "John 3:16", "bible": theirs.pk},
        )
        self.assertContains(answer, "For God so loved the world")
        self.assertNotContains(answer, "Theirs")


class OnAndOffTests(OwnBibleTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        self.record = self.add()

    def names(self):
        return [edition.name for edition in editions.available(self.church)]

    def test_the_default_can_be_turned_off_and_on_again(self):
        self.switch(DEFAULT_SWITCH, False)
        self.assertEqual(self.names(), ["Ang Biblia"])
        self.switch(DEFAULT_SWITCH, True)
        self.assertEqual(self.names(), [bible.SOURCE, "Ang Biblia"])

    def test_an_uploaded_one_can_be_turned_off_and_on_again(self):
        self.switch(switch_url(self.record), False)
        self.assertEqual(self.names(), [bible.SOURCE])
        self.assertTrue(self.record.books.exists())
        self.switch(switch_url(self.record), True)
        self.assertEqual(self.names(), [bible.SOURCE, "Ang Biblia"])

    def test_all_can_be_off(self):
        self.switch(DEFAULT_SWITCH, False)
        self.switch(switch_url(self.record), False)
        self.assertEqual(self.names(), [])

    def test_each_change_is_in_the_audit_trail_once(self):
        self.switch(DEFAULT_SWITCH, False)
        self.switch(DEFAULT_SWITCH, False)
        self.switch(switch_url(self.record), False)
        events = AuditEvent.objects.filter(action=AuditEvent.Action.CHANGED)
        self.assertEqual(
            [event.changes for event in events.order_by("pk")],
            [{bible.SOURCE: ["On", "Off"]}, {"On": ["Yes", "No"]}],
        )

    def test_the_switch_answers_in_place(self):
        for url, name in (
            (DEFAULT_SWITCH, bible.SOURCE),
            (switch_url(self.record), "Ang Biblia"),
        ):
            answer = self.client.post(url, {}, headers={"HX-Request": "true"})
            self.assertContains(answer, f"{name}: </span>Off")
            self.assertContains(answer, f'hx-post="{url}"')

    def test_a_get_changes_nothing(self):
        for url in (DEFAULT_SWITCH, switch_url(self.record), delete_url(self.record)):
            self.assertEqual(self.client.get(url).status_code, 405)

    def test_each_church_has_its_own(self):
        other = make_church("Hope Chapel")
        self.switch(DEFAULT_SWITCH, False)
        self.assertEqual([e.name for e in editions.available(other)], [bible.SOURCE])


class ReadingTests(OwnBibleTestCase):
    """The uploaded Bible browses and reads as the default one does."""

    def setUp(self):
        super().setUp()
        self.record = self.add()
        self.web, self.own = editions.available(self.church)

    def ref(self, typed, edition=None):
        passage = bible.parse(typed, edition=edition or self.own)
        return passage and (passage.reference(), passage.text())

    def test_its_own_names_and_english_ones_both_work(self):
        corinthians = "1 Mga Taga-Corinto 3:16"
        for typed, expected in (
            ("Juan 3:16", "Juan 3:16"),
            ("juan 3:16", "Juan 3:16"),
            ("John 3:16", "Juan 3:16"),
            ("Jn 3.16", "Juan 3:16"),
            ("1 Mga Taga-Corinto 3:16", corinthians),
            ("1 mga taga corinto 3:16", corinthians),
            ("1cor 3:16", corinthians),
            ("Génesis 1:16", "Génesis 1:16"),
            ("genesis 1:16", "Génesis 1:16"),
            ("gen 1:16", "Génesis 1:16"),
        ):
            with self.subTest(typed):
                self.assertEqual(self.ref(typed), (expected, TEXT))
        self.assertEqual(self.ref("Mga Awit 3")[0], "Mga Awit 3")
        self.assertEqual(self.ref("Psalm 3")[0], "Mga Awit 3")

    def test_a_reference_in_its_language_is_read_with_the_default_too(self):
        reference, text = self.ref("Juan 3:16", self.web)
        self.assertEqual(reference, "John 3:16")
        self.assertIn("For God so loved the world", text)

    def test_what_it_doesnt_have_is_not_found(self):
        for typed in ("Juan 4:1", "Juan 3:99", "Tobit 1:1", "Psalm 151", "Various"):
            self.assertIsNone(self.ref(typed))

    def test_browsing(self):
        def suggest(typed):
            return bible.suggest(typed, edition=self.own)

        self.assertEqual(len(suggest("")), 66)
        self.assertEqual(suggest("")[0], ("Génesis ", "3 chapters"))
        for typed in ("ju", "Jua", "joh"):
            self.assertIn(("Juan ", "3 chapters"), suggest(typed))
        self.assertEqual(suggest("Juan ")[2], ("Juan 3:", "17 verses"))
        verses = suggest("Juan 3:")
        self.assertEqual(verses[0], ("Juan 3", "Whole chapter · 17 verses"))
        self.assertEqual(verses[16], ("Juan 3:16", TEXT))

    def test_a_chapter_the_file_leaves_out_isnt_offered(self):
        part = editions.UploadedEdition(self.add("Part", CSV))
        self.assertEqual(
            bible.suggest("John ", edition=part), [("John 3:", "17 verses")]
        )
        self.assertIsNone(bible.parse("John 1", edition=part))
        self.assertEqual(
            [value for value, _ in bible.suggest("John 3:", edition=part)],
            ["John 3", "John 3:15", "John 3:16", "John 3:17"],
        )

    def test_the_deuterocanonical_books_follow_the_setting(self):
        record = self.add("More", f"{HEAD}Tobit,4,7,Give alms\nJohn,3,16,x")
        more = editions.UploadedEdition(record)
        self.assertIsNone(self.ref("Tobit 4:7", more))
        self.assertEqual([b.code for b in more.books()], ["JOH"])
        self.assertEqual(
            bible.passage_text("Tob 4:7", deuterocanon=True, edition=more), "Give alms"
        )


class ThemeTests(OwnBibleTestCase):
    def setUp(self):
        super().setUp()
        self.record = self.add()
        self.service = make_service()
        self.url = reverse(
            "worship:theme", kwargs={"public_id": self.service.public_id}
        )
        self.client.force_login(make_user(role="scheduler"))

    def off(self, *, default=False, own=False):
        BibleSettings.load(self.church)
        BibleSettings.objects.filter(church=self.church).update(use_default=not default)
        Bible.objects.update(is_active=not own)

    def save(self, **data):
        answer = self.client.post(
            self.url, {"title": "Love", "scripture": "John 3:16", "notes": "", **data}
        )
        self.assertEqual(answer.status_code, 302)
        return Theme.objects.get()

    def card(self):
        return self.client.get(
            reverse("worship:service", kwargs={"public_id": self.service.public_id})
        )

    def test_a_dropdown_only_when_there_is_a_choice(self):
        page = self.client.get(self.url)
        self.assertContains(page, 'id="id_bible"')
        self.assertContains(page, ">Ang Biblia</option>")
        self.assertContains(page, f">{bible.SOURCE}</option>")
        for off in ({"default": True}, {"own": True}):
            self.off(**off)
            page = self.client.get(self.url)
            self.assertNotContains(page, 'id="id_bible"')
            self.assertContains(page, "data-scripture-input")

    def test_the_picked_bible_is_kept_and_read(self):
        theme = self.save(bible=self.record.pk)
        self.assertEqual(theme.bible, self.record)
        self.assertEqual(theme.scripture_text, TEXT)
        page = self.card()
        self.assertContains(page, "Read Juan 3:16")
        self.assertContains(page, "gayon na lamang ang pagsinta")
        self.assertContains(page, "· Ang Biblia")
        self.assertContains(
            self.client.get(self.url), f'value="{self.record.pk}" selected'
        )
        theme = self.save(bible="default")
        self.assertIsNone(theme.bible)
        self.assertIn("For God so loved the world", theme.scripture_text)

    def test_the_audit_trail_names_the_bible(self):
        self.save(bible=self.record.pk)
        event = AuditEvent.objects.get(changes__has_key="Main scripture")
        self.assertEqual(event.changes["Bible"], ["", "Ang Biblia"])

    def test_any_other_choice_is_refused(self):
        theirs = self.add("Theirs", church=make_church("Hope Chapel"))
        for value in (theirs.pk, "99999", "x"):
            answer = self.client.post(
                self.url, {"title": "Love", "scripture": "John 3:16", "bible": value}
            )
            self.assertContains(answer, "Select a valid choice")
        self.assertFalse(Theme.objects.exists())

    def test_the_only_one_on_is_used_without_asking(self):
        self.off(default=True)
        self.assertEqual(self.save().scripture_text, TEXT)
        self.assertContains(self.card(), "Read Juan 3:16")

    def test_old_themes_show_the_words_of_the_bible_used_now(self):
        self.save(bible="default")
        self.assertContains(self.card(), "For God so loved the world")
        self.off(default=True)
        page = self.card()
        self.assertContains(page, "John 3:16")
        self.assertContains(page, "Read Juan 3:16")
        self.assertNotContains(page, "For God so loved the world")

    def test_a_theme_goes_back_to_its_bible_when_it_is_on_again(self):
        self.save(bible=self.record.pk)
        self.off(own=True)
        self.assertContains(self.card(), "For God so loved the world")
        self.off()
        self.assertContains(self.card(), "Read Juan 3:16")

    def test_deleting_its_bible_keeps_the_theme(self):
        self.save(bible=self.record.pk, scripture="Juan 3:16")
        self.record.delete()
        theme = Theme.objects.get()
        self.assertIsNone(theme.bible_id)
        self.assertEqual(theme.scripture, "Juan 3:16")
        self.assertContains(self.card(), "Juan 3:16")

    def test_with_all_off_the_reference_is_typed_and_no_passage_shows(self):
        self.off(default=True, own=True)
        page = self.client.get(self.url)
        self.assertContains(page, 'name="scripture"')
        self.assertNotContains(page, "data-scripture-input")
        theme = self.save()
        self.assertEqual((theme.scripture, theme.scripture_text), ("John 3:16", ""))
        page = self.card()
        self.assertContains(page, "John 3:16")
        self.assertNotContains(page, "Read John 3:16")
        self.assertNotContains(page, "Not found in the Bible")
        for name in ("scripture_suggest", "scripture_passage"):
            answer = self.client.get(
                reverse(f"worship:{name}"), {"scripture": "John 3:16"}
            )
            self.assertEqual(answer.status_code, 200)
            self.assertNotContains(answer, "God so loved")
            self.assertNotContains(answer, "Not found")

    def test_suggestions_and_preview_use_the_picked_bible(self):
        picked = {"bible": self.record.pk}
        answer = self.client.get(
            reverse("worship:scripture_suggest"), {"scripture": "Jua", **picked}
        )
        self.assertContains(answer, 'data-value="Juan "')
        passage = reverse("worship:scripture_passage")
        answer = self.client.get(passage, {"scripture": "Juan 3:16", **picked})
        self.assertContains(answer, "· Ang Biblia")
        for nonsense in ("99999", "x", ""):
            answer = self.client.get(
                passage, {"scripture": "John 3:16", "bible": nonsense}
            )
            self.assertContains(answer, "God so loved")

    def test_everyone_who_sees_the_theme_reads_the_passage(self):
        make_theme(self.service, scripture="Juan 3:16", bible=self.record)
        viewer = make_user(role="viewer")
        make_assignment(self.service, viewer)
        self.client.force_login(viewer)
        self.assertContains(self.card(), "Read Juan 3:16")

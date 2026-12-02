"""Which Bibles a church uses (decision 0021): the World English Bible that
comes with CHORD, unless the church turned it off, and the Bibles it uploaded
that are on. When more than one is on, the person writing a theme picks one.
With none on, the Main scripture is typed and no passage shows.
"""

from collections import defaultdict
from dataclasses import replace

from django.db import transaction

from apps.audit.models import AuditEvent
from apps.audit.services import record_change

from . import bible
from .models import Bible, BibleBook, BibleSettings

# Enough for a church's languages, without filling the database.
MAX_BIBLES = 10


class UploadedEdition(bible.Edition):
    """A church's own Bible. A book's text is read only when it is needed."""

    def __init__(self, record, other_names=None):
        super().__init__(other_names)
        self.record = record
        self.name = record.name
        self.value = str(record.pk)
        self._books = None
        self._counts = {}
        self._texts = {}

    def book_list(self):
        if self._books is None:
            rows = {
                code: (name, count)
                for code, name, count in self.record.books.values_list(
                    "code", "name", "chapter_count"
                )
            }
            self._books = [
                replace(book, name=rows[book.code][0], aliases=())
                for book in bible.BOOKS
                if book.code in rows
            ]
            self._counts = {code: count for code, (_, count) in rows.items()}
        return self._books

    def chapter_count(self, book):
        self.book_list()
        return self._counts[book.code]

    def chapters(self, book):
        if book.code not in self._texts:
            self._texts[book.code] = self.record.books.values_list(
                "chapters", flat=True
            ).get(code=book.code)
        return self._texts[book.code]


def _book_names(church):
    """What the church's own Bibles call each book, on or off, so a reference
    written with one is still read with another."""
    names = defaultdict(list)
    for code, name in (
        BibleBook.objects.for_church(church).values_list("code", "name").distinct()
    ):
        names[code].append(name)
    return dict(names)


def available(church):
    """The Bibles that are on: the one that comes with CHORD first."""
    if church is None:
        return []
    names = _book_names(church)
    found = []
    if BibleSettings.load(church).use_default:
        found.append(bible.ShippedEdition(names) if names else bible.WEB)
    for record in Bible.objects.for_church(church).filter(is_active=True):
        found.append(UploadedEdition(record, names))
    return found


def pick(found, value):
    """The Bible of ``found`` that ``value`` names, else the first, or None."""
    return next((e for e in found if e.value == value), found[0] if found else None)


def value_of(bible_id):
    """How a theme's ``bible_id`` is written in a form: none means the Bible
    that comes with CHORD."""
    return str(bible_id) if bible_id else bible.WEB.value


def for_theme(theme, church):
    """The Bible ``theme`` is read with, or None. One that was turned off or
    deleted gives way to the first that is on."""
    return pick(available(church), value_of(theme.bible_id))


@transaction.atomic
def add(church, name, contents, user):
    """Keep an uploaded Bible (``contents`` from ``bible.files.read``)."""
    record = Bible.objects.create(
        church=church,
        name=name,
        book_count=len(contents.books),
        verse_count=contents.verse_count,
        uploaded_by=user,
    )
    BibleBook.objects.bulk_create(
        BibleBook(
            bible=record,
            code=book.code,
            name=book.name,
            chapter_count=sum(1 for verses in book.chapters if verses),
            chapters=book.chapters,
        )
        for book in contents.books
    )
    record_change(
        user,
        record,
        AuditEvent.Action.CREATED,
        {
            "Name": ["", name],
            "Books": ["", str(record.book_count)],
            "Verses": ["", str(record.verse_count)],
            "Confirmed free to use": ["", "Yes"],
        },
    )
    return record

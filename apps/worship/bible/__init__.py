"""The Bible CHORD ships with (Phase 9C): book names, references and the
text of the World English Bible, which is in the public domain.

Used for the theme's Main scripture: suggestions while the pastor types,
a preview of the passage, and the passage's text, which song suggestions
read with the rest of the theme. The text is kept exactly as published
(``data/README.md``).

Which books are offered is church practice, never identity (decision
0001): the 66 books shared by every church's Bible always, and the
deuterocanonical books when the church's Bible settings include them.

A church may also upload Bibles of its own (decision 0021). Each is an
``Edition``, as the World English Bible is (``WEB``): everything here works
the same for both. ``apps/worship/editions.py`` says which a church uses.
"""

import functools
import gzip
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data" / "web.json.gz"
SOURCE = "World English Bible"
MAX_VERSES = 80  # shown and read for one passage; a long one is cut here
SUGGESTIONS = 8


@dataclass(frozen=True)
class Book:
    code: str
    name: str
    aliases: tuple = ()
    deuterocanonical: bool = False


def _book(code, name, *aliases):
    return Book(code, name, aliases)


def _deutero(code, name, *aliases):
    return Book(code, name, aliases, deuterocanonical=True)


BOOKS = (
    _book("GEN", "Genesis", "gen", "ge", "gn"),
    _book("EXO", "Exodus", "exo", "ex", "exod"),
    _book("LEV", "Leviticus", "lev", "le", "lv"),
    _book("NUM", "Numbers", "num", "nu", "nm", "nb"),
    _book("DEU", "Deuteronomy", "deut", "deu", "dt"),
    _book("JOS", "Joshua", "josh", "jos", "jsh"),
    _book("JDG", "Judges", "judg", "jdg", "jg", "jdgs"),
    _book("RUT", "Ruth", "rut", "ru", "rth"),
    _book("1SA", "1 Samuel", "1 sam", "1 sa", "1 sm"),
    _book("2SA", "2 Samuel", "2 sam", "2 sa", "2 sm"),
    _book("1KI", "1 Kings", "1 kgs", "1 ki", "1 kin"),
    _book("2KI", "2 Kings", "2 kgs", "2 ki", "2 kin"),
    _book("1CH", "1 Chronicles", "1 chr", "1 chron", "1 ch"),
    _book("2CH", "2 Chronicles", "2 chr", "2 chron", "2 ch"),
    _book("EZR", "Ezra", "ezr"),
    _book("NEH", "Nehemiah", "neh", "ne"),
    _book("EST", "Esther", "esth", "est", "es"),
    _book("JOB", "Job", "jb"),
    _book("PSA", "Psalms", "psalm", "ps", "psa", "pss", "psm"),
    _book("PRO", "Proverbs", "prov", "pro", "prv", "pr"),
    _book("ECC", "Ecclesiastes", "eccl", "ecc", "ec", "qoh", "qoheleth"),
    _book(
        "SOL",
        "Song of Songs",
        "song",
        "sos",
        "so",
        "song of solomon",
        "canticles",
        "cant",
    ),
    _book("ISA", "Isaiah", "isa", "is"),
    _book("JER", "Jeremiah", "jer", "je", "jr"),
    _book("LAM", "Lamentations", "lam", "la"),
    _book("EZE", "Ezekiel", "ezek", "eze", "ezk"),
    _book("DAN", "Daniel", "dan", "da", "dn"),
    _book("HOS", "Hosea", "hos", "ho"),
    _book("JOE", "Joel", "joe", "jl"),
    _book("AMO", "Amos", "amo", "am"),
    _book("OBA", "Obadiah", "obad", "oba", "ob"),
    _book("JON", "Jonah", "jon", "jnh"),
    _book("MIC", "Micah", "mic", "mc"),
    _book("NAH", "Nahum", "nah", "na"),
    _book("HAB", "Habakkuk", "hab", "hb"),
    _book("ZEP", "Zephaniah", "zeph", "zep", "zp"),
    _book("HAG", "Haggai", "hag", "hg"),
    _book("ZEC", "Zechariah", "zech", "zec", "zc"),
    _book("MAL", "Malachi", "mal", "ml"),
    _deutero("TOB", "Tobit", "tob", "tb"),
    _deutero("JDT", "Judith", "jdt", "jdth"),
    _deutero("ESG", "Esther (Greek)", "esg", "greek esther", "additions to esther"),
    _deutero("WIS", "Wisdom of Solomon", "wisdom", "wis", "ws"),
    _deutero("SIR", "Sirach", "sir", "ecclesiasticus", "ecclus"),
    _deutero("BAR", "Baruch", "bar"),
    _deutero("1MA", "1 Maccabees", "1 macc", "1 mac", "1 ma"),
    _deutero("2MA", "2 Maccabees", "2 macc", "2 mac", "2 ma"),
    _deutero("1ES", "1 Esdras", "1 esd"),
    _deutero("PRM", "Prayer of Manasseh", "pr man", "prayer of manasses", "man"),
    _deutero("PSX", "Psalm 151", "ps151"),
    _deutero("3MA", "3 Maccabees", "3 macc", "3 mac", "3 ma"),
    _deutero("4ES", "2 Esdras", "2 esd", "4 ezra"),
    _deutero("4MA", "4 Maccabees", "4 macc", "4 mac", "4 ma"),
    _deutero("DNG", "Daniel (Greek)", "dng", "greek daniel"),
    _book("MAT", "Matthew", "matt", "mat", "mt"),
    _book("MAR", "Mark", "mrk", "mar", "mk", "mr"),
    _book("LUK", "Luke", "luk", "lk"),
    _book("JOH", "John", "jn", "jhn", "joh"),
    _book("ACT", "Acts", "act", "ac"),
    _book("ROM", "Romans", "rom", "ro", "rm"),
    _book("1CO", "1 Corinthians", "1 cor", "1 co"),
    _book("2CO", "2 Corinthians", "2 cor", "2 co"),
    _book("GAL", "Galatians", "gal", "ga"),
    _book("EPH", "Ephesians", "eph", "ephes"),
    _book("PHI", "Philippians", "phil", "php", "pp"),
    _book("COL", "Colossians", "col"),
    _book("1TH", "1 Thessalonians", "1 thess", "1 thes", "1 th"),
    _book("2TH", "2 Thessalonians", "2 thess", "2 thes", "2 th"),
    _book("1TI", "1 Timothy", "1 tim", "1 ti"),
    _book("2TI", "2 Timothy", "2 tim", "2 ti"),
    _book("TIT", "Titus", "tit"),
    _book("PHM", "Philemon", "philem", "phm", "phlm"),
    _book("HEB", "Hebrews", "heb"),
    _book("JAM", "James", "jas", "jam", "jm"),
    _book("1PE", "1 Peter", "1 pet", "1 pe", "1 pt"),
    _book("2PE", "2 Peter", "2 pet", "2 pe", "2 pt"),
    _book("1JO", "1 John", "1 jn", "1 jhn", "1 joh", "1 jo"),
    _book("2JO", "2 John", "2 jn", "2 jhn", "2 joh", "2 jo"),
    _book("3JO", "3 John", "3 jn", "3 jhn", "3 joh", "3 jo"),
    _book("JUD", "Jude", "jud", "jde"),
    _book("REV", "Revelation", "rev", "re", "apocalypse", "revelations"),
)

_ORDINALS = {
    "i": "1",
    "ii": "2",
    "iii": "3",
    "iv": "4",
    "first": "1",
    "second": "2",
    "third": "3",
    "fourth": "4",
    "1st": "1",
    "2nd": "2",
    "3rd": "3",
    "4th": "4",
}


def normalise(text):
    """Lower case and without accents, "John 3.16" as "john 3:16", "I Cor" or
    "1cor" as "1 cor", no dots or brackets, single spaces, en dashes as
    hyphens, and a hyphen within a name ("Taga-Roma") as a space."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"(\d)\.(\d)", r"\1:\2", text)
    text = re.sub(r"[.()]", " ", text)
    text = re.sub(r"[–—]", "-", text)
    text = re.sub(r"['’ʼ]", "", text)
    text = re.sub(r"(?<=[^\W\d_])-(?=[^\W\d_])", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    first, _, rest = text.partition(" ")
    if first in _ORDINALS and rest and rest[0].isalpha():
        text = f"{_ORDINALS[first]} {rest}"
    return re.sub(r"^([1-5])(?=[^\W\d_])", r"\1 ", text)


def _keys(book):
    return [normalise(book.name), *(normalise(alias) for alias in book.aliases)]


def books(deuterocanon=False):
    """The books CHORD knows, in order."""
    return [b for b in BOOKS if deuterocanon or not b.deuterocanonical]


BOOKS_BY_CODE = {book.code: book for book in BOOKS}


@functools.cache
def _english_keys(code):
    return tuple(_keys(BOOKS_BY_CODE[code]))


@functools.cache
def _chapters():
    with gzip.open(DATA, "rt", encoding="utf-8") as data:
        return json.load(data)["books"]


class Edition:
    """A Bible to browse and read. ``value`` names it in a form; its books
    keep the codes of ``BOOKS``, whatever their names.

    ``other_names`` are the names the church's other Bibles give the books
    (``{code: [name, ...]}``), so "Juan 3:16" is still read after changing
    to a Bible in English."""

    name = ""
    value = ""

    def __init__(self, other_names=None):
        self._other_names = other_names or {}
        self._indexes = {}

    def book_list(self):
        """Every book the Bible has, in order."""
        raise NotImplementedError

    def chapters(self, book):
        """The book's chapters, each a list of its verses' text ("" for a
        verse number the source skips)."""
        raise NotImplementedError

    def chapter_count(self, book):
        return len(self.chapters(book))

    def books(self, deuterocanon=False):
        """The books offered, in order."""
        return [b for b in self.book_list() if deuterocanon or not b.deuterocanonical]

    def keys(self, book):
        """What may be typed for the book: its own name here, its names in
        English, then those of the church's other Bibles."""
        found = [*_keys(book), *_english_keys(book.code)]
        found += [normalise(name) for name in self._other_names.get(book.code, ())]
        return list(dict.fromkeys(found))

    def index(self, deuterocanon):
        """``{typed name: book}``. When two books share a name, a book's name
        in this Bible wins, then the names in English."""
        if deuterocanon not in self._indexes:
            offered = self.books(deuterocanon)
            index = {}
            for names in (
                _keys,
                lambda book: _english_keys(book.code),
                lambda book: map(normalise, self._other_names.get(book.code, ())),
            ):
                for book in offered:
                    for key in names(book):
                        index.setdefault(key, book)
            self._indexes[deuterocanon] = index
        return self._indexes[deuterocanon]


class ShippedEdition(Edition):
    """The World English Bible, which comes with CHORD."""

    name = SOURCE
    value = "default"

    def book_list(self):
        return BOOKS

    def chapters(self, book):
        return _chapters()[book.code]


WEB = ShippedEdition()


def chapter_name(book, single=True):
    """The book's name before one chapter's number: "Psalm 23", not
    "Psalms 23"."""
    return "Psalm" if book.name == "Psalms" and single else book.name


def chapters(book):
    """The book's chapters in the World English Bible."""
    return WEB.chapters(book)


@dataclass(frozen=True)
class Passage:
    edition: Edition
    book: Book
    chapter: int
    verse: int | None = None  # None: whole chapters
    end_chapter: int | None = None
    end_verse: int | None = None

    def reference(self):
        single = self.end_chapter in (None, self.chapter)
        start = f"{chapter_name(self.book, single)} {self.chapter}"
        if self.verse is None:
            if self.end_chapter and self.end_chapter != self.chapter:
                return f"{start}-{self.end_chapter}"
            return start
        start += f":{self.verse}"
        if self.end_verse is None:
            return start
        if self.end_chapter and self.end_chapter != self.chapter:
            return f"{start}-{self.end_chapter}:{self.end_verse}"
        return f"{start}-{self.end_verse}" if self.end_verse != self.verse else start

    def verses(self):
        """(chapter, verse, text) for each verse, at most ``MAX_VERSES``."""
        found = []
        all_chapters = self.edition.chapters(self.book)
        last_chapter = self.end_chapter or self.chapter
        for chapter in range(self.chapter, last_chapter + 1):
            texts = all_chapters[chapter - 1]
            first = self.verse if (self.verse and chapter == self.chapter) else 1
            last = len(texts)
            if chapter == last_chapter and self.end_verse:
                last = self.end_verse
            elif chapter == self.chapter and self.verse and self.end_verse is None:
                last = self.verse
            for number in range(first, last + 1):
                text = texts[number - 1]
                if text:
                    found.append((chapter, number, text))
                if len(found) >= MAX_VERSES:
                    return found
        return found

    def is_cut(self):
        return len(self.verses()) >= MAX_VERSES

    def text(self):
        return " ".join(text for _, _, text in self.verses())


_SPLIT = re.compile(r"^(?P<book>(?:[1-5] ?)?[^\W\d_][^\d:]*?) ?(?P<rest>\d[\d: -]*)?$")
_FULL = re.compile(
    r"^(?P<c1>\d+)(?: ?: ?(?P<v1>\d+))?"
    r"(?: ?- ?(?:(?P<c2>\d+) ?: ?(?P<v2>\d+)|(?P<n2>\d+)))?$"
)


def _valid(passage):
    """``passage`` when its numbers exist in the book, otherwise None."""
    all_chapters = passage.edition.chapters(passage.book)

    def has(chapter, verse=None):
        if not 1 <= chapter <= len(all_chapters) or not all_chapters[chapter - 1]:
            return False
        return verse is None or 1 <= verse <= len(all_chapters[chapter - 1])

    end_chapter = passage.end_chapter or passage.chapter
    if not has(passage.chapter, passage.verse) or not has(
        end_chapter, passage.end_verse
    ):
        return None
    start = (passage.chapter, passage.verse or 0)
    if (end_chapter, passage.end_verse or start[1]) < start:
        return None
    return passage


def _passage(edition, book, rest):
    match = _FULL.match(rest.strip())
    if not match:
        return None
    c1, v1 = int(match["c1"]), match["v1"] and int(match["v1"])
    # "Psalm 151" is its own book where it is offered.
    if book.code == "PSA" and c1 == 151:
        last = next((b for b in edition.book_list() if b.code == "PSX"), None)
        if last is None:
            return None
        book, c1 = last, 1
    if match["c2"]:
        if not v1:
            return None
        passage = Passage(edition, book, c1, v1, int(match["c2"]), int(match["v2"]))
    elif match["n2"]:
        n2 = int(match["n2"])
        passage = (
            Passage(edition, book, c1, v1, c1, n2)
            if v1
            else Passage(edition, book, c1, None, n2)
        )
    else:
        passage = Passage(edition, book, c1, v1 or None)
    return _valid(passage)


def parse(reference, *, deuterocanon=False, edition=WEB):
    """The passage ``reference`` names, or None when it isn't one ("John
    3:16", "Jn 3:16-18", "1 Cor 13", "Psalm 23", "Rom 8:28-9:2")."""
    # "John 3:" (a chapter picked, its verses not yet) names the chapter.
    match = _SPLIT.match(normalise(reference or "").rstrip(": "))
    if not match or not match["rest"]:
        return None
    book = edition.index(deuterocanon).get(match["book"].strip())
    if book is None:
        return None
    passage = _passage(edition, book, match["rest"])
    if passage and passage.book.deuterocanonical and not deuterocanon:
        return None
    return passage


def passage_text(reference, *, deuterocanon=False, edition=WEB):
    """The text of the passage ``reference`` names ("" when it names none)."""
    passage = parse(reference, deuterocanon=deuterocanon, edition=edition)
    return passage.text() if passage else ""


def _snippet(text, length=70):
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


def _completions(edition, book, rest):
    """Suggestions within ``book`` for the numbers typed so far."""
    rest = rest.strip()
    if "-" in rest:
        passage = _passage(edition, book, rest)
        return [(passage.reference(), _snippet(passage.text()))] if passage else []
    chapter_text, colon, verse_text = rest.partition(":")
    chapter_text, verse_text = chapter_text.strip(), verse_text.strip()
    all_chapters = edition.chapters(book)
    if not colon:
        return _chapter_options(edition, book, chapter_text)
    chapter = int(chapter_text)
    if not 1 <= chapter <= len(all_chapters):
        return []
    texts = all_chapters[chapter - 1]
    if not texts:
        return []
    whole = (
        # "John 3:" with no verse yet: the whole chapter can be picked too.
        [(f"{chapter_name(book)} {chapter}", f"Whole chapter · {len(texts)} verses")]
        if not verse_text
        else []
    )
    return whole + [
        (f"{chapter_name(book)} {chapter}:{n}", _snippet(texts[n - 1]))
        for n in range(1, len(texts) + 1)
        if str(n).startswith(verse_text) and texts[n - 1]
    ]


def _chapter_options(edition, book, typed=""):
    """The book's chapters starting with ``typed``. Each value ends in ":",
    so picking one goes on to its verses."""
    all_chapters = edition.chapters(book)
    return [
        (f"{chapter_name(book)} {n}:", f"{len(all_chapters[n - 1])} verses")
        for n in range(1, len(all_chapters) + 1)
        if str(n).startswith(typed) and all_chapters[n - 1]
    ]


def _book_option(edition, book):
    return (f"{book.name} ", f"{edition.chapter_count(book)} chapters")


def suggest(query, *, deuterocanon=False, edition=WEB):
    """(value, description) pairs for what the pastor has typed, to browse
    the Bible: every book when nothing is typed; books by name or
    abbreviation; a book's chapters once its name is followed by a space
    ("John "); a chapter's verses once it ends in ":" ("John 3:"). Only
    numbers typed after a name that fits several books ("jo 3") are kept to
    ``SUGGESTIONS``."""
    query = query or ""
    if not query.strip():
        return [_book_option(edition, book) for book in edition.books(deuterocanon)]
    match = _SPLIT.match(normalise(query))
    if not match:
        return []
    typed, rest = match["book"].strip(), match["rest"]
    exact = edition.index(deuterocanon).get(typed)
    if not rest and exact and query[-1].isspace():
        # A picked book ("John "): its chapters.
        return _chapter_options(edition, exact)
    starting = [
        book
        for book in edition.books(deuterocanon)
        if book != exact and any(key.startswith(typed) for key in edition.keys(book))
    ]
    if not rest:
        # "phil": Philippians (its abbreviation) first, then Philemon.
        candidates = [exact, *starting] if exact else starting
        return [_book_option(edition, book) for book in candidates]
    if exact:
        # With numbers, an exact book name means that book alone.
        return _completions(edition, exact, rest)
    # Otherwise each book's best match first ("jo 3": Joshua 3, Job 3,
    # Joel 3, John 3 ...), then the rest of each book's.
    candidates = starting
    each = [_completions(edition, book, rest) for book in candidates[:SUGGESTIONS]]
    found = []
    for rank in range(SUGGESTIONS):
        found.extend(options[rank] for options in each if rank < len(options))
    return found[:SUGGESTIONS]

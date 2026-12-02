"""Reading the Bible file a church uploads (decision 0021).

Accepted: CSV, JSON, XML, and eBible.org's VPL ("verse per line": a .txt, or
the .zip it is downloaded in). A .zip may also hold one CSV, JSON or XML
file. Only the text of the verses is kept; the file itself isn't.

The file comes from a person, so nothing in it is trusted: its size, unpacked
size, and numbers of chapters and verses are limited, XML may not declare
entities, and every problem becomes a ``ValidationError`` that says what to
do. Nothing is ever fetched, and nothing from the file is logged.
"""

import csv
import io
import json
import re
import unicodedata
import zipfile
import zlib
from dataclasses import dataclass, field
from xml.parsers import expat

from django.core.exceptions import ValidationError

from . import BOOKS, BOOKS_BY_CODE, books, normalise

MAX_BYTES = 15 * 1024 * 1024
MAX_UNPACKED = 40 * 1024 * 1024
MAX_CHAPTERS = 200
MAX_VERSES = 250
MAX_TOTAL_VERSES = 60_000
MAX_TEXT = 4_000
MAX_NAME = 60
# More verses than this given twice, and the file holds more than one Bible.
MAX_REPEATS = 200

EXTENSIONS = (".csv", ".json", ".xml", ".txt", ".zip")
ACCEPTED = "CSV, JSON, XML, or VPL (a .txt or .zip from eBible.org)"

# Codes other formats use for a book (USFM, OSIS), besides ``BOOKS``' own
# names and abbreviations.
OTHER_CODES = {
    "sng": "SOL",
    "ezk": "EZE",
    "jol": "JOE",
    "nam": "NAH",
    "mrk": "MAR",
    "jhn": "JOH",
    "php": "PHI",
    "jas": "JAM",
    "1 jn": "1JO",
    "2 jn": "2JO",
    "3 jn": "3JO",
    "man": "PRM",
    "prman": "PRM",
    "ps2": "PSX",
    "addps": "PSX",
    "2 es": "4ES",
    "addesth": "ESG",
    "esthgr": "ESG",
    "dag": "DNG",
    "dangr": "DNG",
    "acts of the apostles": "ACT",
    "revelation of john": "REV",
    "the revelation": "REV",
    "song of songs": "SOL",
}
# Parts of some files that aren't books of ``BOOKS``: front matter, notes, and
# additions CHORD has no place for. They are left out, and the person is told.
NOT_BOOKS = frozenset(
    "frt int bak oth cnc glo tdx ndx xxa xxb xxc xxd xxe xxf xxg lje s3y sus bel "
    "lao oda eno jub eza 5ez 6ez pss rep 4ba 2ba lba dan3 epjer sgthree".split()
)
SHARED = books()  # the 66, in the order their numbers follow


@dataclass
class ReadBook:
    code: str
    name: str
    chapters: list  # each a list of its verses' text


@dataclass
class ReadBible:
    books: list
    left_out: list = field(default_factory=list)

    @property
    def verse_count(self):
        return sum(
            1 for book in self.books for verses in book.chapters for v in verses if v
        )


def read(upload):
    """The Bible in an uploaded file. Raises ``ValidationError``."""
    name = (upload.name or "").lower()
    if not name.endswith(EXTENSIONS):
        raise ValidationError(f"Choose one of these files: {ACCEPTED}.")
    if upload.size > MAX_BYTES:
        raise ValidationError("The file must be 15 MB or smaller.")
    upload.seek(0)
    data = upload.read(MAX_BYTES + 1)
    if name.endswith(".zip"):
        name, data = _unzip(data)
    reader = {".csv": _csv, ".json": _json, ".xml": _xml, ".txt": _vpl}[
        "." + name.rsplit(".", 1)[-1]
    ]
    verses = _Verses()
    reader(data, verses)
    return _finish(verses)


def _unzip(data):
    """``(name, contents)`` of the Bible in a .zip: the VPL text first."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = [
                m
                for m in archive.infolist()
                if not m.is_dir()
                and not m.filename.startswith("__MACOSX")
                and m.filename.lower().endswith(EXTENSIONS[:-1])
            ]
            members.sort(key=lambda m: _preference(m.filename.lower()))
            if not members:
                raise ValidationError(
                    "The .zip holds no Bible file. It needs one of these inside: "
                    "VPL (.txt), CSV, JSON or XML."
                )
            member = members[0]
            with archive.open(member) as file:
                contents = file.read(MAX_UNPACKED + 1)
    except zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, OSError:
        # RuntimeError: locked with a password.
        raise ValidationError(
            "The .zip couldn't be opened. It may be damaged or locked with a password."
        ) from None
    if len(contents) > MAX_UNPACKED:
        raise ValidationError("The file inside the .zip is too big.")
    return member.filename.lower(), contents


def _preference(name):
    if name.endswith("_vpl.txt"):
        return 0
    return {".csv": 1, ".json": 2, ".xml": 3, ".txt": 4}["." + name.rsplit(".", 1)[-1]]


# --- The verses of a file ---------------------------------------------------


_TAG = re.compile(r"</?[a-zA-Z][^<>]{0,200}>")


def _clean(text):
    """One line of text, without markup or characters that can't be kept."""
    text = _TAG.sub("", str(text))
    text = "".join(
        c if unicodedata.category(c) not in ("Cc", "Cs") else " " for c in text
    )
    return " ".join(text.split())


def _capital(text):
    return text[:1].upper() + text[1:]


def _number(value):
    """The number ``value`` starts with ("3", 3, "16-17", "16a"), or None."""
    if isinstance(value, bool) or value is None:
        return None
    match = re.match(r"\s*(\d{1,4})(?!\d)", str(value))
    return int(match[1]) if match else None


class _Verses:
    """The verses found so far, by book as the file names it."""

    def __init__(self):
        self.books = {}  # label -> {"name": str, "number": int|None, "chapters": {}}
        self.total = 0
        self.repeats = 0

    def add(self, label, chapter, verse, text, *, name="", number=None, where=""):
        label, name = _clean(label), _clean(name)
        if not label and not name and number is None:
            raise ValidationError(_capital(f"{where}the book is missing."))
        chapter_number, verse_number = _number(chapter), _number(verse)
        if chapter_number is None or verse_number is None:
            part, value = (
                ("chapter", chapter) if chapter_number is None else ("verse", verse)
            )
            raise ValidationError(
                _capital(f"{where}the {part} “{_clean(value)[:30]}” isn't a number.")
            )
        if chapter_number == 0 or verse_number == 0:
            return  # a heading some files number 0
        if chapter_number > MAX_CHAPTERS or verse_number > MAX_VERSES:
            raise ValidationError(
                _capital(
                    f"{where}{label or name} {chapter_number}:{verse_number} isn't a "
                    "verse of the Bible."
                )
            )
        key = (normalise(label), normalise(name), number)
        book = self.books.setdefault(
            key, {"label": label, "name": name, "number": number, "chapters": {}}
        )
        verses = book["chapters"].setdefault(chapter_number, {})
        text = _clean(text)[:MAX_TEXT]
        if verse_number in verses:
            # "16a" and "16b" are one verse; a whole Bible twice is refused.
            self.repeats += 1
            text = f"{verses[verse_number]} {text}".strip()[:MAX_TEXT]
            if self.repeats > MAX_REPEATS:
                raise ValidationError(
                    "The file gives the same verses more than once. It may hold "
                    "more than one Bible: upload each in its own file."
                )
        else:
            self.total += 1
            if self.total > MAX_TOTAL_VERSES:
                raise ValidationError("The file has more verses than a Bible.")
        verses[verse_number] = text


def _known_code(text):
    """The code of the book ``text`` names in English or by a code."""
    return _code_index().get(normalise(text))


def _book_code(book):
    """The code of a book as the file names it, or None. Beside a name in
    another language, a short form isn't trusted ("jn" is Jonah in some):
    only a code of a known format is."""
    by_name = _known_code(book["name"]) if book["name"] else None
    if by_name or not book["label"]:
        return by_name
    key = normalise(book["label"])
    if book["name"]:
        return _codes().get(key)
    return _known_code(book["label"])


def _codes():
    return {
        **{normalise(book.code): book.code for book in BOOKS},
        **OTHER_CODES,
    }


_index = {}


def _code_index():
    if not _index:
        for book in BOOKS:
            for name in (book.name, *book.aliases):
                _index.setdefault(normalise(name), book.code)
        for key, code in OTHER_CODES.items():
            _index.setdefault(normalise(key), code)
        for book in BOOKS:
            _index.setdefault(normalise(book.code), book.code)
    return _index


def _finish(verses):
    """The books of ``verses`` with CHORD's codes, or why they can't be told."""
    found, left_out, unknown = [], [], []
    labels = list(verses.books.values())
    numbered = _numbers_are_standard(labels)
    for book in labels:
        names = [book["label"], book["name"]]
        code = _book_code(book)
        if code is None and any(normalise(n) in NOT_BOOKS for n in names if n):
            left_out.append(book["name"] or book["label"])
            continue
        if code is None and numbered:
            code = _by_number(book)
        if code is not None and _clashes(code, book, found):
            code = None
        if code is None:
            unknown.append(book)
        found.append([code, book])
    if unknown:
        _name_by_order(found, unknown)
    books_by_code = {}
    for code, book in found:
        into = books_by_code.setdefault(code, {"name": "", "chapters": {}})
        into["name"] = into["name"] or _display_name(code, book)
        for chapter, texts in book["chapters"].items():
            into["chapters"].setdefault(chapter, {}).update(texts)
    _move_psalm_151(books_by_code)
    result = ReadBible(
        [
            ReadBook(
                book.code,
                books_by_code[book.code]["name"],
                _dense(books_by_code[book.code]["chapters"]),
            )
            for book in BOOKS
            if book.code in books_by_code
        ],
        left_out,
    )
    result.books = [book for book in result.books if any(map(any, book.chapters))]
    if not result.verse_count:
        raise ValidationError(
            "No verses were found in the file. See what each kind of file needs, below."
        )
    return result


def _clashes(code, book, found):
    """Whether another book of the file is already ``code``, with the same
    chapters: one of the two names means another book."""
    return any(
        other == code and book["chapters"].keys() & each["chapters"].keys()
        for other, each in found
    )


def _numbers_are_standard(labels):
    """Whether the file numbers its books 1 (Genesis) to 66 (Revelation): no
    book whose name is known has another number than that."""
    for book in labels:
        number = _label_number(book)
        code = _book_code(book)
        if number is None or code is None:
            continue
        if number <= len(SHARED) and SHARED[number - 1].code != code:
            return False
    return True


def _label_number(book):
    if book["number"] is not None:
        return book["number"]
    for text in (book["label"], book["name"]):
        if re.fullmatch(r"[0-9]{1,3}", text):
            return int(text)
    return None


def _by_number(book):
    number = _label_number(book)
    if number is None or not 1 <= number <= len(SHARED):
        return None
    return SHARED[number - 1].code


def _name_by_order(found, unknown):
    """Book names in another language: told by their place, when the file has
    exactly the 66 books (or the Old or New Testament) in the usual order."""
    orders = {66: SHARED, 39: SHARED[:39], 27: SHARED[39:]}
    order = orders.get(len(found))
    if order and all(
        code in (None, book.code) for (code, _), book in zip(found, order, strict=True)
    ):
        for entry, book in zip(found, order, strict=True):
            entry[0] = book.code
        return
    names = [(b["name"] or b["label"] or str(b["number"]))[:40] for b in unknown]
    listed = ", ".join(names[:5]) + (" and more" if len(names) > 5 else "")
    raise ValidationError(
        f"CHORD doesn't know these books: {listed}. Use their names in English or "
        "codes such as GEN, or put the 66 books in their usual order."
    )


def _plain(name):
    return " ".join(name.lower().replace(".", " ").split())


def _display_name(code, book):
    """The book's name as the file gives it, or CHORD's when the file has only
    a number, a code or an abbreviation, or one that couldn't be typed back."""
    standard = BOOKS_BY_CODE[code].name
    for name in (book["name"], book["label"]):
        key = normalise(name)
        letters = re.sub(r"[\W\d_]", "", name)
        if (
            not key
            or len(name) > MAX_NAME
            or len(letters) < 3
            or re.search(r"\d", re.sub(r"^[1-5]\b", "", key))
            or ":" in key
        ):
            continue
        short = key in OTHER_CODES or key == normalise(code)
        known = _code_index().get(key) == code
        # Accents count here: "Génesis" is a name of its own, "Gen" isn't.
        if short or (known and _plain(standard).startswith(_plain(name))):
            continue
        if known and len(letters) < 4:
            continue  # an abbreviation, such as "1 Thess" or "Jhn"
        return name
    return standard


def _move_psalm_151(books_by_code):
    """Some files keep Psalm 151 as a chapter of Psalms."""
    psalms = books_by_code.get("PSA")
    if psalms and 151 in psalms["chapters"]:
        last = psalms["chapters"].pop(151)
        books_by_code.setdefault(
            "PSX", {"name": BOOKS_BY_CODE["PSX"].name, "chapters": {1: last}}
        )


def _dense(chapters):
    return [
        [chapters[c].get(v, "") for v in range(1, max(chapters[c], default=0) + 1)]
        if c in chapters
        else []
        for c in range(1, max(chapters, default=0) + 1)
    ]


# --- Text files ----------------------------------------------------------------


def _decode(data):
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        encodings = ("utf-16",)
    else:
        encodings = ("utf-8-sig", "cp1252")  # cp1252: saved by Excel on Windows
    for encoding in encodings:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValidationError("The file's text couldn't be read. Save it as UTF-8.")


_VPL_LINE = re.compile(
    r"^(?P<book>\S.{0,60}?)[ \t]+(?P<c>\d{1,3}):(?P<v>\d{1,3}\w{0,2}(?:-\d{1,3})?)"
    r"(?:[ \t]+(?P<text>.*))?$"
)


def _vpl(data, verses):
    """``GEN 1:1 In the beginning ...``, one verse to a line."""
    missed = read_lines = 0
    for line in _decode(data).splitlines():
        line = line.strip("﻿ \t")
        if not line or line.startswith("#"):
            continue
        match = _VPL_LINE.match(line)
        if match is None:
            missed += 1
            continue
        read_lines += 1
        verses.add(match["book"], match["c"], match["v"], match["text"] or "")
    # A title or two is fine; a file mostly of something else isn't VPL.
    if missed > max(10, read_lines // 20):
        raise ValidationError(
            "This .txt file isn't VPL. Each line needs a book, chapter, verse and "
            "text, such as: GEN 1:1 In the beginning..."
        )


# The words a CSV header or a JSON key may use.
FIELDS = {
    "name": ("book_name", "bookname", "book", "name"),
    "label": ("book_code", "code", "book_abbreviation", "abbreviation", "abbrev"),
    "number": ("book_number", "booknumber", "book_id", "bookid", "book_nr", "b"),
    "chapter": ("chapter", "chapter_number", "chapternumber", "chapter_nr", "c"),
    "verse": ("verse", "verse_number", "versenumber", "verse_nr", "v"),
    "text": ("text", "verse_text", "versetext", "content", "scripture", "t"),
}


def _field_names(keys):
    """``{field: key}`` for the keys of a CSV header or a JSON object."""
    plain = {re.sub(r"[\s_-]+", "_", str(k).strip().lower()): k for k in keys}
    return {
        name: next(plain[word] for word in words if word in plain)
        for name, words in FIELDS.items()
        if any(word in plain for word in words)
    }


def _add_row(verses, values, where=""):
    number = values.get("number")
    verses.add(
        values.get("label") or "",
        values.get("chapter"),
        values.get("verse"),
        values.get("text") or "",
        name=values.get("name") or "",
        number=_number(number),
        where=where,
    )


NEEDS = "book, chapter, verse and text"


def _csv(data, verses):
    text = _decode(data)
    first = text.split("\n", 1)[0]
    delimiter = max(",;\t", key=first.count)
    rows = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    columns = None
    try:
        for row in rows:
            if not any(cell.strip() for cell in row):
                continue
            if columns is None:
                columns = _csv_columns(row)
                if columns is not None:
                    continue
                columns = {"name": 0, "chapter": 1, "verse": 2, "text": 3}
                if len(row) < 4 or _number(row[1]) is None or _number(row[2]) is None:
                    raise ValidationError(
                        f"The first row must name the columns: {NEEDS}."
                    )
            values = {k: row[i] for k, i in columns.items() if i < len(row)}
            where = f"line {rows.line_num}: "
            if "text" not in values:
                raise ValidationError(f"Line {rows.line_num} has no text.")
            _add_row(verses, values, where)
    except csv.Error:
        raise ValidationError(
            f"Line {rows.line_num} of the CSV file couldn't be read."
        ) from None


def _csv_columns(row):
    """The place of each column a header row names, or None for no header."""
    places = {cell.strip().lstrip("﻿"): place for place, cell in enumerate(row)}
    columns = {name: places[key] for name, key in _field_names(places).items()}
    has_book = {"name", "label", "number"} & set(columns)
    return (
        columns if has_book and {"chapter", "verse", "text"} <= set(columns) else None
    )


# --- JSON ---------------------------------------------------------------------


def _json(data, verses):
    try:
        content = json.loads(_decode(data))
        _json_bible(content, verses)
    except ValueError, RecursionError:
        raise ValidationError(
            "The JSON file couldn't be read. It may be damaged."
        ) from None
    except TypeError, AttributeError, KeyError, IndexError:
        raise ValidationError(
            f"CHORD doesn't know this JSON. It needs a list of verses with {NEEDS}."
        ) from None


def _json_bible(content, verses):
    if isinstance(content, dict):
        plain = {str(key).lower(): value for key, value in content.items()}
        for key in ("verses", "books", "bible", "data"):
            if isinstance(plain.get(key), list | dict):
                return _json_bible(plain[key], verses)
        # {"Genesis": {"1": {"1": "text"}}}, or CHORD's {"GEN": [["text"]]}
        for name, chapters in content.items():
            if isinstance(chapters, list | dict):
                _json_chapters(verses, {"label": str(name)}, chapters)
        return None
    for entry in content:
        fields = _field_names(entry)
        values = {name: entry[key] for name, key in fields.items()}
        chapters = next(
            (v for k, v in entry.items() if str(k).lower() == "chapters"), None
        )
        if chapters is not None:
            _json_chapters(verses, values, chapters)
        else:
            _add_row(verses, values)
    return None


def _json_chapters(verses, book, chapters):
    """A book's chapters: a list of them or ``{"1": ...}``, each a list of
    verses, ``{"1": "text"}``, or an object with its own ``verses``."""
    for chapter, content in _numbered(chapters, "chapter"):
        if isinstance(content, dict):
            inner = next(
                (v for k, v in content.items() if str(k).lower() == "verses"), None
            )
            content = content if inner is None else inner
        for verse, text in _numbered(content, "verse"):
            if isinstance(text, dict):
                text = text[_field_names(text)["text"]]
            _add_row(
                verses,
                {
                    **{k: v for k, v in book.items() if k != "text"},
                    "chapter": chapter,
                    "verse": verse,
                    "text": text,
                },
            )


def _numbered(content, kind):
    """``(number, value)`` of a list or an object. A list's objects may give
    their own number ("chapter" or "verse"); else it is their place."""
    if isinstance(content, dict):
        yield from content.items()
        return
    for place, value in enumerate(content, start=1):
        number = place
        if isinstance(value, dict):
            key = _field_names(value).get(kind)
            number = value[key] if key is not None else place
        yield number, value


# --- XML ----------------------------------------------------------------------

_BOOK = {"biblebook", "book", "b"}
_CHAPTER = {"chapter", "chap", "c"}
_VERSE = {"vers", "verse", "v"}
# Within a verse, words that aren't its text.
_ASIDE = {"note", "remark", "title", "rdg", "reference", "xref", "caption", "gram"}


class _Refused(Exception):
    pass


class _XmlReader:
    """Reads Zefania, OSIS, OpenSong, Beblia and eBible's VPL XML: books,
    chapters and verses as elements, with their numbers and names in
    attributes. A verse may also be everything between two marks (OSIS)."""

    def __init__(self, verses):
        self.verses = verses
        self.book = None  # (label, name, number)
        self.chapter = None
        self.verse = None  # (label, name, number, chapter, verse)
        self.text = []
        self.marked = False
        self.aside = 0
        self.depth_of_verse = 0

    def start(self, tag, attrs):
        tag = tag.rsplit(":", 1)[-1].lower()
        attrs = {k.rsplit(":", 1)[-1].lower(): v for k, v in attrs.items()}
        if self.aside:
            self.aside += 1
            return
        if self.verse is not None and not self.marked:
            if tag in _ASIDE:
                self.aside = 1
            else:
                self.depth_of_verse += 1
            return
        if tag in _VERSE:
            self._start_verse(attrs)
        elif self.verse is not None and tag in _ASIDE:
            self.aside = 1
        elif tag in _CHAPTER:
            if "eid" not in attrs:
                self.chapter = self._first(
                    attrs, "cnumber", "number", "n", "osisid", "name", "id"
                )
                if self.chapter:
                    self.chapter = self.chapter.rsplit(".", 1)[-1]
        elif tag in _BOOK or (tag == "div" and attrs.get("type") == "book"):
            if self.verse is None:
                self._start_book(attrs)

    @staticmethod
    def _first(attrs, *names):
        return next((attrs[n] for n in names if attrs.get(n)), "")

    def _start_book(self, attrs):
        number = self._first(attrs, "bnumber", "number", "id")
        name = self._first(attrs, "bname", "name", "n", "title")
        label = self._first(attrs, "code", "osisid", "bsname")
        if not label and not name:
            label = self._first(attrs, "id")
        if name.isdigit():
            name, number = "", name
        self.book = (label, name, _number(number) if number.isdigit() else None)
        self.chapter = None

    def _start_verse(self, attrs):
        if "eid" in attrs:
            self._finish_verse()
            return
        osis = (self._first(attrs, "osisid", "sid").split() or [""])[0].split(".")
        if len(osis) == 3:
            label, chapter, verse = osis
            name = self.book[1] if self.book else ""
            found = (label, name, None, chapter, verse)
        elif attrs.get("b") and attrs.get("c") and attrs.get("v"):
            found = (attrs["b"], "", None, attrs["c"], attrs["v"])
        elif self.book is not None:
            verse = self._first(attrs, "vnumber", "number", "n", "name", "id")
            found = (*self.book, self.chapter, verse)
        else:
            return
        self._finish_verse()
        self.verse, self.text = found, []
        self.marked = "sid" in attrs
        self.depth_of_verse = 0

    def end(self, tag):
        if self.aside:
            self.aside -= 1
            return
        if self.verse is None or self.marked:
            return
        if self.depth_of_verse:
            self.depth_of_verse -= 1
        else:
            self._finish_verse()

    def characters(self, data):
        if self.verse is not None and not self.aside:
            self.text.append(data)

    def _finish_verse(self):
        if self.verse is None:
            return
        label, name, number, chapter, verse = self.verse
        self.verse, text = None, "".join(self.text)
        self.verses.add(label, chapter, verse, text, name=name, number=number)


def _xml(data, verses):
    reader = _XmlReader(verses)
    parser = expat.ParserCreate()
    parser.buffer_text = True
    parser.StartElementHandler = reader.start
    parser.EndElementHandler = reader.end
    parser.CharacterDataHandler = reader.characters

    def refuse(*args):
        # Entities can unpack into gigabytes or name files on the server.
        raise _Refused

    parser.EntityDeclHandler = refuse
    try:
        parser.Parse(data, True)
    except _Refused:
        raise ValidationError(
            "This XML file declares entities, which CHORD doesn't accept."
        ) from None
    except expat.ExpatError as error:
        raise ValidationError(
            f"The XML file couldn't be read: it is damaged near line {error.lineno}."
        ) from None
    except ValueError, LookupError:  # an encoding Python doesn't know
        raise ValidationError(
            "The XML file's text couldn't be read. Save it as UTF-8."
        ) from None
    reader._finish_verse()

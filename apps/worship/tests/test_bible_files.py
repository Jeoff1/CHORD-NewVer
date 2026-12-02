"""Reading the Bible file a church uploads (decision 0021). The short texts
here are written for the tests or from the World English Bible (public
domain)."""

import io
import json
import zipfile

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from apps.worship import bible
from apps.worship.bible import files

TEXT = "Sapagka't gayon na lamang ang pagsinta"
CSV = (
    "book,chapter,verse,text\nJohn,3,15,Before it\nJohn,3,16,The verse\nJohn,3,17,After"
)
HEAD = "book,chapter,verse,text\n"
# The same three verses, read: chapters 1 and 2 are left out.
JOHN = {"JOH": [[], [], [*[""] * 14, "Before it", "The verse", "After"]]}


def foreign_names():
    """The 66 books in another language: a few real names, the rest made up."""
    names = [f"Aklat{chr(97 + n // 26)}{chr(97 + n % 26)}" for n in range(66)]
    names[0], names[18], names[42], names[45] = (
        "Génesis",
        "Mga Awit",
        "Juan",
        "1 Mga Taga-Corinto",
    )
    return names


def foreign_csv(names=None):
    """Three chapters of 17 verses in each book; verse 16 is ``TEXT``."""
    lines = []
    for name in names or foreign_names():
        for verse in range(1, 18):
            text = TEXT if verse == 16 else f"Talata {verse}"
            lines += [f"{name},{chapter},{verse},{text}" for chapter in (1, 2, 3)]
    return HEAD + "\n".join(lines)


def upload(content, name="bible.csv"):
    if isinstance(content, str):
        content = content.encode()
    return SimpleUploadedFile(name, content)


def read(content, name="bible.csv"):
    return files.read(upload(content, name))


def texts(contents):
    """``{code: chapters}``."""
    return {book.code: book.chapters for book in contents.books}


def zipped(members):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)
    return data.getvalue()


class AcceptedFileTests(SimpleTestCase):
    """CSV, JSON, XML and VPL, however each names its parts."""

    ROWS = [(15, "Before it"), (16, "The verse"), (17, "After")]
    VPL = "".join(f"JOH 3:{v} {t}\n" for v, t in ROWS)

    def assertJohn(self, cases):
        for name, content in cases.items():
            with self.subTest(name):
                self.assertEqual(texts(read(content, name)), JOHN)

    def test_csv(self):
        self.assertJohn(
            {
                "comma.csv": CSV,
                "semicolon.csv": CSV.replace(",", ";"),
                "no_header.csv": CSV.split("\n", 1)[1],
                "other_words.csv": CSV.replace(
                    HEAD, "Book Name,Chapter Number,Verse,Content\n"
                ),
                "number.csv": CSV.replace("John,", "43,"),
                "code.csv": CSV.replace("John,", "JHN,"),
                "excel.csv": ("﻿" + CSV).encode(),
                "utf16.csv": CSV.encode("utf-16"),
            }
        )

    def test_json(self):
        objects = [
            {"book": "John", "chapter": 3, "verse": v, "text": t} for v, t in self.ROWS
        ]
        verses = [{"verse": v, "text": t} for v, t in self.ROWS]
        chapters = [{"chapter": 3, "verses": verses}]
        self.assertJohn(
            {
                "list.json": json.dumps(objects),
                "verses.json": json.dumps({"name": "x", "verses": objects}),
                "books.json": json.dumps(
                    {"books": [{"name": "John", "chapters": chapters}]}
                ),
                "map.json": json.dumps(
                    {"John": {"3": {str(v): t for v, t in self.ROWS}}}
                ),
                "lists.json": json.dumps({"books": JOHN}),
            }
        )

    def test_xml(self):
        def verses(mark):
            return "".join(mark.format(v=v, t=t) for v, t in self.ROWS)

        self.assertJohn(
            {
                "zefania.xml": '<?xml version="1.0"?><XMLBIBLE><BIBLEBOOK bnumber="43"'
                ' bname="John"><CHAPTER cnumber="3">'
                + verses('<VERS vnumber="{v}">{t}</VERS>')
                + "</CHAPTER></BIBLEBOOK></XMLBIBLE>",
                "osis.xml": '<osis xmlns="http://x"><div type="book" osisID="John">'
                '<chapter osisID="John.3">'
                + verses(
                    '<verse osisID="John.3.{v}">{t}<note>aside <hi>x</hi></note>'
                    "</verse>"
                )
                + "</chapter></div></osis>",
                "osis_marks.xml": '<osis><div type="book" osisID="John"><chapter '
                'sID="John.3" osisID="John.3"/><title>A title</title>'
                + verses(
                    '<p><verse sID="John.3.{v}" osisID="John.3.{v}"/>{t}'
                    '<verse eID="John.3.{v}"/></p> between'
                )
                + '<chapter eID="John.3"/></div></osis>',
                "opensong.xml": '<bible><b n="John"><c n="3">'
                + verses('<v n="{v}">{t}</v>')
                + "</c></b></bible>",
                "beblia.xml": '<bible><book number="43"><chapter number="3">'
                + verses('<verse number="{v}">{t}</verse>')
                + "</chapter></book></bible>",
                "vpl.xml": "<verseFile>"
                + verses('<v b="JHN" c="3" v="{v}">{t}</v>')
                + "</verseFile>",
            }
        )

    def test_vpl_and_zip(self):
        self.assertJohn(
            {
                "vpl.txt": self.VPL,
                "names_vpl.txt": self.VPL.replace("JOH", "John"),
                "eng_vpl.zip": zipped(
                    {"about.htm": "About", "x_vpl.txt": self.VPL, "x.sql": "select"}
                ),
                "one.zip": zipped({"folder/bible.csv": CSV}),
            }
        )

    def test_the_whole_world_english_bible_comes_back_the_same(self):
        lines = [
            f"{book.code} {c}:{v} {text}"
            for book in bible.books(deuterocanon=True)
            for c, verses in enumerate(bible.chapters(book), 1)
            for v, text in enumerate(verses, 1)
            if text
        ]
        contents = read("\n".join(lines), "web_vpl.txt")
        self.assertEqual(len(contents.books), 81)
        self.assertEqual(contents.verse_count, len(lines))
        self.assertEqual(contents.left_out, [])
        for book in contents.books:
            self.assertEqual(book.name, bible.BOOKS_BY_CODE[book.code].name)

    def test_names_in_another_language_are_told_by_their_order(self):
        contents = read(foreign_csv())
        self.assertEqual(
            [b.code for b in contents.books], [b.code for b in bible.books()]
        )
        self.assertEqual([b.name for b in contents.books], foreign_names())

    def test_the_new_testament_alone(self):
        contents = read(foreign_csv(foreign_names()[39:]))
        self.assertEqual(contents.books[0].code, "MAT")
        self.assertEqual(len(contents.books), 27)

    def test_numbers_tell_the_books_and_names_show(self):
        contents = read(
            "book_number,book,chapter,verse,text\n43,Juan,3,16,x\n1,Simula,1,1,y"
        )
        self.assertEqual(
            [(b.code, b.name) for b in contents.books],
            [("GEN", "Simula"), ("JOH", "Juan")],
        )

    def test_a_short_form_in_another_language_is_not_trusted(self):
        # "jn" is John in English, and Jonah in the file's language.
        names = foreign_names()
        rows = [
            {"abbrev": "jn" if n == 31 else f"z{n}", "name": name, "chapters": [["a"]]}
            for n, name in enumerate(names)
        ]
        contents = read(json.dumps(rows), "x.json")
        self.assertEqual(contents.books[31].code, "JON")
        self.assertEqual(contents.books[31].name, names[31])

    def test_abbreviations_show_the_full_name(self):
        for typed in ("Jn", "1 Cor", "Gen", "PHP", "Matt", "ps", "43"):
            with self.subTest(typed):
                book = read(f"{HEAD}{typed},1,1,x").books[0]
                self.assertEqual(book.name, bible.BOOKS_BY_CODE[book.code].name)
        book = read(f"{HEAD}Song of Solomon,1,1,x").books[0]
        self.assertEqual((book.code, book.name), ("SOL", "Song of Solomon"))

    def test_joined_and_split_verses(self):
        contents = read("JOH 3:1a One\nJOH 3:1b two\nJOH 3:2-3 Both\n", "x_vpl.txt")
        self.assertEqual(texts(contents)["JOH"][2], ["One two", "Both"])

    def test_headings_numbered_zero_and_front_matter_are_left_out(self):
        contents = read("PSA 3:0 A psalm\nPSA 3:1 Verse\nFRT 1:1 Preface", "x_vpl.txt")
        self.assertEqual(texts(contents), {"PSA": [[], [], ["Verse"]]})
        self.assertEqual(contents.left_out, ["FRT"])

    def test_psalm_151_is_its_own_book(self):
        contents = read("PSA 150:1 Praise\nPSA 151:1 Last", "x_vpl.txt")
        self.assertEqual(texts(contents)["PSX"], [["Last"]])

    def test_markup_and_stray_characters_are_removed(self):
        text = "In <i>the</i>\u0000 begin\ud800ning\n"
        rows = [{"book": "John", "chapter": 1, "verse": 1, "text": text}]
        contents = read(json.dumps(rows), "x.json")
        self.assertEqual(texts(contents)["JOH"], [["In the begin ning"]])


class RefusedFileTests(SimpleTestCase):
    """Each problem is refused with words that say what to do."""

    def assertRefused(self, content, name, message):
        with self.assertRaises(ValidationError) as caught:
            read(content, name)
        self.assertIn(message, caught.exception.messages[0])

    def test_other_kinds_of_file(self):
        for name in ("bible.pdf", "bible.docx", "bible", "bible.csv.exe"):
            self.assertRefused(CSV, name, "Choose one of these files: CSV, JSON, XML")

    def test_csv(self):
        for content, message in (
            ("", "No verses were found"),
            (HEAD, "No verses were found"),
            ("a,b\n1,2", "The first row must name the columns"),
            (HEAD + "John,three,16,x", "Line 2: the chapter “three”"),
            (HEAD + "John,3,,x", "the verse “” isn't a number"),
            (HEAD + ",3,16,x", "Line 2: the book is missing"),
            (HEAD + "John,3,900,x", "John 3:900 isn't a verse of the Bible"),
            (HEAD + "John,99999999999,1,x", "isn't a number"),
            (HEAD + "Hezekiah,1,1,x", "doesn't know these books: Hezekiah"),
        ):
            with self.subTest(content):
                self.assertRefused(content, "x.csv", message)

    def test_the_other_kinds(self):
        for name, content, message in (
            ("x.txt", "Just a letter.\n" * 30, "This .txt file isn't VPL"),
            ("x.json", "{not json", "couldn't be read"),
            ("x.json", "[" * 100_000, "couldn't be read"),
            ("x.json", "3", "doesn't know this JSON"),
            ("x.json", '["a"]', "doesn't know this JSON"),
            ("x.json", '[{"a": 1}]', "book is missing"),
            ("x.xml", "<bible><b>", "damaged near line 1"),
            ("x.xml", "not xml", "damaged near line 1"),
            ("x.zip", b"not a zip", "couldn't be opened"),
            ("x.zip", zipped({"readme.md": "x"}), "holds no Bible file"),
        ):
            with self.subTest(content[:40]):
                self.assertRefused(content, name, message)

    def test_too_big(self):
        big = upload("x")
        big.size = files.MAX_BYTES + 1
        with self.assertRaisesMessage(ValidationError, "15 MB or smaller"):
            files.read(big)
        bomb = zipped({"x_vpl.txt": b"0" * (files.MAX_UNPACKED + 10)})
        self.assertLess(len(bomb), 1_000_000)
        self.assertRefused(bomb, "x.zip", "too big")

    def test_two_bibles_in_one_file(self):
        twice = foreign_csv() + "\n" + foreign_csv().split("\n", 1)[1]
        self.assertRefused(twice, "x.csv", "more than one Bible")

    def test_xml_that_declares_entities(self):
        bomb = (
            '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "ha"><!ENTITY b "&a;&a;">]>'
            '<bible><b n="John"><c n="3"><v n="16">&b;</v></c></b></bible>'
        )
        outside = bomb.replace('<!ENTITY a "ha">', '<!ENTITY a SYSTEM "file:///x">')
        for content in (bomb, bomb.encode("utf-16"), outside):
            self.assertRefused(content, "x.xml", "declares entities")

    def test_books_the_file_numbers_another_way(self):
        # 17 isn't Esther here, so 18 can't be trusted to be Job.
        self.assertRefused(
            "book_number,book,chapter,verse,text\n17,Tobit,1,1,x\n18,Yudit,1,1,x",
            "x.csv",
            "doesn't know these books: Yudit",
        )

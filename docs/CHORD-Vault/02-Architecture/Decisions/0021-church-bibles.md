---
status: accepted
---

# A church may upload its own Bibles, and turn the default one off

The Administrator uploads Bibles on the Bible settings page and turns each one,
the World English Bible included, on or off. The owner asked for it on
2026-12-03. It changes the decision of 2026-11-26 ([[Design-Decisions]], "Main
scripture from a stored Bible"), which had CHORD's one public-domain Bible only.

- **Who:** `worship.manage_bibles`, the Administrator's alone (and lent with
  Temporary Admin Access, [[0020-temporary-admin-access]]). Schedulers keep the
  deuterocanonical setting and see which Bibles are on.
- **Free to use:** the page recommends a public domain Bible, or one whose
  license lets churches use it. The Administrator must tick "I know this Bible
  is free to use". CHORD can't check it. Everyone who sees a theme can read its
  passage, so a copyrighted Bible would be shown to them all.
- **Files:** CSV, JSON, XML (Zefania, OSIS, OpenSong, Beblia, eBible.org's VPL)
  and VPL (.txt, or eBible.org's .zip), named under the upload. Up to 15 MB.
- **Several per church,** at most 10 (`editions.MAX_BIBLES`). Each can be turned
  off or deleted.
- **More than one on:** the person writing a theme picks one (`Theme.bible`;
  none means the World English Bible). One on: it is used without asking. None
  on: the reference is typed and no passage shows.
- **A theme whose Bible is off or deleted** keeps its reference and shows the
  words of the first Bible that is on. Its stored text for suggestions changes
  the next time it is saved, as with the books setting.
- **Book names** are the file's. English names still work when typing, and so do
  the names of the church's other Bibles.

## Considered Options

- **PDF files.** Verses get mixed up when a PDF is read. Not accepted.
- **Allow copyrighted Bibles with a copyright line.** The owner chose
  free-to-use Bibles only.
- **Keep the uploaded file.** Only the text is needed, so the file isn't kept.
- **One table row per verse.** About 31,000 rows per Bible, when a page reads
  one book. One row per book (`BibleBook.chapters`, JSON) is enough.

## Consequences

- **A file comes from a person, so nothing in it is trusted.** `bible/files.py`
  limits its size, unpacked size, chapters and verses, refuses XML entities, and
  removes markup. A file it can't read changes nothing.
- **A book CHORD can't tell is refused,** never guessed. Short forms in another
  language aren't trusted ("jn" is John in English and Jonah elsewhere). Names
  in another language are told by their order, so the file needs the 66 books,
  or one Testament, in the usual order.
- **Song suggestions read the passage.** The models know English best, so a
  passage in another language helps them less.

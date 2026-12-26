<p align="center">
  <img src="artwork/cover.jpg" alt="Cover of the Anamnesis Edition: C. G. Jung, Psychological Types, translated by H. Godwin Baynes" width="260">
</p>

<h1 align="center">Psychological Types</h1>

<p align="center">
  <em>or The Psychology of Individuation · by C. G. Jung · translated by H. Godwin Baynes · London: Kegan Paul, 1923</em><br>
  An Anamnesis Edition for phones, e-readers and print
</p>

<p align="center">
  <a href="https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.epub"><b>Anamnesis Edition EPUB</b></a> ·
  <a href="https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.pdf"><b>Anamnesis Edition PDF</b></a> ·
  <a href="https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.mobi"><b>Kindle MOBI</b></a><br>
  <a href="https://archive.org/details/psychological_types">Original book (scan)</a> ·
  <a href="https://github.com/djstout/psychological-types/releases">All releases</a>
</p>

---

*Psychological Types* (1921) is where Jung set out the attitudes of introversion and extraversion and the four
functions, thinking, feeling, sensation and intuition. He traces the opposition of the types through the history of
thought, from the early Church and the scholastic quarrel over universals, through Schiller, Nietzsche, Spitteler
and William James, before describing the types themselves and defining the terms of his psychology. H. Godwin
Baynes's translation of 1923 was the first in English. This Anamnesis Edition rebuilds it from a scan, so you can
read it comfortably on a phone or e-reader, or print it.

## Downloads

### The Anamnesis Edition

| File | Description |
|---|---|
| [**EPUB**](https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.epub) | For a phone, tablet or e-reader: Apple Books, KOReader, Kobo, Moon+ Reader, ReadEra, Thorium and others. This is the edition at its best. |
| [**PDF**](https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.pdf) | For a computer, or for printing: 702 pages at 6 × 9 inches, with every link working. |
| [**MOBI**](https://github.com/djstout/psychological-types/releases/latest/download/Psychological.Types.mobi) | For a Kindle: its web browser downloads this file straight to the Kindle (a Kindle's browser will not download an EPUB). It reads like the EPUB. |

### The original book

| File | Description |
|---|---|
| [**The 1923 first impression (scan)**](https://archive.org/details/psychological_types) | The University of Victoria Libraries' copy, scanned for the Internet Archive. |
| [**Later impressions**](https://archive.org/details/psychologicaltyp0000cgju) | The third impression and [the fourth](https://archive.org/details/psychologicaltyp00jung_1) (Brigham Young University), printed from the same plates and read beside it. |

Use them to check anything in this edition.

## Why this edition

*Psychological Types* is not on Project Gutenberg, Standard Ebooks or Faded Page. Otherwise it is free only as scans
with their raw OCR, which lose the italics, run the notes into the text and break the words hyphenated across lines.

## What the edition adds

- **All 307 notes**, tied to their marks and giving their page.
- **The Definitions of Chapter XI**, each term in bold with its number, as in the book.
- **The whole index**, 1,925 entries, with every page number a link.
- **The italics.** None of the readings keeps them. They were recovered by measuring the slant of every word on the
  scan and checked by eye.
- **The book's headings in the Contents**, so you can find your place by them, and the printed page numbers, so "go to
  page" in your reader uses the 1923 pages.
- **A layout that adapts.** Your reader's font, size and day, sepia and dark modes are respected.

## How accurate is it?

No paid OCR was used. The scan was read by the Internet Archive's OCR and Apple Vision, and two later impressions,
printed from the same plates, were read the same two ways beside it. Where the readings differ, the reading most of
them share was taken, and every place that did not settle it was checked on the scan.

- The corrections live in [`scripts/proofreading.py`](scripts/proofreading.py) and the places decided by eye in
  [`scripts/settled.py`](scripts/settled.py), each checked against the scan. The book's few obvious misprints are
  listed in [`proofreading/book-errors.md`](proofreading/book-errors.md).
- The poem of Angelus Silesius (pp. 317–318) and William James's two columns (p. 374), set side by side in the book,
  were set by hand from the scan in [`proofreading/hand.md`](proofreading/hand.md).
- The index was read by seven readings of each line and then checked against the scan, column by column, into
  [`proofreading/index.md`](proofreading/index.md).
- R. F. C. Hull's translation of 1971 in the Collected Works is a different translation and is not used.

A misreading that all the readings share can still slip through. Before you quote the book, check the scan: every
page is marked.

### Found a mistake?

[Open an issue](https://github.com/djstout/psychological-types/issues) with the page number, what the edition says,
and what the scan says. Corrections confirmed against the scan go into the next release.

## Building it yourself

Everything is built from the readings of the scans in `proofreading/readings/` and `original/`, which are never
edited. All corrections live in the scripts and the lists in `proofreading/`, so every change to the text can be
traced.

You'll need Python 3 and Pillow. The PDF needs [WeasyPrint](https://weasyprint.org), and checking needs
[EPUBCheck](https://www.w3.org/publishing/epubcheck/). Remaking the readings of the scans needs macOS (for Apple
Vision) and the scans' page images (see `scripts/read_scan.py`).

```sh
python3 scripts/reconcile.py     # the readings compared and settled
python3 scripts/layout.py        # the text laid out from the settled readings and the line geometry
python3 scripts/notes.py         # the notes, tied to their marks
python3 scripts/find_italics.py  # the italics, from the slant of each word, and the quotation marks
python3 scripts/build_epub.py    # the EPUB, in a few seconds
python3 scripts/check_epub.py    # XML errors, broken links and leftovers
python3 scripts/build_pdf.py     # the PDF (brew install weasyprint)
epubcheck "build/Psychological Types.epub"   # the official validator (brew install epubcheck)
```

### What's where

```
original/        the scan, its OCR (the Internet Archive's hOCR) and page numbers
artwork/         the cover
scripts/
  read_scan.py         the Apple Vision reading of every page
  read_witnesses.py    the readings of the two later impressions
  reconcile.py         the readings compared and settled, word by word (settled.py: the places decided by eye)
  index_vote.py        the index, by vote of seven readings of each line
  proofreading.py      every correction, checked against the scan
  text.py              the settled text with those corrections, which the other scripts read
  layout.py            paragraphs, headings, verse and quotations, from the position and size of each line
  notes.py             ties each note to its mark
  read_slant.py        measures how much every word on the scan leans
  find_italics.py      turns that into the italics; also sets the quotation marks
  build_epub.py        turns all that into the EPUB
  build_pdf.py         typesets the EPUB as a PDF
  check_epub.py        checks a build and counts known problems
  make_release.py      builds, checks and publishes a GitHub release
proofreading/    the readings, the settled text, the index, the italics, the book's own mistakes, and the note on the text
docs/            the plan
build/           the EPUB (the PDF is attached to releases instead)
```

## Copyright and sources

**This edition is in the public domain in the United States**, where the translation, published in 1923, entered the
public domain in 2019. Jung died in 1961 and Baynes in 1943, so in countries where copyright lasts seventy years from
the author's death the book remains in copyright until the end of 2031.

The scan is on the Internet Archive: the University of Victoria Libraries' copy of the 1923 first impression,
[psychological_types](https://archive.org/details/psychological_types). The later impressions read beside it are
[psychologicaltyp0000cgju](https://archive.org/details/psychologicaltyp0000cgju) (the third) and
[psychologicaltyp00jung_1](https://archive.org/details/psychologicaltyp00jung_1) (the fourth).

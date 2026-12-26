# Psychological Types (1923): plan

## The book

C. G. Jung, *Psychological Types, or The Psychology of Individuation*, translated by H. Godwin Baynes. International
Library of Psychology, Philosophy and Scientific Method, ed. C. K. Ogden. London: Kegan Paul, Trench, Trubner & Co.;
New York: Harcourt, Brace & Company, 1923. xxii + 654 pages: Contents, Translator's Preface (pp. i–xxii), Foreword
(p. 7), Introduction (p. 9), Chapters I–XI (pp. 15–617; Chapter X the general description of the types, Chapter XI
the Definitions), Conclusion (pp. 618–628), Index (pp. 629–654, two columns). Footnotes numbered afresh on each page.

## Rights

United States: published 1923, public domain since 1 January 2019. Jung died in 1961 and Baynes in 1943: the book is
in copyright in life + 70 countries until the end of 2031.

## Edition

- **The 1923 first impression.** Later impressions (1924, 1926, 1933, ...) are printed from the same plates and vote
  as further copies. The Collected Works translation (R. F. C. Hull, 1971) is a different translation and is not used.

## Existing free editions

- Not on Project Gutenberg, Standard Ebooks or Faded Page. Otherwise only scans with raw OCR (and a LibriVox reading).

## Scans

- **Primary:** `psychological_types` (University of Victoria Libraries, 600 ppi, 686 images): the 1923 first
  impression (title verso with no reprint line; printed by the Edinburgh Press).
- **Witnesses:** `psychologicaltyp0000cgju` (Harcourt, Brace, third impression, 690 images) and
  `psychologicaltyp00jung_1` (Harcourt, Brace, fourth impression, Brigham Young University, 688 images). Both with
  hOCR; each is read a second time by Apple Vision.
- Not used: `jung-c.-g.-psychological-types-1923` (despite its name a reprint of 1953 or later) and the DLI copies.
- The edge check passed on all of them (26 Dec 2026); the primary's one flagged side (leaf 165) is a Latin passage.
  The primary copy has a reader's pencil marks in some margins.
- PDF page p is leaf p − 1. Printed page = PDF − 28 from p. 7 (PDF 35) to p. 654 (PDF 682), with no leaf missing or
  doubled. Translator's Preface: roman = PDF − 12 (PDF 13 = p. i, PDF 34 = p. xxii).

## Method

The free pipeline of AGENTS.md, with the *Phenomenology of Mind* scripts as the template (one volume here: base 0
only), and the *Critique of Pure Reason* index tools for the two-column index, linked to its pages.

## Progress

- **Vote settled (26 Dec 2026).** reconcile.py leaves no passage open. The last 28 outside the index were read on the
  scan (scripts/settled.py). The poem in two columns on pp. 317–318 and James's table on p. 374 are still to be set
  by hand in proofreading/hand.md at layout.
- **Index (26 Dec 2026).** scripts/index_vote.py reads each line of the index (PDF 657–682) by vote of seven
  readings: Vision on each column cut out alone at 300 dpi (proofreading/readings/vision-index-columns/), Vision and
  the Archive's hOCR of the whole page, and of each of the two other copies. Every page was then read against the
  scan, column by column, into proofreading/index.md: lines put in order, ditto marks for sub-entries that begin with
  a capital, italics marked with `*`. Eight misprints of the index are corrected and listed in
  proofreading/index-misprints.tsv (Mühler for Müller twice, Nartorp, Sehiller, Teachcr, and three of punctuation).
  build_epub.py's index_entries() makes 1,925 entries of it (1,073 main), sub-entries indented, page numbers linked.
- **Built (26 Dec 2026).** Layout, 307 notes, italics (1,432 phrases), the Definitions' terms in bold, the
  Silesius poem and James's table set by hand, ten misreadings and four misprints corrected. check_epub and EPUBCheck
  clean; PDF 702 pages. Release notes: docs/release-1.0.md.
- **Next:** create djstout/psychological-types (public), push, `make_release.py docs/release-1.0.md`, then the site,
  the library, the Kindle and both catalogs.

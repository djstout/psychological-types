#!/usr/bin/env python3
"""Build the Anamnesis Edition EPUB of C. G. Jung's *Psychological Types*, translated by H. Godwin Baynes (London:
Kegan Paul, Trench, Trubner & Co.; New York: Harcourt, Brace & Company, 1923).

    python3 scripts/build_epub.py      # writes build/Psychological Types.epub

Sources, all made from free readings of the scans and settled on the scans themselves (docs/plan.md):
  proofreading/text-final.md      the text, page by page (scripts/layout.py, notes.py, find_italics.py); its markup
                                  is described in scripts/layout.py and below
  proofreading/about.html         the note on the text

Page numbers: the `<!-- Page N -->` markers are pages of the scan PDF; each is labelled with its printed page (roman
for the Translator's Preface, i–xxii). The index (proofreading/index.md) is set column by column, its pages linked.

The markup of the text beyond paragraphs and notes:
  # … ###### a | b | c       a heading at the book's level 1–6, its printed lines; ~line is printed but left out of
                             the Contents
  {repeat} …                 a section's title repeated above Hegel's text, after the translator's summary
  > …                        a paragraph in the smaller type: the translator's bracketed summary of a section ("[" to
                             "]"), or a quotation ("> + " carries one on from the page before)
  | …                        a line of verse (consecutive lines are one stanza)
  {signature} …              a signature, set to the right;  {volume-end} …  the end of Volume I
"""
import html
import re
import sys
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout  # noqa: E402
import reconcile  # noqa: E402
import text as page_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TEXT = ROOT / "proofreading" / "text-final.md"
INDEX = ROOT / "proofreading" / "index.md"
ABOUT = ROOT / "proofreading" / "about.html"
COVER = ROOT / "artwork" / "cover.jpg"
CSS = Path(__file__).resolve().parent / "book.css"
OUT = ROOT / "build" / "Psychological Types.epub"
BOOK_ID = "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, "reader-edition/psychological-types/1923"))

# The Anamnesis Edition: its number (raise it for each release) and who prepared it
EDITION, EDITION_YEAR, EDITOR = "1.0", "2026", "Daniel Stout II"
REPO = "https://github.com/djstout/psychological-types"
SCANS = ["https://archive.org/details/psychological_types", "https://archive.org/details/psychologicaltyp0000cgju",
         "https://archive.org/details/psychologicaltyp00jung_1"]
TITLE, AUTHOR, TRANSLATOR = "Psychological Types", "C. G. Jung", "H. Godwin Baynes"


def roman(n):
    out = ""
    for v, r in ((40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out, n = out + r, n - v
    return out


ROMAN = [roman(n) for n in range(1, 60)]


def page_label(key):
    """A scan page's printed page: roman for the Translator's Preface (PDF 13-34, pp. i-xxii)."""
    if key < 35:
        return roman(reconcile.roman_page(key))
    return str(reconcile.printed_page(key))


def page_order(label):
    return (0, ROMAN.index(label)) if not label.isdigit() else (1, int(label))


def page_key(k):
    return k


# ---------------------------------------------------------------------------------------------------------------
# Typesetting
# ---------------------------------------------------------------------------------------------------------------

PB_OPEN, PB_CLOSE = "\x03", "\x04"
AB_SEEN = set()


def pb(label):
    return (f'<span class="pb" id="p{label}" epub:type="pagebreak" role="doc-pagebreak" '
            f'aria-label="Page {label}" title="Page {label}"></span>')


def ab(m):
    """Kant's pagination (A 7, B 11): a small label, with an anchor the first time it stands."""
    ed, num = m.group(1), m.group(2).strip()
    key = f"{ed}{num.replace(' ', '')}"
    anchor = "" if key in AB_SEEN else f' id="{key}"'
    AB_SEEN.add(key)
    return f'<span class="ab"{anchor}>{ed}&#160;{num}</span>'


def small_caps(s):
    """Words the book sets in capitals as small capitals; a numeral (XI, LXX) stays as it is."""
    def sc(m):
        w = m.group(0)
        if re.fullmatch(r"[IVXLC]+", w):
            return w
        return f'<span class="sc">{w[0] + w[1:].lower()}</span>'
    return re.sub(r"(?<![\w&;#])[A-ZÄÖÜÉ][A-ZÄÖÜÉ’]*[A-ZÄÖÜÉ](?![\w’])", sc, s)


def typeset(s, refs=None):
    """Escape, then italics (*...*), capitals, Kant's pagination, page markers and note references ([^n])."""
    if s.count("*") % 2:
        sys.exit(f"unbalanced italics: {s[:120]!r}")
    s = html.escape(s, quote=False)
    s = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", s)
    s = small_caps(s)
    s = re.sub(r"⟦([AB]) ([^⟧]+)⟧", ab, s)
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(PB_OPEN + r"([^" + PB_CLOSE + r"]+)" + PB_CLOSE, lambda m: pb(m.group(1)), s)
    s = re.sub(r"\[\^(\d+)\]", (lambda m: refs(int(m.group(1)))) if refs else (lambda m: ""), s)
    return s


def unmarked(s):
    """A heading without its page markers, Kant's pagination and note references, its italics kept."""
    return re.sub(r"\[\^\d+\]|⟦[^⟧]*⟧|" + PB_OPEN + "[^" + PB_CLOSE + "]*" + PB_CLOSE, "", s).strip()


def plain(s):
    """A heading for the contents and the tab: no marks, notes or asterisks."""
    return unmarked(s).replace("*", "")


def printed_parts(parts):
    return [p[1:] if p.startswith("~") else p for p in parts if not p.startswith("=")]


def toc_name(parts):
    """A heading's name in the Contents: its =name, else its printed lines but the ~ ones, joined."""
    named = [p[1:] for p in parts if p.startswith("=")]
    if named:
        return plain(named[0])
    keep = [plain(p) for p in parts if not p.startswith(("~", "="))]
    keep = [k for k in keep if k] or [plain(p.lstrip("~")) for p in parts if not p.startswith("=")][-1:]
    out = keep[0]
    for k in keep[1:]:
        out += (" " if out.endswith(".") or re.fullmatch(r"\(\w+\)|a \(\d\)", out) else
                ". " if re.fullmatch(r"§ \d+|[IVX]+|[A-Za-z]", out) else ": ") + k
    return out


# ---------------------------------------------------------------------------------------------------------------
# The text: sections and their blocks
# ---------------------------------------------------------------------------------------------------------------

class Section:
    def __init__(self, level, parts, file):
        self.level, self.parts, self.file = level, parts, file
        self.marks = ""
        self.blocks = []          # [kind, text] or [kind, [rows]]
        self.headings = []        # (level, id, name) for the Contents


ALL_NOTES = {}    # n: (text, page label)
USED = []


def load_pages():
    """The text's pages, and an empty page for each page of the book the text has none for (a blank, the second
    edition's table of contents, which the Contents here replace), so that its marker goes with what follows."""
    t = TEXT.read_text(encoding="utf-8")
    pages = {}
    for n, b in re.findall(r"<!-- Page (p?\d+) -->\n(.*?)(?=<!-- Page |\Z)", t, re.S):
        pages[n if n.startswith("p") else int(n)] = [x for x in b.split("\n") if x.strip()]
    first = min(k for k in pages if isinstance(k, int))
    inline = {int(x) for x in re.findall(r"\{page (\d+)\}", t)}     # (the Antinomy's facing pages)
    for p in sorted(set(reconcile.PAGES) | (reconcile.BLANK - reconcile.DUPLICATES)):
        if first <= p and not 1000 <= p < 1015 and p not in layout.SKIP and p not in inline:
            pages.setdefault(p, [])
    return pages


def splits_file(level, parts):
    """A new file at each heading of the book's first three levels, and at each Book, Chapter and Appendix."""
    if level <= 3:
        return True
    return level <= 5 and any(re.match(r"(Book|Chapter) [IVX]+$|Appendix\b", p.lstrip("~")) for p in parts)


def sections_from_text(pages, words):
    secs = []
    sec = None
    pending = []                  # page labels not yet placed
    count = {}

    def mark():
        nonlocal pending
        s = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in pending)
        pending = []
        return s

    def file_name(parts):
        base = re.sub(r"[^a-z0-9]+", "-", toc_name(parts).replace("§", "section").lower()).strip("-")[:40].strip("-")
        count[base] = count.get(base, 0) + 1
        return f"{base}{'' if count[base] == 1 else '-' + str(count[base])}.xhtml"

    def add_line(line, key):
        m = re.match(r"\{page (\d+)\}$", line)
        if m:
            pending.append(page_label(int(m.group(1))))
            return
        line = re.sub(r"\{page (\d+)\} ?", lambda m: f"{PB_OPEN}{page_label(int(m.group(1)))}{PB_CLOSE}", line)
        m = re.match(r"(#{1,8}) (.+)", line)
        if m:
            level, parts = len(m.group(1)), [p.strip() for p in m.group(2).split(" | ")]
            hid = f"h{sum(len(s.headings) for s in secs)}"
            sec.blocks.append(["heading", (level, parts, hid, mark())])
            sec.headings.append((level, hid, toc_name(parts)))
            return
        for tag, kind in (("{center}", "centre"), ("{repeat}", "repeat"), ("{volume-end}", "volume-end"),
                          ("{signature}", "signature")):
            if line.startswith(tag + " "):
                sec.blocks.append([kind, mark() + line[len(tag) + 1:]])
                return
        if line == "{break}":
            sec.blocks.append(["break", mark()])
            return
        m = re.match(r"\{contents(\d?)\} (.+?) \| (\S+)$", line)
        if m:
            sec.blocks.append(["contents", (int(m.group(1) or 1), mark() + m.group(2), m.group(3))])
            return
        m = re.match(r"\{tr\} (.*)", line)
        if m:
            cells = [c.strip() for c in m.group(1).split("|")]
            if pending:
                cells[0] = mark() + cells[0]
            if sec.blocks and sec.blocks[-1][0] == "table":
                sec.blocks[-1][1].append(cells)
            else:
                sec.blocks.append(["table", [cells]])
            return
        m = re.match(r"\[\^(\d+)\]: (.+)", line)
        if m:
            n = int(m.group(1))
            if n in ALL_NOTES:
                sys.exit(f"note {n} twice")
            ALL_NOTES[n] = (m.group(2), page_label(key))
            return
        if line == "|" or line.startswith("| "):
            if line == "|" or not (sec.blocks and sec.blocks[-1][0] == "verse"):
                sec.blocks.append(["verse", []])
            if line != "|":
                sec.blocks[-1][1].append(mark() + line[2:])
            return
        if line.startswith("> ") and not line.startswith("> + "):
            sec.blocks.append(["small", mark() + line[2:]])
            return
        if line.startswith(("+ ", "> + ")):
            kind = "small" if line.startswith(">") else "p"
            prev = next((b for b in reversed(sec.blocks) if b[0] == kind), None) \
                if sec.blocks and sec.blocks[-1][0] in (kind, "table") else None
            if prev is None and sec.blocks and sec.blocks[-1][0] in ("p", "small"):
                prev = sec.blocks[-1]          # carried on in the other type: the readings misjudge its size
            rest = line[4:] if kind == "small" else line[2:]
            if prev is None:
                sec.blocks.append([kind, mark() + rest])
                return
            joined = layout.join_lines(prev[1], rest, words)
            cut = len(joined) - len(rest)
            if joined.endswith(rest) and prev[1].endswith("-") and cut == len(prev[1]) - 1:
                cut += re.match(r"[^\s]*", rest).end()          # after the word the page broke
            prev[1] = joined[:cut] + mark() + joined[cut:]
            return
        if re.match(r"[{#>]|\[\^\d+\]:", line):
            sys.exit(f"page {key}: markup not understood: {line[:60]!r}")
        sec.blocks.append(["p", mark() + line])

    for key in sorted(pages, key=page_key):
        if key in reconcile.INDEX:          # (the index is set from its draft, column by column)
            continue
        pending.append(page_label(key))
        for line in pages[key]:
            m = re.match(r"(#{1,8}) (.+)", line)
            if m:
                level, parts = len(m.group(1)), [p.strip() for p in m.group(2).split(" | ")]
                if sec is None or splits_file(level, parts):
                    sec = Section(level, parts, file_name(parts))
                    sec.marks = mark()
                    secs.append(sec)
                    sec.headings.append((level, "top", toc_name(parts)))
                    continue
            add_line(line, key)
    if pending:
        sys.exit(f"page markers with nowhere to go: {pending}")
    return secs


# ---------------------------------------------------------------------------------------------------------------
# The index
# ---------------------------------------------------------------------------------------------------------------

# Hyphens at a line's end that belong to the word (the body text spells these with a hyphen)
KEEP_HYPHEN = {"function-complexes", "type-descriptions", "Self-criticism", "symbol-formation"}
# Entries printed with no page number: the next line is an entry of its own, not their turnover
NO_NUMBER = {"Savage *v.* Barbarian"}


def index_entries():
    """The index's entries, from its printed lines (proofreading/index.md, read on the scan column by column): a line
    marked ",," (the printed ditto) begins a sub-entry; a line after a complete entry (one ending in a page number or
    "et seq.") begins a main entry when it begins with a capital, a quotation mark or an italic, and a sub-entry
    (whose ditto the readings missed) when it begins in lower case; any other line is the turnover of the line before.
    A page marker goes before the entry the page begins in."""
    entries = []
    for raw in INDEX.read_text(encoding="utf-8").splitlines():
        m = re.match(r"<!-- Page (\d+) -->", raw)
        if m:
            entries.append(["pb", page_label(int(m.group(1)))])
            continue
        line = raw.strip()
        if not line:
            continue
        prev = next((e for e in reversed(entries) if e[0] != "pb"), None)
        complete = prev is not None and (re.search(r"(\d|et seq\.)$", prev[1]) or prev[1] in NO_NUMBER)
        if line.startswith(",,"):
            entries.append(["sub", re.sub(r"^(,,\s*)+", "", line)])
        elif prev is None or complete:
            start = re.sub(r"^[*'‘]+", "", line)[:1]
            entries.append(["sub" if start.islower() or start in "(-" else "e", line])
        elif prev[1].endswith("-") and line[:1].islower():
            word = re.search(r"([\w']+)-$", prev[1]).group(1) + "-" + re.match(r"\w+", line).group(0)
            prev[1] = prev[1][:-1] + ("-" if word in KEEP_HYPHEN else "") + line
        elif prev[1].endswith("-") and re.match(r"\d", line):
            prev[1] = prev[1][:-1] + "–" + line
        else:
            prev[1] += " " + line
    for e in entries:
        if e[0] != "pb":
            e[1] = re.sub(r"(\d)-(\d)", r"\1–\2", e[1])
    return entries


def index_italics(t):
    """The index's italics: those marked in index.md as on the scan, and "et seq." and "v." throughout."""
    t = re.sub(r"(?<!\*)\bet seq\.", "*et seq.*", t)
    # index.md keeps straight quotes: curl them (an opening mark at the start or after a space, bracket or asterisk)
    t = re.sub(r"(^|(?<=[\s(*]))'", "‘", t).replace("'", "’")
    return re.sub(r'(^|(?<=[\s(*]))"', "“", t).replace('"', "”")


def index_section(before):
    sec = Section(1, ["Index"], "index.xhtml")
    sec.headings.append((1, "top", "Index"))
    sec.marks = before
    marks, letter = [], None
    for kind, t in index_entries():
        if kind == "pb":
            marks.append(t)
            continue
        first = re.sub(r"^[*'‘\"“(]+", "", t)[:1].upper().translate(str.maketrans("ÆÉÇŒ", "AECO"))
        if kind == "e" and first != letter and first.isalpha() and first.isascii():
            letter = first
            sec.blocks.append(["idx-letter", letter])
        mk = "".join(f"{PB_OPEN}{l}{PB_CLOSE}" for l in marks)
        if not sec.blocks[:-1]:
            sec.marks, mk = sec.marks + mk, ""
        sec.blocks.append(["idx" if kind == "e" else "idx-sub", mk + index_italics(t)])
        marks = []
    return sec


def link_pages(s):
    """An index entry's page references as links to the pages (resolved once every page's file is known): the
    numbers after the colon, or after the last comma where an entry has no colon."""
    if " : " in s:
        head, sep, rest = s.partition(" : ")
    else:
        head, sep, rest = s.rpartition(", ")
        if not re.fullmatch(r"[\d, –]+", rest):
            return s
    rest = re.sub(r"(?<![\w.;&#])(\d{1,3})(?=(?:–\d+)?(?:[,;.)]|\s|$|<))",
                  lambda m: f'<a class="idx-link" href="@p{m.group(1)}">{m.group(1)}</a>'
                  if 1 <= int(m.group(1)) <= 654 else m.group(1), rest)
    return head + sep + rest


# ---------------------------------------------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------------------------------------------

def page_doc(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head>
  <meta charset="UTF-8"/>
  <title>{html.escape(title)}</title>
  <link rel="stylesheet" type="text/css" href="style.css"/>
</head>
<body>
{body}
</body>
</html>
"""


class Notes:
    """A file's notes, numbered through it, each giving its page."""

    def __init__(self):
        self.used = []
        self.seen = set()

    def ref(self, n):
        if n not in ALL_NOTES:
            sys.exit(f"reference {n} but no such note")
        if n in USED:
            sys.exit(f"note {n} referred to from two files")
        if n in self.used:        # a second mark for the same note (a word glossed twice on a page)
            k = self.used.index(n) + 1
            return f'<a class="fn-ref" href="#fn-{k}" epub:type="noteref" role="doc-noteref"><sup>{k}</sup></a>'
        self.used.append(n)
        k = len(self.used)
        return (f'<a class="fn-ref" id="fnref-{k}" href="#fn-{k}" epub:type="noteref" role="doc-noteref">'
                f'<sup>{k}</sup></a>')

    def html(self):
        rows = []
        k = 0
        while k < len(self.used):        # (a note of the first edition's text can have notes of its own)
            n = self.used[k]
            k += 1
            t, label = ALL_NOTES[n]
            back = f'<a class="fn-back" href="#fnref-{k}" title="Back to the text">{k}</a> '
            # a note's paragraphs are parted by a line separator (layout.NOTE_LINE), "| " after it where the passage
            # was set by hand; a word broken at the break is joined
            t = re.sub(r"(\w)-\u2028(?:\| )?(?=[a-z])", r"\1", t)
            paras = [typeset(x, self.ref) for x in re.split(r"\u2028(?:\| )?", t)]
            paras[-1] += f' <span class="fn-page">(p.&#160;{label})</span>'
            body = f"<p>{back}{paras[0]}</p>" + "".join(f'<p class="fn-cont">{x}</p>' for x in paras[1:])
            rows.append(f'<aside class="footnote" epub:type="footnote" role="doc-footnote" id="fn-{k}">{body}</aside>')
        if not rows:
            return ""
        return ('<section class="footnotes" epub:type="footnotes" role="doc-endnotes">'
                '<h2 class="footnotes-heading">Notes</h2>' + "\n".join(rows) + "</section>")


def heading_html(level, parts, hid, marks, top_level, notes, top=False):
    """A heading: its printed lines but the last as small lines above, the last as the heading itself."""
    lines = printed_parts(parts)
    if not lines:               # (a file named only in the Contents)
        return f'<div id="{hid}">{typeset(marks)}</div>'
    
    n = 1 if top else min(6, max(2, level - top_level + 1))
    kc = "chapter-kicker" if top else "h-kicker"
    kick = "".join(f'<p class="{kc}">{typeset(k, notes.ref)}</p>' for k in lines[:-1])
    cls = "hgroup chapter-header" if top else f"hgroup h-level{level}"
    run = f' data-run="{html.escape(plain(lines[-1]))}"' if top else ""
    return (f'<div class="{cls}" id="{hid}">{typeset(marks)}{kick}'
            f'<h{n} class="h-title"{run}>{typeset(lines[-1], notes.ref)}</h{n}></div>')


def table_html(rows, notes):
    width = max(len(r) for r in rows)
    out = []
    for r in rows:
        cells = r + [""] * (width - len(r))
        out.append("<tr>" + "".join(
            f'<td>{"<br/>".join(typeset(x.strip(), notes.ref) for x in c.split("//"))}</td>' for c in cells) + "</tr>")
    return f'<div class="table-wrap"><table class="cat-table">{"".join(out)}</table></div>'


# The terms of Chapter XI, the Definitions, each set in bold with its number (longest first where one begins another)
DEFINED = "|".join(re.escape(t) for t in ['Abstraction', 'Affectivity', 'Affect', 'Anima', 'Apperception', 'Archaism', 'Assimilation', 'Attitude', 'Collective', 'Compensation', 'Concretism', 'Consciousness', 'Constructive', 'Differentiation', 'Dissimilation', 'Ego', 'Emotion', 'Enantiodromia', 'Extraversion', 'Feeling-into', 'Feeling', 'Function', 'Idea', 'Identification', 'Identity', 'Image', 'Individuality', 'Individuation', 'Individual', 'Inferior Function', 'Instinct', 'Intellect', 'Introjection', 'Introversion', 'Intuition', 'Irrational', 'Libido', 'The Objective Plane', 'Orientation', '“Participation Mystique”', 'Phantasy', 'Power-complex', 'Projection', 'Rational', 'Reductive', 'Self', 'Sensation', 'Soul-Image', 'Soul', 'Subjective Plane', 'Symbol', 'Synthetic', 'Thinking', 'Transcendent Function', 'Type', 'Unconscious', 'Will'])


def body_html(sec, notes):
    out = []
    opening = True
    in_summary = False
    for b in sec.blocks:
        kind = b[0]
        if kind == "heading":
            level, parts, hid, marks = b[1]
            out.append(heading_html(level, parts, hid, marks, sec.level, notes))
        elif kind == "minor":
            out.append(f'<p class="minor-heading">{typeset(b[1].replace("*", ""), notes.ref)}</p>')
        elif kind == "repeat":
            out.append(f'<p class="repeat-heading">{typeset(b[1], notes.ref)}</p>')
        elif kind == "volume-end":
            out.append(f'<p class="volume-end">{typeset(b[1], notes.ref)}</p>')
        elif kind == "verse":
            out.append('<div class="verse">' + "".join(f'<p class="verse-line">{typeset(x, notes.ref)}</p>'
                                                       for x in b[1]) + "</div>")
        elif kind == "small":
            t = typeset(b[1], notes.ref)
            bare = re.sub(r"<[^>]+>", "", t).strip()
            if bare.startswith("["):
                in_summary = True
            cls = "summary" if in_summary else "quotation"
            out.append(f'<p class="{cls}{" first" if opening or bare.startswith("[") else ""}">{t}</p>')
            if in_summary and re.search(r"\][.,;:]?$", bare):
                in_summary = False
        elif kind == "centre":
            out.append(f'<p class="centre line">{typeset(b[1], notes.ref)}</p>')
        elif kind == "dedication":
            out.append(f'<p class="dedication-line">{typeset(b[1], notes.ref)}</p>')
        elif kind == "signature":
            out.append(f'<p class="signature">{typeset(b[1], notes.ref)}</p>')
        elif kind == "titlepage":
            lines = [typeset(x.strip(), notes.ref) for x in b[1].split("//")]
            out.append('<div class="facsimile-title" lang="de" xml:lang="de">'
                       + "".join(f'<p class="tp-line">{x}</p>' for x in lines) + "</div>")
        elif kind == "break":
            out.append(f'<p class="scene-break">{typeset(b[1])}* * *</p>')
        elif kind == "contents":
            depth, t, pg = b[1]
            target = f' <a class="toc-pg" href="@p{pg}">{pg}</a>' if pg.isdigit() else f" {pg}"
            out.append(f'<p class="contents-a depth{depth}">{typeset(t, notes.ref)}{target}</p>')
        elif kind == "table":
            out.append(table_html(b[1], notes))
        elif kind == "idx-letter":
            out.append(f'<h2 class="idx-letter">{b[1]}</h2>')
        elif kind == "idx":
            out.append(f'<p class="idx-entry">{link_pages(typeset(b[1]))}</p>')
        elif kind == "idx-sub":
            out.append(f'<p class="idx-entry idx-sub">{link_pages(typeset(b[1]))}</p>')
        elif kind == "p":
            t = typeset(b[1], notes.ref)
            if sec.file == "chapter-xi-definitions.xhtml":       # a definition's number and term are in bold
                t = re.sub(r"^((?:<span class=\"pb\"[^>]*></span>)*)(\d{1,2}\. (?:" + DEFINED + r")(?:\.(?=—))?)",
                           r'\1<b class="term">\2</b>', t)
            out.append(f'<p class="first">{t}</p>' if opening else f"<p>{t}</p>")
        opening = kind in ("heading", "minor", "centre", "table", "break", "repeat", "verse", "volume-end") or \
            kind == "small" and in_summary is False and "summary" in out[-1][:20]
    return out


def section_doc(sec):
    notes = Notes()
    head = heading_html(sec.level, sec.parts, "top", sec.marks, sec.level, notes, top=True)
    body = body_html(sec, notes)
    foot = notes.html()
    USED.extend(notes.used)
    return page_doc(toc_name(sec.parts), head + "\n".join(body) + foot)


def title_page():
    return page_doc(TITLE, f"""<div class="title-page" epub:type="titlepage">
  <p class="edition-tag">1923 · Anamnesis Edition</p>
  <h1 class="book-title">{TITLE}</h1>
  <p class="book-subtitle">or The Psychology of Individuation</p>
  <hr class="ornament-rule"/>
  <p class="book-by">By</p>
  <p class="book-author">{AUTHOR}</p>
  <p class="colophon-small">Translated, with an Introduction, by {TRANSLATOR}</p>
  <p class="colophon-small">International Library of Psychology, Philosophy and Scientific Method · Edited by C. K. Ogden</p>
  <p class="colophon-small">London: Kegan Paul, Trench, Trubner &amp; Co., Ltd. · New York: Harcourt, Brace &amp; Company, Inc., 1923</p>
  <p class="colophon-small">Anamnesis Edition {EDITION} · Prepared by {EDITOR}</p>
</div>""")


def toc_items(secs, deepest):
    """The headings as (level, href, name)."""
    return [(level, s.file + ("" if hid == "top" else f"#{hid}"), name)
            for s in secs for level, hid, name in s.headings if level <= deepest]


def nested(items, tag, cls=""):
    """Nested lists from (level, href, name), each item under the nearest shallower one before it."""
    def walk(i, level):
        parts = []
        while i < len(items) and items[i][0] >= level:
            lv, href, name = items[i]
            j, sub = i + 1, ""
            if j < len(items) and items[j][0] > lv:
                inner, j = walk(j, items[j][0])
                sub = f"<{tag}{cls}>{inner}</{tag}>"
            parts.append(f'<li><a href="{href}">{html.escape(name)}</a>{sub}</li>')
            i = j
        return "".join(parts), i
    s, _ = walk(0, min(x[0] for x in items))
    return f"<{tag}{cls}>{s}</{tag}>"


def contents_page(secs):
    body = nested(toc_items(secs, 6), "ul", ' class="toc-list"')
    body += ('<h2 class="toc-group">Anamnesis Edition</h2><ul class="toc-list">'
             '<li><a href="about.xhtml">About This Edition</a></li></ul>')
    return page_doc("Contents", '<div class="hgroup chapter-header"><h1 class="h-title">Contents</h1></div>' + body)


def nav_doc(secs, page_targets):
    items = [(1, "title.xhtml", "Title Page"), (1, "contents.xhtml", "Contents")]
    items += toc_items(secs, 6)
    items.append((1, "about.xhtml", "About This Edition"))
    plist = "\n".join(f'<li><a href="{f}#p{l}">{l}</a></li>' for l, f in page_targets)
    body = next(s.file for s in secs if s.parts[-1] == "Foreword")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="en" lang="en">
<head><meta charset="UTF-8"/><title>Contents</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>
<nav epub:type="toc" id="toc"><h1>Contents</h1>
{nested(items, "ol")}
</nav>
<nav epub:type="page-list" id="page-list" hidden="hidden"><h1>Pages</h1><ol>
{plist}
</ol></nav>
<nav epub:type="landmarks" id="landmarks" hidden="hidden"><h1>Landmarks</h1><ol>
<li><a epub:type="titlepage" href="title.xhtml">Title Page</a></li>
<li><a epub:type="toc" href="contents.xhtml">Contents</a></li>
<li><a epub:type="bodymatter" href="{body}">Foreword</a></li>
</ol></nav>
</body>
</html>
"""


def edition_credit():
    return (f'<h2 class="section-heading">This Edition</h2>'
            f'<p class="first">Anamnesis Edition {EDITION}, {EDITION_YEAR}. Prepared by {EDITOR}.</p>'
            f'<p>The latest version, the scans it was made from and the scripts that build it are at '
            f'<a href="{REPO}">{REPO.removeprefix("https://")}</a>, where you can also report a mistake.</p>')


def about_page():
    body = ABOUT.read_text(encoding="utf-8") if ABOUT.exists() else ""
    return page_doc("About This Edition", '<div class="hgroup chapter-header"><h1 class="h-title">About This '
                    'Edition</h1></div>' + body + edition_credit())


def opf(files, images):
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    items = ['<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
             '<item id="css" href="style.css" media-type="text/css"/>']
    for k, f in enumerate(files):
        items.append(f'<item id="x{k}" href="{f}" media-type="application/xhtml+xml"/>')
    for img in images:
        props = ' properties="cover-image"' if img == "cover.jpg" else ""
        items.append(f'<item id="img-{Path(img).stem}" href="images/{img}" media-type="image/jpeg"{props}/>')
    spine = "\n".join(f'<itemref idref="x{k}"/>' for k in range(len(files)))
    sources = "\n".join(f"<dc:source>{s}</dc:source>" for s in SCANS)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>
<dc:title>{TITLE}</dc:title>
<dc:creator id="author">{AUTHOR}</dc:creator>
<dc:contributor id="translator">{TRANSLATOR}</dc:contributor>
<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>
<dc:contributor id="editor">{EDITOR}</dc:contributor>
<meta refines="#editor" property="role" scheme="marc:relators">edt</meta>
<dc:language>en</dc:language>
<dc:date>1923</dc:date>
<dc:publisher>Anamnesis Edition</dc:publisher>
<dc:description>C. G. Jung's Psychological Types (Psychologische Typen, 1921) in H. Godwin Baynes's translation, the first in English: complete, with the translator's preface, the eleven chapters, the Definitions, the Conclusion and the index, its page numbers linked, and Jung's notes, linked. The first edition of 1923 (London: Kegan Paul; New York: Harcourt, Brace), rebuilt from scans, keeping the printed page numbers.</dc:description>
{sources}
<meta property="dcterms:modified">{modified}</meta>
<meta property="schema:accessMode">textual</meta>
<meta property="schema:accessModeSufficient">textual</meta>
<meta property="schema:accessibilityFeature">structuralNavigation</meta>
<meta property="schema:accessibilityFeature">printPageNumbers</meta>
<meta property="schema:accessibilityHazard">none</meta>
<meta property="schema:accessibilitySummary">Headings, linked notes and the printed page numbers.</meta>
<meta property="pageBreakSource">C. G. Jung, Psychological Types, translated by H. Godwin Baynes, Kegan Paul, London, 1923.</meta>
</metadata>
<manifest>
{chr(10).join(items)}
</manifest>
<spine>
{spine}
</spine>
</package>
"""


def main():
    raw = page_text.load()
    words = layout.unbroken_words(raw)
    pages = load_pages()
    secs = sections_from_text(pages, words)
    secs.append(index_section(""))

    docs = {}
    if COVER.exists():
        with Image.open(COVER) as im:
            cw, ch = im.size
        docs["cover.xhtml"] = page_doc("Cover", f'<div class="cover"><img src="images/cover.jpg" alt="Cover" '
                                       f'width="{cw}" height="{ch}"/></div>')
    docs["title.xhtml"] = title_page()
    docs["contents.xhtml"] = contents_page(secs)
    for s in secs:
        docs[s.file] = section_doc(s)
    if sorted(USED) != sorted(ALL_NOTES):
        sys.exit(f"notes without a reference: {sorted(set(ALL_NOTES) - set(USED))}")
    docs["about.xhtml"] = about_page()

    page_targets = []
    for f, x in docs.items():
        page_targets += [(l, f) for l in re.findall(r'<span class="pb" id="p([^"]+)"', x)]
    page_targets.sort(key=lambda t: page_order(t[0]))
    labels = [l for l, _ in page_targets]
    if len(set(labels)) != len(labels):
        sys.exit(f"page markers in the book twice: {sorted({l for l in labels if labels.count(l) > 1})}")
    nums = sorted(int(l) for l in labels if l.isdigit())
    missing = [n for n in range(1, nums[-1] + 1) if n not in nums]
    if missing:
        print(f"pages without a marker (blank in the book): {missing}")
    where = dict(page_targets)
    unresolved = set()

    def resolve(m):
        label = m.group(1)
        if label not in where:
            unresolved.add(label)
            label = str(max(n for n in nums if n <= int(label)))
        return f'href="{where[label]}#p{label}"'
    docs = {f: re.sub(r'href="@p([^"]+)"', resolve, x) for f, x in docs.items()}
    if unresolved:
        print(f"references to pages without a marker, sent to the page before: {sorted(unresolved, key=int)}")

    files = list(docs)
    images = ["cover.jpg"] if COVER.exists() else []
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp.epub")
    with zipfile.ZipFile(tmp, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""", compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/package.opf", opf(files, images), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/nav.xhtml", nav_doc(secs, page_targets), compress_type=zipfile.ZIP_DEFLATED)
        z.writestr("OEBPS/style.css", CSS.read_text(encoding="utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        for f, d in docs.items():
            z.writestr(f"OEBPS/{f}", d, compress_type=zipfile.ZIP_DEFLATED)
        for img in images:
            z.write(COVER, f"OEBPS/images/{img}", compress_type=zipfile.ZIP_STORED)
    tmp.replace(OUT)
    nh = sum(len(s.headings) for s in secs)
    print(f"Built {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.1f} MB): {len(secs)} files of text, {nh} "
          f"headings, {len(USED)} notes, {len(page_targets)} page markers")


if __name__ == "__main__":
    main()

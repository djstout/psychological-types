#!/usr/bin/env python3
"""The index (PDF 657–682, pp. 629–654, two columns) read line by line, by vote of six readings.

    python3 scripts/index_vote.py     # writes proofreading/index-voted.md and proofreading/index-open.md

The readings: Apple Vision and the Archive's hOCR of the scan, and of each of the two other copies. Each reading's
lines are split at the gutter and read left column then right. Each line is normalised (ditto marks made ",,", the
digits of page numbers mended: Vision reads the old-style 1 as I and 0 as o) and the readings' lines are aligned with
Vision's reading of the scan. A line is settled when one form has at least three votes and twice as many as the next;
otherwise it is listed in index-open.md, to be read on the scan. proofreading/index.md, the proofread index, is made
from index-voted.md with those lines decided by eye.
"""
import difflib
import html
import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reconcile  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted(reconcile.INDEX)
TOP = 0.072          # above this: the running head and page number (the first page's "INDEX" is dropped by its text)
FOOT = 0.93          # below this: the page number


@lru_cache(None)
def hocr_leaves(path):
    return Path(path).read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]


def hocr_rows(path, leaf):
    """[(box as fractions, text)] for the words of one hOCR leaf."""
    page = hocr_leaves(str(path))[leaf]
    m = re.search(r'bbox 0 0 (\d+) (\d+)', page)
    W, H = int(m.group(1)), int(m.group(2))
    out = []
    for m in re.finditer(r'class="ocrx_word"[^>]*title="bbox (\d+) (\d+) (\d+) (\d+)[^"]*"[^>]*>([^<]*)<', page):
        w = html.unescape(m.group(5)).strip()
        if w:
            x0, y0, x1, y1 = (int(v) for v in m.groups()[:4])
            out.append(((x0 / W, y0 / H, x1 / W, y1 / H), w))
    return out


def gutter(rows):
    """The x between the columns: the widest band near the middle that no box covers."""
    best, at = 0, 0.5
    for i in range(380, 620, 2):
        x = i / 1000
        if any(b[0] < x < b[2] for b, _ in rows):
            continue
        run = 0
        while x + run / 1000 < 0.62 and not any(b[0] < x + run / 1000 < b[2] for b, _ in rows):
            run += 2
        if run > best:
            best, at = run, x + run / 2000
    return at


def lines_of(rows):
    """Boxes of one column -> its lines, top to bottom (boxes on one row joined left to right)."""
    rows = [r for r in rows if TOP < (r[0][1] + r[0][3]) / 2 < FOOT]
    lines = []
    for b, t in sorted(rows, key=lambda r: ((r[0][1] + r[0][3]) / 2, r[0][0])):
        mid, h = (b[1] + b[3]) / 2, b[3] - b[1]
        if lines and abs(mid - lines[-1]["mid"]) < 0.45 * min(h, lines[-1]["h"]):
            lines[-1]["parts"].append((b, t))
        else:
            lines.append({"mid": mid, "h": h, "parts": [(b, t)]})
    return [" ".join(t for _, t in sorted(l["parts"], key=lambda p: p[0][0])) for l in lines]


def columns(rows):
    rows = [r for r in rows if TOP < (r[0][1] + r[0][3]) / 2 < FOOT]
    if not rows:
        return []
    g = gutter(rows)
    left = [r for r in rows if r[0][2] <= g + 0.01]
    right = [r for r in rows if r[0][2] > g + 0.01 and r[0][0] >= g - 0.03]
    split = [r for r in rows if r[0][0] < g - 0.03 and r[0][2] > g + 0.01]   # a Vision line across the gutter
    for b, t in split:          # cut at the widest space nearest the gutter, in proportion to its characters
        cut = int(len(t) * (g - b[0]) / (b[2] - b[0]))
        sp = min((i for i, c in enumerate(t) if c == " "), key=lambda i: abs(i - cut), default=None)
        if sp is None:
            left.append((b, t))
            continue
        left.append(((b[0], b[1], g, b[3]), t[:sp]))
        right.append(((g, b[1], b[2], b[3]), t[sp + 1:]))
    return lines_of(left) + lines_of(right)


DITTO = re.compile(r"^\s*(?:,\s?,|„|\"|“|”|»|«|''|‘‘|’’|,|\.\s?\.|99|>>|”,|\^)\s*(?=\S)")
DIGITS = str.maketrans({"г": "1", "о": "0", "О": "0", "Б": "6", "з": "3", "t": "1", "j": "3", "I": "1", "l": "1", "i": "1", "O": "0", "o": "0", "б": "6", "З": "3", "S": "5", "І": "1",
                        "Z": "2", "z": "2", "B": "8", "g": "9", "J": "3", "T": "7", "b": "6", "s": "5"})


DIGIT_CHARS = set("IlioOбЗSІZzBgJTbsгоОБзtj")


def numbers(s):
    """The page numbers after the colon (or in a turnover line of numbers) with their digits mended."""
    def fix(m):
        w = m.group(0)
        if w.lower() in {"see", "ff", "and", "of", "in", "on", "to", "is", "as", "the"}:
            return w
        if len(w) <= 4 and all(c.isdigit() or c in DIGIT_CHARS for c in w):
            return w.translate(DIGITS)
        return w
    return re.sub(r"[^\W_]+", fix, s)


def is_ditto(line):
    s = re.sub(r"^[•·*]\s*", "", re.sub(r"\s+", " ", line).strip())
    return bool(DITTO.match(s)) and not re.match(r"^['‘’]\s?\w", s)


def norm(line):
    s = line.replace("—", "-").replace("–", "-").replace("’", "'").replace("‘", "'")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^[•·*]\s*", "", s)
    s = re.sub(r"(^|\s)' (?=\w)", r"\1'", s)
    s = re.sub(r"(?<=\w) '(?=\s|$|:)", "'", s)
    s = s.replace("¬", "-")
    sub = bool(DITTO.match(s))
    if sub:
        s = DITTO.sub("", s)
    if ":" in s:
        head, _, tail = s.partition(":")
        s = head.rstrip() + " : " + numbers(tail).strip()
    elif re.fullmatch(r"[\dIlioOбЗSІ ,\-.]+", s):
        s = numbers(s)
    s = re.sub(r"\s*,\s*", ", ", s)
    s = re.sub(r"\s*-\s*(?=\d)", "-", s)
    s = re.sub(r"\s+", " ", s).strip().rstrip()
    s = s.replace("Æ", "Æ").replace("^Esth", "Æsth").replace("AEsth", "Æsth").replace("ZEsth", "Æsth")
    s = re.sub(r"^(?:A|Æ|Ä|Ai|Aé|E|AE|4E|')sth", "Æsth", s)
    s = re.sub(r"\bet se[gq]\b", "et seq", s)
    return s


def key(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


COLS = ROOT / "proofreading" / "readings" / "vision-index-columns"


def column_reading(pdf):
    """Vision's reading of each column of the scan cut out on its own at 300 dpi (it then misses fewer short lines):
    proofreading/readings/vision-index-columns/PDF-L.tsv and -R.tsv, boxes as fractions of the column's image."""
    out = []
    for side in "LR":
        rows = reconcile.vision_rows_of(COLS / f"{pdf}-{side}.tsv")
        rows = [((b[0], 0.08 + b[1] * 0.8, b[2], 0.08 + b[3] * 0.8), t) for b, t in rows]   # keep inside TOP..FOOT
        out += lines_of(rows)
    return out


def readings(pdf):
    """{name: [line]} for one page."""
    out = {"scan/columns": column_reading(pdf), "scan/vision": columns(reconcile.vision_rows(pdf))}
    out["scan/hocr"] = columns(hocr_rows(reconcile.HOCR[0], pdf - reconcile.LEAF_SHIFT[0]))
    printed = reconcile.printed_page(pdf)
    base_words = [w for l in out["scan/columns"] for w in reconcile.TOKEN.findall(l) if len(w) > 3]
    for name, leaves, off, _ in reconcile.witnesses("body"):
        leaf = reconcile.leaf_for(leaves, off, printed, base_words)
        if leaf is None:
            continue
        copy = name.split("/")[0]
        if name.endswith("/vision"):
            rows = reconcile.vision_rows_of(ROOT / "proofreading" / "readings" / f"vision-{copy}" / f"{leaf:04d}.tsv")
        else:
            rows = hocr_rows(reconcile.WIT / f"{copy} hOCR.html", leaf)
        out[name] = columns(rows)
    return out


import unicodedata

TOK = re.compile(r"[^\W_]+|[^\w\s]")
FOLD = str.maketrans({"æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe", "ı": "i"})


def fold(t):
    t = unicodedata.normalize("NFKD", t.translate(FOLD))
    return "".join(c for c in t if not unicodedata.combining(c)).replace('"', "'")


def add(d, form, prio):
    """Count a reading's spelling of a token: d[form] = [Vision's votes for it, best priority]."""
    v = d.setdefault(form, [0, prio])
    v[0] += prio <= 1
    v[1] = min(v[1], prio)


def best_form(forms):
    """Of readings of one token that fold alike: the one most of Vision's readings spell (the Archive's engine drops
    accents and invents others), the scan's own on a tie. forms: {form: [Vision's votes, best priority]}."""
    return min(forms, key=lambda f: (-forms[f][0], forms[f][1]))


def vote_line(pforms):
    """pforms: [(priority, reading's text of the line)], the scan's Vision first -> (text, settled, doubts)."""
    forms = [f for _, f in pforms]
    prio = [q for q, _ in pforms]
    base = forms[0]
    spans = [(m.start(), m.end(), m.group(0)) for m in TOK.finditer(base)]
    bk = [fold(t) for _, _, t in spans]
    at = [Counter() for _ in spans]          # votes on the token at each position (folded) -> forms
    gap = [Counter() for _ in range(len(spans) + 1)]   # votes on what is inserted before each position
    raw_at = [{} for _ in spans]
    raw_gap = [{} for _ in range(len(spans) + 1)]
    n = len(forms)
    for i, f in enumerate(forms):
        toks = TOK.findall(f)
        fk = [fold(t) for t in toks]
        if i == 0:
            for j, t in enumerate(toks):
                at[j][fk[j]] += 1
                add(raw_at[j].setdefault(fk[j], {}), t, 0)
            for j in range(len(spans) + 1):
                gap[j][""] += 1
            continue
        sm = difflib.SequenceMatcher(None, bk, fk, autojunk=False)
        ins = {}
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            if op == "equal" or (op == "replace" and a2 - a1 == b2 - b1):
                for a, b in zip(range(a1, a2), range(b1, b2)):
                    at[a][fk[b]] += 1
                    add(raw_at[a].setdefault(fk[b], {}), toks[b], prio[i])
            elif op == "replace":
                # unequal: the first tokens take the places, the rest are inserted after
                k = min(a2 - a1, b2 - b1)
                for a, b in zip(range(a1, a1 + k), range(b1, b1 + k)):
                    at[a][fk[b]] += 1
                    add(raw_at[a].setdefault(fk[b], {}), toks[b], prio[i])
                for a in range(a1 + k, a2):
                    at[a][""] += 1
                if b2 - b1 > k:
                    ins[a2] = " ".join(fk[b1 + k:b2])
                    add(raw_gap[a2].setdefault(ins[a2], {}), " ".join(toks[b1 + k:b2]), prio[i])
            elif op == "delete":
                for a in range(a1, a2):
                    at[a][""] += 1
            elif op == "insert":
                ins[a1] = " ".join(fk[b1:b2])
                add(raw_gap[a1].setdefault(ins[a1], {}), " ".join(toks[b1:b2]), prio[i])
        for j in range(len(spans) + 1):
            gap[j][ins.get(j, "")] += 1
    ok = True
    doubt = []
    out = []
    pos = 0

    def decide(c):
        (top, k), *rest = c.most_common() + [(None, 0)]
        return top, k >= 3 and k >= 2 * rest[0][1]

    for j in range(len(spans) + 1):
        g, sure = decide(gap[j])
        if not sure and gap[j]["'"] >= 2 and gap[j]["'"] >= gap[j].most_common(1)[0][1] - 1:
            g, sure = "'", True                 # Vision drops quotation marks; the Archive's engine keeps them
        if not sure:
            ok = False
            doubt.append(f"before {j}: " + " / ".join(f"{t or '∅'} {c}" for t, c in gap[j].most_common()))
        if g:
            form = best_form(raw_gap[j][g])
            out.append(("ins", form))
        if j == len(spans):
            break
        s0, s1, t = spans[j]
        w, sure = decide(at[j])
        if not sure and t == "'" and at[j]["'"] >= 2 and at[j]["'"] >= at[j].most_common(1)[0][1] - 1:
            w, sure = "'", True
        if not sure:
            ok = False
            doubt.append(f"{t}: " + " / ".join(f"{x or '∅'} {c}" for x, c in at[j].most_common()))
        out.append(("tok", (s0, s1, best_form(raw_at[j][w]) if w else "")))
    # rebuild on the base's spacing
    text, last = "", 0
    for kind, v in out:
        if kind == "tok":
            s0, s1, t = v
            text += base[last:s0] + t
            last = s1
        else:
            nxt = base[last:last + 1]
            if re.fullmatch(r"[^\w\s]", v) and v in "'":   # a quotation mark: open before a word, close after
                text += v
            elif re.fullmatch(r"[,.:;)]", v):
                text = text.rstrip() + v
            else:
                text += ("" if not text or text.endswith((" ", "'", "(", "-")) else " ") + v + ("" if nxt in " ,.:;)" or not nxt else " ")
    text += base[last:]
    text = re.sub(r"\s+", " ", text).strip()
    return text, ok, doubt


def vote(pdf):
    """[(line, settled, doubts)] for one page. Lines the scan's Vision reading lacks but two other readings agree on
    (and put at the same place) are put in, and listed."""
    pairs = {n: [(norm(l), is_ditto(l)) for l in ls] for n, ls in readings(pdf).items()}
    pairs = {n: [(x, d) for x, d in ps if x and x.upper() != "INDEX"] for n, ps in pairs.items()}
    rs = {n: [x for x, _ in ps] for n, ps in pairs.items()}
    ditto = [Counter({d: 1}) for _, d in pairs["scan/columns"]]
    folio = str(reconcile.printed_page(pdf))
    base = rs["scan/columns"]
    group = [[(0, b)] for b in base]
    extra = {}
    for name, ls in rs.items():
        if name == "scan/columns":
            continue
        sm = difflib.SequenceMatcher(None, [key(b) for b in base], [key(l) for l in ls], autojunk=False)
        for op, a1, a2, b1, b2 in sm.get_opcodes():
            for b in range(b1, b2):
                if op == "equal" or op == "replace":
                    cand = [(difflib.SequenceMatcher(None, key(base[a]), key(ls[b])).ratio(), a) for a in range(a1, a2)]
                    if op == "equal" or (cand and max(cand)[0] > 0.6):
                        a = a1 + (b - b1) if op == "equal" else max(cand)[1]
                        group[a].append((1 if "vision" in name else 2, ls[b]))
                        ditto[a][pairs[name][b][1]] += 1
                        continue
                extra.setdefault(a1 if op == "insert" else a2, {}).setdefault(key(ls[b]), []).append(ls[b])
    out = []
    for i in range(len(base) + 1):
        for k, forms in extra.get(i, {}).items():
            top, n = Counter(forms).most_common(1)[0]
            if top == folio or not k:
                continue
            if n >= 3:                  # a line Vision missed (most often a short turnover of page numbers)
                out.append((top, True, []))
            elif len(forms) >= 2:
                out.append((top, False, ["not in the scan's Vision reading: " +
                            " / ".join(f"{t} {c}" for t, c in Counter(forms).most_common())]))
        if i < len(base):
            g = group[i]
            line = vote_line(g) if len(g) >= 3 else (g[0][1], False, ["too few readings: " + " / ".join(f for _, f in g)])
            if ditto[i][True] >= 2:     # a sub-entry: its ditto mark, which Vision often drops, seen by two readings
                line = (",, " + line[0],) + line[1:]
            out.append(line)
    return out


def main():
    voted, open_ = [], ["# Index lines the vote leaves open", "",
                        "Each is read on the scan; the reading goes into proofreading/index.md.", ""]
    n_open = n_all = 0
    for pdf in PAGES:
        voted.append(f"<!-- Page {pdf} -->")
        for i, (line, ok, doubts) in enumerate(vote(pdf)):
            n_all += 1
            voted.append(line if ok else f"{line}   ⟨?⟩")
            if not ok:
                n_open += 1
                open_.append(f"- {pdf}:{i} `{line}` — " + "; ".join(doubts))
        voted.append("")
    (ROOT / "proofreading" / "index-voted.md").write_text("\n".join(voted) + "\n", encoding="utf-8")
    (ROOT / "proofreading" / "index-open.md").write_text("\n".join(open_) + "\n", encoding="utf-8")
    print(f"{n_all} lines, {n_open} open")


if __name__ == "__main__":
    main()

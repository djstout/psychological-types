"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page,
and a correction must keep the page's count of lines: the lines' geometry, the headings (layout.STRUCTURE) and the
hand-set lines are found by their place on the page. A line to drop becomes empty; a signature or date set at the right
of a line stays on it (layout.split_signatures sets it on a line of its own).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    # words the readings ran together where the line is set tight
    (135, "ideaabout", "idea about"),
    (523, "intoopposition", "into opposition"),
    (218, "materiallife", "material life"),
    (230, "goodsense", "good sense"),
    (97, "gonedeep", "gone deep"),
    # words every reading got wrong
    (61, "unheavals", "upheavals"),
    (516, "of chiet", "of chief"),
    (271, "7.” Whosoever", "7. “Whosoever"),
    (273, "I. “Brahman is", "1. “Brahman is"),
    (275, "I. “When it", "1. “When it"),
    (276, "Io.” And this", "10. “And this"),
    (286, "I. “Rita is", "1. “Rita is"),
    (289, "II. The following inv", "11. The following inv"),
    # the book's misprints (book-errors.md)
    (275, "4 “Brahman is a light", "4. “Brahman is a light"),
    (175, "their opposion", "their opposition"),
    (377, "takes predecence", "takes precedence"),
    (418, "be subtantiated", "be substantiated"),
]

DATES_ON_PAGE = []

CORRECTIONS_1927 = []      # (none here)

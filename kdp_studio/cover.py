"""KDP Studio — cover calculator + basic cover builder.

Dimensions come from rules.cover_dimensions_pt(). The builder draws a
clean, print-ready cover skeleton (front / spine / back with safe zones
and the barcode box) that a designer then fills with art. Never guess
cover dimensions — always compute them from trim + pages + paper + ink.
"""
import os

from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas

from . import rules


def _wrap_text(text, font, size, max_width):
    """Wrap text to lines that fit max_width. Returns a list of lines."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if stringWidth(trial, font, size) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def _fit_size(text, font, start, max_width, minimum=14):
    size = start
    while size > minimum and stringWidth(text, font, size) > max_width:
        size -= 2
    return size


# ------------------------------------------------------------------ v1.3
# Genre Pop covers (trend brief, docs/cover-trend-brief.md, 5 Dec 2026):
# one saturated color owns the cover, a huge title on top, a BIG white
# panel showing a REAL puzzle from the book, a yellow "{N} PUZZLES"
# badge, and "WITH FULL ANSWER KEY". Patterns only — no cover, brand
# or text was copied; our brand stays PLAYFULINK.
COVER_THEMES = {
    # name: (background, dark/shadow+spine, badge text color is black)
    "sudoku": ("#1D4ED8", "#1E3A8A"),
    "crossword": ("#7C3AED", "#4C1D95"),
    "word_search": ("#16A34A", "#14532D"),
    "maze": ("#EA580C", "#7C2D12"),
    "mixed": ("#0F766E", "#134E4A"),
}
# v1.6: the four new puzzle types share the theme colour of their
# closest v1.1 cousin (same map as book_builder.THEME_FOR_TYPE).
COVER_THEME_FOR_TYPE = {
    "cryptogram": "crossword", "kakuro": "sudoku",
    "word_scramble": "word_search", "bingo": "maze",
}
COVER_BADGE = "#FACC15"  # yellow badge, black text — the count sells it
COVER_THEME_LABELS = {
    "sudoku": "Sudoku — blue",
    "crossword": "Crosswords — purple",
    "word_search": "Word Search — green",
    "maze": "Mazes — orange",
    "mixed": "Mixed — teal",
}

# ------------------------------------------------------------------ v1.6
# Direction B — "Big Number" (trend brief, docs/cover-trend-brief.md):
# cream field, the puzzle count as the hero number in huge black,
# the genre word in the one accent color, ONE giant puzzle, one
# benefit line. 2 colors only (+ black): cream, black, accent.
# No badge (the count IS the hero), no pencil, no motif — restraint
# is the design. The back cover stays the v1.4 designed back, so
# front and back share the theme accent.
COVER_BIG_NUMBER_CREAM = "#FAF6ED"
BIG_NUMBER_GENRE_WORDS = {
    "sudoku": "SUDOKU",
    "crossword": "CROSSWORDS",
    "word_search": "WORD SEARCH",
    "maze": "MAZES",
    "cryptogram": "CRYPTOGRAMS",
    "kakuro": "KAKURO",
    "word_scramble": "WORD SCRAMBLES",
    "bingo": "BINGO",
    "mixed": "MIXED PUZZLES",
}


def _draw_front_big_number(c, fx, back_w, h, s, b, theme, bg_hex, dark_hex,
                           title, author, puzzle_count, large_print,
                           sample_puzzle):
    """Draw the Big Number front (Direction B).

    Top to bottom, all inside the 0.25" safe zone: series label;
    book title (Archivo Black, black); the hero count in huge black
    Archivo Black; the genre word in the accent color; ONE giant
    puzzle drawn ALIVE (the same _draw_cover_puzzle as Genre Pop);
    one benefit line + the author, black. The subtitle is not shown
    on this front — the genre word carries that job, and the
    subtitle still appears on the back via the selling points.
    """
    cx = fx + back_w / 2
    title_font = get_title_font()
    # series label, small, black
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", max(9, int(12 * s)))
    c.drawCentredString(cx, h - b - 40 * s,
                        "P L A Y F U L I N K   P U Z Z L E   B O O K S")
    # book title, black, at most 2 lines
    title_lines, title_size = _fit_title_lines(
        title[:80] or "Puzzle Book", back_w - 72, int(30 * s),
        font=title_font)
    ty = h - b - 88 * s
    c.setFillColor(black)
    c.setFont(title_font, title_size)
    for line in title_lines:
        c.drawCentredString(cx, ty, line)
        ty -= title_size * 1.05
    # hero number: huge black count
    count_text = str(puzzle_count)
    num_size = int(160 * s)
    while num_size > 60 and stringWidth(
            count_text, title_font, num_size) > back_w - 120:
        num_size -= 10
    num_top = ty - 8 * s
    c.setFillColor(black)
    c.setFont(title_font, num_size)
    c.drawCentredString(cx, num_top - num_size, count_text)
    # Genre word follows the book's actual dominant puzzle type
    # (mixed for tied books) — NOT the theme colour family: a
    # Cryptogram book says CRYPTOGRAMS, not CROSSWORDS (its theme
    # colour is purple, borrowed from Crosswords).
    ptype = sample_puzzle[0] if sample_puzzle else theme
    genre_word = ("MIXED PUZZLES" if theme == "mixed"
                  else BIG_NUMBER_GENRE_WORDS.get(ptype, "MIXED PUZZLES"))
    genre_size = _fit_size(genre_word, title_font, int(48 * s),
                           back_w - 72, minimum=20)
    gy = num_top - num_size - 14 * s - genre_size
    c.setFillColor(HexColor(bg_hex))
    c.setFont(title_font, genre_size)
    c.drawCentredString(cx, gy, genre_word)
    # ONE giant puzzle, drawn ALIVE
    puzzle_top = gy - 22 * s
    # bottom reserve: benefit line + (large-print line) + author +
    # the safe zone — the puzzle must never crowd the bottom stack.
    bottom_reserve = (150 if large_print else 124) * s
    avail_h = puzzle_top - bottom_reserve
    pad = 56 * s if ptype == "maze" else 16 * s
    grid_size = max(180 * s, min(360 * s, back_w - 96 * s,
                                 avail_h - pad))
    grid_x0 = fx + (back_w - grid_size) / 2
    grid_top = puzzle_top - (28 * s if ptype == "maze" else 8 * s)
    _draw_cover_puzzle(c, sample_puzzle, grid_x0, grid_top, grid_size,
                       bg_hex, dark_hex)
    # one benefit line + author, black, inside the safe zone
    author_y = b + 0.25 * 72 + 14 * s
    c.setFillColor(black)
    c.setFont("Helvetica", max(10, int(13 * s)))
    if author:
        c.drawCentredString(cx, author_y, author[:60])
    benefit_y = author_y + 26 * s
    if large_print:
        c.setFillColor(HexColor(bg_hex))
        c.setFont("Helvetica-Bold", max(10, int(13 * s)))
        c.drawCentredString(cx, benefit_y, "★  LARGE PRINT  ★")
        benefit_y += 22 * s
    key_text = "WITH FULL ANSWER KEY"
    key_font = max(10, int(13 * s))
    key_w = stringWidth(key_text, "Helvetica-Bold", key_font)
    _draw_check(c, cx - key_w / 2 - 24 * s, benefit_y - 2 * s, 13 * s,
                HexColor(bg_hex), width=2.5)
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", key_font)
    c.drawCentredString(cx + 8 * s, benefit_y, key_text)


# ------------------------------------------------------------------ v1.8
# Direction C — "Title-as-Puzzle" (trend brief,
# docs/cover-trend-brief.md): the title words themselves are hidden
# in a word-search grid on the front cover and circled in the theme
# colour — the cover demonstrates the product AND the title in one
# image. Best for Word Search books (the brief's example: LARGE /
# PRINT / WORD / SEARCH found in the grid); the author may pick it
# for any book, and the form says so honestly.
#
# Honest note: the front grid is a REAL word search built from the
# title words (every word verified findable) — it is a cover puzzle
# generated for the title, not one of the book's interior puzzles.
# The back cover's "TRY ONE NOW!" card still shows two real puzzles
# from inside the book, so the back never misrepresents the contents.
TITLE_AS_PUZZLE_GRID = 12
TITLE_AS_PUZZLE_MAX_WORDS = 6
TITLE_AS_PUZZLE_CAPTION = "CAN YOU FIND THE TITLE WORDS?"


def title_search_words(title, size=TITLE_AS_PUZZLE_GRID,
                       max_words=TITLE_AS_PUZZLE_MAX_WORDS):
    """Title words that can hide in a size x size word search:
    3..size letters, upper-cased, de-duplicated, longest first
    (most visible in the grid). Returns [] when the title has no
    usable word (e.g. a one-letter title)."""
    import re
    words = []
    for w in re.split(r"[^A-Za-z]+", title or ""):
        w = w.upper()
        if 3 <= len(w) <= size and w not in words:
            words.append(w)
    words.sort(key=lambda w: -len(w))
    return words[:max_words]


def generate_title_word_search(title, size=TITLE_AS_PUZZLE_GRID, rng=None):
    """A real word search hiding the title words, every word verified
    findable. Returns the word-search dict, or None when the title
    has no usable word or the words cannot be placed — the caller
    then falls back to Genre Pop, never a broken cover."""
    from . import puzzles as _puzzles
    words = title_search_words(title, size=size)
    if not words:
        return None
    try:
        # Orthogonal directions only (across/down, either way): a
        # diagonal word's axis-aligned circle would enclose a square
        # of unrelated letters and read as a mistake — the critic
        # round caught exactly that on the first renders.
        ws = _puzzles.generate_word_search(
            size=size, words=words, rng=rng,
            directions=[(0, 1), (0, -1), (1, 0), (-1, 0)])
    except (RuntimeError, ValueError):
        return None
    ok, _missing = _puzzles.verify_word_search(ws)
    return ws if ok else None


def _draw_front_title(c, cx, ty, title, max_width, start_size,
                      title_font, dark_hex):
    """Draw the huge two-tone front title (last word yellow, dark
    shadow), at most 2 lines, first baseline at ty. Returns
    (y_below_last_line, title_size). Shared by Genre Pop and
    Title-as-Puzzle so the two styles can never drift apart."""
    title_lines, title_size = _fit_title_lines(
        title[:80] or "Puzzle Book", max_width, start_size,
        font=title_font)
    line_h = title_size * 1.02
    last_word = (title[:80] or "Puzzle Book").split()[-1]
    for li, line in enumerate(title_lines):
        if (li == len(title_lines) - 1 and " " in line
                and line.endswith(last_word)):
            prefix = line[: -len(last_word)].rstrip()
            w_prefix = stringWidth(prefix + " ", title_font,
                                   title_size)
            w_last = stringWidth(last_word, title_font, title_size)
            x0 = cx - (w_prefix + w_last) / 2
            c.setFillColor(HexColor(dark_hex))
            c.setFont(title_font, title_size)
            c.drawString(x0 + 3, ty - 3, prefix + " ")
            c.drawString(x0 + w_prefix + 3, ty - 3, last_word)
            c.setFillColor(white)
            c.drawString(x0, ty, prefix + " ")
            c.setFillColor(HexColor(COVER_BADGE))
            c.drawString(x0 + w_prefix, ty, last_word)
        else:
            c.setFillColor(HexColor(dark_hex))
            c.setFont(title_font, title_size)
            c.drawCentredString(cx + 3, ty - 3, line)
            c.setFillColor(white)
            c.drawCentredString(cx, ty, line)
        ty -= line_h
    return ty, title_size


def _draw_front_bottom(c, cx, badge_y_top, puzzle_count, large_print,
                       author, s, dark_hex, large_print_line=True):
    """The shared front bottom stack (Genre Pop + Title-as-Puzzle):
    yellow count badge with vector stars, 'WITH FULL ANSWER KEY'
    with a vector check, the '★ LARGE PRINT ★' line when set, the
    author. badge_y_top is the top of the badge; the stack hangs
    down from there. large_print_line=False suppresses the LARGE
    PRINT line (Title-as-Puzzle shows it as a pill instead)."""
    if puzzle_count:
        badge_text = f"{puzzle_count} PUZZLES"
        badge_font = max(12, int(26 * s))
        text_w = stringWidth(badge_text, "Helvetica-Bold", badge_font)
        star_r = 9 * s
        badge_w = (text_w + 56 * s
                   + 2 * (star_r * 2 + 12 * s))
        badge_h = 52 * s
        c.setFillColor(HexColor(COVER_BADGE))
        c.setStrokeColor(HexColor(dark_hex))
        c.setLineWidth(1.5)
        c.roundRect(cx - badge_w / 2, badge_y_top - badge_h, badge_w,
                    badge_h, badge_h / 2, stroke=1, fill=1)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", badge_font)
        c.drawCentredString(cx, badge_y_top - badge_h / 2 - badge_font * 0.35,
                            badge_text)
        _draw_star(c, cx - text_w / 2 - 12 * s - star_r,
                   badge_y_top - badge_h / 2, star_r, black)
        _draw_star(c, cx + text_w / 2 + 12 * s + star_r,
                   badge_y_top - badge_h / 2, star_r, black)
    key_y = badge_y_top - (52 * s if puzzle_count else 0) - 26 * s
    key_text = "WITH FULL ANSWER KEY"
    key_font = max(10, int(13 * s))
    key_w = stringWidth(key_text, "Helvetica-Bold", key_font)
    _draw_check(c, cx - key_w / 2 - 24 * s, key_y - 2 * s, 13 * s,
                HexColor(COVER_BADGE), width=2.5)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", key_font)
    c.drawCentredString(cx + 8 * s, key_y, key_text)
    lp_line = large_print and large_print_line
    if lp_line:
        c.setFont("Helvetica-Bold", max(10, int(13 * s)))
        c.drawCentredString(cx, key_y - 22 * s, "★  LARGE PRINT  ★")
    if author:
        c.setFont("Helvetica", max(10, int(13 * s)))
        c.drawCentredString(cx, key_y - (46 * s if lp_line else 24 * s),
                            author[:60])


def _draw_front_title_as_puzzle(c, fx, back_w, h, s, b, theme, bg_hex,
                                dark_hex, title, subtitle, author,
                                puzzle_count, large_print, title_ws):
    """Draw the Title-as-Puzzle front (Direction C).

    Top to bottom, all inside the 0.25" safe zone: series label;
    the huge two-tone title; a yellow rule; the subtitle in yellow;
    a yellow LARGE PRINT pill when set; the 'CAN YOU FIND THE
    TITLE WORDS?' caption; a BIG white panel with the word-search
    grid hiding the title words, every one circled in the theme
    colour, with the vector pencil across its corner; the shared
    bottom stack (count badge + answer key + author)."""
    cx = fx + back_w / 2
    title_font = get_title_font()
    # faint background motif first — texture behind everything
    _draw_front_motif(c, theme, fx, back_w, h, s)
    # series label
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", max(9, int(12 * s)))
    c.drawCentredString(cx, h - b - 40 * s,
                        "P L A Y F U L I N K   P U Z Z L E   B O O K S")
    # huge title, white with a strong dark shadow (max 2 lines)
    ty = h - b - 96 * s
    ty, title_size = _draw_front_title(c, cx, ty, title, back_w - 72,
                                       int(64 * s), title_font, dark_hex)
    line_h = title_size * 1.02
    # yellow rule under the title
    rule_w = min(150 * s, (back_w - 72) * 0.5)
    c.setFillColor(HexColor(COVER_BADGE))
    c.rect(cx - rule_w / 2, ty + line_h - title_size * 0.30,
           rule_w, 4.5 * s, stroke=0, fill=1)
    # subtitle in yellow
    sub_y = ty - 8 * s
    if subtitle:
        sub_size = _fit_size(subtitle[:90], "Helvetica-Bold",
                             max(11, int(16 * s)), back_w - 72, minimum=10)
        c.setFillColor(HexColor(COVER_BADGE))
        c.setFont("Helvetica-Bold", sub_size)
        c.drawCentredString(cx, sub_y, subtitle[:90])
        sub_y -= sub_size + 6 * s
    # audience pill (LARGE PRINT) — the brief puts it on top
    if large_print:
        pill_text = "★  LARGE PRINT  ★"
        pill_font = max(10, int(13 * s))
        pill_w = stringWidth(pill_text, "Helvetica-Bold",
                             pill_font) + 36 * s
        pill_h = 30 * s
        pill_y = sub_y - pill_h
        c.setFillColor(HexColor(COVER_BADGE))
        c.setStrokeColor(HexColor(dark_hex))
        c.setLineWidth(1.5)
        c.roundRect(cx - pill_w / 2, pill_y, pill_w, pill_h,
                    pill_h / 2, stroke=1, fill=1)
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", pill_font)
        c.drawCentredString(cx, pill_y + pill_h / 2 - pill_font * 0.35,
                            pill_text)
        sub_y = pill_y - 10 * s
    # caption: the invitation to find the title words
    cap_font = max(10, int(14 * s))
    c.setFillColor(HexColor(COVER_BADGE))
    c.setFont("Helvetica-Bold", cap_font)
    c.drawCentredString(cx, sub_y - cap_font, TITLE_AS_PUZZLE_CAPTION)
    panel_top = sub_y - cap_font - 26 * s
    # big white puzzle panel — same bottom-stack reserve as Genre
    # Pop, so the author can never land inside the safe zone.
    bottom_stack = 22 + 52 + 26 + (46 if large_print else 24)
    badge_block = bottom_stack * s + 0.25 * 72 + 18
    avail_h = panel_top - badge_block
    grid_size = max(120 * s, min(380 * s, back_w - 72 - 48 * s,
                                 avail_h - 44 * s))
    panel_w = grid_size + 48 * s
    panel_h = grid_size + 44 * s
    panel_x0 = fx + (back_w - panel_w) / 2
    # drop shadow first, then the white panel with a thicker border
    c.saveState()
    c.setFillColor(black)
    c.setFillAlpha(0.28)
    c.roundRect(panel_x0 + 6 * s, panel_top - panel_h - 6 * s,
                panel_w, panel_h, 14, stroke=0, fill=1)
    c.restoreState()
    c.setFillColor(white)
    c.setStrokeColor(HexColor(dark_hex))
    c.setLineWidth(3)
    c.roundRect(panel_x0, panel_top - panel_h, panel_w, panel_h,
                14, stroke=1, fill=1)
    grid_x0 = fx + (back_w - grid_size) / 2
    grid_top = panel_top - 22 * s
    from . import puzzles as _puzzles
    cell = grid_size / title_ws["size"]
    _puzzles.draw_word_search_grid(c, title_ws, grid_x0, grid_top,
                                   grid_size, max(10, cell * 0.62))
    # Circle EVERY title word — they are the point of this cover.
    _circle_word_search_words(c, title_ws, title_ws["words"],
                              grid_x0, grid_top, grid_size, bg_hex)
    # The pencil: the 'puzzle being solved' moment.
    _draw_pencil(c, grid_x0 + grid_size - 6 * s,
                 grid_top - grid_size + 48 * s, 38, 112 * s, 13 * s)
    # shared bottom stack (badge + answer key + author); the LARGE
    # PRINT line is suppressed here — the pill above carries it.
    badge_y_top = panel_top - panel_h - 22 * s
    _draw_front_bottom(c, cx, badge_y_top, puzzle_count, large_print,
                       author, s, dark_hex, large_print_line=False)


# ------------------------------------------------------------------ v1.5
# Title font: Archivo Black (SIL OFL 1.1 — licence-clear, shipped in
# kdp_studio/fonts/ with its OFL.txt). It won the v1.5 head-to-head
# (docs/font-test-v15-headtohead.md) among licence-clear fonts: the
# closest OFL analogue to Expo Black, which stays LOCKED pending
# licence proof from Salah. The font is registered lazily; if the
# file is ever missing the title falls back to Helvetica-Bold —
# never a crash, never a silent substitution the tests cannot see
# (see tests/test_cover_design.py).
TITLE_FONT_NAME = "CoverTitle"
TITLE_FONT_FILE = "ArchivoBlack-Regular.ttf"
# What PDF readers report for the embedded font (the family name
# inside the TTF — ReportLab embeds under the font's own name, not
# the registered alias). Tests check spans for this string.
TITLE_FONT_FAMILY = "ArchivoBlack"
TITLE_FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "fonts", TITLE_FONT_FILE)
_title_font_checked = False
_title_font_available = False


def get_title_font():
    """Return the registered display font for cover titles, or
    'Helvetica-Bold' when the font file is missing/unreadable."""
    global _title_font_checked, _title_font_available
    if _title_font_checked:
        return TITLE_FONT_NAME if _title_font_available else "Helvetica-Bold"
    _title_font_checked = True
    try:
        if os.path.isfile(TITLE_FONT_PATH):
            if TITLE_FONT_NAME not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(
                    TTFont(TITLE_FONT_NAME, TITLE_FONT_PATH))
            _title_font_available = True
    except Exception:
        _title_font_available = False
    return TITLE_FONT_NAME if _title_font_available else "Helvetica-Bold"


def reset_title_font_cache():
    """Tests only: forget the lazy check so a patched path is honored."""
    global _title_font_checked, _title_font_available
    _title_font_checked = False
    _title_font_available = False


# ------------------------------------------------------------------ v1.8.3
# Skeleton font: DejaVu Sans / Bold (Bitstream Vera licence, shipped
# in kdp_studio/fonts/ with LICENSE-DejaVu.txt). The cover skeleton
# used non-embedded Helvetica before; KDP asks for embedded fonts.
# Registered lazily like the title font, Helvetica fallback if the
# files are ever missing.
SKELETON_FONT_NAME = "SkeletonSans"
SKELETON_FONT_BOLD_NAME = "SkeletonSans-Bold"
_FONTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "fonts")
_skeleton_fonts_checked = False
_skeleton_fonts_available = False


def get_skeleton_fonts():
    """(regular, bold) font names for the cover skeleton — embedded
    DejaVu when present, Helvetica pair as fallback."""
    global _skeleton_fonts_checked, _skeleton_fonts_available
    if not _skeleton_fonts_checked:
        _skeleton_fonts_checked = True
        try:
            for name, fname in (
                    (SKELETON_FONT_NAME, "DejaVuSans.ttf"),
                    (SKELETON_FONT_BOLD_NAME, "DejaVuSans-Bold.ttf")):
                path = os.path.join(_FONTS_DIR, fname)
                if not os.path.isfile(path):
                    raise FileNotFoundError(path)
                if name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(name, path))
            _skeleton_fonts_available = True
        except Exception:
            _skeleton_fonts_available = False
    if _skeleton_fonts_available:
        return SKELETON_FONT_NAME, SKELETON_FONT_BOLD_NAME
    return "Helvetica", "Helvetica-Bold"


# ------------------------------------------------------------------ v1.4
# Critic round (docs/critic-v13.md, 5 Dec 2026): v1.3 was clean but
# read as a template, not a designed cover — flat field, sterile
# puzzle, default Helvetica-Bold everywhere, and an unfinished back.
# v1.4 adds what the bestselling covers have: a faint background
# motif, a puzzle that looks SOLVED (highlighted cells / a traced
# path), a vector pencil, colour-layered type, a panel with real
# depth, and a back cover that is designed (benefit boxes + a
# two-puzzle card). All drawn in vector with the Helvetica family
# only — no new fonts, no images, nothing copied.

def _draw_star(c, cx, cy, r, color):
    """A 5-point vector star (drawn, never typed — crisper than any
    font glyph at small sizes)."""
    import math
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    p = c.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    c.setFillColor(color)
    c.drawPath(p, stroke=0, fill=1)


def _draw_check(c, x, y, size, color, width=None):
    """A vector check mark inside the box (x, y, size)."""
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(width or max(2.0, size * 0.14))
    c.setLineCap(1)
    c.setLineJoin(1)
    p = c.beginPath()
    p.moveTo(x + size * 0.18, y + size * 0.50)
    p.lineTo(x + size * 0.42, y + size * 0.24)
    p.lineTo(x + size * 0.84, y + size * 0.78)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def _draw_pencil(c, tip_x, tip_y, angle_deg, length, width):
    """A diagonal vector pencil, tip at (tip_x, tip_y), body running
    down-right at angle_deg below the horizontal — the 'puzzle being
    solved' moment the bestselling covers all use. The tip points
    up-left into the grid; the eraser ends past the panel corner."""
    c.saveState()
    c.translate(tip_x, tip_y)
    c.rotate(-angle_deg)
    # body
    c.setFillColor(HexColor("#FBBF24"))
    c.setStrokeColor(HexColor("#B45309"))
    c.setLineWidth(0.75)
    c.rect(0, -width / 2, length, width, stroke=1, fill=1)
    # darker stripe along the body
    c.setFillColor(HexColor("#D97706"))
    c.rect(0, -width / 2, length, width * 0.22, stroke=0, fill=1)
    # wood tip (pointing up-left in page space)
    p = c.beginPath()
    p.moveTo(0, -width / 2)
    p.lineTo(0, width / 2)
    p.lineTo(-16, 0)
    p.close()
    c.setFillColor(HexColor("#F3D9A4"))
    c.setStrokeColor(HexColor("#B45309"))
    c.drawPath(p, stroke=1, fill=1)
    # graphite
    p = c.beginPath()
    p.moveTo(-16, 0)
    p.lineTo(-7, -width * 0.22)
    p.lineTo(-7, width * 0.22)
    p.close()
    c.setFillColor(HexColor("#374151"))
    c.drawPath(p, stroke=0, fill=1)
    # ferrule + eraser
    c.setFillColor(HexColor("#9CA3AF"))
    c.rect(length, -width / 2, 5, width, stroke=0, fill=1)
    c.setFillColor(HexColor("#F472B6"))
    c.roundRect(length + 5, -width / 2, 12, width, 3, stroke=0, fill=1)
    c.restoreState()


_FRONT_MOTIF = {
    # theme: (glyphs, kind) — "text" draws oversized letters/digits,
    # "square" faint squares (crossword), "circle" faint discs (maze).
    "sudoku": ("57932", "text"),
    "crossword": (None, "square"),
    "word_search": ("SEARCH", "text"),
    "maze": (None, "circle"),
    "mixed": ("579ACE", "text"),
}


def _draw_front_motif(c, theme, fx, back_w, h, s):
    """Faint oversized glyphs on the theme field — the background
    device every bestselling cover has (faint numbers / letters /
    rays) and v1.3 lacked. White at ~9% alpha: visible as texture,
    invisible as content. Deterministic positions in the margins,
    so the title, panel and badge stay clean; the panel is drawn
    after the motif and covers any overlap."""
    glyphs, kind = _FRONT_MOTIF.get(theme, _FRONT_MOTIF["mixed"])
    spots = [
        (fx + 52 * s, h - 330 * s, 84 * s, -10),
        (fx + back_w - 52 * s, h - 360 * s, 96 * s, 8),
        (fx + 58 * s, h - 540 * s, 76 * s, 6),
        (fx + back_w - 58 * s, h - 580 * s, 88 * s, -8),
        (fx + 62 * s, 108 * s, 72 * s, -6),
        (fx + back_w - 62 * s, 96 * s, 80 * s, 10),
    ]
    c.saveState()
    c.setFillColor(white)
    c.setFillAlpha(0.09)
    if kind == "text":
        for i, (x, y, size, rot) in enumerate(spots):
            c.saveState()
            c.translate(x, y)
            c.rotate(rot)
            c.setFont("Helvetica-Bold", size)
            c.drawCentredString(0, 0, glyphs[i % len(glyphs)])
            c.restoreState()
    elif kind == "square":
        for x, y, size, _rot in spots:
            c.rect(x - size / 2, y - size / 2, size, size,
                   stroke=0, fill=1)
    else:  # circle
        for x, y, size, _rot in spots:
            c.circle(x, y, size / 2, stroke=0, fill=1)
    c.restoreState()


def _second_sample_puzzle(sample_puzzle):
    """A second real puzzle of the SAME type as the sample, for the
    back cover's two-puzzle card. Never a different type — the back
    must only show what the book contains."""
    from . import puzzles as _puzzles
    if not sample_puzzle:
        return ("sudoku", _puzzles.generate_sudoku("medium"))
    ptype, _data = sample_puzzle
    if ptype == "sudoku":
        return ("sudoku", _puzzles.generate_sudoku("medium"))
    if ptype == "crossword":
        return ("crossword", _puzzles.generate_crossword("general", 15))
    if ptype == "word_search":
        return ("word_search",
                _puzzles.generate_word_search("general", 15))
    if ptype == "maze":
        return ("maze", _puzzles.generate_maze("medium"))
    if ptype == "cryptogram":
        return ("cryptogram", _puzzles.generate_cryptogram("medium"))
    if ptype == "kakuro":
        return ("kakuro", _puzzles.generate_kakuro("medium"))
    if ptype == "word_scramble":
        return ("word_scramble",
                _puzzles.generate_word_scramble("general", "medium"))
    if ptype == "bingo":
        return ("bingo", _puzzles.generate_bingo_set(1)["cards"][0])
    return ("sudoku", _puzzles.generate_sudoku("medium"))


def _fit_title_lines(title, max_width, start_size, font="Helvetica-Bold"):
    """Wrap the title to at most 2 lines, shrinking until it fits.
    Returns (lines, size)."""
    size = start_size
    while size > 24:
        lines = _wrap_text(title, font, size, max_width)
        if len(lines) <= 2:
            return lines, size
        size -= 4
    return _wrap_text(title, font, 24, max_width)[:2], 24


def _circle_word_search_words(c, ws, words, x0, y_top, grid_size,
                              theme_hex):
    """Circle the given hidden words in the theme colour (5 pt) —
    the bold circles the bestselling covers use. words are keys of
    ws["placements"]; a missing word is skipped, never a crash."""
    n = ws["size"]
    cell = grid_size / n
    c.saveState()
    c.setStrokeColor(HexColor(theme_hex))
    c.setLineWidth(5)
    for word in words:
        cells = ws["placements"].get(word)
        if not cells:
            continue
        rows = [r for r, _cc in cells]
        cols = [cc for _r, cc in cells]
        rx = x0 + min(cols) * cell - cell * 0.18
        ry_top = y_top - min(rows) * cell + cell * 0.18
        rw = (max(cols) - min(cols) + 1) * cell + cell * 0.36
        rh = (max(rows) - min(rows) + 1) * cell + cell * 0.36
        c.roundRect(rx, ry_top - rh, rw, rh, cell * 0.45,
                    stroke=1, fill=0)
    c.restoreState()


def _draw_cover_puzzle(c, sample_puzzle, x0, y_top, grid_size, theme_hex,
                       dark_hex):
    """Draw the book's own puzzle inside a white panel.

    sample_puzzle is (type, data): Sudoku data is a (puzzle, solution)
    tuple, Crossword/Word Search/Maze data is the generated dict from
    puzzles.py, Bingo data is one card dict, Cryptogram/Word Scramble
    data is the generated dict. The puzzle is drawn ALIVE, the way
    the bestselling covers draw it: Sudoku gets a row of just-solved
    cells highlighted in yellow with the solution digits in the dark
    theme colour; Crossword gets its longest across word highlighted
    in yellow with its letters shown; Word Search gets 3 words
    circled in bold theme colour; Maze gets its solution path traced
    in the theme colour; Kakuro gets one just-solved run highlighted;
    Bingo gets its FREE centre circled; Cryptogram and Word Scramble
    use their compact panel variants.
    """
    from . import puzzles as _puzzles

    if not sample_puzzle:
        # No puzzle supplied (direct call): a real generated Sudoku so
        # the panel is never empty decoration.
        sample_puzzle = ("sudoku", _puzzles.generate_sudoku("medium"))
    ptype, data = sample_puzzle
    if ptype == "sudoku":
        puzzle = data[0] if isinstance(data, tuple) else data
        solution = (data[1] if isinstance(data, tuple)
                    and len(data) > 1 else None)
        cell = grid_size / 9.0
        font_pt = max(11, cell * 0.55)
        chosen = []
        if solution:
            # A row of just-solved cells: the row with the most empty
            # cells (up to 5), highlighted in yellow.
            empties = [(r, cc) for r in range(9) for cc in range(9)
                       if not puzzle[r][cc]]
            if empties:
                from collections import Counter
                rows = Counter(r for r, _cc in empties)
                best_row = max(rows, key=lambda r: rows[r])
                chosen = [(r, cc) for r, cc in empties
                          if r == best_row][:5] or empties[:5]
                for r, cc in chosen:
                    c.setFillColor(HexColor(COVER_BADGE))
                    c.rect(x0 + cc * cell, y_top - (r + 1) * cell,
                           cell, cell, stroke=0, fill=1)
        _puzzles.draw_sudoku_grid(c, puzzle, x0, y_top, grid_size,
                                  font_pt)
        for r, cc in chosen:
            c.setFillColor(HexColor(dark_hex))
            c.setFont("Helvetica-Bold", font_pt)
            c.drawCentredString(
                x0 + (cc + 0.5) * cell,
                y_top - (r + 0.5) * cell - font_pt * 0.35,
                str(solution[r][cc]))
    elif ptype == "crossword":
        _puzzles.draw_crossword_grid(c, data, x0, y_top, grid_size)
        # Highlight the longest across word (yellow tint + letters),
        # so the grid reads as a puzzle being solved.
        across = [p for p in data.get("placements", [])
                  if p.get("direction") == "across"]
        if across:
            best = max(across, key=lambda p: len(p["word"]))
            word = best["word"]
            r0, c0 = best["row"], best["col"]
            cell = grid_size / data["size"]
            c.saveState()
            c.setFillColor(HexColor(COVER_BADGE))
            c.setFillAlpha(0.55)
            for i in range(len(word)):
                c.rect(x0 + (c0 + i) * cell + 1.5,
                       y_top - (r0 + 1) * cell + 1.5,
                       cell - 3, cell - 3, stroke=0, fill=1)
            c.restoreState()
            for i, ch in enumerate(word):
                c.setFillColor(HexColor(dark_hex))
                c.setFont("Helvetica-Bold", max(10, cell - 8))
                c.drawCentredString(
                    x0 + (c0 + i + 0.5) * cell,
                    y_top - (r0 + 1) * cell + cell / 2 - 5, ch)
    elif ptype == "word_search":
        n = data["size"]
        cell = grid_size / n
        _puzzles.draw_word_search_grid(c, data, x0, y_top, grid_size,
                                       max(10, cell * 0.62))
        # Circle the 3 longest hidden words in the theme color —
        # bold (5 pt) now, like the bestselling covers.
        words = sorted(data["placements"],
                       key=lambda w: -len(w))[:3]
        _circle_word_search_words(c, data, words, x0, y_top,
                                  grid_size, theme_hex)
    elif ptype == "maze":
        # draw_maze draws START/FINISH in the ambient fill color —
        # force black so the labels stay visible on the white panel.
        c.setFillColor(black)
        c.setStrokeColor(black)
        _puzzles.draw_maze(c, data, x0, y_top, grid_size)
        # Trace the solution path in the theme colour.
        path = _puzzles.maze_solution_cells(data)
        if path:
            cell = grid_size / data["cols"]
            pts = [(x0 + (cc + 0.5) * cell,
                    y_top - (rr + 0.5) * cell) for rr, cc in path]
            c.saveState()
            c.setStrokeColor(HexColor(theme_hex))
            c.setLineWidth(5)
            c.setLineJoin(1)
            c.setLineCap(1)
            p = c.beginPath()
            p.moveTo(*pts[0])
            for pt in pts[1:]:
                p.lineTo(*pt)
            c.drawPath(p, stroke=1, fill=0)
            c.restoreState()
    elif ptype == "cryptogram":
        # Compact panel: the first lines of the cipher with their
        # answer boxes, so the panel reads as a code being cracked.
        _puzzles.draw_cryptogram_panel(c, data, x0, y_top, grid_size)
    elif ptype == "kakuro":
        _puzzles.draw_kakuro_grid(c, data, x0, y_top, grid_size)
        # Highlight one just-solved run (yellow + solution digits),
        # like the Sudoku row — derived from the solution so it can
        # never disagree with the puzzle. Never breaks the cover:
        # any shape surprise just skips the highlight.
        try:
            sol = data["solution"]
            size = data["size"]
            cell = grid_size / size
            run = []
            for (r, cc), clue in sorted(data["clues"].items()):
                if clue.get("across"):
                    j = cc + 1
                    while (j < size and sol[r][j] is not None):
                        run.append((r, j))
                        j += 1
                    if len(run) >= 2:
                        break
                    run = []
            for r, cc in run:
                c.setFillColor(HexColor(COVER_BADGE))
                c.rect(x0 + cc * cell, y_top - (r + 1) * cell,
                       cell, cell, stroke=0, fill=1)
            for r, cc in run:
                c.setFillColor(HexColor(dark_hex))
                c.setFont("Helvetica-Bold", max(10, cell * 0.5))
                c.drawCentredString(
                    x0 + (cc + 0.5) * cell,
                    y_top - (r + 0.5) * cell - max(10, cell * 0.5) * 0.35,
                    str(sol[r][cc]))
        except Exception:
            pass
    elif ptype == "word_scramble":
        # Compact panel: the first scrambled words in large letters
        # with their answer boxes underneath.
        _puzzles.draw_word_scramble_panel(c, data, x0, y_top, grid_size)
    elif ptype == "bingo":
        _puzzles.draw_bingo_card(c, data, x0, y_top, grid_size)
        # The FREE centre is already "marked" — circle it in the
        # theme colour so the card reads as a game in progress.
        # v1.7: the circle wraps the STAR only, never the word FREE
        # below it. The card is a header row + 5 grid rows (6 rows
        # total); the FREE cell (grid row 2, col 2) spans
        # y_top-3*cell .. y_top-4*cell, and the star centre sits
        # BINGO_FREE_STAR_CY up from the cell bottom (see
        # puzzles.py) — the circle is centred on the star with
        # radius BINGO_FREE_CIRCLE_R, so its bottom edge stays a
        # clear gap above the FREE text. The old circle (centred on
        # the cell, radius 0.42*cell) cut straight through the word.
        cell = grid_size / 6.0
        cx = x0 + 2.5 * cell
        cy = (y_top - 4 * cell
              + cell * _puzzles.BINGO_FREE_STAR_CY)
        c.saveState()
        c.setStrokeColor(HexColor(theme_hex))
        c.setLineWidth(4)
        c.circle(cx, cy, cell * _puzzles.BINGO_FREE_CIRCLE_R,
                 stroke=1, fill=0)
        c.restoreState()
    else:  # unknown type — fall back to a Sudoku panel
        puzzle, _sol = _puzzles.generate_sudoku("medium")
        cell = grid_size / 9.0
        _puzzles.draw_sudoku_grid(c, puzzle, x0, y_top, grid_size,
                                  max(11, cell * 0.55))


def build_book_cover(out_pdf, trim_w=8.5, trim_h=11.0, pages=110,
                     ink="black", paper="white", title="",
                     subtitle="", author="", back_text="",
                     front_bg="#122A6E", spine_bg="#122A6E",
                     back_bg="#F5F1E8", accent="#E8A33D",
                     theme="auto", sample_puzzle=None, puzzle_count=0,
                     large_print=False, selling_points=None,
                     style="genre_pop"):
    """Draw a REAL designed book cover (v1.5 — Archivo Black title).

    Front (top to bottom, all inside the 0.25" safe zone): the
    "PLAYFULINK PUZZLE BOOKS" series label; a HUGE two-tone title
    set in Archivo Black (last word yellow) with a strong shadow and
    subtitle in yellow; a BIG white panel with a drop shadow showing
    a REAL puzzle from this book, drawn ALIVE (highlighted cells /
    a traced path) with a vector pencil across its corner; a yellow
    "{N} PUZZLES" badge with vector stars; "WITH FULL ANSWER KEY";
    the author. A faint motif of oversized glyphs textures the
    theme field behind it all.
    Spine: theme-dark, author + title rotated — only when pages >= 80
    AND the text fits inside the spine clearances (0.0625" each side).
    Back: a theme-color band + bold headline with a yellow rule,
    benefit BOXES (tinted, theme chip + vector check) instead of
    plain bullets, a full-width "TRY ONE NOW!" card with TWO real
    puzzles from the book side by side, and the clear white barcode
    box (2 x 1.2").

    theme: "auto" (from the sample puzzle's type, else "mixed"),
    or one of "sudoku" / "crossword" / "word_search" / "maze" /
    "mixed". sample_puzzle is (type, data) as described in
    _draw_cover_puzzle. puzzle_count is the real count for the badge
    (0 hides the badge). front_bg/spine_bg/back_bg/accent are kept
    for backward compatibility and are superseded by the theme.
    style: "genre_pop" (default — theme field, big puzzle panel,
    yellow count badge), "big_number" (Direction B — cream field,
    the count as the hero number, genre word in the accent color,
    one giant puzzle; needs a real puzzle_count, otherwise it falls
    back to genre_pop) or "title_as_puzzle" (Direction C — the title
    words hidden in a word-search grid and circled in the theme
    colour; falls back to genre_pop when the title has no usable
    word).

    Returns (out_pdf, spine_text_drawn).
    """
    if theme == "auto":
        if sample_puzzle and sample_puzzle[0] in COVER_THEMES:
            theme = sample_puzzle[0]
        elif sample_puzzle and sample_puzzle[0] in COVER_THEME_FOR_TYPE:
            theme = COVER_THEME_FOR_TYPE[sample_puzzle[0]]
        else:
            theme = "mixed"
    if theme not in COVER_THEMES:
        theme = "mixed"
    bg_hex, dark_hex = COVER_THEMES[theme]
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper)
    c = rl_canvas.Canvas(out_pdf, pagesize=(w, h))
    b = rules.BLEED_IN * 72
    back_w = trim_w * 72
    safe = 0.25 * 72  # 18 pt safe zone
    fx = b + back_w + spine_pt  # front panel left edge
    # Scale factor: all front sizes are designed for 8.5x11 and shrink
    # proportionally on smaller trims (6x9, 8.5x8.5).
    s = min(back_w / 612.0, (trim_h * 72.0) / 792.0)
    # ---- back cover: white, theme band on top ----
    c.setFillColor(white)
    c.rect(0, 0, b + back_w, h, stroke=0, fill=1)
    band_h = 124 * s
    c.setFillColor(HexColor(bg_hex))
    c.rect(0, h - band_h, b + back_w, band_h, stroke=0, fill=1)
    # ---- spine: theme dark ----
    c.setFillColor(HexColor(dark_hex))
    c.rect(b + back_w, 0, spine_pt, h, stroke=0, fill=1)
    # ---- front cover: theme color, full bleed — or cream for
    # Big Number (Direction B), where the count is the hero.
    c.setFillColor(HexColor(COVER_BIG_NUMBER_CREAM
                            if style == "big_number" else bg_hex))
    c.rect(fx, 0, back_w + b, h, stroke=0, fill=1)
    # barcode box (back, lower right): 2 x 1.2", clear white
    bw, bh = rules.BARCODE_W_IN * 72, rules.BARCODE_H_IN * 72
    bx = b + back_w - safe - bw
    by = b + safe
    c.setFillColor(white)
    c.rect(bx, by, bw, bh, stroke=0, fill=1)
    # ---- back-cover content ----
    # v1.4: the back is DESIGNED, not left over. A smaller band with
    # a yellow rule, benefit BOXES (tinted, with a theme chip +
    # vector check) instead of plain bullets, and a full-width
    # "TRY ONE NOW!" card showing TWO real puzzles from the book
    # side by side — the product itself fills the space the old back
    # left empty. The barcode box (lower right) stays clear white.
    cx_back = (b + back_w) / 2
    head_lines, head_size = _fit_title_lines(
        "HOURS OF BRAIN-TRAINING FUN", back_w - 72, int(28 * s) + 2)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", head_size)
    hy = h - band_h / 2 + (len(head_lines) - 1) * head_size * 0.5
    for line in head_lines:
        c.drawCentredString(cx_back, hy, line)
        hy -= head_size * 1.05
    # yellow rule under the headline, inside the band
    last_base = hy + head_size * 1.05
    rule_w = 120 * s
    c.setFillColor(HexColor(COVER_BADGE))
    c.rect(cx_back - rule_w / 2, last_base - head_size * 0.55,
           rule_w, 3.5 * s, stroke=0, fill=1)
    points = selling_points
    if points is None:
        points = [back_text] if back_text else []
    points = points[:4]
    # benefit boxes: one tinted box per point, chip + vector check
    n_boxes = len(points)
    box_h = (46 if n_boxes <= 3 else 42) * s
    box_gap = (8 if n_boxes <= 3 else 7) * s
    box_x0 = b + 36 * s
    box_w = back_w - 72 * s
    y_top = h - band_h - 20 * s
    for point in points:
        box_top = y_top
        c.saveState()
        c.setFillColor(HexColor(bg_hex))
        c.setFillAlpha(0.10)
        c.roundRect(box_x0, box_top - box_h, box_w, box_h, 8,
                    stroke=0, fill=1)
        c.restoreState()
        chip = 26 * s
        chip_x = box_x0 + 14 * s
        chip_y = box_top - box_h / 2 - chip / 2
        c.setFillColor(HexColor(bg_hex))
        c.roundRect(chip_x, chip_y, chip, chip, 5, stroke=0, fill=1)
        _draw_check(c, chip_x, chip_y, chip, white)
        font_size = max(11, int(13 * s))
        text_x = chip_x + chip + 12 * s
        lines = _wrap_text(point, "Helvetica-Bold", font_size,
                           box_w - (14 * s + chip + 12 * s + 12 * s))
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", font_size)
        if len(lines) == 1:
            c.drawString(text_x, box_top - box_h / 2 - font_size * 0.35,
                         lines[0])
        else:
            ly = box_top - box_h / 2 + font_size * 0.55
            for line in lines[:2]:
                c.drawString(text_x, ly, line)
                ly -= font_size * 1.15
        y_top -= box_h + box_gap
    boxes_end = y_top + box_gap
    # "TRY ONE NOW!" card: two real puzzles from the book, side by
    # side. The card is sized to fit the space left above the footer
    # (which the barcode box and PLAYFULINK occupy), so the layout
    # holds on every trim; the card is skipped if the puzzles would
    # come out smaller than 130 pt.
    footer_top = by + bh + 44
    if sample_puzzle:
        card_x0 = b + 36 * s
        card_w = back_w - 72 * s
        card_top = boxes_end - 14 * s
        card_h_avail = card_top - (footer_top + 12 * s)
        # Mazes draw START above the grid and FINISH below it, so a
        # maze card needs extra room at both ends — otherwise the
        # labels collide with the card's own label row and border.
        is_maze = sample_puzzle[0] == "maze"
        top_gap = 26 * s if is_maze else 12 * s
        reserve = 22 * s if is_maze else 10 * s
        puzzle_size = min(300 * s,
                          card_h_avail - 24 * s - top_gap - reserve,
                          (card_w - 48 * s) / 2)
        if puzzle_size >= 130 * s:
            card_h = 24 * s + top_gap + puzzle_size + reserve
            card_bottom = card_top - card_h
            c.saveState()
            c.setFillColor(HexColor(bg_hex))
            c.setFillAlpha(0.06)
            c.roundRect(card_x0, card_bottom, card_w, card_h, 10,
                        stroke=0, fill=1)
            c.restoreState()
            c.setStrokeColor(HexColor(bg_hex))
            c.setLineWidth(1.5)
            c.roundRect(card_x0, card_bottom, card_w, card_h, 10,
                        stroke=1, fill=0)
            label_y = card_top - 24 * s
            c.setFillColor(HexColor(dark_hex))
            c.setFont("Helvetica-Bold", max(11, int(14 * s)))
            c.drawString(card_x0 + 16 * s, label_y, "TRY ONE NOW!")
            c.setFillColor(HexColor("#4B5563"))
            c.setFont("Helvetica", max(9, int(10 * s)))
            c.drawRightString(card_x0 + card_w - 16 * s, label_y,
                              "Two real puzzles from inside the book")
            gap = 16 * s
            total_w = 2 * puzzle_size + gap
            px0 = card_x0 + (card_w - total_w) / 2
            p_top = label_y - top_gap
            _draw_cover_puzzle(c, sample_puzzle, px0, p_top,
                               puzzle_size, bg_hex, dark_hex)
            second = _second_sample_puzzle(sample_puzzle)
            _draw_cover_puzzle(c, second, px0 + puzzle_size + gap,
                               p_top, puzzle_size, bg_hex, dark_hex)
    # footer: a theme rule, then the brand, bigger than v1.3
    c.setStrokeColor(HexColor(bg_hex))
    c.setLineWidth(2)
    c.line(b + 36, by + bh + 42, b + back_w - 36, by + bh + 42)
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(b + 36, by + bh + 26, "PLAYFULINK")
    c.setFont("Helvetica", 11)
    c.drawString(b + 36, by + bh + 9, "Puzzles  •  Answers included")
    # ---- spine text (only when it fits the clearances) ----
    # Measured (PyMuPDF span bbox of 90-degree rotated text): the
    # glyphs span 1.377x the font size across the spine, reaching
    # 0.72x the font size to the left of the spine centre. So the font
    # must satisfy 0.75 x font <= spine/2 - clearance, else the text
    # would cross a fold line and check_cover would (rightly) fail it.
    # A black/white spine narrower than ~19.5 pt (~121 pages) simply
    # cannot hold legible spine text inside the 0.0625" clearances —
    # such books get a clean blank spine, as professional designers do.
    clear = rules.SPINE_TEXT_CLEARANCE_IN * 72
    spine_drawn = False
    if pages >= rules.SPINE_TEXT_MIN_PAGES and title:
        font_size = min(11.0, (spine_pt / 2 - clear) / 0.75)
        if font_size >= 7:
            spine_text = f"{author}  •  {title}"
            max_len = h - 2 * b - 72
            while (len(spine_text) > 4 and
                   stringWidth(spine_text, "Helvetica-Bold",
                               font_size) > max_len):
                spine_text = spine_text[:-5] + "…"
            c.saveState()
            c.setFillColor(white)
            c.setFont("Helvetica-Bold", font_size)
            c.translate(b + back_w + spine_pt / 2, h / 2)
            c.rotate(90)
            c.drawCentredString(0, -font_size * 0.35, spine_text)
            c.restoreState()
            spine_drawn = True
    # ---- front cover ----
    # Big Number (Direction B) draws its own front and returns; the
    # back and spine above are shared with Genre Pop.
    if style == "big_number" and puzzle_count:
        _draw_front_big_number(c, fx, back_w, h, s, b, theme, bg_hex,
                               dark_hex, title, author, puzzle_count,
                               large_print, sample_puzzle)
        c.showPage()
        c.save()
        return out_pdf, spine_drawn
    # Title-as-Puzzle (Direction C) draws its own front and returns.
    # When the title has no usable word, it falls through to Genre
    # Pop below — the book still gets a real cover, never a failure.
    if style == "title_as_puzzle":
        title_ws = generate_title_word_search(title)
        if title_ws is not None:
            _draw_front_title_as_puzzle(c, fx, back_w, h, s, b, theme,
                                        bg_hex, dark_hex, title,
                                        subtitle, author, puzzle_count,
                                        large_print, title_ws)
            c.showPage()
            c.save()
            return out_pdf, spine_drawn
    cx = fx + back_w / 2
    # faint background motif first — texture behind everything
    _draw_front_motif(c, theme, fx, back_w, h, s)
    # series label
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", max(9, int(12 * s)))
    c.drawCentredString(cx, h - b - 40 * s,
                        "P L A Y F U L I N K   P U Z Z L E   B O O K S")
    # huge title, white with a strong dark shadow (max 2 lines).
    # The last word is yellow — the colour-layered type the
    # bestselling covers use — and a yellow rule anchors the title.
    # v1.5: the title is set in Archivo Black (get_title_font();
    # Helvetica-Bold fallback). Only the front title uses it — the
    # back headline, badge, spine and body stay Helvetica.
    title_font = get_title_font()
    ty = h - b - 96 * s
    ty, title_size = _draw_front_title(c, cx, ty, title, back_w - 72,
                                       int(64 * s), title_font, dark_hex)
    line_h = title_size * 1.02
    # yellow rule under the title
    rule_w = min(150 * s, (back_w - 72) * 0.5)
    c.setFillColor(HexColor(COVER_BADGE))
    c.rect(cx - rule_w / 2, ty + line_h - title_size * 0.30,
           rule_w, 4.5 * s, stroke=0, fill=1)
    # subtitle in yellow
    sub_y = ty - 8 * s
    if subtitle:
        sub_size = _fit_size(subtitle[:90], "Helvetica-Bold",
                             max(11, int(16 * s)), back_w - 72, minimum=10)
        c.setFillColor(HexColor(COVER_BADGE))
        c.setFont("Helvetica-Bold", sub_size)
        c.drawCentredString(cx, sub_y, subtitle[:90])
        sub_y -= sub_size + 6 * s
    # big white puzzle panel (grid sized to fit the space left above
    # the badge block, so the layout holds on small trims too)
    # Reserve the FULL bottom stack below the panel — badge gap +
    # badge + answer-key line + (large-print line) + author line — so
    # the author can never land inside the 0.25" safe zone. (A large-
    # print cover once put the author 14 pt from the bottom edge.)
    bottom_stack = 22 + 52 + 26 + (46 if large_print else 24)
    badge_block = bottom_stack * s + safe + 18
    panel_top = sub_y - 26 * s
    avail_h = panel_top - badge_block
    panel_type = sample_puzzle[0] if sample_puzzle else "sudoku"
    pad = 60 * s if panel_type == "maze" else 44 * s
    grid_size = max(120 * s, min(380 * s, back_w - 72 - 48 * s,
                                 avail_h - pad))
    # The panel hugs the puzzle — no dead white space at its sides.
    panel_w = grid_size + 48 * s
    panel_h = grid_size + pad
    panel_x0 = fx + (back_w - panel_w) / 2
    # drop shadow first (dark, translucent), then the white panel
    # with a thicker dark border — the panel must sit ON the field,
    # not float on it (v1.3 flaw F4).
    c.saveState()
    c.setFillColor(black)
    c.setFillAlpha(0.28)
    c.roundRect(panel_x0 + 6 * s, panel_top - panel_h - 6 * s,
                panel_w, panel_h, 14, stroke=0, fill=1)
    c.restoreState()
    c.setFillColor(white)
    c.setStrokeColor(HexColor(dark_hex))
    c.setLineWidth(3)
    c.roundRect(panel_x0, panel_top - panel_h, panel_w, panel_h,
                14, stroke=1, fill=1)
    grid_x0 = fx + (back_w - grid_size) / 2
    grid_top = panel_top - (pad / 2)
    if panel_type == "maze":
        grid_top = panel_top - 30 * s
    _draw_cover_puzzle(c, sample_puzzle, grid_x0, grid_top, grid_size,
                       bg_hex, dark_hex)
    # The pencil: the 'puzzle being solved' moment. Tip touches the
    # grid's bottom-right, body runs down-right past the panel corner.
    _draw_pencil(c, grid_x0 + grid_size - 6 * s,
                 grid_top - grid_size + 48 * s, 38, 112 * s, 13 * s)
    # yellow count badge + answer-key line + author
    badge_y_top = panel_top - panel_h - 22 * s
    _draw_front_bottom(c, cx, badge_y_top, puzzle_count, large_print,
                       author, s, dark_hex)
    c.showPage()
    c.save()
    return out_pdf, spine_drawn


def dimensions(trim_w=8.5, trim_h=11.0, pages=110, ink="black", paper="white"):
    """(width_pt, height_pt, spine_pt, spine_in) for the full cover PDF."""
    w, h, s = rules.cover_dimensions_pt(trim_w, trim_h, pages, ink, paper)
    return w, h, s, s / 72.0


def build_cover_skeleton(out_pdf, trim_w=8.5, trim_h=11.0, pages=110,
                         ink="black", paper="white", title="",
                         subtitle="", author="", back_text="",
                         front_bg="#122A6E", spine_bg="#122A6E",
                         back_bg="#F5F1E8"):
    """Draw a print-ready cover skeleton PDF (1 page).

    Safe zone (0.25") and the barcode box are drawn as guides only on
    the back cover; the spine band is marked. Fill with real art after.
    Text is set in embedded DejaVu (v1.8.3); spine text size is
    derived from the actual spine width so it can never cross a fold
    line, and is skipped when the spine is too thin to hold it.
    """
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper)
    font, font_bold = get_skeleton_fonts()
    c = rl_canvas.Canvas(out_pdf, pagesize=(w, h))
    b = rules.BLEED_IN * 72
    back_w = trim_w * 72
    # back cover
    c.setFillColor(HexColor(back_bg))
    c.rect(0, 0, b + back_w, h, stroke=0, fill=1)
    # spine
    c.setFillColor(HexColor(spine_bg))
    c.rect(b + back_w, 0, spine_pt, h, stroke=0, fill=1)
    # front cover
    c.setFillColor(HexColor(front_bg))
    c.rect(b + back_w + spine_pt, 0, back_w + b, h, stroke=0, fill=1)
    # barcode box (back, lower right): 2 x 1.2", clear white
    bw, bh = rules.BARCODE_W_IN * 72, rules.BARCODE_H_IN * 72
    bx = b + back_w - 0.25 * 72 - bw
    by = b + 0.25 * 72
    c.setFillColor(white)
    c.rect(bx, by, bw, bh, stroke=0, fill=1)
    # spine text (only when KDP allows it AND it fits): rotated text
    # spans about 1.377x its font size across the spine (measured),
    # and KDP wants 0.0625" clearance from each fold line.
    if pages >= rules.SPINE_TEXT_MIN_PAGES and title:
        clear_pt = rules.SPINE_TEXT_CLEARANCE_IN * 72
        size = min(14.0, (spine_pt - 2 * clear_pt) / 1.377)
        if size >= 7.0:
            text = f"{author}  •  {title}" if author else title
            max_len = h - 2 * (b + 0.25 * 72)
            while text and stringWidth(text, font_bold, size) > max_len:
                text = text[:-2].rstrip() + "…"
            c.saveState()
            c.setFillColor(white)
            c.setFont(font_bold, size)
            cx = b + back_w + spine_pt / 2
            cy = h / 2
            c.translate(cx, cy)
            c.rotate(90)
            c.drawCentredString(0, -size * 0.35, text)
            c.restoreState()
    # front title block (fitted to the front panel, inside safe zone)
    fx = b + back_w + spine_pt
    safe_w = back_w - 2 * 0.25 * 72
    c.setFillColor(white)
    if title:
        size = _fit_size(title, font_bold, 44, safe_w, minimum=16)
        c.setFont(font_bold, size)
        c.drawCentredString(fx + back_w / 2, h - b - 120, title)
    if subtitle:
        size = _fit_size(subtitle, font, 16, safe_w, minimum=10)
        c.setFont(font, size)
        c.drawCentredString(fx + back_w / 2, h - b - 160, subtitle)
    if author:
        size = _fit_size(author, font, 14, safe_w, minimum=10)
        c.setFont(font, size)
        c.drawCentredString(fx + back_w / 2, b + 40, author)
    # back text (wrapped to the back panel, clear of the barcode box)
    if back_text:
        c.setFillColor(black)
        c.setFont(font, 11)
        lines = []
        for para in back_text.split("\n"):
            lines.extend(_wrap_text(para, font, 11,
                                    back_w - 2 * 0.5 * 72))
        tx = c.beginText(b + 36, h - b - 60)
        tx.setLeading(15)
        for line in lines[:24]:
            tx.textLine(line)
        c.drawText(tx)
    c.showPage()
    c.save()
    return out_pdf

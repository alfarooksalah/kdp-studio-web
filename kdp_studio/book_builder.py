"""KDP Studio — Book Builder (v1.2, 5 Dec 2026).

One flow that turns puzzle choices into a complete, upload-ready KDP
book: a full interior PDF (title, copyright, contents, how-to-play,
puzzles, answer key) + a real designed cover PDF sized from the true
page count.

Layout rules (KDP written rules, via rules.py):
- Interior: trim size, No Bleed, black ink, white paper, all content
  inside 0.5 in margins (>= 0.375 in gutter, >= 0.25 in outside).
- Fonts >= 9 pt in the body (KDP minimum 7 pt).
- KDP paperbacks need 24+ pages — a smaller mix is refused with a
  clear message, never silently delivered as a book.
- Contents page numbers are computed from the real layout plan and
  must match the actual pages (the tests prove this).
- Cover: exact size from cover.dimensions() (spine from the real page
  count); spine text only when pages >= 80 AND it fits the spine
  clearances; barcode box 2x1.2 in clear white on the back.

Honesty note: a PASS from verify.check_interior / check_cover means
the file matches KDP's written rules. Amazon's own review is always
the final word — this module never claims KDP approval.
"""
import math
import random
from datetime import date

from reportlab.lib.colors import black
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as rl_canvas

from . import cover as cover_mod
from . import puzzles
from .puzzles import (
    draw_crossword_clues, draw_crossword_grid, draw_maze,
    draw_sudoku_grid, draw_word_search_grid, wrap_text,
)

MIN_PAGES = 24
FRONT_MATTER_PAGES = 4  # title, copyright, contents, how to play
MAX_PER_TYPE = 30

PUZZLE_TYPES = ("sudoku", "crossword", "word_search", "maze")
TYPE_LABELS = {
    "sudoku": "Sudoku",
    "crossword": "Crosswords",
    "word_search": "Word Search",
    "maze": "Mazes",
}
TYPE_INSTRUCTIONS = {
    "sudoku": "Fill each row, column and 3 x 3 box with 1 to 9.",
    "crossword": "Fill the grid from the clues. One letter per square.",
    "word_search": "Find the listed words — across, down or diagonal.",
    "maze": "Find your way from START to FINISH. One path only.",
}
HOW_TO_PLAY = {
    "sudoku": ("Sudoku", "Fill each row, column and 3 x 3 box with the "
                "numbers 1 to 9. Each puzzle has exactly one solution — "
                "if you get stuck, the answer is in the Answer Key."),
    "crossword": ("Crosswords", "Read the clues and fill the grid, one "
                  "letter per square. Words read across and down, and "
                  "every crossing letter must agree in both words."),
    "word_search": ("Word Search", "Find each listed word hidden in the "
                    "grid. Words can run across, down or diagonally, "
                    "forwards or backwards. Circle each word as you find it."),
    "maze": ("Mazes", "Find your way from START to FINISH. There is "
             "only one correct path — dead ends are part of the fun."),
}

DEFAULT_BACK_TEXT = (
    "Hours of brain-training fun — Sudoku, crosswords, word searches "
    "and mazes, all with full answer keys at the back. Great for quiet "
    "afternoons, travel and gifts."
)


def _clamp_count(n, default=10):
    try:
        return max(0, min(MAX_PER_TYPE, int(n)))
    except (TypeError, ValueError):
        return default


def _answer_pages(counts):
    """Answer-key pages per type (same layout as the v1.1 generators):
    Sudoku 2 solutions per page, everything else 1 per page."""
    return {
        "sudoku": math.ceil(counts["sudoku"] / 2),
        "crossword": counts["crossword"],
        "word_search": counts["word_search"],
        "maze": counts["maze"],
    }


# --------------------------------------------------------------------- plan
def plan_book(title="My Puzzle Book", subtitle="", author="PLAYFULINK",
              trim_w=8.5, trim_h=11.0,
              sudoku=10, crossword=10, word_search=10, maze=10,
              sudoku_difficulty="medium", maze_difficulty="medium",
              theme="general", crossword_size=15, word_search_size=15,
              large_print=False, seed=None):
    """Generate all puzzles and compute the real page plan.

    Returns a plan dict with the generated puzzle data, section start
    pages, answer-key start page and total page count. Raises
    ValueError if the mix cannot reach the KDP 24-page minimum.
    """
    counts = {
        "sudoku": _clamp_count(sudoku),
        "crossword": _clamp_count(crossword),
        "word_search": _clamp_count(word_search),
        "maze": _clamp_count(maze),
    }
    total_puzzles = sum(counts.values())
    if total_puzzles == 0:
        raise ValueError(
            "Choose at least one puzzle: set a count above 0 for Sudoku, "
            "Crosswords, Word Search or Mazes.")
    ans_pages = _answer_pages(counts)
    total_pages = FRONT_MATTER_PAGES + total_puzzles + sum(ans_pages.values())
    if total_pages < MIN_PAGES:
        need = MIN_PAGES - total_pages  # each added puzzle adds >= 1 page
        raise ValueError(
            f"Your book would have only {total_pages} pages — KDP "
            f"paperbacks need at least {MIN_PAGES} pages. Add at least "
            f"{need} more puzzle(s) (raise any puzzle count above) and "
            "try again. A book under 24 pages cannot be uploaded to KDP.")
    rng = random.Random(seed) if seed is not None else random.Random()
    data = {}
    if counts["sudoku"]:
        data["sudoku"] = [puzzles.generate_sudoku(sudoku_difficulty, rng)
                          for _ in range(counts["sudoku"])]
    if counts["crossword"]:
        data["crossword"] = [puzzles.generate_crossword(
            theme, crossword_size, rng) for _ in range(counts["crossword"])]
    if counts["word_search"]:
        data["word_search"] = [puzzles.generate_word_search(
            theme, word_search_size, rng)
            for _ in range(counts["word_search"])]
    if counts["maze"]:
        data["maze"] = [puzzles.generate_maze(maze_difficulty, rng)
                        for _ in range(counts["maze"])]
    # Real page plan: front matter is exactly 4 pages, then one page
    # per puzzle, then the answer key in the same section order.
    page = FRONT_MATTER_PAGES + 1
    sections = []
    for t in PUZZLE_TYPES:
        if counts[t]:
            sections.append({
                "type": t, "label": TYPE_LABELS[t], "count": counts[t],
                "start_page": page,
            })
            page += counts[t]
    answer_key_start = page
    answer_sections = []
    for t in PUZZLE_TYPES:
        if counts[t]:
            answer_sections.append({
                "type": t, "label": TYPE_LABELS[t], "count": counts[t],
                "start_page": page, "pages": ans_pages[t],
            })
            page += ans_pages[t]
    assert page - 1 == total_pages, "page plan does not add up"
    return {
        "title": (title or "My Puzzle Book").strip(),
        "subtitle": (subtitle or "").strip(),
        "author": (author or "PLAYFULINK").strip(),
        "trim_w": float(trim_w), "trim_h": float(trim_h),
        "counts": counts, "data": data,
        "sections": sections, "answer_sections": answer_sections,
        "answer_key_start": answer_key_start,
        "total_pages": total_pages,
        "answer_pages": sum(ans_pages.values()),
        "sudoku_difficulty": sudoku_difficulty,
        "maze_difficulty": maze_difficulty,
        "theme": theme, "crossword_size": int(crossword_size),
        "word_search_size": int(word_search_size),
        "large_print": bool(large_print),
        "year": date.today().year,
    }


# ------------------------------------------------------------------ geometry
def _geom(plan):
    W = plan["trim_w"] * 72.0
    H = plan["trim_h"] * 72.0
    M = 36.0  # 0.5 in margins on every side
    return {"W": W, "H": H, "M": M, "CW": W - 2 * M,
            "y_top": H - 92.0, "bottom": 48.0,
            "avail_h": (H - 92.0) - 48.0}


def _page_header(c, g, title, subtitle, page_no):
    c.setFillColor(black)
    title_size = _fit_font(title, "Helvetica-Bold", 16, g["CW"],
                           min_size=12)
    c.setFont("Helvetica-Bold", title_size)
    c.drawCentredString(g["W"] / 2, g["H"] - 54, title[:70])
    if subtitle:
        sub_size = _fit_font(subtitle, "Helvetica", 11, g["CW"],
                             min_size=9)
        sub = subtitle[:95]
        while (len(sub) > 4 and
               stringWidth(sub, "Helvetica", sub_size) > g["CW"]):
            sub = sub[:-5] + "…"
        c.setFont("Helvetica", sub_size)
        c.drawCentredString(g["W"] / 2, g["H"] - 72, sub)
    c.setFont("Helvetica", 10)
    c.drawCentredString(g["W"] / 2, 32, f"Page {page_no}")


def _fit_font(text, font, start_size, max_width, min_size=14):
    size = start_size
    while size > min_size and stringWidth(text, font, size) > max_width:
        size -= 2
    return size


# ------------------------------------------------------------ front matter
def _title_page(c, g, plan):
    W, H = g["W"], g["H"]
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(W / 2, H - 120, "P L A Y F U L I N K")
    title = plan["title"]
    size = _fit_font(title, "Helvetica-Bold", 40, g["CW"] - 24, min_size=20)
    title_y = H * 0.60
    c.setFont("Helvetica-Bold", size)
    c.drawCentredString(W / 2, title_y, title[:80])
    c.setLineWidth(2)
    c.line(W / 2 - 90, title_y - 22, W / 2 + 90, title_y - 22)
    if plan["subtitle"]:
        sub_size = _fit_font(plan["subtitle"], "Helvetica", 16,
                             g["CW"] - 24, min_size=11)
        c.setFont("Helvetica", sub_size)
        c.drawCentredString(W / 2, title_y - 52, plan["subtitle"][:80])
    author_size = _fit_font(plan["author"], "Helvetica", 14,
                            g["CW"] - 24, min_size=10)
    c.setFont("Helvetica", author_size)
    c.drawCentredString(W / 2, title_y - 96, plan["author"][:60])
    c.setFont("Helvetica", 12)
    c.drawCentredString(W / 2, 140, "A Puzzle Book")
    c.setFont("Helvetica", 11)
    c.drawCentredString(W / 2, 116, f"PLAYFULINK  •  {plan['year']}")


def _copyright_page(c, g, plan, page_no):
    _page_header(c, g, "Copyright", "", page_no)
    y = g["y_top"] - 20
    lines = [
        f"Copyright © {plan['year']} {plan['author']}. All rights reserved.",
        "",
        "All puzzles in this book were generated by KDP Studio. Every "
        "puzzle was checked by a solver before printing, and every answer "
        "in the Answer Key was re-derived from the puzzle itself.",
        "",
        f"First edition, {plan['year']}.",
        "",
        "Published by PLAYFULINK.",
        "",
        "This book was designed to meet Amazon KDP's written rules for "
        "paperbacks. Amazon's own review is always the final word.",
    ]
    c.setFont("Helvetica", 11)
    for line in lines:
        if not line:
            y -= 8
            continue
        for wrapped in wrap_text(line, "Helvetica", 11, g["CW"]):
            c.drawString(g["M"], y, wrapped)
            y -= 16
        y -= 4


def _contents_line(c, g, text, page, y):
    c.setFont("Helvetica", 12)
    page_str = str(page)
    text_w = stringWidth(text, "Helvetica", 12)
    page_w = stringWidth(page_str, "Helvetica", 12)
    dots_w = g["CW"] - text_w - page_w - 12
    dot_w = stringWidth(".", "Helvetica", 12)
    dots = "." * max(2, int(dots_w / dot_w))
    c.drawString(g["M"], y, text)
    c.drawString(g["M"] + text_w + 6, y, dots)
    c.drawString(g["W"] - g["M"] - page_w, y, page_str)


def _contents_page(c, g, plan, page_no):
    _page_header(c, g, "Contents", "", page_no)
    y = g["y_top"] - 30
    _contents_line(c, g, "How to Play", FRONT_MATTER_PAGES, y)
    y -= 26
    for s in plan["sections"]:
        _contents_line(c, g, f"{s['label']} ({s['count']} puzzles)",
                       s["start_page"], y)
        y -= 26
    _contents_line(c, g, "Answer Key", plan["answer_key_start"], y)


def _how_to_play_page(c, g, plan, page_no):
    _page_header(c, g, "How to Play", "", page_no)
    y = g["y_top"] - 20
    for s in plan["sections"]:
        heading, body = HOW_TO_PLAY[s["type"]]
        c.setFont("Helvetica-Bold", 13)
        c.drawString(g["M"], y, heading)
        y -= 20
        c.setFont("Helvetica", 11)
        for line in wrap_text(body, "Helvetica", 11, g["CW"]):
            c.drawString(g["M"], y, line)
            y -= 16
        y -= 14


# ------------------------------------------------------------ puzzle pages
def _sudoku_page(c, g, plan, puzzle, number, page_no):
    label = puzzles.SUDOKU_LABELS.get(plan["sudoku_difficulty"], "Medium")
    _page_header(c, g, f"Sudoku #{number} — {label}",
                 TYPE_INSTRUCTIONS["sudoku"], page_no)
    base = 500 if plan["large_print"] else 450
    size = min(base, g["CW"], g["avail_h"])
    font = max(12, round((24 if plan["large_print"] else 20) * size / base))
    draw_sudoku_grid(c, puzzle, (g["W"] - size) / 2, g["y_top"], size, font)


def _sudoku_answer_page(c, g, plan, items, page_no):
    _page_header(c, g, "Answer Key — Sudoku",
                 "Solutions. Each row, column and 3 x 3 box holds 1 to 9.",
                 page_no)
    small = min(200.0, g["CW"], (g["avail_h"] - 76) / 2)
    y = g["y_top"]
    for number, solution in items:
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(g["W"] / 2, y, f"Sudoku #{number}")
        y -= 14
        draw_sudoku_grid(c, solution, (g["W"] - small) / 2, y, small, 12)
        y -= small + 48


def _clue_height(cw, font_pt, col_w):
    """Height the two-column clue block needs (title + wrapped lines)."""
    heights = []
    for clues in (cw["across"], cw["down"]):
        lines = 0
        for num, clue in clues:
            lines += len(wrap_text(f"{num}. {clue}", "Helvetica",
                                   font_pt, col_w))
        heights.append(16 + lines * 13 + len(clues) * 2)
    return max(heights)


def _crossword_page(c, g, plan, cw, number, page_no, solution=False):
    label = puzzles.THEME_LABELS.get(plan["theme"], "General Knowledge")
    if solution:
        _page_header(c, g, f"Answer Key — Crossword #{number}",
                     f"Solution — {label}.", page_no)
    else:
        _page_header(c, g, f"Crossword #{number} — {label}",
                     TYPE_INSTRUCTIONS["crossword"], page_no)
    size = plan["crossword_size"]
    base = {11: 400, 13: 390, 15: 370}.get(size, 370)
    if plan["large_print"]:
        base += 30
    font_pt = 11 if plan["large_print"] else 10
    if solution:
        words = ", ".join(sorted(p["word"] for p in cw["placements"]))
        wlines = wrap_text(words, "Helvetica", 10, g["CW"])
        reserve = 22 + 15 + 15 + len(wlines) * 13
    else:
        reserve = 22 + _clue_height(cw, font_pt, (g["CW"] - 20) / 2)
    grid_size = min(base, g["CW"], g["avail_h"] - reserve)
    x0 = (g["W"] - grid_size) / 2
    draw_crossword_grid(c, cw, x0, g["y_top"], grid_size,
                        show_solution=solution)
    y = g["y_top"] - grid_size - 22
    if solution:
        c.setFont("Helvetica-Bold", 11)
        c.drawString(g["M"], y, "Words in this puzzle:")
        y -= 15
        c.setFont("Helvetica", 10)
        for line in wlines:
            c.drawString(g["M"], y, line)
            y -= 13
    else:
        draw_crossword_clues(c, cw["across"], cw["down"], y,
                             font_pt, content_w=g["CW"])


def _word_search_page(c, g, plan, ws, number, page_no, solution=False):
    label = puzzles.THEME_LABELS.get(plan["theme"], "General Knowledge")
    if solution:
        _page_header(c, g, f"Answer Key — Word Search #{number}",
                     f"Solution — {label}. Shaded letters are the words.",
                     page_no)
    else:
        _page_header(c, g, f"Word Search #{number} — {label}",
                     TYPE_INSTRUCTIONS["word_search"], page_no)
    size = plan["word_search_size"]
    base = 500 if plan["large_print"] else 450
    if size == 12:
        base_font = 22 if plan["large_print"] else 20
    else:
        base_font = 18 if plan["large_print"] else 16
    if solution:
        grid_size = min(base, g["CW"], g["avail_h"])
    else:
        grid_size = min(base, g["CW"], g["avail_h"] - 24 - 122)
    font_pt = max(11, round(base_font * grid_size / base))
    x0 = (g["W"] - grid_size) / 2
    sol_cells = set()
    if solution:
        for cells in ws["placements"].values():
            sol_cells.update(cells)
    draw_word_search_grid(c, ws, x0, g["y_top"], grid_size, font_pt,
                          solution_cells=sol_cells if solution else None)
    if not solution:
        y = g["y_top"] - grid_size - 24
        c.setFont("Helvetica-Bold", 12)
        c.drawString(g["M"], y, "Words to find:")
        y -= 18
        c.setFont("Helvetica", 11)
        words = sorted(ws["words"])
        half = (len(words) + 1) // 2
        for col_words, x in ((words[:half], g["M"]),
                             (words[half:], g["M"] + g["CW"] / 2)):
            yy = y
            for w in col_words:
                c.drawString(x, yy, w)
                yy -= 16


def _maze_page(c, g, plan, maze, number, page_no, solution=False):
    label = puzzles.MAZE_LABELS.get(plan["maze_difficulty"], "Medium")
    if solution:
        _page_header(c, g, f"Answer Key — Maze #{number}",
                     f"Solution — {label}. The grey line is the only path.",
                     page_no)
    else:
        _page_header(c, g, f"Maze #{number} — {label}",
                     TYPE_INSTRUCTIONS["maze"], page_no)
    grid_size = min(470, g["CW"], g["avail_h"] - 28)
    x0 = (g["W"] - grid_size) / 2
    sol = puzzles.maze_solution_cells(maze) if solution else None
    draw_maze(c, maze, x0, g["y_top"] - 12, grid_size, solution_cells=sol)


# -------------------------------------------------------------- build all
def build_interior_pdf(plan, out_path):
    """Draw the full interior from a plan. Returns (path, total_pages)."""
    g = _geom(plan)
    c = rl_canvas.Canvas(out_path, pagesize=(g["W"], g["H"]))
    page_no = 0
    _title_page(c, g, plan)
    c.showPage()
    page_no = 1
    page_no += 1
    _copyright_page(c, g, plan, page_no)
    c.showPage()
    page_no += 1
    _contents_page(c, g, plan, page_no)
    c.showPage()
    page_no += 1
    _how_to_play_page(c, g, plan, page_no)
    c.showPage()
    for s in plan["sections"]:
        t = s["type"]
        for i, item in enumerate(plan["data"][t], 1):
            page_no += 1
            if t == "sudoku":
                _sudoku_page(c, g, plan, item[0], i, page_no)
            elif t == "crossword":
                _crossword_page(c, g, plan, item, i, page_no)
            elif t == "word_search":
                _word_search_page(c, g, plan, item, i, page_no)
            else:
                _maze_page(c, g, plan, item, i, page_no)
            c.showPage()
    for s in plan["answer_sections"]:
        t = s["type"]
        items = plan["data"][t]
        if t == "sudoku":
            for start in range(0, len(items), 2):
                page_no += 1
                chunk = [(start + j + 1, items[start + j][1])
                         for j in range(min(2, len(items) - start))]
                _sudoku_answer_page(c, g, plan, chunk, page_no)
                c.showPage()
        elif t == "crossword":
            for i, item in enumerate(items, 1):
                page_no += 1
                _crossword_page(c, g, plan, item, i, page_no, solution=True)
                c.showPage()
        elif t == "word_search":
            for i, item in enumerate(items, 1):
                page_no += 1
                _word_search_page(c, g, plan, item, i, page_no,
                                  solution=True)
                c.showPage()
        else:
            for i, item in enumerate(items, 1):
                page_no += 1
                _maze_page(c, g, plan, item, i, page_no, solution=True)
                c.showPage()
    c.save()
    assert page_no == plan["total_pages"], (
        f"drew {page_no} pages, plan said {plan['total_pages']}")
    return out_path, plan["total_pages"]


def build_cover_pdf(plan, out_path, back_text=""):
    """Draw the real book cover, sized from the true page count.
    Returns (path, spine_text_drawn)."""
    return cover_mod.build_book_cover(
        out_path, plan["trim_w"], plan["trim_h"], plan["total_pages"],
        ink="black", paper="white",
        title=plan["title"], subtitle=plan["subtitle"],
        author=plan["author"],
        back_text=back_text or DEFAULT_BACK_TEXT)


def build_book(interior_path, cover_path, back_text="", **kwargs):
    """Plan + build a whole book. Returns a manifest dict with paths,
    page counts, section start pages and the answer-key start page."""
    plan = plan_book(**kwargs)
    build_interior_pdf(plan, interior_path)
    _cover_path, spine_drawn = build_cover_pdf(plan, cover_path,
                                               back_text=back_text)
    return {
        "title": plan["title"], "author": plan["author"],
        "trim": f"{plan['trim_w']}x{plan['trim_h']}",
        "total_pages": plan["total_pages"],
        "interior_path": interior_path, "cover_path": cover_path,
        "spine_text_drawn": spine_drawn,
        "sections": plan["sections"],
        "answer_sections": plan["answer_sections"],
        "answer_key_start": plan["answer_key_start"],
        "plan": plan,
    }


__all__ = [
    "MIN_PAGES", "FRONT_MATTER_PAGES", "MAX_PER_TYPE",
    "plan_book", "build_interior_pdf", "build_cover_pdf", "build_book",
    "DEFAULT_BACK_TEXT",
]

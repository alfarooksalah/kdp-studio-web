"""Tests for the KDP Studio v1.5 covers (Archivo Black title font),
plus v1.6 Big Number, v1.7 Bingo FREE fix and v1.8 Title-as-Puzzle.

Run:  python3 tests/test_cover_design.py
Every check uses real numbers from the built files — no silent
fallback. Amazon's own review is always the final word.

Covers are also rendered to /tmp/cover-v15-*.png (+ thumbnails) for
a human visual check at thumbnail size — the tests prove the rules,
the eye proves the cover sells.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz
import numpy as np
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from kdp_studio import book_builder, cover as cover_mod, puzzles, rules, verify

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SAMPLES = os.path.join(REPO, "samples")
TMP = "/tmp"


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def count_fails(results):
    return sum(1 for r in results if r["level"] == "FAIL")


def _hex_to_rgb(hexstr):
    h = hexstr.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _front_pixel(doc, x_frac=0.75, y=30):
    """Pixel colour on the front panel near the top edge (pure theme
    background, above the series label). Returns (r, g, b)."""
    page = doc[0]
    pix = page.get_pixmap(dpi=72)
    x = int(page.rect.width * x_frac)
    return pix.pixel(x, y)


def _close(c1, c2, tol=8):
    return all(abs(a - b) <= tol for a, b in zip(c1, c2))


def _render(doc, name):
    page = doc[0]
    pix = page.get_pixmap(dpi=110)
    pix.save(os.path.join(TMP, f"cover-v15-{name}.png"))
    zoom = 150.0 / page.rect.width
    thumb = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    thumb.save(os.path.join(TMP, f"cover-v15-{name}-thumb.png"))


def _title_span_fonts(pdf_path):
    """Font names of the spans that carry the front title words."""
    fonts = set()
    with fitz.open(pdf_path) as doc:
        d = doc[0].get_text("dict")
    for b in d["blocks"]:
        for line in b.get("lines", []):
            for span in line["spans"]:
                fonts.add(span["font"])
    return fonts


def test_title_font():
    """v1.5: the cover title is set in Archivo Black (CoverTitle),
    with a Helvetica-Bold fallback when the font file is missing —
    and the fallback cover still passes check_cover."""
    print("title font (Archivo Black, fallback to Helvetica-Bold):")
    check("title font file exists",
          os.path.isfile(cover_mod.TITLE_FONT_PATH),
          cover_mod.TITLE_FONT_PATH)
    check("get_title_font() returns the display font",
          cover_mod.get_title_font() == cover_mod.TITLE_FONT_NAME,
          cover_mod.get_title_font())
    check("display font is registered in ReportLab",
          cover_mod.TITLE_FONT_NAME
          in pdfmetrics.getRegisteredFontNames())
    plan = book_builder.plan_book(
        title="Sudoku Puzzles", subtitle="Easy to Hard",
        author="PLAYFULINK", sudoku=30, crossword=0,
        word_search=0, maze=0, seed=21)
    out = os.path.join(TMP, "cover-v15-titlefont.pdf")
    _p, spine_drawn = book_builder.build_cover_pdf(plan, out)
    fonts = _title_span_fonts(out)
    check("title spans use the display font on the built cover",
          any(cover_mod.TITLE_FONT_FAMILY in f for f in fonts),
          f"fonts on cover: {sorted(fonts)}")
    # Fallback: point at a missing file — the title must fall back
    # to Helvetica-Bold and the cover must still pass check_cover.
    real_path = cover_mod.TITLE_FONT_PATH
    try:
        cover_mod.TITLE_FONT_PATH = os.path.join(
            TMP, "no-such-font.ttf")
        cover_mod.reset_title_font_cache()
        check("missing font file falls back to Helvetica-Bold",
              cover_mod.get_title_font() == "Helvetica-Bold",
              cover_mod.get_title_font())
        out_fb = os.path.join(TMP, "cover-v15-titlefont-fallback.pdf")
        _p, spine_drawn = book_builder.build_cover_pdf(plan, out_fb)
        res = verify.check_cover(
            out_fb, plan["trim_w"], plan["trim_h"],
            pages=plan["total_pages"], ink="black", paper="white",
            spine_text=spine_drawn)
        check("fallback cover still check_cover 0 FAIL",
              count_fails(res) == 0,
              f"{count_fails(res)} FAIL")
        fb_fonts = _title_span_fonts(out_fb)
        check("fallback cover title spans use Helvetica-Bold",
              any("Helvetica-Bold" in f for f in fb_fonts),
              f"fonts on fallback cover: {sorted(fb_fonts)}")
        check("fallback cover uses no display font",
              not any(cover_mod.TITLE_FONT_FAMILY in f
                      for f in fb_fonts))
    finally:
        cover_mod.TITLE_FONT_PATH = real_path
        cover_mod.reset_title_font_cache()
    check("display font restored after fallback test",
          cover_mod.get_title_font() == cover_mod.TITLE_FONT_NAME,
          cover_mod.get_title_font())


def test_theme(name, plan_kwargs, expected_hex, badge_text,
               cover_theme="auto", seed=21):
    print(f"{name} cover (theme {expected_hex}, badge '{badge_text}'):")
    plan = book_builder.plan_book(seed=seed, **plan_kwargs)
    out = os.path.join(TMP, f"cover-v15-{name}.pdf")
    _path, spine_drawn = book_builder.build_cover_pdf(
        plan, out, cover_theme=cover_theme)
    total = plan["total_pages"]
    res = verify.check_cover(out, plan["trim_w"], plan["trim_h"],
                             pages=total, ink="black", paper="white",
                             spine_text=spine_drawn)
    check("check_cover 0 FAIL", count_fails(res) == 0,
          f"{count_fails(res)} FAIL: "
          f"{[r['message'] for r in res if r['level'] == 'FAIL']}")
    safe_warns = [r for r in res if r["level"] == "WARN"
                  and "safe zone" in r["message"]]
    check("no safe-zone WARN", not safe_warns,
          str([r["message"] for r in safe_warns]))
    w, h, spine_pt, _sp = cover_mod.dimensions(
        plan["trim_w"], plan["trim_h"], total, "black", "white")
    with fitz.open(out) as doc:
        rect = doc[0].rect
        check("cover is exactly 1 page", len(doc) == 1)
        check("cover size equals cover.dimensions()",
              abs(rect.width - w) < 1 and abs(rect.height - h) < 1,
              f"got {rect.width:.1f}x{rect.height:.1f} pt, "
              f"expected {w:.1f}x{h:.1f} pt")
        text = doc[0].get_text()
        check(f"badge '{badge_text}' on the cover",
              badge_text in text, f"page text: {text[:200]!r}")
        check("'WITH FULL ANSWER KEY' on the cover",
              "WITH FULL ANSWER KEY" in text)
        check("title on the cover (all words; may wrap to 2 lines)",
              all(w in text for w in plan["title"].split()),
              f"title words: {plan['title'].split()}")
        check("series label on the cover",
              "PLAYFULINK" in text)
        check("back sample puzzles 'TRY ONE NOW!' on the cover",
              "TRY ONE NOW!" in text)
        check("back card shows two puzzles from the book",
              "Two real puzzles from inside the book" in text)
        check("first benefit box on the back",
              f"{sum(plan['counts'].values())} puzzles" in text)
        if plan.get("large_print"):
            check("'LARGE PRINT' on the cover", "LARGE PRINT" in text)
        if name == "maze":
            check("maze START/FINISH labels visible",
                  "START" in text and "FINISH" in text)
        px = _front_pixel(doc)
        check(f"front background is the theme color {expected_hex}",
              _close(px, _hex_to_rgb(expected_hex)),
              f"sampled pixel {px}")
        # v1.4 alpha guard: the benefit boxes (10% tint) and the back
        # card (6% tint) must be PALE, not solid theme color — calling
        # setFillAlpha BEFORE setFillColor once shipped them solid
        # (ReportLab resets the alpha when the color is set), which
        # made the back puzzles' grid lines invisible on the card.
        # A pale tint has a channel sum over 600; every solid theme
        # color sums to 334 or less.
        pix72 = doc[0].get_pixmap(dpi=72)
        box_px = pix72.pixel(540, 168)
        check("benefit box is a pale tint, not solid theme color",
              sum(box_px) > 600, f"box pixel {box_px}")
        n_pts = 4 if plan.get("large_print") else 3
        box_h = 46 if n_pts <= 3 else 42
        box_gap = 8 if n_pts <= 3 else 7
        boxes_end = (792 - 124 - 20
                     - (n_pts * box_h + (n_pts - 1) * box_gap))
        card_top = boxes_end - 14
        card_px = pix72.pixel(300, int(810 - card_top + 8))
        check("back card is a pale tint, not solid theme color",
              sum(card_px) > 600, f"card pixel {card_px}")
        _render(doc, name)
    return out


def test_big_number(name, plan_kwargs, expected_genre_word, seed=21):
    """v1.6 Direction B: cream field, the count as the hero number,
    the genre word in the accent color, one giant puzzle. No badge
    (the count IS the hero), no pencil, no motif. The back stays the
    v1.4 designed back."""
    print(f"Big Number {name} cover (hero count, genre "
          f"'{expected_genre_word}'):")
    plan = book_builder.plan_book(seed=seed, **plan_kwargs)
    out = os.path.join(TMP, f"cover-v16-{name}.pdf")
    _path, spine_drawn = book_builder.build_cover_pdf(
        plan, out, cover_style="big_number")
    total = plan["total_pages"]
    count = sum(plan["counts"].values())
    res = verify.check_cover(out, plan["trim_w"], plan["trim_h"],
                             pages=total, ink="black", paper="white",
                             spine_text=spine_drawn)
    check("check_cover 0 FAIL", count_fails(res) == 0,
          f"{count_fails(res)} FAIL: "
          f"{[r['message'] for r in res if r['level'] == 'FAIL']}")
    safe_warns = [r for r in res if r["level"] == "WARN"
                  and "safe zone" in r["message"]]
    check("no safe-zone WARN", not safe_warns,
          str([r['message'] for r in safe_warns]))
    w, h, spine_pt, _sp = cover_mod.dimensions(
        plan["trim_w"], plan["trim_h"], total, "black", "white")
    with fitz.open(out) as doc:
        rect = doc[0].rect
        check("cover is exactly 1 page", len(doc) == 1)
        check("cover size equals cover.dimensions()",
              abs(rect.width - w) < 1 and abs(rect.height - h) < 1,
              f"got {rect.width:.1f}x{rect.height:.1f} pt, "
              f"expected {w:.1f}x{h:.1f} pt")
        text = doc[0].get_text()
        # The hero number must be drawn HUGE on the front (not just
        # mentioned in the back benefit box): find its span size.
        d = doc[0].get_text("dict")
        hero_sizes = [sp["size"] for b in d["blocks"]
                      for line in b.get("lines", [])
                      for sp in line["spans"]
                      if sp["text"].strip() == str(count)]
        check(f"hero number '{count}' on the cover",
              str(count) in text, f"page text: {text[:200]!r}")
        check(f"hero number '{count}' is huge (>= 100 pt)",
              hero_sizes and max(hero_sizes) >= 100,
              f"span sizes: {hero_sizes}")
        check(f"genre word '{expected_genre_word}' on the cover",
              expected_genre_word in text)
        check(f"no count badge ('{count} PUZZLES' must not appear)",
              f"{count} PUZZLES" not in text)
        check("'WITH FULL ANSWER KEY' on the cover",
              "WITH FULL ANSWER KEY" in text)
        check("title on the cover (all words; may wrap to 2 lines)",
              all(w in text for w in plan["title"].split()),
              f"title words: {plan['title'].split()}")
        check("series label on the cover",
              "PLAYFULINK" in text)
        check("back sample puzzles 'TRY ONE NOW!' on the cover",
              "TRY ONE NOW!" in text)
        # Front field is cream (#FAF6ED), sampled above the series
        # label so no text is in the way.
        px = _front_pixel(doc, y=10)
        check("front field is cream, not the theme color",
              _close(px, _hex_to_rgb("#FAF6ED")),
              f"sampled pixel {px}")
        # The shared v1.4 back: benefit boxes must still be pale.
        pix72 = doc[0].get_pixmap(dpi=72)
        box_px = pix72.pixel(540, 168)
        check("benefit box is a pale tint, not solid theme color",
              sum(box_px) > 600, f"box pixel {box_px}")
        page = doc[0]
        pix = page.get_pixmap(dpi=110)
        pix.save(os.path.join(TMP, f"cover-v16-{name}.png"))
        zoom = 150.0 / page.rect.width
        thumb = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
        thumb.save(os.path.join(TMP, f"cover-v16-{name}-thumb.png"))
    if total >= 121:
        check("big book: spine text was drawn", spine_drawn is True)
    return out


def test_new_type_panels():
    """v1.6: each new type gets its own cover — the panel must show
    that type's real puzzle, and the theme colour must be its family
    colour (Cryptogram purple, Kakuro blue, Scramble green, Bingo
    orange). Renders are saved for the critic's visual check."""
    print("new-type cover panels (single-type books):")
    cases = [
        ("cryptogram", dict(cryptogram=15), "#7C3AED", "15 PUZZLES"),
        ("kakuro", dict(kakuro=15), "#1D4ED8", "15 PUZZLES"),
        ("word_scramble", dict(word_scramble=15), "#16A34A", "15 PUZZLES"),
        ("bingo", dict(bingo=25), "#EA580C", "25 PUZZLES"),
    ]
    zero = dict(sudoku=0, crossword=0, word_search=0, maze=0,
                cryptogram=0, kakuro=0, word_scramble=0, bingo=0)
    for name, kwargs, theme_hex, badge in cases:
        plan = book_builder.plan_book(
            title=f"{name.replace('_', ' ').title()} Puzzles",
            subtitle="", author="PLAYFULINK", seed=41,
            **{**zero, **kwargs})
        out = os.path.join(TMP, f"cover-v16-panel-{name}.pdf")
        _path, spine_drawn = book_builder.build_cover_pdf(plan, out)
        total = plan["total_pages"]
        res = verify.check_cover(out, plan["trim_w"], plan["trim_h"],
                                 pages=total, ink="black", paper="white",
                                 spine_text=spine_drawn)
        check(f"{name} cover check_cover 0 FAIL",
              count_fails(res) == 0,
              f"{count_fails(res)} FAIL: "
              f"{[r['message'] for r in res if r['level'] == 'FAIL']}")
        with fitz.open(out) as doc:
            text = doc[0].get_text()
            check(f"{name} cover badge '{badge}'",
                  badge in text)
            px = _front_pixel(doc)
            check(f"{name} cover theme colour is {theme_hex}",
                  _close(px, _hex_to_rgb(theme_hex)),
                  f"sampled pixel {px}")
            pix = doc[0].get_pixmap(dpi=110)
            pix.save(os.path.join(TMP, f"cover-v16-panel-{name}.png"))
            zoom = 150.0 / doc[0].rect.width
            thumb = doc[0].get_pixmap(matrix=fitz.Matrix(zoom, zoom))
            thumb.save(os.path.join(TMP,
                                    f"cover-v16-panel-{name}-thumb.png"))
    # Samples for the parent agent to show Salah.
    import shutil
    for name in ("cryptogram", "kakuro", "word_scramble", "bingo"):
        shutil.copyfile(os.path.join(TMP, f"cover-v16-panel-{name}.pdf"),
                        os.path.join(SAMPLES,
                                     f"sample-book-cover-{name}.pdf"))
    shutil.copyfile(os.path.join(TMP, "cover-v16-bignumber-cryptogram.pdf"),
                    os.path.join(SAMPLES,
                                 "sample-book-cover-bignumber-"
                                 "cryptogram.pdf"))
    print("  samples: sample-book-cover-cryptogram.pdf (purple) + "
          "sample-book-cover-kakuro.pdf (blue) + "
          "sample-book-cover-word_scramble.pdf (green) + "
          "sample-book-cover-bingo.pdf (orange) + "
          "sample-book-cover-bignumber-cryptogram.pdf")


def test_bingo_free_cell():
    """v1.7: the Bingo FREE cell — star above, word FREE below, the
    theme circle around the STAR only. The v1.6 layout put the star
    just above the word and the cell-centred circle (radius
    0.42*cell) cut straight through FREE on the front panel and the
    back card. This test draws one real Bingo panel at known
    geometry and checks the pixels: no theme-orange pixel in the
    word's band, and a clean white gap between the star's lowest
    black pixel and the word's highest black pixel."""
    from reportlab.pdfgen import canvas as rl_canvas
    from kdp_studio import puzzles as _puzzles
    import random

    print("bingo FREE cell (v1.7 fix):")
    card = _puzzles.generate_bingo_set(1, random.Random(7))["cards"][0]
    out = os.path.join(TMP, "cover-v17-bingo-free.pdf")
    c = rl_canvas.Canvas(out, pagesize=(612, 792))
    grid_size = 300.0
    x0, y_top = 100.0, 700.0
    cover_mod._draw_cover_puzzle(c, ("bingo", card), x0, y_top,
                                 grid_size, "#EA580C", "#7C2D12")
    c.showPage()
    c.save()
    cell = grid_size / 6.0  # 50 pt
    with fitz.open(out) as doc:
        text = doc[0].get_text()
        check("FREE word present in the panel text layer",
              "FREE" in text)
        pix = doc[0].get_pixmap(dpi=150)
        scale = 150.0 / 72.0
        ph = doc[0].rect.height

        def px(pdf_x, pdf_y):
            return (int(pdf_x * scale), int((ph - pdf_y) * scale))

        def is_orange(p):
            return p[0] > 200 and 60 < p[1] < 130 and p[2] < 60

        def is_black(p):
            return p[0] < 60 and p[1] < 60 and p[2] < 60

        # FREE cell: x0+2*cell .. x0+3*cell, y_top-4*cell .. y_top-3*cell.
        # Interior x-range (middle 60%) avoids the grid lines.
        ix0, _ = px(x0 + 2.2 * cell, 0)
        ix1, _ = px(x0 + 2.8 * cell, 0)
        # Text band: bottom 30% of the cell — must hold no orange.
        _, iy_text_top = px(0, y_top - 3.7 * cell)
        _, iy_text_bot = px(0, y_top - 4.0 * cell)
        orange_in_text = 0
        for iy in range(iy_text_top, iy_text_bot + 1):
            for ix in range(ix0, ix1 + 1):
                if is_orange(pix.pixel(ix, iy)):
                    orange_in_text += 1
        check("no theme-orange pixel in the FREE word band",
              orange_in_text == 0,
              f"{orange_in_text} orange pixels in the word band")
        # Gap zone: rows strictly BETWEEN the star's lowest row and
        # the word's highest row (exclusive ends — the boundary rows
        # hold the star's / word's own antialiased edge pixels).
        _, iy_gap_top = px(0, y_top - 3.46 * cell)
        _, iy_gap_bot = px(0, y_top - 3.70 * cell)
        black_in_gap = 0
        black_in_star = 0
        black_in_word = 0
        _, iy_star_top = px(0, y_top - 3.15 * cell)
        _, iy_star_bot = px(0, y_top - 3.46 * cell)
        for iy in range(iy_gap_top + 1, iy_gap_bot):
            for ix in range(ix0, ix1 + 1):
                if is_black(pix.pixel(ix, iy)):
                    black_in_gap += 1
        for iy in range(iy_star_top, iy_star_bot + 1):
            for ix in range(ix0, ix1 + 1):
                if is_black(pix.pixel(ix, iy)):
                    black_in_star += 1
        for iy in range(iy_text_top, iy_text_bot + 1):
            for ix in range(ix0, ix1 + 1):
                if is_black(pix.pixel(ix, iy)):
                    black_in_word += 1
        check("star drawn (black pixels in the star zone)",
              black_in_star > 0, f"{black_in_star} black pixels")
        check("FREE word drawn (black pixels in the word zone)",
              black_in_word > 0, f"{black_in_word} black pixels")
        check("clean white gap between star and FREE word",
              black_in_gap == 0,
              f"{black_in_gap} black pixels in the gap zone")


def test_title_word_search():
    """v1.8 Direction C engine: title words extracted longest-first,
    the grid built from them, every word verified findable, and
    every placement across/down only — never diagonal. A diagonal
    word's axis-aligned circle encloses a square of unrelated
    letters and reads as a mistake (the critic round caught exactly
    that on the first renders)."""
    print("title word search (Direction C engine):")
    check("title words extracted longest-first, deduped",
          cover_mod.title_search_words("The Big Puzzle Book")
          == ["PUZZLE", "BOOK", "THE", "BIG"])
    check("one-word title with no usable word -> []",
          cover_mod.title_search_words("A") == [])
    check("words longer than the grid are dropped",
          cover_mod.title_search_words(
              "Antidisestablishmentarianism") == [])
    check("hyphens split words",
          cover_mod.title_search_words("Word-Search Fun")
          == ["SEARCH", "WORD", "FUN"])
    for seed in range(20):
        ws = cover_mod.generate_title_word_search(
            "The Big Puzzle Book", rng=random.Random(seed))
        check(f"seed {seed}: title grid built", ws is not None)
        ok, missing = puzzles.verify_word_search(ws)
        check(f"seed {seed}: every title word verified findable",
              ok, str(missing))
        for w, cells in ws["placements"].items():
            dr = cells[1][0] - cells[0][0]
            dc = cells[1][1] - cells[0][1]
            check(f"seed {seed}: '{w}' is across/down, not diagonal",
                  dr == 0 or dc == 0, f"dir ({dr}, {dc})")
    check("title with no usable word -> None (Genre Pop fallback)",
          cover_mod.generate_title_word_search("A") is None)


def test_title_as_puzzle_circles():
    """v1.8 Direction C: every title word is circled in the theme
    colour inside the panel grid — the circles are drawn, and they
    stay inside the grid (no stray theme-colour pixels outside it)."""
    print("title-as-puzzle circles (pixel test):")
    ws = cover_mod.generate_title_word_search(
        "Word Search", rng=random.Random(5))
    check("title grid has both title words",
          set(ws["words"]) == {"WORD", "SEARCH"})
    theme = "#16A34A"
    rgb = np.array(_hex_to_rgb(theme), dtype=np.int16)
    path = os.path.join(TMP, "tap-circles.pdf")
    c = canvas.Canvas(path, pagesize=(500, 900))
    x0, y_top, size = 100, 800, 300
    cell = size / 12
    c.setFont("Helvetica-Bold", 11)
    for r in range(12):
        for col in range(12):
            c.drawCentredString(x0 + (col + 0.5) * cell,
                                y_top - (r + 0.5) * cell - 4,
                                ws["grid"][r][col])
    cover_mod._circle_word_search_words(
        c, ws, ws["words"], x0, y_top, 12, theme)
    c.save()
    with fitz.open(path) as doc:
        pix = doc[0].get_pixmap(dpi=72)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).astype(np.int16)
    arr = arr.reshape(pix.height, pix.width, pix.n)
    # PDF point (x, y) -> pixmap pixel (x, 900 - y) at 72 dpi.
    mask = np.all(np.abs(arr - rgb) <= 8, axis=2)
    # Grid bbox in pixels, plus half a cell of margin (a circle may
    # reach 0.18 of a cell past an edge word).
    m = int(0.5 * cell)
    gx0, gx1 = x0 - m, x0 + size + m
    gy0, gy1 = 900 - y_top - m, 900 - (y_top - size) + m
    inside = mask[gy0:gy1, gx0:gx1].sum()
    check("theme-colour circle pixels exist inside the grid",
          inside > 50, f"only {inside} theme pixels inside the grid")
    total = mask.sum()
    check("no theme-colour pixels outside the grid (+ margin)",
          total == inside, f"{total - inside} stray theme pixels")


def test_title_as_puzzle(name, plan_kwargs, expected_hex, badge_text,
                         seed=21):
    """v1.8 Direction C: the title words hidden in a word-search
    grid and circled on the front, with the Genre Pop bottom stack,
    the two-tone Archivo Black title, the count badge, the
    answer-key line and all KDP hard constraints intact."""
    print(f"{name} cover (Title-as-Puzzle, theme {expected_hex}, "
          f"badge '{badge_text}'):")
    plan = book_builder.plan_book(seed=seed, **plan_kwargs)
    out = os.path.join(TMP, f"cover-v18-{name}.pdf")
    _path, spine_drawn = book_builder.build_cover_pdf(
        plan, out, cover_style="title_as_puzzle")
    total = plan["total_pages"]
    res = verify.check_cover(out, plan["trim_w"], plan["trim_h"],
                             pages=total, ink="black", paper="white",
                             spine_text=spine_drawn)
    check("check_cover 0 FAIL", count_fails(res) == 0,
          f"{count_fails(res)} FAIL: "
          f"{[r['message'] for r in res if r['level'] == 'FAIL']}")
    safe_warns = [r for r in res if r["level"] == "WARN"
                  and "safe zone" in r["message"]]
    check("no safe-zone WARN", not safe_warns,
          str([r["message"] for r in safe_warns]))
    w, h, spine_pt, _sp = cover_mod.dimensions(
        plan["trim_w"], plan["trim_h"], total, "black", "white")
    with fitz.open(out) as doc:
        rect = doc[0].rect
        check("cover is exactly 1 page", len(doc) == 1)
        check("cover size equals cover.dimensions()",
              abs(rect.width - w) < 1 and abs(rect.height - h) < 1,
              f"got {rect.width:.1f}x{rect.height:.1f} pt, "
              f"expected {w:.1f}x{h:.1f} pt")
        text = doc[0].get_text()
        check(f"badge '{badge_text}' on the cover",
              badge_text in text, f"page text: {text[:200]!r}")
        check("'WITH FULL ANSWER KEY' on the cover",
              "WITH FULL ANSWER KEY" in text)
        check("caption 'CAN YOU FIND THE TITLE WORDS?' on the cover",
              "CAN YOU FIND THE TITLE WORDS?" in text)
        check("title on the cover (all words; may wrap to 2 lines)",
              all(w in text for w in plan["title"].split()),
              f"title words: {plan['title'].split()}")
        check("series label on the cover",
              "PLAYFULINK" in text)
        check("back sample puzzles 'TRY ONE NOW!' on the cover",
              "TRY ONE NOW!" in text)
        check("back card shows two puzzles from the book",
              "Two real puzzles from inside the book" in text)
        check("first benefit box on the back",
              f"{sum(plan['counts'].values())} puzzles" in text)
        if plan.get("large_print"):
            check("'LARGE PRINT' on the cover", "LARGE PRINT" in text)
        px = _front_pixel(doc)
        check(f"front background is the theme color {expected_hex}",
              _close(px, _hex_to_rgb(expected_hex)),
              f"sampled pixel {px}")
        pix72 = doc[0].get_pixmap(dpi=72)
        box_px = pix72.pixel(540, 168)
        check("benefit box is a pale tint, not solid theme color",
              sum(box_px) > 600, f"box pixel {box_px}")
        _render(doc, name)
    fonts = _title_span_fonts(out)
    check("title spans use the display font on the built cover",
          any(cover_mod.TITLE_FONT_FAMILY in f for f in fonts),
          f"fonts on cover: {sorted(fonts)}")
    return out


def test_title_as_puzzle_fallback():
    """v1.8 Direction C: a title with no usable word (e.g. 'A')
    falls back to the Genre Pop cover — the book still gets a real
    cover, never a failure, and no Title-as-Puzzle caption."""
    print("title-as-puzzle fallback (title 'A'):")
    plan = book_builder.plan_book(
        title="A", subtitle="Sudoku", author="PLAYFULINK",
        sudoku=30, crossword=0, word_search=0, maze=0, seed=21)
    out = os.path.join(TMP, "cover-v18-fallback.pdf")
    _path, spine_drawn = book_builder.build_cover_pdf(
        plan, out, cover_style="title_as_puzzle")
    res = verify.check_cover(out, plan["trim_w"], plan["trim_h"],
                             pages=plan["total_pages"], ink="black",
                             paper="white", spine_text=spine_drawn)
    check("fallback cover check_cover 0 FAIL", count_fails(res) == 0,
          f"{count_fails(res)} FAIL: "
          f"{[r['message'] for r in res if r['level'] == 'FAIL']}")
    with fitz.open(out) as doc:
        text = doc[0].get_text()
    check("fallback cover has no Title-as-Puzzle caption",
          "CAN YOU FIND THE TITLE WORDS?" not in text)
    check("fallback cover still has the count badge",
          "30 PUZZLES" in text)


def main():
    test_title_font()
    test_bingo_free_cell()
    # One book per theme — each cover must sell its own genre.
    test_theme("sudoku",
               dict(title="Sudoku Puzzles", subtitle="Easy to Hard",
                    author="PLAYFULINK", sudoku=30, crossword=0,
                    word_search=0, maze=0),
               "#1D4ED8", "30 PUZZLES")
    test_theme("crossword",
               dict(title="Crossword Puzzles", subtitle="For Adults",
                    author="PLAYFULINK", sudoku=0, crossword=30,
                    word_search=0, maze=0),
               "#7C3AED", "30 PUZZLES")
    test_theme("wordsearch",
               dict(title="Word Search", subtitle="Large Print",
                    author="PLAYFULINK", sudoku=0, crossword=0,
                    word_search=30, maze=0, large_print=True),
               "#16A34A", "30 PUZZLES")
    test_theme("maze",
               dict(title="Maze Puzzles", subtitle="Boost Your Brain",
                    author="PLAYFULINK", sudoku=0, crossword=0,
                    word_search=0, maze=30),
               "#EA580C", "30 PUZZLES")
    # Mixed book (10/10/10/10): tied counts -> teal "mixed" theme.
    mixed = test_theme(
        "mixed",
        dict(title="The Big Puzzle Book",
             subtitle="Sudoku • Crosswords • Word Search • Mazes",
             author="PLAYFULINK", sudoku=10, crossword=10,
             word_search=10, maze=10),
        "#0F766E", "40 PUZZLES", seed=7)
    # Explicit override: the same mixed book in Sudoku blue.
    test_theme("mixed-blue-override",
               dict(title="The Big Puzzle Book",
                    subtitle="Sudoku • Crosswords • Word Search • Mazes",
                    author="PLAYFULINK", sudoku=10, crossword=10,
                    word_search=10, maze=10),
               "#1D4ED8", "40 PUZZLES", cover_theme="sudoku", seed=7)
    # Big Number (v1.6, Direction B): a 150-puzzle mixed book and a
    # 30-puzzle Sudoku book. The big book also proves the spine is
    # wide enough for spine text at 284 pages.
    big_mixed = test_big_number(
        "bignumber-mixed",
        dict(title="The Big Puzzle Book",
             subtitle="Sudoku • Crosswords • Word Search • Mazes",
             author="PLAYFULINK", sudoku=40, crossword=40,
             word_search=35, maze=35),
        "MIXED PUZZLES", seed=31)
    test_big_number(
        "bignumber-sudoku",
        dict(title="Sudoku Puzzles", subtitle="Easy to Hard",
             author="PLAYFULINK", sudoku=30, crossword=0,
             word_search=0, maze=0),
        "SUDOKU", seed=32)
    # Big Number with a new type: the genre word must name the
    # book's real type (CRYPTOGRAMS), not its theme-colour family
    # (CROSSWORDS).
    test_big_number(
        "bignumber-cryptogram",
        dict(title="Cryptogram Puzzles", subtitle="Famous Quotes",
             author="PLAYFULINK", sudoku=0, crossword=0,
             word_search=0, maze=0, cryptogram=30),
        "CRYPTOGRAMS", seed=33)
    test_new_type_panels()
    # Title-as-Puzzle (v1.8, Direction C): mixed, word search and
    # crossword books — the title words hidden in a word-search grid.
    test_title_word_search()
    test_title_as_puzzle_circles()
    tap_mixed = test_title_as_puzzle(
        "titleaspuzzle-mixed",
        dict(title="The Big Puzzle Book",
             subtitle="Sudoku • Crosswords • Word Search • Mazes",
             author="PLAYFULINK", sudoku=10, crossword=10,
             word_search=10, maze=10),
        "#0F766E", "40 PUZZLES", seed=7)
    tap_wordsearch = test_title_as_puzzle(
        "titleaspuzzle-wordsearch",
        dict(title="Word Search", subtitle="Large Print",
             author="PLAYFULINK", sudoku=0, crossword=0,
             word_search=30, maze=0, large_print=True),
        "#16A34A", "30 PUZZLES", seed=21)
    tap_crossword = test_title_as_puzzle(
        "titleaspuzzle-crossword",
        dict(title="Crossword Puzzles", subtitle="For Adults",
             author="PLAYFULINK", sudoku=0, crossword=30,
             word_search=0, maze=0),
        "#7C3AED", "30 PUZZLES", seed=21)
    test_title_as_puzzle_fallback()
    # Samples for the parent agent to show Salah.
    import shutil
    shutil.copyfile(mixed,
                    os.path.join(SAMPLES, "sample-book-cover.pdf"))
    shutil.copyfile(os.path.join(TMP, "cover-v15-sudoku.pdf"),
                    os.path.join(SAMPLES, "sample-book-cover-sudoku.pdf"))
    shutil.copyfile(os.path.join(TMP, "cover-v15-wordsearch.pdf"),
                    os.path.join(SAMPLES,
                                 "sample-book-cover-wordsearch.pdf"))
    shutil.copyfile(os.path.join(TMP, "cover-v15-maze.pdf"),
                    os.path.join(SAMPLES, "sample-book-cover-maze.pdf"))
    shutil.copyfile(big_mixed,
                    os.path.join(SAMPLES,
                                 "sample-book-cover-bignumber.pdf"))
    shutil.copyfile(tap_mixed,
                    os.path.join(SAMPLES,
                                 "sample-book-cover-titleaspuzzle.pdf"))
    shutil.copyfile(tap_wordsearch,
                    os.path.join(SAMPLES,
                                 "sample-book-cover-titleaspuzzle-wordsearch.pdf"))
    shutil.copyfile(tap_crossword,
                    os.path.join(SAMPLES,
                                 "sample-book-cover-titleaspuzzle-crossword.pdf"))
    print("  samples: sample-book-cover.pdf (mixed, teal) + "
          "sample-book-cover-sudoku.pdf (blue) + "
          "sample-book-cover-wordsearch.pdf (green) + "
          "sample-book-cover-maze.pdf (orange) + "
          "sample-book-cover-bignumber.pdf (Big Number, 150 puzzles) + "
          "sample-book-cover-titleaspuzzle.pdf (mixed, Direction C) + "
          "sample-book-cover-titleaspuzzle-wordsearch.pdf + "
          "sample-book-cover-titleaspuzzle-crossword.pdf")
    print("ALL COVER DESIGN TESTS PASSED")


if __name__ == "__main__":
    main()

"""KDP Studio — review engine.

`review_book()` runs the full KDP compliance check on an interior PDF
and/or a cover PDF and returns a structured report. The pixel audit
implements the lessons of the Brain Games bleed rejections (Nov 2026):
colour must continue across the trim line into the bleed zone on every
edge where it touches.

The inside edge is deliberately not audited. A bleed page gets its extra
0.125" on the outside and 0.125" top and bottom only, so the inside edge
sits at the trim line with no bleed zone behind it: full-page art simply
stops there. KDP's margin rules protect text from the trim, and the text
margins are checked separately.

Amazon's own review is always the final word — a PASS here means the
file matches KDP's *written* rules, not that Amazon will accept it.
"""
import os
import numpy as np
from PIL import Image

from . import rules

try:
    import fitz  # PyMuPDF
except ImportError:  # pragma: no cover
    fitz = None


def _result(level, message):
    return {"level": level, "message": message}


# ------------------------------------------------------------------ helpers
def _fonts_embedded(page):
    """(embedded_names, unembedded_names) from a page's font list."""
    emb, unemb = [], []
    for f in page.get_fonts():
        name = f[3]
        (emb if "+" in name else unemb).append(name)
    return emb, unemb


def _ink_box(page, dpi=72):
    """Bounding box in points of the ink actually on the page, or None.

    Measures what will print rather than the box a placement claims: an image
    whose pixels carry a white border has ink well inside the page even when
    its box covers the whole page. 72 dpi is 1 pt of precision, which is far
    finer than any margin threshold.
    """
    pix = page.get_pixmap(dpi=dpi)
    if not pix.width or not pix.height:
        return None
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.width, pix.n)
    if pix.n >= 3:
        ink = arr[:, :, :3].astype(np.int16).min(axis=2) < 242
    else:
        ink = arr[:, :, 0] < 242
    rows = np.flatnonzero(ink.any(axis=1))
    if rows.size == 0:
        return None
    cols = np.flatnonzero(ink.any(axis=0))
    scale = 72.0 / dpi
    return (cols[0] * scale, rows[0] * scale,
            (cols[-1] + 1) * scale, (rows[-1] + 1) * scale)


def _image_dpis(page):
    """Effective DPI of every image placed on the page."""
    dpis = []
    doc = page.parent
    for img in page.get_images(full=True):
        xref = img[0]
        rects = page.get_image_rects(xref)
        if not rects:
            continue
        try:
            xref_pix = fitz.Pixmap(doc, xref)
            iw = xref_pix.width
        except Exception:
            continue
        for r in rects:
            w_in = r.width / 72.0
            if w_in > 0:
                dpis.append(iw / w_in)
    return dpis


def _content_boxes(page):
    """All text-block and image bboxes on the page (points, page coords)."""
    boxes = []
    d = page.get_text("dict")
    for b in d["blocks"]:
        if b["type"] == 0:
            for line in b["lines"]:
                for span in line["spans"]:
                    boxes.append((span["bbox"], span["size"], span["text"][:40]))
        else:
            boxes.append((b["bbox"], None, "[image]"))
    return boxes


def _text_boxes(page):
    """Text spans only: (bbox, size, text). Images are not text.

    The cover checks are about words: spine clearances, the safe zone, the
    barcode area. A raster cover has no words at all, so it has nothing to
    say to them, and a full-page background image must not be reported as
    text crossing a fold line.
    """
    return [b for b in _content_boxes(page) if b[1] is not None]


# ------------------------------------------------------------- pixel audit
def bleed_audit(pdf_path, trim_w_in=8.5, trim_h_in=11.0, dpi=150):
    """Pixel-level bleed audit of a BLEED interior PDF.

    Returns a list of (page_no, issue) — empty means every page passed.
    Rule: where colour touches a trim edge it must continue into the bleed
    zone with the same colour, so the trim has something to cut into.

    Only the three edges that carry a bleed zone are audited: top, bottom
    and outside. The inside edge has no bleed zone, so art reaching it is
    normal and is not reported.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF is required (pip install pymupdf)")
    doc = fitz.open(pdf_path)
    bleed_px = int(round(rules.BLEED_IN * dpi))
    trim_w_px = int(round(trim_w_in * dpi))
    trim_h_px = int(round(trim_h_in * dpi))
    issues = []
    for i, page in enumerate(doc):
        pno = i + 1
        odd = (pno % 2 == 1)
        pix = page.get_pixmap(dpi=dpi)
        # A bleed page is trim + 0.125" on the top, bottom and outside edges.
        # A trim-sized PDF has none of that, and the edge rows below would run
        # off the array: say so instead of raising IndexError.
        exp_w_px = int(round((trim_w_in + rules.BLEED_IN) * dpi))
        exp_h_px = int(round((trim_h_in + 2 * rules.BLEED_IN) * dpi))
        if pix.width < exp_w_px or pix.height < exp_h_px:
            issues.append((pno, f"page is {pix.width / dpi:.3f} x "
                                f"{pix.height / dpi:.3f} in but a bleed page at "
                                f"{trim_w_in} x {trim_h_in} in is "
                                f"{trim_w_in + rules.BLEED_IN:.3f} x "
                                f"{trim_h_in + 2 * rules.BLEED_IN:.3f} in — this "
                                "file has no bleed zone, so tick \"bleed "
                                "interior\" only if the art really runs off "
                                "the trim"))
            continue
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n)
        if pix.n == 4:
            arr = arr[:, :, :3]
        arr = arr.astype(np.int16)
        x0 = 0 if odd else bleed_px
        x1 = x0 + trim_w_px
        y0 = bleed_px
        y1 = y0 + trim_h_px
        nonwhite = arr.min(axis=2) < 242

        # top edge: inside row vs bleed-zone row
        for edge, inside, outside in (
                ("top", nonwhite[y0, x0:x1], nonwhite[y0 - 1, x0:x1]),
                ("bottom", nonwhite[y1 - 1, x0:x1], nonwhite[y1, x0:x1])):
            mismatch = inside != outside
            if mismatch.any():
                n = int(mismatch.sum())
                issues.append((pno, f"{edge} edge: colour stops at trim "
                                    f"in {n} columns"))
        # outside side edge
        if odd:
            inside = nonwhite[y0:y1, x1 - 1]
            outside = nonwhite[y0:y1, x1]
        else:
            inside = nonwhite[y0:y1, x0]
            outside = nonwhite[y0:y1, x0 - 1]
        mismatch = inside != outside
        if mismatch.any():
            issues.append((pno, f"outside edge: colour stops at trim "
                                f"in {int(mismatch.sum())} rows"))
    return issues


def _margin_level(box, page_w, page_h, odd, gutter, outside):
    """'fail', 'warn' or None for one box against KDP's margins.

    The gutter is the inside edge: left on odd pages, right on even ones.
    """
    x0, y0, x1, y1 = box
    inside_gap = (x0 / 72.0) if odd else ((page_w - x1) / 72.0)
    outside_gap = ((page_w - x1) / 72.0) if odd else (x0 / 72.0)
    top_gap, bot_gap = y0 / 72.0, (page_h - y1) / 72.0
    worst = min(inside_gap, outside_gap, top_gap, bot_gap)
    if inside_gap < gutter or min(outside_gap, top_gap, bot_gap) < outside:
        return "fail"
    if worst < 0.40:
        return "warn"
    return None


# ------------------------------------------------------------ interior check
def check_interior(pdf_path, trim_w=8.5, trim_h=11.0, pages=None,
                   bleed=False, ink="black", paper="white"):
    """Full interior review. Returns a list of result dicts."""
    if fitz is None:
        raise RuntimeError("PyMuPDF is required (pip install pymupdf)")
    res = []
    size = os.path.getsize(pdf_path)
    if size > rules.MAX_PDF_MB * 1024 * 1024:
        res.append(_result("FAIL", f"file is {size/1e6:.1f} MB, "
                                   f"max {rules.MAX_PDF_MB} MB"))
    else:
        res.append(_result("PASS", f"file size {size/1e6:.1f} MB"))
    doc = fitz.open(pdf_path)
    n = len(doc)
    if pages is not None and n != pages:
        res.append(_result("FAIL", f"page count is {n}, expected {pages}"))
    else:
        res.append(_result("PASS", f"page count {n}"))
    lo, hi, limit_note = rules.page_limits(trim_w, trim_h, ink, paper)
    if lo is None:
        res.append(_result("FAIL", f"page count: {limit_note}"))
    elif n < lo or n > hi:
        res.append(_result("FAIL", f"page count is {n}, KDP allows {lo} to "
                                   f"{hi} for {limit_note}"))
    else:
        res.append(_result("PASS", f"page count {n} is within {lo} to {hi} "
                                   f"for {limit_note}"))
    exp_w, exp_h = ((trim_w + rules.BLEED_IN) * 72, (trim_h + 2 * rules.BLEED_IN) * 72) \
        if bleed else (trim_w * 72, trim_h * 72)
    tol = rules.PAGE_SIZE_TOLERANCE_PT
    bad_size = [i + 1 for i, p in enumerate(doc)
                if abs(p.rect.width - exp_w) > tol
                or abs(p.rect.height - exp_h) > tol]
    if bad_size:
        first = doc[bad_size[0] - 1].rect
        res.append(_result("FAIL", f"wrong page size on pages {bad_size[:8]} "
                                   f"(first is {first.width:.2f}x"
                                   f"{first.height:.2f} pt, expected "
                                   f"{exp_w:.2f}x{exp_h:.2f} pt)"))
    else:
        res.append(_result("PASS", f"all pages {exp_w:.2f}x{exp_h:.2f} pt"))
    try:
        gutter, outside = rules.gutter_for(n, bleed)
    except ValueError as exc:
        # Page count is outside every row of the gutter table, so there is no
        # margin rule to measure against. Report it instead of crashing.
        res.append(_result("FAIL", str(exc)))
        return res
    min_font, min_dpi, unembedded = 99.0, 9999.0, set()
    margin_fail, margin_warn = [], []
    for i, page in enumerate(doc):
        pno = i + 1
        emb, unemb = _fonts_embedded(page)
        unembedded.update(unemb)
        for d in _image_dpis(page):
            min_dpi = min(min_dpi, d)
        pw, ph = page.rect.width, page.rect.height
        odd = (pno % 2 == 1)
        boxes = _content_boxes(page)
        # Text is checked on its own box, on every page. Art that bleeds off
        # the edge is normal on a bleed page, but text in the gutter or
        # running off the edge is a rejection whether the page bleeds or not.
        for bbox, fsize, _txt in boxes:
            if not fsize:
                continue
            if fsize < min_font:
                min_font = fsize
            level = _margin_level(bbox, pw, ph, odd, gutter, outside)
            if level == "fail":
                margin_fail.append(pno)
            elif level == "warn":
                margin_warn.append(pno)
        # Art is measured on its ink, not on the box that carries it: an image
        # box may cover the page while its ink sits inside the margins (fixed
        # 8 Dec 2026, it used to fail ten pages of a good book).
        ink = _ink_box(page)
        if ink is None:
            continue
        if bleed and (ink[0] <= 1 or ink[1] <= 1
                      or ink[2] >= pw - 1 or ink[3] >= ph - 1):
            # Ink running off the top, bottom or outside edge of a bleed page
            # is meant to bleed there, and the pixel audit checks that it does.
            continue
        level = _margin_level(ink, pw, ph, odd, gutter, outside)
        if level == "fail":
            margin_fail.append(pno)
        elif level == "warn":
            margin_warn.append(pno)
    if min_font < rules.MIN_FONT_PT:
        # KDP publishes no minimum font size, so a small font is a reading
        # risk, not a rule broken. Report the number and let it through.
        res.append(_result("WARN", f"smallest font is {min_font:.1f} pt, "
                                   f"below the {rules.MIN_FONT_PT:.0f} pt we "
                                   "recommend for print"))
    else:
        res.append(_result("PASS", f"smallest font {min_font:.1f} pt"))
    if min_dpi < rules.MIN_DPI:
        # KDP says "we recommend at least 300 DPI", so a soft image is a
        # warning about how it will print, not a rejection.
        res.append(_result("WARN", f"lowest effective image DPI is "
                                   f"{min_dpi:.0f}, below the {rules.MIN_DPI} "
                                   "DPI KDP recommends; images may look soft "
                                   "in print"))
    elif min_dpi < 9999:
        res.append(_result("PASS", f"lowest effective image DPI {min_dpi:.0f}"))
    if unembedded:
        res.append(_result("WARN", "fonts not embedded (subset prefix "
                                   f"missing): {sorted(unembedded)[:4]}"))
    else:
        res.append(_result("PASS", "all fonts embedded"))
    if margin_fail:
        res.append(_result("FAIL", "content inside KDP minimum margins on "
                                   f"pages {sorted(set(margin_fail))[:10]}"))
    elif margin_warn:
        res.append(_result("WARN", "content closer than 0.40\" to an edge on "
                                   f"pages {sorted(set(margin_warn))[:10]}"))
    else:
        res.append(_result("PASS", "all content respects margins "
                                   f"(gutter {gutter}\", outside {outside}\")"))
    if bleed:
        audit = bleed_audit(pdf_path, trim_w, trim_h)
        if audit:
            pages_hit = sorted(set(p for p, _ in audit))
            res.append(_result("FAIL", f"bleed audit (outside, top and "
                                       f"bottom edges): {len(audit)} issues "
                                       f"on pages {pages_hit[:10]}"))
            for pno, msg in audit[:6]:
                res.append(_result("FAIL", f"  p{pno}: {msg}"))
        else:
            res.append(_result("PASS", "bleed audit (outside, top and "
                                       "bottom edges): 0 issues on all pages"))
    return res


# --------------------------------------------------------------- cover check
def check_cover(pdf_path, trim_w=8.5, trim_h=11.0, pages=None,
                ink="black", paper="white", color_mode="standard"):
    """Full cover review. Returns a list of result dicts."""
    if fitz is None:
        raise RuntimeError("PyMuPDF is required (pip install pymupdf)")
    # A cover PDF cannot tell us the page count: the spine width and the cover
    # size both come from it. Say which number was assumed rather than
    # pretending 110 was measured.
    assumed_pages = None
    if not pages:
        assumed_pages, pages = 110, 110
    res = []
    if assumed_pages is not None:
        res.append(_result("WARN", f"no page count was given, so {assumed_pages} "
                                   "pages is assumed for the spine width and the "
                                   "cover size — enter the real page count to "
                                   "check the spine"))
    exp_w, exp_h, spine_pt = rules.cover_dimensions_pt(
        trim_w, trim_h, pages, ink, paper, color_mode=color_mode)
    doc = fitz.open(pdf_path)
    if len(doc) != 1:
        res.append(_result("FAIL", f"cover PDF has {len(doc)} pages, "
                                   "must be exactly 1"))
        return res
    page = doc[0]
    tol = rules.COVER_SIZE_TOLERANCE_PT
    dw = page.rect.width - exp_w
    dh = page.rect.height - exp_h
    if abs(dw) > tol or abs(dh) > tol:
        side = "wide" if abs(dw) >= abs(dh) else "tall"
        off = dw if side == "wide" else dh
        res.append(_result("FAIL", f"cover size is {page.rect.width:.2f}x"
                                   f"{page.rect.height:.2f} pt, expected "
                                   f"{exp_w:.2f}x{exp_h:.2f} pt, off by "
                                   f"{off:+.2f} pt {side} (spine "
                                   f"{spine_pt/72:.4f}\")"))
    else:
        res.append(_result("PASS", f"cover size {page.rect.width:.2f}x"
                                   f"{page.rect.height:.2f} pt, expected "
                                   f"{exp_w:.2f}x{exp_h:.2f} pt, spine "
                                   f"{spine_pt/72:.4f}\""))
    # spine fold lines (points from the left edge of the cover)
    b = rules.BLEED_IN * 72
    fold_left = b + trim_w * 72
    fold_right = fold_left + spine_pt
    clear = rules.SPINE_TEXT_CLEARANCE_IN * 72
    # Spine text is detected on the page, never assumed. Plenty of covers
    # carry no words on the spine at all, so a clean cover must pass.
    spine_words = [t for bb, _fs, t in _text_boxes(page)
                   if fold_left <= (bb[0] + bb[2]) / 2 <= fold_right]
    if pages < rules.SPINE_TEXT_MIN_PAGES:
        if spine_words:
            res.append(_result("FAIL", f"spine text on a {pages}-page book — "
                                       "KDP allows spine text only above "
                                       f"{rules.SPINE_TEXT_MIN_PAGES - 1} "
                                       f"pages, found: {spine_words[:3]}"))
        else:
            res.append(_result("PASS", f"no spine text, correct for a "
                                       f"{pages}-page book"))
    elif spine_words:
        res.append(_result("PASS", f"spine text found on a {pages}-page book, "
                                   "which KDP allows"))
    else:
        res.append(_result("PASS", "no spine text on the spine"))
    crossing = []
    for bbox, _fs, txt in _text_boxes(page):
        x0, _y0, x1, _y1 = bbox
        if x0 < fold_right + clear and x1 > fold_left - clear:
            if x0 < fold_left + clear or x1 > fold_right - clear:
                # text inside the spine band but too close to a fold line,
                # or text crossing a fold line
                if not (fold_left + clear <= x0 and x1 <= fold_right - clear):
                    crossing.append(txt)
    if crossing:
        res.append(_result("FAIL", "text too close to / crossing a spine "
                                   f"fold line: {crossing[:3]}"))
    else:
        res.append(_result("PASS", "spine text clearances OK"))
    # Barcode area: lower-right of the back cover, 2x1.2". KDP prints its own
    # barcode there and asks only that the space be clear of text and art. It
    # does not have to be white, so a tinted or photographic background is
    # fine and is not reported (the published wrap was flagged for a tinted
    # background it prints perfectly well over).
    bw, bh = rules.BARCODE_W_IN * 72, rules.BARCODE_H_IN * 72
    bx0 = b + trim_w * 72 - 0.25 * 72 - bw
    by0 = page.rect.height - b - 0.25 * 72 - bh
    barcode_rect = fitz.Rect(bx0, by0, bx0 + bw, by0 + bh)
    text_in_box = [t for bb, _fs, t in _text_boxes(page)
                   if fitz.Rect(bb).intersects(barcode_rect)]
    if text_in_box:
        res.append(_result("FAIL", "text inside the barcode area: "
                                   f"{text_in_box[:3]}"))
    else:
        res.append(_result("PASS", 'barcode area 2x1.2" clear of text'))
    # safe zone: no text within 0.25" of any outer edge
    edge_text = [t for bb, _fs, t in _text_boxes(page)
                 if bb[0] < 18 or bb[1] < 18
                 or bb[2] > page.rect.width - 18
                 or bb[3] > page.rect.height - 18]
    if edge_text:
        res.append(_result("WARN", "text within the 0.25\" safe zone: "
                                   f"{edge_text[:3]}"))
    else:
        res.append(_result("PASS", "no text inside the 0.25\" safe zone"))
    return res


# ------------------------------------------------------------------- report
def format_report(title, results):
    fails = sum(1 for r in results if r["level"] == "FAIL")
    warns = sum(1 for r in results if r["level"] == "WARN")
    if fails:
        verdict = "NOT READY"
    elif warns:
        verdict = (f"READY with {warns} warning{'s' if warns != 1 else ''} "
                   "(pending Amazon review)")
    else:
        verdict = "READY (pending Amazon review)"
    lines = [f"== {title} ==", f"FAIL: {fails}   WARN: {warns}",
             f"Verdict: {verdict}", ""]
    for r in results:
        lines.append(f"[{r['level']}] {r['message']}")
    lines.append("")
    lines.append("Note: a PASS here means the file matches KDP's written "
                 "rules. Amazon's own review is the final word.")
    return "\n".join(lines)

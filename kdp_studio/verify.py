"""KDP Studio — review engine.

`review_book()` runs the full KDP compliance check on an interior PDF
and/or a cover PDF and returns a structured report. The pixel audit
implements the lessons of the Brain Games bleed rejections (Nov 2026):
colour must continue across the trim line into the bleed zone on every
edge where it touches.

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
    """Text spans only — raster art is not text and must not be
    judged by text rules (fold lines, barcode area, safe zone)."""
    return [b for b in _content_boxes(page) if b[1] is not None]


def _ink_box(page, bbox, render_cache):
    """The bbox of the actual ink inside an image box, or None when
    the image is all white there. Margins are measured on ink, not
    on the image rectangle: a picture with a white background that
    reaches the page edge is not a margin violation (v1.8.3).
    render_cache holds one 72-dpi render of the page."""
    if "arr" not in render_cache:
        pix = page.get_pixmap(dpi=72)
        arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n)
        if pix.n == 4:
            arr = arr[:, :, :3]
        render_cache["arr"] = arr
        render_cache["scale"] = pix.width / page.rect.width
    arr, scale = render_cache["arr"], render_cache["scale"]
    x0 = max(0, int(bbox[0] * scale))
    y0 = max(0, int(bbox[1] * scale))
    x1 = min(arr.shape[1], int(round(bbox[2] * scale)))
    y1 = min(arr.shape[0], int(round(bbox[3] * scale)))
    if x1 <= x0 or y1 <= y0:
        return None
    crop = arr[y0:y1, x0:x1]
    nonwhite = crop.min(axis=2) < 242
    if not nonwhite.any():
        return None
    rows = np.where(nonwhite.any(axis=1))[0]
    cols = np.where(nonwhite.any(axis=0))[0]
    return ((x0 + cols[0]) / scale, (y0 + rows[0]) / scale,
            (x0 + cols[-1] + 1) / scale, (y0 + rows[-1] + 1) / scale)


# ------------------------------------------------------------- pixel audit
def bleed_audit(pdf_path, trim_w_in=8.5, trim_h_in=11.0, dpi=150):
    """Pixel-level bleed audit of a BLEED interior PDF.

    Returns a list of (page_no, issue) — empty means every page passed.
    Rule: where colour touches a trim edge it must continue into the
    bleed zone with the same colour. (There is no bleed zone on the
    gutter side, so nothing is audited there; the gutter margin is
    covered by the margin check. An earlier version claimed a
    "gutter strip" audit over a zero-width strip that never fired —
    removed in v1.8.3 so the report only claims what it checked.)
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
        # Guard: a trim-sized page has no bleed area to audit. Say so
        # plainly instead of indexing outside the render.
        exp_w = (trim_w_in + rules.BLEED_IN) * 72
        exp_h = (trim_h_in + 2 * rules.BLEED_IN) * 72
        if abs(page.rect.width - exp_w) > 2 or abs(page.rect.height - exp_h) > 2:
            issues.append((pno, "page is not bleed-sized "
                                f"({page.rect.width:.0f}x{page.rect.height:.0f} pt, "
                                f"expected {exp_w:.0f}x{exp_h:.0f} pt) — "
                                "no bleed area to audit; this file has "
                                "no bleed"))
            continue
        pix = page.get_pixmap(dpi=dpi)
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
    # Page-count limits depend on trim + ink + paper (v1.8.3): an
    # 8.5x11 black-ink book stops at 590 pages, standard colour
    # starts at 72 — "24-828" alone lets both through to a late
    # Amazon rejection.
    problem = rules.page_count_problem(n, trim_w, trim_h, ink, paper)
    if problem:
        res.append(_result("FAIL", problem))
    else:
        lo, hi = rules.page_limits(trim_w, trim_h, ink, paper)
        res.append(_result("PASS", f"page count {n} is inside KDP's "
                                   f"{lo}-{hi} range for this trim/ink/paper"))
    exp_w, exp_h = ((trim_w + rules.BLEED_IN) * 72, (trim_h + 2 * rules.BLEED_IN) * 72) \
        if bleed else (trim_w * 72, trim_h * 72)
    bad_size = [i + 1 for i, p in enumerate(doc)
                if abs(p.rect.width - exp_w) > 0.1
                or abs(p.rect.height - exp_h) > 0.1]
    if bad_size:
        p0 = doc[bad_size[0] - 1]
        res.append(_result("FAIL", f"wrong page size on pages {bad_size[:8]}: "
                                   f"measured {p0.rect.width:.1f}x"
                                   f"{p0.rect.height:.1f} pt, expected "
                                   f"{exp_w:.1f}x{exp_h:.1f} pt"))
    else:
        res.append(_result("PASS", f"all pages {exp_w:.0f}x{exp_h:.0f} pt"))
    gutter, outside = rules.gutter_for(n, bleed)
    min_font, min_dpi, unembedded = 99.0, 9999.0, set()
    margin_fail, margin_warn = [], []
    for i, page in enumerate(doc):
        pno = i + 1
        emb, unemb = _fonts_embedded(page)
        unembedded.update(unemb)
        for d in _image_dpis(page):
            min_dpi = min(min_dpi, d)
        odd = (pno % 2 == 1)
        render_cache = {}
        # inside (gutter) edge is left on odd pages, right on even pages
        for bbox, fsize, _txt in _content_boxes(page):
            x0, y0, x1, y1 = bbox
            # Bleed art (fixed 27 Nov 2026): in a bleed book, an image that
            # touches a page edge is *meant* to bleed past the trim line —
            # it is not a margin violation. The pixel audit below checks
            # the bleed instead. Text is always margin-checked. Without
            # this skip, every image-only bleed interior failed the
            # margin check on all pages.
            if bleed and fsize is None:
                if (x0 <= 1 or y0 <= 1 or x1 >= page.rect.width - 1
                        or y1 >= page.rect.height - 1):
                    continue
            if fsize is None:
                # Measure the ink, not the image rectangle (v1.8.3):
                # white background inside the image box is not
                # content. An all-white image has no ink to check.
                ink_box = _ink_box(page, bbox, render_cache)
                if ink_box is None:
                    continue
                x0, y0, x1, y1 = ink_box
            if fsize:
                min_font = min(min_font, fsize)
            inside_gap = (x0 / 72.0) if odd else ((page.rect.width - x1) / 72.0)
            outside_gap = ((page.rect.width - x1) / 72.0) if odd else (x0 / 72.0)
            top_gap, bot_gap = y0 / 72.0, (page.rect.height - y1) / 72.0
            worst = min(inside_gap, outside_gap, top_gap, bot_gap)
            if inside_gap < gutter or min(outside_gap, top_gap, bot_gap) < outside:
                margin_fail.append(pno)
            elif worst < 0.40:
                margin_warn.append(pno)
    # Small fonts / low DPI are WARN, not FAIL (v1.8.3): KDP
    # recommends 7 pt / 300 DPI but does not reject on them alone.
    if min_font < rules.MIN_FONT_PT:
        res.append(_result("WARN", f"smallest font is {min_font:.1f} pt — "
                                   f"KDP recommends at least "
                                   f"{rules.MIN_FONT_PT} pt; smaller text "
                                   "may print poorly"))
    else:
        res.append(_result("PASS", f"smallest font {min_font:.1f} pt"))
    if min_dpi < rules.MIN_DPI:
        res.append(_result("WARN", f"lowest effective image DPI is "
                                   f"{min_dpi:.0f} — KDP recommends "
                                   f"{rules.MIN_DPI} DPI; lower may "
                                   "print blurry"))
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
            res.append(_result("FAIL", f"bleed pixel audit: "
                                       f"{len(audit)} issues on pages "
                                       f"{pages_hit[:10]}"))
            for pno, msg in audit[:6]:
                res.append(_result("FAIL", f"  p{pno}: {msg}"))
        else:
            res.append(_result("PASS", "bleed pixel audit: "
                                       "0 issues on all pages"))
    return res


# --------------------------------------------------------------- cover check
def check_cover(pdf_path, trim_w=8.5, trim_h=11.0, pages=None,
                ink="black", paper="white", spine_text=None):
    """Full cover review. Returns a list of result dicts.

    pages=None means "not told": 110 is assumed for the size math and
    the assumption is announced as a WARN, never silent. Spine text
    is DETECTED from the file's text layer (v1.8.3) instead of being
    assumed from the spine_text flag, which is kept only for
    backward compatibility and no longer decides anything.
    """
    if fitz is None:
        raise RuntimeError("PyMuPDF is required (pip install pymupdf)")
    res = []
    assumed = pages is None
    if assumed:
        pages = 110
        res.append(_result("WARN", "page count not given — assuming "
                                   "110 pages for the spine math; enter "
                                   "the real page count for an exact "
                                   "check"))
    problem = rules.page_count_problem(pages, trim_w, trim_h, ink, paper)
    if problem:
        res.append(_result("FAIL", problem))
    try:
        exp_w, exp_h, spine_pt = rules.cover_dimensions_pt(
            trim_w, trim_h, pages, ink, paper)
    except ValueError as e:
        res.append(_result("FAIL", str(e)))
        return res
    doc = fitz.open(pdf_path)
    if len(doc) != 1:
        res.append(_result("FAIL", f"cover PDF has {len(doc)} pages, "
                                   "must be exactly 1"))
        return res
    page = doc[0]
    if abs(page.rect.width - exp_w) > 0.1 or abs(page.rect.height - exp_h) > 0.1:
        res.append(_result("FAIL", f"cover size measured "
                                   f"{page.rect.width:.1f}x"
                                   f"{page.rect.height:.1f} pt, expected "
                                   f"{exp_w:.1f}x{exp_h:.1f} pt "
                                   f"(spine {spine_pt/72:.4f}\")"))
    else:
        res.append(_result("PASS", f"cover size {exp_w:.1f}x{exp_h:.1f} pt, "
                                   f"spine {spine_pt/72:.4f}\""))
    # spine fold lines (points from the left edge of the cover)
    b = rules.BLEED_IN * 72
    fold_left = b + trim_w * 72
    fold_right = fold_left + spine_pt
    clear = rules.SPINE_TEXT_CLEARANCE_IN * 72
    text_boxes = _text_boxes(page)
    # Spine text = text whose centre sits inside the spine band.
    spine_texts = [txt for (x0, _y0, x1, _y1), _fs, txt in text_boxes
                   if fold_left <= (x0 + x1) / 2 <= fold_right
                   and txt.strip()]
    if spine_texts and pages < rules.SPINE_TEXT_MIN_PAGES:
        res.append(_result("FAIL", f"spine text detected on a "
                                   f"{pages}-page book — KDP allows "
                                   "spine text only above "
                                   f"{rules.SPINE_TEXT_MIN_PAGES - 1} "
                                   f"pages: {spine_texts[:2]}"))
    elif spine_texts:
        res.append(_result("PASS", "spine text detected and allowed "
                                   f"({pages} pages)"))
    else:
        res.append(_result("PASS", "no spine text detected in the file"))
    crossing = []
    for bbox, _fs, txt in text_boxes:
        x0, _y0, x1, _y1 = bbox
        if x0 < fold_right + clear and x1 > fold_left - clear:
            if not (fold_left + clear <= x0 and x1 <= fold_right - clear):
                # text inside the spine band but too close to a fold
                # line, or text crossing a fold line. Raster art is
                # excluded: a full-bleed background image crossing
                # the fold is normal cover design, not text.
                crossing.append(txt)
    if crossing:
        res.append(_result("FAIL", "text too close to / crossing a spine "
                                   f"fold line: {crossing[:3]}"))
    else:
        res.append(_result("PASS", "spine text clearances OK"))
    # Barcode area: lower-right of the back cover, 2x1.2". KDP
    # prints the barcode over any background — the area only has to
    # be free of TEXT; a coloured/tinted background is fine (v1.8.3;
    # before, a non-white background failed wrongly).
    bw, bh = rules.BARCODE_W_IN * 72, rules.BARCODE_H_IN * 72
    bx0 = b + trim_w * 72 - 0.25 * 72 - bw
    by0 = page.rect.height - b - 0.25 * 72 - bh
    barcode_rect = fitz.Rect(bx0, by0, bx0 + bw, by0 + bh)
    text_in_box = [t for bb, _fs, t in text_boxes
                   if fitz.Rect(bb).intersects(barcode_rect) and t.strip()]
    if text_in_box:
        res.append(_result("FAIL", "text inside the 2x1.2\" barcode "
                                   f"area: {text_in_box[:3]} — KDP "
                                   "prints the barcode there"))
    else:
        res.append(_result("PASS", "barcode area 2x1.2\" free of text "
                                   "(background tint is allowed)"))
    # safe zone: no text within 0.25" of any outer edge
    edge_text = [t for bb, _fs, t in text_boxes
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
    lines = [f"== {title} ==", f"FAIL: {fails}   WARN: {warns}",
             f"Verdict: {'NOT READY' if fails else 'READY (pending Amazon review)'}", ""]
    for r in results:
        lines.append(f"[{r['level']}] {r['message']}")
    lines.append("")
    lines.append("Note: a PASS here means the file matches KDP's written "
                 "rules. Amazon's own review is the final word.")
    return "\n".join(lines)

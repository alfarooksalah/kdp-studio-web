"""KDP Studio — cover calculator + basic cover builder.

Dimensions come from rules.cover_dimensions_pt(). The builder draws a
clean, print-ready cover skeleton (front / spine / back with safe zones
and the barcode box) that a designer then fills with art. Never guess
cover dimensions — always compute them from trim + pages + paper + ink.
"""
from reportlab.lib.pagesizes import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfbase.pdfmetrics import stringWidth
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


def build_book_cover(out_pdf, trim_w=8.5, trim_h=11.0, pages=110,
                     ink="black", paper="white", title="",
                     subtitle="", author="", back_text="",
                     front_bg="#122A6E", spine_bg="#122A6E",
                     back_bg="#F5F1E8", accent="#E8A33D"):
    """Draw a REAL designed book cover (v1.2), not just a skeleton.

    Front: navy with a faint puzzle-grid motif, gold rule, title /
    subtitle / author centred, PLAYFULINK brand at the foot.
    Spine: navy, author + title rotated — only when pages >= 80 AND
    the text fits inside the spine clearances (0.0625" each side).
    Back: cream with the back-cover text and the clear white barcode
    box (2 x 1.2"). All text stays inside the 0.25" safe zone.

    Returns (out_pdf, spine_text_drawn).
    """
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper)
    c = rl_canvas.Canvas(out_pdf, pagesize=(w, h))
    b = rules.BLEED_IN * 72
    back_w = trim_w * 72
    safe = 0.25 * 72  # 18 pt safe zone
    fx = b + back_w + spine_pt  # front panel left edge
    # back cover
    c.setFillColor(HexColor(back_bg))
    c.rect(0, 0, b + back_w, h, stroke=0, fill=1)
    # spine
    c.setFillColor(HexColor(spine_bg))
    c.rect(b + back_w, 0, spine_pt, h, stroke=0, fill=1)
    # front cover
    c.setFillColor(HexColor(front_bg))
    c.rect(fx, 0, back_w + b, h, stroke=0, fill=1)
    # barcode box (back, lower right): 2 x 1.2", clear white
    bw, bh = rules.BARCODE_W_IN * 72, rules.BARCODE_H_IN * 72
    bx = b + back_w - safe - bw
    by = b + safe
    c.setFillColor(white)
    c.rect(bx, by, bw, bh, stroke=0, fill=1)
    # ---- back-cover text ----
    if back_text:
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(b + 36, h - b - 70, "About this book")
        c.setFont("Helvetica", 11)
        y = h - b - 100
        for line in _wrap_text(back_text, "Helvetica", 11,
                               back_w - 72)[:14]:
            c.drawString(b + 36, y, line)
            y -= 16
        c.setFont("Helvetica-Bold", 11)
        c.drawString(b + 36, by + bh + 24, "PLAYFULINK")
        c.setFont("Helvetica", 10)
        c.drawString(b + 36, by + bh + 8,
                     "Puzzles  •  Answers included")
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
    # faint 9x9 puzzle-grid motif, upper third
    motif = 180.0
    mx0 = fx + (back_w - motif) / 2
    my_top = h - b - 64
    c.setStrokeColor(HexColor("#1E3A8A"))
    c.setLineWidth(0.75)
    for i in range(10):
        x = mx0 + i * motif / 9.0
        c.line(x, my_top - motif, x, my_top)
        y = my_top - i * motif / 9.0
        c.line(mx0, y, mx0 + motif, y)
    # title block
    cx = fx + back_w / 2
    title_y = my_top - motif - 64
    title_size = _fit_size(title[:60], "Helvetica-Bold", 44,
                           back_w - 72, minimum=20)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", title_size)
    c.drawCentredString(cx, title_y, title[:60])
    # gold rule under the title
    c.setStrokeColor(HexColor(accent))
    c.setLineWidth(2.5)
    c.line(cx - 60, title_y - 20, cx + 60, title_y - 20)
    if subtitle:
        sub_size = _fit_size(subtitle[:80], "Helvetica", 16,
                             back_w - 72, minimum=11)
        c.setFillColor(white)
        c.setFont("Helvetica", sub_size)
        c.drawCentredString(cx, title_y - 52, subtitle[:80])
    c.setFillColor(white)
    if author.strip().upper() != "PLAYFULINK":
        c.setFont("Helvetica", 14)
        c.drawCentredString(cx, b + 96, author[:60])
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(cx, b + 58, "P L A Y F U L I N K")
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

    Safe zone (0.25\") and the barcode box are drawn as guides only on
    the back cover; the spine band is marked. Fill with real art after.
    """
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper)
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
    # spine text (only when allowed)
    if pages >= rules.SPINE_TEXT_MIN_PAGES and title:
        c.saveState()
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 11)
        cx = b + back_w + spine_pt / 2
        cy = h / 2
        c.translate(cx, cy)
        c.rotate(90)
        c.drawCentredString(0, -4, f"{author}  •  {title}"[:60])
        c.restoreState()
    # front title block
    fx = b + back_w + spine_pt
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 44)
    c.drawCentredString(fx + back_w / 2, h - b - 120, title[:40])
    c.setFont("Helvetica", 16)
    c.drawCentredString(fx + back_w / 2, h - b - 160, subtitle[:70])
    c.setFont("Helvetica", 14)
    c.drawCentredString(fx + back_w / 2, b + 40, author)
    # back text
    if back_text:
        c.setFillColor(black)
        c.setFont("Helvetica", 11)
        tx = c.beginText(b + 36, h - b - 60)
        for line in back_text.split("\n")[:12]:
            tx.textLine(line[:80])
        c.drawText(tx)
    c.showPage()
    c.save()
    return out_pdf

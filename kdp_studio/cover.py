"""KDP Studio — cover calculator + basic cover builder.

Dimensions come from rules.cover_dimensions_pt(). The builder draws a
clean, print-ready cover skeleton (front / spine / back with safe zones
and the barcode box) that a designer then fills with art. Never guess
cover dimensions — always compute them from trim + pages + paper + ink.
"""
from reportlab.lib.pagesizes import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas as rl_canvas

from . import rules


def dimensions(trim_w=8.5, trim_h=11.0, pages=110, ink="black", paper="white",
               color_mode="standard"):
    """(width_pt, height_pt, spine_pt, spine_in) for the full cover PDF."""
    w, h, s = rules.cover_dimensions_pt(trim_w, trim_h, pages, ink, paper,
                                        color_mode=color_mode)
    return w, h, s, s / 72.0


def build_cover_skeleton(out_pdf, trim_w=8.5, trim_h=11.0, pages=110,
                         ink="black", paper="white", title="",
                         subtitle="", author="", back_text="",
                         front_bg="#122A6E", spine_bg="#122A6E",
                         back_bg="#F5F1E8", color_mode="standard"):
    """Draw a print-ready cover skeleton PDF (1 page).

    Safe zone (0.25\") and the barcode box are drawn as guides only on
    the back cover; the spine band is marked. Fill with real art after.
    """
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper,
                                     color_mode)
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

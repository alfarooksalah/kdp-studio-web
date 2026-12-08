"""KDP Studio — cover calculator + basic cover builder.

Dimensions come from rules.cover_dimensions_pt(). The builder draws a
clean, print-ready cover skeleton (front / spine / back with safe zones
and the barcode box) that a designer then fills with art. Never guess
cover dimensions — always compute them from trim + pages + paper + ink.
"""
import os

from reportlab.lib.pagesizes import inch
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas

from . import rules

# KDP wants every font embedded, and reportlab's built-in faces are standard
# 14: it can reference them but never embed them. So the template brings its
# own: DejaVu Sans, whose Bitstream Vera licence allows shipping it (see
# fonts/LICENSE-DejaVu.txt).
_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
FONT_BODY = "KDP-Sans"
FONT_BOLD = "KDP-Sans-Bold"


def _register_fonts():
    """Register the bundled faces once, ignoring repeat registration."""
    have = set(pdfmetrics.getRegisteredFontNames())
    for name, filename in ((FONT_BODY, "DejaVuSans.ttf"),
                           (FONT_BOLD, "DejaVuSans-Bold.ttf")):
        if name not in have:
            pdfmetrics.registerFont(TTFont(name, os.path.join(_FONT_DIR, filename)))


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
    _register_fonts()
    w, h, spine_pt, _sp = dimensions(trim_w, trim_h, pages, ink, paper,
                                     color_mode)
    c = rl_canvas.Canvas(out_pdf, pagesize=(w, h),
                        initialFontName=FONT_BODY, initialFontSize=11)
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
    # Spine text: only when KDP allows it, and only at a size that keeps the
    # 0.0625" clearance inside each fold. A spine is narrow, so the size comes
    # from the spine width rather than a guess: 11 pt on a 110-page spine is
    # wider than the spine and crosses both folds, which KDP rejects.
    if pages >= rules.SPINE_TEXT_MIN_PAGES and title:
        clear = rules.SPINE_TEXT_CLEARANCE_IN * 72
        size = min(9.0, (spine_pt - 2 * clear) / 1.25)
        label = f"{author}  •  {title}" if author else title
        while label and pdfmetrics.stringWidth(label, FONT_BOLD, size) > h - 2 * b - 36:
            label = label[:-2]
        if size >= 5.0:
            c.saveState()
            c.setFillColor(white)
            c.setFont(FONT_BOLD, size)
            cx = b + back_w + spine_pt / 2
            c.translate(cx, h / 2)
            c.rotate(90)
            c.drawCentredString(0, -size * 0.26, label)
            c.restoreState()
    # front title block
    fx = b + back_w + spine_pt
    c.setFillColor(white)
    c.setFont(FONT_BOLD, 44)
    c.drawCentredString(fx + back_w / 2, h - b - 120, title[:40])
    c.setFont(FONT_BODY, 16)
    c.drawCentredString(fx + back_w / 2, h - b - 160, subtitle[:70])
    c.setFont(FONT_BODY, 14)
    c.drawCentredString(fx + back_w / 2, b + 40, author)
    # back text
    if back_text:
        c.setFillColor(black)
        c.setFont(FONT_BODY, 11)
        tx = c.beginText(b + 36, h - b - 60)
        for line in back_text.split("\n")[:12]:
            tx.textLine(line[:80])
        c.drawText(tx)
    c.showPage()
    c.save()
    return out_pdf

"""KDP Studio — bleed + margin fixer (v5 method).

Generalised from ~/workspace/kdp_fix_book_v5.py, which fixed the 2027
Brain Games Activity Book after its second KDP bleed rejection (25 Nov
2026). The v5 rules, enforced by construction:

- Top/bottom edge-colour rings are CLIPPED to the foreground's x-range,
  so they never reach a side trim edge.
- The OUTSIDE side ring is kept (it matches the bleed zone exactly).
- The GUTTER side gets NO ring and is painted WHITE from the page edge
  to the foreground, full height, after the foreground paste.
- Bleed-zone strips above/below the trim over the corner squares are
  painted white, so bleed zone and trim area agree everywhere.
- Foreground is shrunk into a 0.40" safe area and pasted with a
  feathered edge.

Run verify.bleed_audit() on the output before uploading. Amazon's own
review is the final word.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import rules


def _build_page(trim, page_no, trim_w_px, trim_h_px, bleed_px, bleed_bot_px,
                safe_inset_px, dpi):
    canvas_w = trim_w_px + bleed_px
    canvas_h = trim_h_px + bleed_px + bleed_bot_px
    odd = (page_no % 2 == 1)
    arr = np.array(trim)
    pad_left = 0 if odd else bleed_px
    pad_right = bleed_px if odd else 0
    canvas_arr = np.pad(arr, ((bleed_px, bleed_bot_px),
                              (pad_left, pad_right), (0, 0)), mode="edge")
    trim_x0, trim_y0 = pad_left, bleed_px
    trim_x1, trim_y1 = trim_x0 + trim_w_px, trim_y0 + trim_h_px
    canvas_arr[trim_y0:trim_y1, trim_x0:trim_x1] = 255
    safe_x0 = trim_x0 + safe_inset_px
    safe_y0 = trim_y0 + safe_inset_px
    safe_x1 = trim_x0 + trim_w_px - safe_inset_px
    safe_y1 = trim_y0 + trim_h_px - safe_inset_px
    safe_w, safe_h = safe_x1 - safe_x0, safe_y1 - safe_y0
    scale = min(safe_w / trim_w_px, safe_h / trim_h_px)
    fg_w, fg_h = int(trim_w_px * scale), int(trim_h_px * scale)
    fx = safe_x0 + (safe_w - fg_w) // 2
    fy = safe_y0 + (safe_h - fg_h) // 2
    fg_x1, fg_y1 = fx + fg_w, fy + fg_h
    # v5 rings (clipped)
    canvas_arr[trim_y0:fy, fx:fg_x1] = arr[0:1, (fx - trim_x0):(fg_x1 - trim_x0)]
    canvas_arr[fg_y1:trim_y1, fx:fg_x1] = arr[-1:, (fx - trim_x0):(fg_x1 - trim_x0)]
    _y0, _y1 = fy - trim_y0, fg_y1 - trim_y0
    if odd:  # outside = right
        canvas_arr[fy:fg_y1, fg_x1:trim_x1] = arr[_y0:_y1, -1:]
    else:    # outside = left
        canvas_arr[fy:fg_y1, trim_x0:fx] = arr[_y0:_y1, 0:1]
    canvas = Image.fromarray(canvas_arr)
    fg = trim.resize((fg_w, fg_h), Image.LANCZOS)
    mask = Image.new("L", (fg_w, fg_h), 0)
    ImageDraw.Draw(mask).rectangle([24, 24, fg_w - 24, fg_h - 24], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(18))
    canvas.paste(fg, (fx, fy), mask)
    # v5 white-outs (after paste)
    ca = np.array(canvas)
    if odd:
        ca[:, 0:fx] = 255
    else:
        ca[:, fg_x1:] = 255
    ca[0:bleed_px, trim_x0:fx] = 255
    ca[0:bleed_px, fg_x1:trim_x1] = 255
    ca[canvas_h - bleed_bot_px:canvas_h, trim_x0:fx] = 255
    ca[canvas_h - bleed_bot_px:canvas_h, fg_x1:trim_x1] = 255
    return Image.fromarray(ca)


def fix_bleed(src_pdf, out_pdf, trim_w=8.5, trim_h=11.0, dpi=300,
              safe_inset_in=0.40, quality=92, workdir=None):
    """Rebuild an image-only trim-sized PDF as a bleed PDF (v5 method).

    Returns the output path. The output page size is
    (trim+0.125) x (trim+0.25) inches. Always run verify.bleed_audit()
    on the result before uploading.

    Refuses (ValueError) a book with a real text layer (v1.8.3):
    this fix rebuilds every page as a picture, so real text would
    come out blurrier and stop being text. Such a book should be
    re-exported with bleed from its source program instead.
    """
    import fitz
    with fitz.open(src_pdf) as _doc:
        for i, _page in enumerate(_doc):
            if _page.get_text().strip():
                raise ValueError(
                    f"Page {i + 1} contains real text. This bleed fix "
                    "rebuilds every page as a picture, which would "
                    "make that text blurry and stop it being text, "
                    "so it refuses to run. Re-export the book with "
                    "0.125\" bleed from the program you made it in "
                    "instead. (Image-only books — colouring/activity "
                    "pages — are what this fix is for.)")
    trim_w_px, trim_h_px = int(trim_w * dpi), int(trim_h * dpi)
    bleed_px = int(round(rules.BLEED_IN * dpi))
    total_h_px = int(round((trim_h + 2 * rules.BLEED_IN) * dpi))
    bleed_bot_px = total_h_px - trim_h_px - bleed_px
    safe_inset_px = int(round(safe_inset_in * dpi))
    out_w_pt, out_h_pt = rules.bleed_page_size_pt(trim_w, trim_h)
    workdir = workdir or "/tmp/kdp_studio_fix"
    os.makedirs(workdir, exist_ok=True)
    doc = fitz.open(src_pdf)
    new = fitz.open()
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=dpi)
        trim = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        canvas = _build_page(trim, i + 1, trim_w_px, trim_h_px,
                             bleed_px, bleed_bot_px, safe_inset_px, dpi)
        jpg = os.path.join(workdir, f"fixed-{i+1:02d}.jpg")
        canvas.save(jpg, "JPEG", quality=quality, dpi=(dpi, dpi))
        npage = new.new_page(width=out_w_pt, height=out_h_pt)
        npage.insert_image(fitz.Rect(0, 0, out_w_pt, out_h_pt), filename=jpg)
    new.save(out_pdf, deflate=True)
    return out_pdf

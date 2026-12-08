"""Build the PDFs the tests need, so no binary fixtures live in the repo."""
import pymupdf


def blank(path, pages=24, width=612, height=792):
    doc = pymupdf.open()
    for _ in range(pages):
        doc.new_page(width=width, height=height)
    doc.save(path)
    doc.close()
    return path


def with_text(path, pages=24, width=612, height=792, size=12, text="text"):
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page(width=width, height=height)
        page.insert_text((40, 80), text, fontsize=size)
    doc.save(path)
    doc.close()
    return path


def solid(path, pages=24, width=621, height=810, rect=None):
    """Every page filled edge to edge with black."""
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page(width=width, height=height)
        page.draw_rect(rect or pymupdf.Rect(0, 0, width, height),
                       color=None, fill=(0, 0, 0))
    doc.save(path)
    doc.close()
    return path


def image_page(path, pages=1, width=612, height=792, dpi=300,
               white_border_in=0.0, image_pages=1):
    """One image per page. A white border is baked into the pixels, so the
    ink sits inside the margin even when the image box covers the page."""
    import numpy as np

    doc = pymupdf.open()
    px_w, px_h = int(width / 72 * dpi), int(height / 72 * dpi)
    pixels = np.full((px_h, px_w, 3), 255, dtype=np.uint8)
    border = int(white_border_in * dpi)
    pixels[border:px_h - border, border:px_w - border] = 120
    pix = pymupdf.Pixmap(pymupdf.csRGB, px_w, px_h, pixels.tobytes(), False)
    for i in range(pages):
        page = doc.new_page(width=width, height=height)
        if i < image_pages:
            page.insert_image(pymupdf.Rect(0, 0, width, height), pixmap=pix)
    doc.save(path)
    doc.close()
    return path

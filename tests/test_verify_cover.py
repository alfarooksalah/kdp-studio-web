"""What the cover review says about a wrap."""
import pymupdf
import pytest

from kdp_studio import rules, verify
import pdfhelpers


WIDTH, HEIGHT, _SPINE = rules.cover_dimensions_pt(8.5, 11, 110, "black", "white")


def fails(results):
    return [r["message"] for r in results if r["level"] == "FAIL"]


def test_exact_cover_size_passes(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "exact.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=110)) == []


def test_cover_slightly_too_wide_fails(tmp_path):
    """0.75 pt too wide is a real error, not rounding, and must not pass."""
    pdf = pdfhelpers.blank(str(tmp_path / "wide.pdf"), pages=1, width=1260.59, height=HEIGHT)
    assert any("cover size" in m for m in fails(verify.check_cover(pdf, 8.5, 11, pages=110)))


def test_cover_message_reports_the_measured_width(tmp_path):
    """A cover inside tolerance still reports what the file measures, not
    what it is supposed to measure."""
    pdf = pdfhelpers.blank(str(tmp_path / "near.pdf"), pages=1, width=1259.89, height=HEIGHT)
    results = verify.check_cover(pdf, 8.5, 11, pages=110)
    assert any("1259.89" in r["message"] for r in results), [r["message"] for r in results]


def test_cover_a_fraction_of_a_point_out_is_rounding_not_an_error(tmp_path):
    """A correctly built wrap lands within a few hundredths of a point, so
    rounding must still pass."""
    pdf = pdfhelpers.blank(str(tmp_path / "rounding.pdf"), pages=1,
                           width=round(WIDTH, 2), height=round(HEIGHT, 2))
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=110)) == []


def test_text_in_the_barcode_area_fails(tmp_path):
    """The one thing that does matter there: words printed where the barcode
    goes."""
    pdf = pdfhelpers.blank(str(tmp_path / "barcode-text.pdf"), pages=1,
                           width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].insert_text((470, 740), "ISBN", fontsize=12)
    doc.saveIncr()
    doc.close()
    assert any("barcode" in m for m in fails(verify.check_cover(pdf, 8.5, 11, pages=110)))


def test_text_across_the_spine_fold_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "fold.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].insert_text((622, 400), "TITLE", fontsize=12)
    doc.saveIncr()
    doc.close()
    assert any("spine" in m for m in fails(verify.check_cover(pdf, 8.5, 11, pages=110)))


def test_cover_with_no_text_layer_is_not_judged_as_text(tmp_path):
    """A raster cover has no text layer, so the spine and safe-zone checks
    have nothing to say about it. Its images are not text."""
    pdf = pdfhelpers.image_page(str(tmp_path / "raster.pdf"), pages=1,
                                width=WIDTH, height=HEIGHT, dpi=100)
    messages = [r["message"] for r in verify.check_cover(pdf, 8.5, 11, pages=110)
                if r["level"] in ("FAIL", "WARN")]
    assert not any("spine" in m or "safe zone" in m for m in messages), messages


def test_cover_text_in_the_safe_zone_still_warns(tmp_path):
    """The guard on the other side: real text near an edge must still be
    reported."""
    pdf = pdfhelpers.blank(str(tmp_path / "edge.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].insert_text((10, 400), "EDGE", fontsize=12)
    doc.saveIncr()
    doc.close()
    warns = [r["message"] for r in verify.check_cover(pdf, 8.5, 11, pages=110)
             if r["level"] == "WARN"]
    assert any("safe zone" in m for m in warns), warns


def test_barcode_area_may_be_tinted(tmp_path):
    """KDP prints its own barcode over that area and asks only that it be
    clear of text and art, not that it be white."""
    pdf = pdfhelpers.blank(str(tmp_path / "cream.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].draw_rect(pymupdf.Rect(0, 0, WIDTH, HEIGHT), color=None, fill=(0.96, 0.95, 0.91))
    doc.saveIncr()
    doc.close()
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=110)) == []


def test_clean_cover_for_a_short_book_passes(tmp_path):
    """A 60-page book has a thin spine and no words on it. Nothing about that
    cover is wrong, so nothing may FAIL."""
    width, height, _spine = rules.cover_dimensions_pt(8.5, 11, 60, "black", "white")
    pdf = pdfhelpers.blank(str(tmp_path / "short.pdf"), pages=1,
                           width=width, height=height)
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=60)) == []


def test_spine_text_on_a_short_book_is_reported(tmp_path):
    """Spine text is detected, not assumed: when it is really there on a
    60-page book, KDP rejects it and so do we."""
    width, height, spine = rules.cover_dimensions_pt(8.5, 11, 60, "black", "white")
    pdf = pdfhelpers.blank(str(tmp_path / "short-spine-text.pdf"), pages=1,
                           width=width, height=height)
    fold_left = rules.BLEED_IN * 72 + 8.5 * 72
    doc = pymupdf.open(pdf)
    doc[0].insert_text((fold_left + 1, 400), "A", fontsize=6)
    doc.saveIncr()
    doc.close()
    assert any("spine text" in m
               for m in fails(verify.check_cover(pdf, 8.5, 11, pages=60)))


def test_spine_text_that_fits_the_spine_passes(tmp_path):
    """The other direction: above 79 pages spine text is allowed, so a cover
    carrying it must not be failed for it."""
    width, height, spine = rules.cover_dimensions_pt(8.5, 11, 110, "black", "white")
    pdf = pdfhelpers.blank(str(tmp_path / "long-spine-text.pdf"), pages=1,
                           width=width, height=height)
    fold_left = rules.BLEED_IN * 72 + 8.5 * 72
    doc = pymupdf.open(pdf)
    doc[0].insert_text((fold_left + 5, 400), "A", fontsize=7)
    doc.saveIncr()
    doc.close()
    results = verify.check_cover(pdf, 8.5, 11, pages=110)
    assert fails(results) == [], fails(results)
    assert any("spine text" in r["message"] for r in results),         [r["message"] for r in results]

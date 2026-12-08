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


def test_text_across_the_spine_fold_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "fold.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].insert_text((622, 400), "TITLE", fontsize=12)
    doc.saveIncr()
    doc.close()
    assert any("spine" in m for m in fails(verify.check_cover(pdf, 8.5, 11, pages=110)))


@pytest.mark.xfail(strict=True, reason="images are fed into the text checks")
def test_cover_with_no_text_layer_is_not_judged_as_text(tmp_path):
    pdf = pdfhelpers.image_page(str(tmp_path / "raster.pdf"), pages=1,
                                width=WIDTH, height=HEIGHT, dpi=100)
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=110)) == []


@pytest.mark.xfail(strict=True, reason="barcode box must be near-white, which KDP does not require")
def test_barcode_area_may_be_tinted(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "cream.pdf"), pages=1, width=WIDTH, height=HEIGHT)
    doc = pymupdf.open(pdf)
    doc[0].draw_rect(pymupdf.Rect(0, 0, WIDTH, HEIGHT), color=None, fill=(0.96, 0.95, 0.91))
    doc.saveIncr()
    doc.close()
    assert fails(verify.check_cover(pdf, 8.5, 11, pages=110)) == []

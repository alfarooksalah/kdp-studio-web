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


@pytest.mark.xfail(strict=True, reason="1 pt tolerance hides a 0.75 pt spine error")
def test_cover_slightly_too_wide_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "wide.pdf"), pages=1, width=1260.59, height=HEIGHT)
    assert any("cover size" in m for m in fails(verify.check_cover(pdf, 8.5, 11, pages=110)))


@pytest.mark.xfail(strict=True, reason="the PASS line prints the expected size, not the file's")
def test_cover_message_reports_the_measured_width(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "wide2.pdf"), pages=1, width=1260.59, height=HEIGHT)
    results = verify.check_cover(pdf, 8.5, 11, pages=110)
    assert any("1260.6" in r["message"] for r in results)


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

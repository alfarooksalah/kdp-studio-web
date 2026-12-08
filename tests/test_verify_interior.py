"""What the interior review says about a PDF, page by page."""
import pymupdf
import pytest

from kdp_studio import verify
import pdfhelpers


def fails(results):
    return [r["message"] for r in results if r["level"] == "FAIL"]


def test_correct_page_size_passes(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "ok.pdf"), pages=24)
    assert fails(verify.check_interior(pdf, 8.5, 11, pages=24)) == []


def test_wrong_page_size_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "small.pdf"), pages=24, width=600, height=800)
    assert any("wrong page size" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_font_below_seven_points_fails(tmp_path):
    pdf = pdfhelpers.with_text(str(tmp_path / "tiny.pdf"), pages=24, size=5)
    assert any("smallest font" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_low_dpi_image_fails(tmp_path):
    pdf = pdfhelpers.image_page(str(tmp_path / "lowdpi.pdf"), pages=24, dpi=150)
    assert any("DPI" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


@pytest.mark.xfail(strict=True, reason="margin check measures the image box, not the ink")
def test_full_page_image_with_white_margins_passes(tmp_path):
    pdf = pdfhelpers.image_page(str(tmp_path / "border.pdf"), pages=24,
                                dpi=300, white_border_in=0.5)
    assert fails(verify.check_interior(pdf, 8.5, 11, pages=24)) == []


@pytest.mark.xfail(strict=True, reason="page-count limits are never enforced")
def test_page_count_over_the_8_5x11_cap_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "long.pdf"), pages=600)
    assert any("page count" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=600)))


def test_bleed_colour_stopping_at_the_trim_fails(tmp_path):
    pdf = pdfhelpers.solid(str(tmp_path / "stops.pdf"), pages=24, width=621, height=810,
                           rect=pymupdf.Rect(0, 9, 612, 801))
    assert any("bleed" in m for m in fails(
        verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)))


@pytest.mark.xfail(strict=True, reason="the gutter half of the bleed audit never runs")
def test_bleed_colour_running_through_the_gutter_fails(tmp_path):
    pdf = pdfhelpers.solid(str(tmp_path / "gutter.pdf"), pages=24, width=621, height=810)
    assert any("gutter" in m for m in fails(
        verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)))


@pytest.mark.xfail(strict=True, reason="short books raise a traceback instead of a message")
def test_short_book_gives_a_clean_message(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "short.pdf"), pages=20)
    messages = fails(verify.check_interior(pdf, 8.5, 11, pages=20))
    assert any("24" in m for m in messages)

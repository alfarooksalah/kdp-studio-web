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


def test_page_half_a_point_wrong_fails(tmp_path):
    """Half a point is a real error at print, not rounding, and the cover
    check already judges to a tenth of a point."""
    pdf = pdfhelpers.blank(str(tmp_path / "half.pdf"), pages=24, width=612.5, height=792)
    assert any("wrong page size" in m
               for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_page_rounding_passes(tmp_path):
    """A page written as 611.98 is rounding, not an error."""
    pdf = pdfhelpers.blank(str(tmp_path / "round.pdf"), pages=24, width=611.98, height=792)
    assert fails(verify.check_interior(pdf, 8.5, 11, pages=24)) == []


def test_wrong_page_size_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "small.pdf"), pages=24, width=600, height=800)
    assert any("wrong page size" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_font_below_seven_points_warns_not_fails(tmp_path):
    pdf = pdfhelpers.with_text(str(tmp_path / "tiny.pdf"), pages=24, size=5)
    results = verify.check_interior(pdf, 8.5, 11, pages=24)
    assert not any("smallest font" in m for m in fails(results)), fails(results)
    warns = [r["message"] for r in results if r["level"] == "WARN"]
    assert any("smallest font" in m and " pt" in m for m in warns), warns


def test_low_dpi_image_warns_not_fails(tmp_path):
    pdf = pdfhelpers.image_page(str(tmp_path / "lowdpi.pdf"), pages=24, dpi=150)
    results = verify.check_interior(pdf, 8.5, 11, pages=24)
    assert not any("DPI" in m for m in fails(results)), fails(results)
    warns = [r["message"] for r in results if r["level"] == "WARN"]
    assert any("150" in m and "DPI" in m for m in warns), warns


def test_full_page_image_with_white_margins_passes(tmp_path):
    """An image box may cover the page while its ink sits well inside the
    margins. Margins are about ink, so this is a clean book."""
    pdf = pdfhelpers.image_page(str(tmp_path / "border.pdf"), pages=24,
                                dpi=300, white_border_in=0.5)
    assert fails(verify.check_interior(pdf, 8.5, 11, pages=24)) == []


def test_image_ink_running_to_the_edge_fails_the_margin(tmp_path):
    """The other side of the same rule: ink at the page edge in a book with
    no bleed has no margin at all and must still fail."""
    pdf = pdfhelpers.image_page(str(tmp_path / "edge.pdf"), pages=24,
                                dpi=300, white_border_in=0.0)
    assert any("margin" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_text_outside_the_margin_still_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "tight.pdf"), pages=24)
    doc = pymupdf.open(pdf)
    doc[0].insert_text((10, 300), "too close to the edge", fontsize=12)
    doc.saveIncr()
    doc.close()
    assert any("margin" in m for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24)))


def test_page_count_over_the_8_5x11_cap_fails(tmp_path):
    """8.5x11 black ink tops out at 590 pages on KDP, not 828."""
    pdf = pdfhelpers.blank(str(tmp_path / "long.pdf"), pages=600)
    assert any("page count" in m and "590" in m
               for m in fails(verify.check_interior(pdf, 8.5, 11, pages=600)))


def test_page_count_cap_follows_the_trim_size(tmp_path):
    """The same 600 pages are fine at 7x10, which KDP allows up to 828. A
    blanket cap would be a false alarm on a good book."""
    pdf = pdfhelpers.blank(str(tmp_path / "7x10.pdf"), pages=600, width=504, height=720)
    assert not any("page count" in m
                   for m in fails(verify.check_interior(pdf, 7, 10, pages=600)))


def test_standard_colour_below_72_pages_fails(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "colour-short.pdf"), pages=48)
    assert any("72" in m
               for m in fails(verify.check_interior(pdf, 8.5, 11, pages=48, ink="color")))


def test_standard_colour_at_110_pages_passes_the_page_count(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "colour.pdf"), pages=110)
    assert not any("page count" in m
                   for m in fails(verify.check_interior(pdf, 8.5, 11, pages=110, ink="color")))


def test_bleed_colour_stopping_at_the_trim_fails(tmp_path):
    pdf = pdfhelpers.solid(str(tmp_path / "stops.pdf"), pages=24, width=621, height=810,
                           rect=pymupdf.Rect(0, 9, 612, 801))
    assert any("bleed" in m for m in fails(
        verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)))


def test_bleed_audit_names_only_the_edges_it_checks(tmp_path):
    """A bleed page carries no bleed allowance on the inside edge, so the
    audit looks at the three edges that have one. It must say that, instead
    of claiming a gutter check it never runs."""
    pdf = pdfhelpers.solid(str(tmp_path / "fullbleed.pdf"), pages=24, width=621, height=810)
    audit = [r["message"] for r in verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)
             if "audit" in r["message"]]
    assert audit, "the bleed audit must report what it found"
    assert all("gutter" not in m for m in audit), audit
    assert any("outside" in m and "top" in m and "bottom" in m for m in audit), audit


def test_bleed_page_still_checks_text_margins(tmp_path):
    """Art bleeding off the edge is normal on a bleed page, so the art is
    left to the pixel audit. Text is not art: a line jammed into the gutter
    of a full-bleed page is a KDP rejection and must still be caught."""
    pdf = pdfhelpers.solid(str(tmp_path / "bleedtext.pdf"), pages=24, width=621, height=810)
    doc = pymupdf.open(pdf)
    for i in range(24):
        doc[i].insert_text((4, 400), "text 0.05in from the edge", fontsize=12)
    doc.saveIncr()
    doc.close()
    assert any("margin" in m
               for m in fails(verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)))


def test_bleed_art_reaching_the_inside_edge_is_not_a_defect(tmp_path):
    """Full-page colour running to the inside trim edge is normal for a bleed
    book. KDP's margin rules protect text, and the inside edge has no bleed
    zone, so the art stops at the trim line. It is not an error."""
    pdf = pdfhelpers.solid(str(tmp_path / "edge.pdf"), pages=24, width=621, height=810)
    assert fails(verify.check_interior(pdf, 8.5, 11, pages=24, bleed=True)) == []


def test_short_book_gives_a_clean_message(tmp_path):
    pdf = pdfhelpers.blank(str(tmp_path / "short.pdf"), pages=20)
    messages = fails(verify.check_interior(pdf, 8.5, 11, pages=20))
    assert any("24" in m for m in messages)


def test_warnings_leave_the_verdict_ready(tmp_path):
    """Warnings are advice, not a rejection: a file whose only problems are
    warnings must still read READY, and say how many warnings it has."""
    pdf = pdfhelpers.image_page(str(tmp_path / "soft.pdf"), pages=24, dpi=150,
                                white_border_in=0.5)
    results = verify.check_interior(pdf, 8.5, 11, pages=24)
    text = verify.format_report("Interior", results)
    assert "NOT READY" not in text, text
    assert "READY with" in text and "warning" in text, text


def test_bleed_audit_on_a_trim_sized_pdf_says_so_instead_of_crashing(tmp_path):
    """Ticking "bleed interior" on an ordinary trim-sized PDF used to end in
    IndexError: index 1668 is out of bounds for axis 0 with size 1650. A file
    with no bleed zone has to get a sentence, not a traceback."""
    pdf = pdfhelpers.blank(str(tmp_path / "trim-sized.pdf"), pages=24,
                           width=612, height=792)
    issues = verify.bleed_audit(pdf, 8.5, 11)
    assert issues, "a trim-sized PDF has no bleed zone, so the audit must say so"
    assert "bleed" in issues[0][1].lower()

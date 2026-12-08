"""The cover template the app hands out must pass the app's own cover check.

It used to fail on its own output: 11 pt spine text on a 17.8 pt spine
crossed the fold lines, and the font was Helvetica, one of the standard 14
that reportlab can reference but never embed.
"""
import pymupdf

from kdp_studio import cover, verify


def fails(results):
    return [r["message"] for r in results if r["level"] == "FAIL"]


def test_generated_cover_passes_the_cover_check(tmp_path):
    out = str(tmp_path / "cover.pdf")
    cover.build_cover_skeleton(out, 8.5, 11, pages=110, title="The Rahmans",
                               subtitle="A Ramadan Story", author="Salah Elwakil",
                               back_text="A family Ramadan, told for young readers.")
    results = verify.check_cover(out, 8.5, 11, pages=110)
    assert fails(results) == [], fails(results)


def test_generated_cover_embeds_its_font(tmp_path):
    """KDP wants every font embedded, so the template has to bring a real
    TrueType face rather than reference Helvetica. An embedded subset shows
    up in the PDF's font list with a six-letter subset prefix."""
    out = str(tmp_path / "cover.pdf")
    cover.build_cover_skeleton(out, 8.5, 11, pages=110, title="The Rahmans",
                               author="Salah Elwakil")
    doc = pymupdf.open(out)
    names = [f[3] for f in doc[0].get_fonts()]
    assert names, "the cover has no fonts at all"
    assert all("+" in n for n in names), names


def test_generated_cover_for_a_short_book_carries_no_spine_text(tmp_path):
    out = str(tmp_path / "short-cover.pdf")
    cover.build_cover_skeleton(out, 8.5, 11, pages=60, title="The Rahmans",
                               author="Salah Elwakil")
    results = verify.check_cover(out, 8.5, 11, pages=60)
    assert fails(results) == [], fails(results)

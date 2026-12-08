"""The bleed fixer must not quietly destroy a vector book."""
import pymupdf
import pytest

from kdp_studio import fix
import pdfhelpers


@pytest.mark.xfail(strict=True, reason="fix-bleed rasterises vector text with no warning")
def test_vector_text_survives_the_bleed_fix(tmp_path):
    src = pdfhelpers.with_text(str(tmp_path / "vector.pdf"), pages=4,
                               width=432, height=648, text="text that must survive")
    out = str(tmp_path / "fixed.pdf")
    fix.fix_bleed(src, out, 6, 9)
    doc = pymupdf.open(out)
    assert doc[0].get_text().strip() != ""

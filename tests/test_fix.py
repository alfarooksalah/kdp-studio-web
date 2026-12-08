"""The bleed fixer must not quietly destroy a vector book."""
import os

import pymupdf
import pytest

from kdp_studio import fix
import pdfhelpers


def test_fix_bleed_refuses_a_file_with_text(tmp_path):
    """The fixer rebuilds pages as pictures. A book with a text layer would
    come out softer, unsearchable and unselectable, so it refuses and says
    why instead of doing it quietly."""
    src = pdfhelpers.with_text(str(tmp_path / "vector.pdf"), pages=4,
                               width=432, height=648, text="text that must survive")
    out = str(tmp_path / "fixed.pdf")
    with pytest.raises(ValueError) as err:
        fix.fix_bleed(src, out, 6, 9)
    message = str(err.value)
    assert "text" in message and "4" in message
    assert not os.path.exists(out)


def test_fix_bleed_still_converts_an_image_only_interior(tmp_path):
    src = pdfhelpers.image_page(str(tmp_path / "raster.pdf"), pages=2,
                                width=432, height=648, dpi=150)
    out = str(tmp_path / "fixed.pdf")
    fix.fix_bleed(src, out, 6, 9)
    assert os.path.exists(out)
    doc = pymupdf.open(out)
    assert len(doc) == 2
    assert doc[0].rect.width == pytest.approx(6.125 * 72)
    assert doc[0].rect.height == pytest.approx(9.25 * 72)

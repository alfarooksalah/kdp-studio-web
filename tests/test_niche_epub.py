"""Tests for the KDP Studio v1.7 tools: niche-check + EPUB checker.

Run:  python3 tests/test_niche_epub.py
Every check uses real numbers from the built files — no silent
fallback. Amazon's own review is always the final word.
"""
import base64
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kdp_studio import epub as epub_mod
from kdp_studio import niche as niche_mod

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TMP = "/tmp"

_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8"
    "z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


# ---------------------------------------------------------------- niche math
def test_niche_math():
    print("niche math:")
    vals, skipped = niche_mod.parse_numbers("120000, 90k, 150000")
    check("parse_numbers keeps numbers, reports the rest",
          vals == [120000.0, 150000.0] and skipped == ["90k"],
          f"got {vals}, skipped {skipped}")
    strong = niche_mod.analyze_niche([50000, 60000, 70000],
                                     [12.99, 14.99, 9.99])
    check("strong niche: avg BSR + avg price computed",
          abs(strong["avg_bsr"] - 60000) < 1
          and abs(strong["avg_price"] - 12.66) < 0.01,
          f"avg BSR {strong['avg_bsr']}, avg price {strong['avg_price']}")
    check("strong niche verdict",
          strong["verdict"] == "strong", strong["verdict"])
    weak = niche_mod.analyze_niche([600000, 700000], [4.99, 5.99])
    check("weak niche verdict (high BSR, low prices)",
          weak["verdict"] == "weak", weak["verdict"])
    empty = niche_mod.analyze_niche([], [])
    check("no BSRs pasted -> weak with a plain reason",
          empty["verdict"] == "weak"
          and any("No competitor BSRs" in r for r in empty["reasons"]))
    check("break-even ACOS: Detective Academy 23.8%",
          niche_mod.break_even_acos(3.57, 14.99) == 23.8,
          str(niche_mod.break_even_acos(3.57, 14.99)))
    check("break-even ACOS: Word Search 39.7%",
          niche_mod.break_even_acos(5.55, 13.99) == 39.7)
    check("break-even ACOS: Color Quest Collection 34.0%",
          niche_mod.break_even_acos(5.10, 14.99) == 34.0)
    check("break-even ACOS: zero price -> None",
          niche_mod.break_even_acos(3.57, 0) is None)
    check("break-even ACOS: negative royalty -> None",
          niche_mod.break_even_acos(-1, 14.99) is None)
    # The three example books compute to the numbers we quote.
    for book, roy, price in niche_mod.EXAMPLE_ACOS:
        acos = niche_mod.break_even_acos(roy, price)
        check(f"example ACOS {book} computes to {acos}%",
              acos is not None and acos > 0)


def test_keywords():
    print("backend keywords:")
    clean = ["brain games adults", "large print number grids",
             "easy relaxing activity", "gift for seniors",
             "mind training book", "logic challenges daily",
             "puzzle fun travel"]
    res = niche_mod.check_keywords("Sudoku Puzzles", clean)
    check("7 clean keywords pass",
          res["passed"] and not res["issues"], str(res["issues"]))
    bad = ["sudoku book", "sudoku games", "x" * 51,
           "brain games", "brain teasers", "", ""]
    res = niche_mod.check_keywords("My Puzzles", bad)
    msgs = " | ".join(res["issues"])
    check("word repeated across keywords is caught",
          "already in keyword 1" in msgs, msgs)
    check("keyword over 50 characters is caught",
          "50 per keyword" in msgs, msgs)
    check("fewer than 7 keywords is flagged",
          "only 5 keyword(s)" in msgs, msgs)
    check("bad keywords do not pass", not res["passed"])
    res = niche_mod.check_keywords("Sudoku Puzzles", ["sudoku book"]
                                   + [""] * 6)
    check("word already in the title is caught",
          any("already in the title" in m for m in res["issues"]),
          str(res["issues"]))


def test_review_gaps():
    print("competitor review gaps:")
    complaints = [
        "too easy, finished the whole book in one day",
        "there is no answer key anywhere",
        "the print is too small to read",
        "great book, loved it",
        "the cover is ugly",
    ]
    gaps = niche_mod.group_review_gaps(complaints)
    labels = {g["gap"]: g for g in gaps}
    check("too-easy complaint -> difficulty gap",
          "Difficulty too low" in labels)
    check("no-answer-key complaint -> answer-key gap",
          "Missing answer key" in labels)
    check("small-print complaint -> print gap",
          "Print too small" in labels)
    check("cover complaint -> cover gap",
          "Cover complaints" in labels)
    check("unmatched praise -> Other bucket",
          "Other — read it yourself" in labels
          and labels["Other — read it yourself"]["complaints"]
          == ["great book, loved it"])
    check("every gap carries an answer to build",
          all(g["our_answer"] for g in gaps))
    verdict, fixes, _notes = niche_mod.niche_verdict(
        {"verdict": "strong"}, {"passed": True, "fixes": []},
        {"title_readable": True, "colours_stand_out": True,
         "puzzle_visible": True}, cover_tested=True)
    check("strong niche + clean keywords + thumbs ticked -> READY",
          verdict == "READY", verdict)
    verdict, fixes, _notes = niche_mod.niche_verdict(
        {"verdict": "weak"}, {"passed": False, "fixes": ["fix keywords"]},
        {}, cover_tested=False)
    check("weak niche -> NEEDS WORK with fixes",
          verdict == "NEEDS WORK" and len(fixes) >= 2, str(fixes))


# ---------------------------------------------------------------- EPUB
def _make_epub(path, spine=("ch1", "ch2"), toc="ncx", image="img.png"):
    """Build a minimal EPUB. spine: manifest ids in reading order
    (add "nope" for a broken spine). toc: "ncx", "nav" or None.
    image: the img src used in chapter 1 ("gone.png" = missing)."""
    opf_items = [
        ('<item id="ch1" href="ch1.xhtml" media-type="application/xhtml+xml"/>'),
        ('<item id="ch2" href="ch2.xhtml" media-type="application/xhtml+xml"/>'),
    ]
    if toc == "ncx":
        opf_items.append(
            '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>')
    if toc == "nav":
        opf_items.append(
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>')
    opf_items.append(
        '<item id="img" href="img.png" media-type="image/png"/>')
    spine_xml = "".join(f'<itemref idref="{r}"/>' for r in spine)
    opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="book-id" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Test Book</dc:title>
    <dc:creator>PLAYFULINK</dc:creator>
    <dc:language>en</dc:language>
    <dc:identifier id="book-id">urn:test:123</dc:identifier>
  </metadata>
  <manifest>{''.join(opf_items)}</manifest>
  <spine>{spine_xml}</spine>
</package>"""
    xhtml = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{t}</title></head>
<body><h1>{t}</h1><p>Some text here.</p>{img}</body></html>"""
    ch1 = xhtml.format(t="Chapter 1",
                       img=f'<img src="{image}" alt="pic"/>' if image else "")
    ch2 = xhtml.format(t="Chapter 2", img="")
    ncx = """<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head><meta name="dtb:uid" content="urn:test:123"/></head>
  <docTitle><text>Test Book</text></docTitle>
  <navMap><navPoint id="n1" playOrder="1">
    <navLabel><text>Chapter 1</text></navLabel>
    <content src="ch1.xhtml"/>
  </navPoint></navMap>
</ncx>"""
    nav = """<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>Contents</title></head>
<body><nav epub:type="toc"><ol>
<li><a href="ch1.xhtml">Chapter 1</a></li>
<li><a href="ch2.xhtml">Chapter 2</a></li>
</ol></nav></body></html>"""
    container = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(zipfile.ZipInfo("mimetype"),
                    b"application/epub+zip",
                    compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container)
        zf.writestr("OEBPS/content.opf", opf)
        zf.writestr("OEBPS/ch1.xhtml", ch1)
        zf.writestr("OEBPS/ch2.xhtml", ch2)
        if toc == "ncx":
            zf.writestr("OEBPS/toc.ncx", ncx)
        if toc == "nav":
            zf.writestr("OEBPS/nav.xhtml", nav)
        zf.writestr("OEBPS/img.png", _PNG_1X1)
    return path


def test_epub():
    print("EPUB checker:")
    clean = _make_epub(os.path.join(TMP, "v17-clean.epub"))
    res, fails, warns = epub_mod.check_epub_summary(clean)
    check("clean EPUB: 0 FAIL",
          fails == 0,
          "; ".join(r["message"] for r in res if r["level"] == "FAIL"))
    check("clean EPUB: metadata + spine + TOC pass",
          any("Metadata present" in r["message"] for r in res)
          and any("Spine OK" in r["message"] for r in res)
          and any("NCX table of contents" in r["message"] for r in res))
    broken = _make_epub(os.path.join(TMP, "v17-broken-spine.epub"),
                        spine=("ch1", "nope"))
    res, fails, _w = epub_mod.check_epub_summary(broken)
    check("broken spine reference fails with a spine message",
          fails >= 1 and any("Spine" in r["message"]
                             for r in res if r["level"] == "FAIL"),
          "; ".join(r["message"] for r in res if r["level"] == "FAIL"))
    notoc = _make_epub(os.path.join(TMP, "v17-no-toc.epub"), toc=None)
    res, fails, _w = epub_mod.check_epub_summary(notoc)
    check("missing TOC fails with a TOC message",
          fails >= 1 and any("table of contents" in r["message"]
                             for r in res if r["level"] == "FAIL"))
    noimg = _make_epub(os.path.join(TMP, "v17-no-image.epub"),
                       image="gone.png")
    res, fails, _w = epub_mod.check_epub_summary(noimg)
    check("referenced image missing from the archive fails",
          fails >= 1 and any("missing from the archive" in r["message"]
                             for r in res if r["level"] == "FAIL"))
    nav = _make_epub(os.path.join(TMP, "v17-nav.epub"), toc="nav")
    res, fails, _w = epub_mod.check_epub_summary(nav)
    check("EPUB 3 nav TOC passes",
          fails == 0 and any("nav table of contents" in r["message"]
                             for r in res),
          "; ".join(r["message"] for r in res if r["level"] == "FAIL"))
    notzip = os.path.join(TMP, "v17-notzip.epub")
    with open(notzip, "w") as fh:
        fh.write("this is not a zip file")
    res, fails, _w = epub_mod.check_epub_summary(notzip)
    check("non-ZIP file fails plainly",
          fails >= 1 and any("Not a valid ZIP" in r["message"]
                             for r in res if r["level"] == "FAIL"))
    # A clean sample for the route demo / Salah.
    import shutil
    shutil.copyfile(clean, os.path.join(REPO, "samples",
                                        "sample-book.epub"))
    print("  sample: samples/sample-book.epub (clean, passes)")


# ---------------------------------------------------------------- Flask
def test_flask():
    print("Flask routes:")
    os.environ.setdefault("PYTHONPATH",
                          "/home/hatch/.local/lib/python3.12/site-packages")
    import app as app_mod
    client = app_mod.app.test_client()
    r = client.get("/niche-check")
    check("GET /niche-check 200", r.status_code == 200, str(r.status_code))
    r = client.get("/check-epub")
    check("GET /check-epub 200", r.status_code == 200, str(r.status_code))
    form = {
        "bsrs": "50000, 60000, 70000",
        "prices": "12.99, 14.99, 9.99",
        "complaints": "too easy, finished in a day\nno answer key",
        "title": "Sudoku Puzzles",
        "royalty": "3.57", "price": "14.99",
        "sample_cover": "sample-book-cover-sudoku.pdf",
        "thumb_title": "1", "thumb_colours": "1", "thumb_puzzle": "1",
    }
    for i, kw in enumerate(["brain games adults",
                            "large print number grids",
                            "easy relaxing activity", "gift for seniors",
                            "mind training book", "logic challenges daily",
                            "puzzle fun travel"], start=1):
        form[f"keyword{i}"] = kw
    r = client.post("/niche-check", data=form)
    body = r.get_data(as_text=True)
    check("POST /niche-check 200", r.status_code == 200,
          str(r.status_code))
    check("POST /niche-check verdict READY (strong niche, clean keywords)",
          "READY" in body and "NEEDS WORK" not in body,
          body[:200])
    check("POST /niche-check shows the 120 px thumbnail",
          "120 px wide" in body and "data:image/png;base64" in body)
    check("POST /niche-check shows the computed ACOS",
          "23.8%" in body)
    with open(os.path.join(TMP, "v17-clean.epub"), "rb") as fh:
        r = client.post("/check-epub", data={
            "epub": (fh, "clean.epub")},
            content_type="multipart/form-data")
    body = r.get_data(as_text=True)
    check("POST /check-epub (clean) 200", r.status_code == 200,
          str(r.status_code))
    check("POST /check-epub (clean) verdict READY",
          "READY" in body and "NOT READY" not in body, body[:200])
    with open(os.path.join(TMP, "v17-broken-spine.epub"), "rb") as fh:
        r = client.post("/check-epub", data={
            "epub": (fh, "broken.epub")},
            content_type="multipart/form-data")
    body = r.get_data(as_text=True)
    check("POST /check-epub (broken spine) 200", r.status_code == 200,
          str(r.status_code))
    check("POST /check-epub (broken spine) verdict NOT READY",
          "NOT READY" in body, body[:200])
    r = client.get("/")
    check("home page lists the two new tools",
          r.status_code == 200
          and b"niche-check" in r.data and b"check-epub" in r.data)


def main():
    test_niche_math()
    test_keywords()
    test_review_gaps()
    test_epub()
    test_flask()
    print("ALL NICHE + EPUB TESTS PASSED")


if __name__ == "__main__":
    main()

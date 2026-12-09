"""Regression tests for the v1.8.3 maintenance fixes (9 Dec 2026).

These fixes were adopted from a review of another assistant's branch
(docs/review-other-assistant-main.md), reimplemented from KDP's
published figures: standard-colour spine factor, the US printing-cost
table, page-count limits by trim/ink/paper, false-positive reductions
in the checks, metadata content rules, bleed-fix text refusal, and
the embedded-font cover skeleton.

Run:  python3 tests/test_v183_fixes.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kdp_studio import book_builder, cover as cover_mod, fix, rules, verify

TMP = "/tmp/kdp-v183-tests"
os.makedirs(TMP, exist_ok=True)


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def fails(results):
    return [r for r in results if r["level"] == "FAIL"]


# ------------------------------------------------------------------ spine
def test_spine_rates():
    print("spine rates (standard colour = black/white factor):")
    check("black/white 0.002252",
          rules.spine_rate("black", "white") == 0.002252)
    check("standard colour 0.002252 (was wrongly 0.002347)",
          rules.spine_rate("color", "white") == 0.002252)
    check("premium colour 0.002347",
          rules.spine_rate("premium", "white") == 0.002347)
    check("cream 0.0025", rules.spine_rate("black", "cream") == 0.0025)
    check("110pp standard-colour spine 0.2477in",
          abs(rules.spine_width_in(110, "color", "white") - 0.24772) < 1e-9)
    check("110pp premium spine 0.2582in",
          abs(rules.spine_width_in(110, "premium", "white") - 0.25817) < 1e-9)
    for ink in ("color", "premium"):
        try:
            rules.spine_rate(ink, "cream")
            check(f"{ink} on cream refused", False, "no error raised")
        except ValueError as e:
            check(f"{ink} on cream refused with a clear sentence",
                  "white paper" in str(e), str(e))


# ----------------------------------------------------------- printing cost
def test_printing_cost():
    print("US printing cost table:")
    cases = [
        # (pages, ink, trim_w, trim_h, paper, expected)
        (24, "black", 6, 9, "white", 2.30),      # flat, regular (his bug)
        (110, "black", 6, 9, "white", 2.30),     # flat top of band
        (111, "black", 6, 9, "white", 2.33),     # 1 + 111*.012
        (300, "black", 6, 9, "white", 4.60),
        (110, "black", 8.5, 11, "white", 2.84),  # flat, large
        (300, "black", 8.5, 11, "white", 6.10),  # 1 + 300*.017
        (110, "color", 8.5, 11, "white", 5.42),  # anchor
        (150, "color", 6, 9, "white", 4.83),     # regular rate, not large
        (40, "premium", 6, 9, "white", 3.60),    # flat
        (41, "premium", 6, 9, "white", 3.67),    # 1 + 41*.065 = 3.665
        (100, "premium", 8.5, 11, "white", 9.00),
        (40, "premium", 8.5, 11, "white", 4.20),
        (100, "black", 6, 9, "groundwood", 2.23),
        (200, "black", 6, 9, "groundwood", 3.28),  # 1 + 200*.0114
        (100, "black", 6, 9.5, "white", 2.84),   # large by height
    ]
    for pages, ink, tw, th, paper, expected in cases:
        cost, _note = rules.printing_cost_usd(pages, ink, tw, th, paper)
        check(f"{ink} {pages}pp {tw}x{th} {paper} = ${expected:.2f}",
              cost == expected, f"got ${cost:.2f}")
    roy, cost, _ = rules.print_royalty_usd(14.99, 110, "color", 8.5, 11)
    check("royalty anchor std colour 110pp @14.99 = $3.57",
          roy == 3.57 and cost == 5.42, f"roy {roy} cost {cost}")
    roy, cost, _ = rules.print_royalty_usd(9.99, 110, "black", 8.5, 11)
    check("royalty anchor black large 110pp @9.99 = $3.15",
          roy == 3.15 and cost == 2.84, f"roy {roy} cost {cost}")


# -------------------------------------------------------------- page limits
def test_page_limits():
    print("page-count limits by trim/ink/paper:")
    check("8.5x11 black/white 24-590",
          rules.page_limits(8.5, 11, "black", "white") == (24, 590))
    check("8.5x8.5 black/cream 24-550",
          rules.page_limits(8.5, 8.5, "black", "cream") == (24, 550))
    check("6x9 black/white 24-828",
          rules.page_limits(6, 9, "black", "white") == (24, 828))
    check("standard colour 72-600 even at 8.5x11",
          rules.page_limits(8.5, 11, "color", "white") == (72, 600))
    check("premium 8.5x11 24-590",
          rules.page_limits(8.5, 11, "premium", "white") == (24, 590))
    check("colour on cream not offered",
          rules.page_limits(6, 9, "color", "cream") is None)
    check("591pp at 8.5x11 black is a problem",
          "590" in (rules.page_count_problem(591, 8.5, 11) or ""))
    check("50pp standard colour is a problem (min 72)",
          "72" in (rules.page_count_problem(50, 6, 9, "color") or ""))
    check("110pp 8.5x11 black is fine",
          rules.page_count_problem(110, 8.5, 11) is None)


def test_builder_limits():
    print("book builder page limits + ink choice:")
    try:
        book_builder.plan_book(sudoku=100, crossword=100, word_search=100,
                               maze=100, cryptogram=100, kakuro=100)
        check("oversize 8.5x11 book refused", False, "no error")
    except ValueError as e:
        check("oversize 8.5x11 book refused naming the 590 cap",
              "590" in str(e), str(e))
    try:
        book_builder.plan_book(sudoku=10, crossword=0, word_search=0,
                               maze=0, ink="color")
        check("small standard-colour book refused", False, "no error")
    except ValueError as e:
        check("small standard-colour book refused naming 72 minimum",
              "72" in str(e), str(e))
    try:
        book_builder.plan_book(ink="color", paper="cream")
        check("colour on cream refused in builder", False, "no error")
    except ValueError as e:
        check("colour on cream refused in builder",
              "white paper" in str(e), str(e))
    plan = book_builder.plan_book(sudoku=30, crossword=0, word_search=0,
                                  maze=0, ink="premium")
    check("premium plan carries ink", plan["ink"] == "premium")


# ------------------------------------------------------------ interior check
def _make_pdf(path, pages, draw=None, w=612, h=792):
    import fitz
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page(width=w, height=h)
        if draw:
            draw(page, i)
    doc.save(path)
    doc.close()
    return path


def test_interior_false_positives():
    print("interior check false positives:")
    import fitz
    # Full-page image with white background, ink centred: the image
    # box touches every edge but the ink respects margins.
    from PIL import Image
    img_path = os.path.join(TMP, "white-bg.png")
    img = Image.new("RGB", (612, 792), "white")
    for x in range(200, 412):
        for y in range(300, 492):
            img.putpixel((x, y), (20, 20, 160))
    img.save(img_path)

    def draw_image(page, _i):
        page.insert_image(fitz.Rect(0, 0, 612, 792), filename=img_path)
    path = _make_pdf(os.path.join(TMP, "white-bg.pdf"), 24, draw_image)
    res = verify.check_interior(path, 8.5, 11)
    check("white-background full-page image passes margins",
          not any("margins" in r["message"] for r in fails(res)),
          str(fails(res)))

    # Small font + low DPI are WARN, not FAIL.
    def draw_small(page, _i):
        page.insert_text((72, 72), "tiny", fontsize=5)
    path = _make_pdf(os.path.join(TMP, "small-font.pdf"), 24, draw_small)
    res = verify.check_interior(path, 8.5, 11)
    font_res = [r for r in res if "smallest font" in r["message"]]
    check("font under 7pt is WARN not FAIL",
          font_res and font_res[0]["level"] == "WARN", str(font_res))

    # Page limit: 591 blank pages at 8.5x11 black ink must FAIL.
    path = _make_pdf(os.path.join(TMP, "too-many.pdf"), 591)
    res = verify.check_interior(path, 8.5, 11)
    check("591pp 8.5x11 fails the 590 cap",
          any("590" in r["message"] for r in fails(res)), str(fails(res)))

    # Bleed audit on a trim-sized file: clear issue, no crash.
    path = _make_pdf(os.path.join(TMP, "trim-sized.pdf"), 24)
    issues = verify.bleed_audit(path, 8.5, 11)
    check("bleed audit guards trim-sized input",
          issues and "no bleed" in issues[0][1], str(issues[:2]))


# --------------------------------------------------------------- cover check
def test_cover_false_positives():
    print("cover check false positives:")
    # Skeleton at 50 pages (no spine text): must pass, spine text
    # detected as absent instead of assumed present.
    out = os.path.join(TMP, "skel50.pdf")
    cover_mod.build_cover_skeleton(out, 8.5, 11, 50, "black", "white",
                                   title="My Book", author="Salah")
    res = verify.check_cover(out, 8.5, 11, pages=50)
    check("50pp skeleton cover 0 FAIL", not fails(res), str(fails(res)))
    check("no spine text detected (not assumed)",
          any("no spine text detected" in r["message"] for r in res))

    # Assumed page count is announced.
    res = verify.check_cover(out, 8.5, 11, pages=None)
    check("assumed 110 pages announced as WARN",
          any(r["level"] == "WARN" and "assuming" in r["message"]
              for r in res), str(res[:2]))

    # Tinted barcode area: recolour the whole back cover, keep the
    # barcode area text-free -> PASS. Then put text there -> FAIL.
    import fitz
    w, h, spine_pt, _ = cover_mod.dimensions(8.5, 11, 110, "black", "white")
    doc = fitz.open()
    page = doc.new_page(width=w, height=h)
    page.draw_rect(fitz.Rect(0, 0, w, h), fill=(0.1, 0.2, 0.6))
    page.insert_text((w - 300, 100), "Front Title", fontsize=30,
                     color=(1, 1, 1))
    tinted = os.path.join(TMP, "tinted-barcode.pdf")
    doc.save(tinted)
    doc.close()
    res = verify.check_cover(tinted, 8.5, 11, pages=110)
    check("tinted barcode area passes (text-free is what matters)",
          not any("barcode" in r["message"] for r in fails(res)),
          str(fails(res)))
    check("full-bleed raster/rect cover not judged as crossing text",
          not any("fold" in r["message"] for r in fails(res)),
          str(fails(res)))

    doc = fitz.open(tinted)
    page = doc[0]
    b = rules.BLEED_IN * 72
    bx = b + 8.5 * 72 - 0.25 * 72 - 2 * 72
    by = page.rect.height - b - 0.25 * 72 - 1.2 * 72
    page.insert_text((bx + 10, by + 40), "Buy me", fontsize=14,
                     color=(1, 1, 1))
    texty = os.path.join(TMP, "text-barcode.pdf")
    doc.save(texty)
    doc.close()
    res = verify.check_cover(texty, 8.5, 11, pages=110)
    check("text in barcode area fails",
          any("barcode" in r["message"] for r in fails(res)),
          str(fails(res)))

    # Spine text on a short book is detected and fails.
    out = os.path.join(TMP, "spine-short.pdf")
    doc = fitz.open()
    w, h, spine_pt, _ = cover_mod.dimensions(8.5, 11, 50, "black", "white")
    page = doc.new_page(width=w, height=h)
    fold_left = rules.BLEED_IN * 72 + 8.5 * 72
    page.insert_text((fold_left + spine_pt / 2 + 3, h / 2), "Spine",
                     fontsize=8, rotate=90)
    doc.save(out)
    doc.close()
    res = verify.check_cover(out, 8.5, 11, pages=50)
    check("detected spine text under 80pp fails",
          any("spine text detected" in r["message"] for r in fails(res)),
          str(fails(res)))


# ------------------------------------------------------------------ skeleton
def test_skeleton_embedded_font():
    print("cover skeleton embedded font + spine fit:")
    import fitz
    for ink in ("black", "color", "premium"):
        out = os.path.join(TMP, f"skel-{ink}.pdf")
        cover_mod.build_cover_skeleton(
            out, 8.5, 11, 300, ink, "white",
            title="The Big Puzzle Book", author="PLAYFULINK",
            back_text="A back-cover blurb that wraps nicely.")
        doc = fitz.open(out)
        fonts = [f[3] for f in doc[0].get_fonts()]
        doc.close()
        check(f"{ink} skeleton embeds DejaVu",
              any("DejaVu" in f and "+" in f for f in fonts), str(fonts))
        res = verify.check_cover(out, 8.5, 11, pages=300, ink=ink)
        check(f"{ink} 300pp skeleton passes own cover check",
              not fails(res), str(fails(res)))


# ------------------------------------------------------------------ metadata
def test_metadata_content():
    print("metadata content rules:")
    def levels(**kw):
        base = dict(title="Puzzle Book", subtitle="",
                    description="Fun puzzles for everyone.",
                    keywords=["puzzles"], categories=[])
        base.update(kw)
        return rules.check_metadata(**base)

    clean = levels()
    check("clean metadata has no FAIL",
          not [r for r in clean if r[0] == "FAIL"], str(clean))
    cases = [
        (dict(title="The #1 Bestseller Puzzle Book"), "rank"),
        (dict(keywords=["best seller puzzles"]), "rank"),
        (dict(description="Please leave a review on Amazon!"), "review"),
        (dict(description='"Wonderful book!" — Jane Smith'), "testimonial"),
        (dict(description="Readers love this book"), "testimonial"),
        (dict(description="Only $9.99 today"), "price"),
        (dict(description="50% off this week, buy now"), "promotional"),
        (dict(description="Contact me at salah@example.com"), "email"),
        (dict(description="Great puzzles \U0001F600 for all"), "emoji"),
        (dict(title="Puzzle Book \U0001F600"), "emoji"),
    ]
    for kw, word in cases:
        res = levels(**kw)
        check(f"metadata rejects {word}: {list(kw.values())[0][:40]!r}",
              any(r[0] == "FAIL" and word in r[1] for r in res),
              str(res))
    res = levels(description="Free your mind with these puzzles.")
    check("bare 'free' is WARN, not FAIL",
          any(r[0] == "WARN" and "free" in r[1] for r in res)
          and not [r for r in res if r[0] == "FAIL"], str(res))


# ------------------------------------------------------------------ fix bleed
def test_fix_bleed_text_refusal():
    print("bleed fix refuses real text:")
    def draw_text(page, _i):
        page.insert_text((72, 72), "Chapter one", fontsize=12)
    path = _make_pdf(os.path.join(TMP, "text-book.pdf"), 24, draw_text)
    try:
        fix.fix_bleed(path, os.path.join(TMP, "text-fixed.pdf"), dpi=72)
        check("text book refused", False, "no error raised")
    except ValueError as e:
        check("text book refused with explanation",
              "real text" in str(e), str(e))
    # Image-only book still fixes fine.
    from PIL import Image
    img_path = os.path.join(TMP, "art.png")
    Image.new("RGB", (612, 792), (200, 60, 60)).save(img_path)
    import fitz
    def draw_image(page, _i):
        page.insert_image(fitz.Rect(0, 0, 612, 792), filename=img_path)
    path = _make_pdf(os.path.join(TMP, "art-book.pdf"), 24, draw_image)
    out = fix.fix_bleed(path, os.path.join(TMP, "art-fixed.pdf"), dpi=72)
    check("image-only book still fixed", os.path.isfile(out))


# ---------------------------------------------------------------------- app
def test_app_routes():
    print("app routes (premium choice, Arabic labels):")
    import app as appmod
    client = appmod.app.test_client()
    r = client.post("/cover-calc?lang=en", data={
        "trim": "8.5x11", "pages": "110", "ink": "premium",
        "paper": "white"})
    body = r.get_data(as_text=True)
    check("cover-calc premium 110pp spine 0.2582",
          r.status_code == 200 and "0.2582" in body, body[:200])
    r = client.post("/cover-calc?lang=en", data={
        "trim": "8.5x11", "pages": "110", "ink": "color",
        "paper": "white"})
    body = r.get_data(as_text=True)
    check("cover-calc standard colour 110pp spine 0.2477",
          "0.2477" in body, body[:200])
    r = client.post("/cover-calc?lang=en", data={
        "trim": "8.5x11", "pages": "", "ink": "black", "paper": "white"})
    check("cover-calc without pages is refused, not assumed",
          r.status_code == 400)
    r = client.post("/royalty?lang=en", data={
        "price": "24.99", "pages": "100", "ink": "premium",
        "paper": "white", "trim": "8.5x11"})
    body = r.get_data(as_text=True)
    check("royalty premium 100pp large: cost $9.00 royalty $5.99",
          "$9.00" in body and "$5.99" in body, body[:300])
    r = client.get("/build-book?lang=ar")
    body = r.get_data(as_text=True)
    check("Arabic build-book shows premium colour label",
          "لون فاخر" in body)
    r = client.get("/cover-calc?lang=ar")
    body = r.get_data(as_text=True)
    check("Arabic cover-calc shows groundwood label",
          "جراوند وود" in body)


def main():
    test_spine_rates()
    test_printing_cost()
    test_page_limits()
    test_builder_limits()
    test_interior_false_positives()
    test_cover_false_positives()
    test_skeleton_embedded_font()
    test_metadata_content()
    test_fix_bleed_text_refusal()
    test_app_routes()
    print("ALL V1.8.3 FIX TESTS PASSED")


if __name__ == "__main__":
    main()

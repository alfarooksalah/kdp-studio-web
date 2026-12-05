"""Tests for the KDP Studio Book Builder (v1.2).

Run:  python3 tests/test_book_builder.py
Every check uses real numbers from the built files — no silent
fallback. Amazon's own review is always the final word.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz

from kdp_studio import book_builder, cover as cover_mod, puzzles, rules, verify

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SAMPLES = os.path.join(REPO, "samples")


def page_texts(pdf_path):
    with fitz.open(pdf_path) as doc:
        return [p.get_text() for p in doc]


def find_pages(texts, needle):
    return [i + 1 for i, t in enumerate(texts) if needle in t]


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def count_fails(results):
    return sum(1 for r in results if r["level"] == "FAIL")


def count_warns(results):
    return sum(1 for r in results if r["level"] == "WARN")


def test_mixed_book_structure():
    print("mixed book (10/10/10/10, medium, 8.5x11, seed 7):")
    plan = book_builder.plan_book(
        title="The Big Puzzle Book", subtitle="Sudoku • Crosswords • "
        "Word Search • Mazes", author="PLAYFULINK",
        sudoku=10, crossword=10, word_search=10, maze=10,
        sudoku_difficulty="medium", maze_difficulty="medium",
        theme="general", seed=7)
    check("total pages >= 24", plan["total_pages"] >= 24,
          f"{plan['total_pages']} pages")
    check("total pages exactly 79 (4 + 40 + 35 answers)",
          plan["total_pages"] == 79, f"got {plan['total_pages']}")
    expected_starts = {"sudoku": 5, "crossword": 15,
                       "word_search": 25, "maze": 35}
    for s in plan["sections"]:
        check(f"section {s['type']} starts on page {expected_starts[s['type']]}",
              s["start_page"] == expected_starts[s["type"]],
              f"got {s['start_page']}")
    check("answer key starts on page 45",
          plan["answer_key_start"] == 45, f"got {plan['answer_key_start']}")
    interior = os.path.join(SAMPLES, "sample-book-interior.pdf")
    cover_path = os.path.join(SAMPLES, "sample-book-cover.pdf")
    book_builder.build_interior_pdf(plan, interior)
    book_builder.build_cover_pdf(plan, cover_path)
    texts = page_texts(interior)
    check("interior PDF has 79 pages", len(texts) == 79,
          f"got {len(texts)}")
    # Contents page (page 3) numbers must match the ACTUAL pages.
    contents = texts[2]
    entries = {}
    for line in contents.splitlines():
        m = re.match(r"^(.*?)\s*\.+\s*(\d+)\s*$", line.strip())
        if m:
            entries[m.group(1).strip()] = int(m.group(2))
    check("contents lists How to Play on page 4",
          entries.get("How to Play") == 4, str(entries))
    check("contents lists Sudoku on page 5",
          entries.get("Sudoku (10 puzzles)") == 5, str(entries))
    check("contents lists Crosswords on page 15",
          entries.get("Crosswords (10 puzzles)") == 15, str(entries))
    check("contents lists Word Search on page 25",
          entries.get("Word Search (10 puzzles)") == 25, str(entries))
    check("contents lists Mazes on page 35",
          entries.get("Mazes (10 puzzles)") == 35, str(entries))
    check("contents lists Answer Key on page 45",
          entries.get("Answer Key") == 45, str(entries))
    # Actual section first pages (from the drawn headers). The em-dash
    # distinguishes "#1 —" from "#10".
    check("Sudoku #1 really is on page 5",
          find_pages(texts, "Sudoku #1 —") == [5],
          str(find_pages(texts, "Sudoku #1 —")))
    check("Crossword #1 really is on page 15",
          find_pages(texts, "Crossword #1 —") == [15],
          str(find_pages(texts, "Crossword #1 —")))
    check("Word Search #1 really is on page 25",
          find_pages(texts, "Word Search #1 —") == [25],
          str(find_pages(texts, "Word Search #1 —")))
    check("Maze #1 really is on page 35",
          find_pages(texts, "Maze #1 —") == [35],
          str(find_pages(texts, "Maze #1 —")))
    check("first Answer Key page really is page 45",
          find_pages(texts, "Answer Key —")[0] == 45,
          str(find_pages(texts, "Answer Key —")[:3]))
    check("35 answer-key pages",
          len(find_pages(texts, "Answer Key —")) == 35,
          f"got {len(find_pages(texts, 'Answer Key —'))}")
    check("title page has no printed page number",
          "Page 1" not in texts[0])
    check("copyright page is numbered Page 2",
          "Page 2" in texts[1])
    check("last puzzle page is numbered Page 79",
          "Page 79" in texts[78])
    return plan, interior, cover_path


def test_answers_match(plan):
    print("answers match their puzzles (re-derived by solvers):")
    ok = 0
    for puzzle, solution in plan["data"]["sudoku"]:
        assert puzzles.solve_sudoku(puzzle) == solution
        assert puzzles.count_sudoku_solutions(puzzle, limit=2) == 1
        ok += 1
    check("all 10 Sudoku solutions unique + correct", ok == 10)
    for cw in plan["data"]["crossword"]:
        good, problems = puzzles.verify_crossword(cw)
        assert good, problems
    check("all 10 Crossword solutions letter-correct", True)
    for ws in plan["data"]["word_search"]:
        good, missing = puzzles.verify_word_search(ws)
        assert good, missing
    check("all 10 Word Search solutions findable", True)
    for mz in plan["data"]["maze"]:
        assert puzzles.verify_maze(mz)
    check("all 10 Maze solutions solvable", True)


def test_checks(plan, interior, cover_path):
    print("KDP checks on the built files:")
    total = plan["total_pages"]
    res_i = verify.check_interior(interior, 8.5, 11.0, pages=total,
                                  bleed=False, ink="black", paper="white")
    check("interior check_interior 0 FAIL",
          count_fails(res_i) == 0,
          f"{count_fails(res_i)} FAIL, {count_warns(res_i)} WARN: "
          f"{[r['message'] for r in res_i if r['level'] != 'PASS']}")
    res_c = verify.check_cover(cover_path, 8.5, 11.0, pages=total,
                               ink="black", paper="white", spine_text=False)
    check("cover check_cover 0 FAIL (79 pp, no spine text)",
          count_fails(res_c) == 0,
          f"{count_fails(res_c)} FAIL, {count_warns(res_c)} WARN: "
          f"{[r['message'] for r in res_c if r['level'] != 'PASS']}")
    w, h, spine_pt, _sp = cover_mod.dimensions(8.5, 11.0, total, "black",
                                               "white")
    with fitz.open(cover_path) as doc:
        rect = doc[0].rect
        check("cover is exactly 1 page", len(doc) == 1)
    check("cover size equals cover.dimensions() for 79 pages",
          abs(rect.width - w) < 1 and abs(rect.height - h) < 1,
          f"got {rect.width:.1f}x{rect.height:.1f} pt, "
          f"expected {w:.1f}x{h:.1f} pt (spine {spine_pt / 72:.4f}\")")
    cover_text = page_texts(cover_path)[0]
    check("cover shows the book title", "The Big Puzzle Book" in cover_text)
    check("cover shows the author", "PLAYFULINK" in cover_text)


def test_small_book_rejected():
    print("small-book rejection:")
    try:
        book_builder.plan_book(sudoku=2, crossword=0, word_search=0,
                               maze=0)
    except ValueError as e:
        check("2-puzzle mix raises ValueError mentioning 24",
              "24" in str(e), str(e))
        check("error tells how many more puzzles are needed",
              "more puzzle" in str(e), str(e))
    else:
        raise AssertionError("2-puzzle mix was NOT rejected")
    try:
        book_builder.plan_book(sudoku=0, crossword=0, word_search=0,
                               maze=0)
    except ValueError as e:
        check("0-puzzle mix raises ValueError", True, str(e))
    else:
        raise AssertionError("0-puzzle mix was NOT rejected")


def test_spine_text_book():
    print("spine books (15/15/15/15 = 117 pp; 20/20/20/20 = 154 pp):")
    # 117 pages: the spine (0.178") is too narrow to hold spine text
    # inside the 0.0625" fold clearances, so it stays blank — by design.
    plan = book_builder.plan_book(
        title="The Big Puzzle Book", author="PLAYFULINK",
        sudoku=15, crossword=15, word_search=15, maze=15, seed=11)
    check("total pages 117 (>= 80, spine text allowed in principle)",
          plan["total_pages"] == 117, f"got {plan['total_pages']}")
    interior = "/tmp/book-spine-interior.pdf"
    cover_path = "/tmp/book-spine-cover.pdf"
    book_builder.build_interior_pdf(plan, interior)
    _path, spine_drawn = book_builder.build_cover_pdf(plan, cover_path)
    check("117 pp: spine text correctly NOT drawn (spine too narrow)",
          spine_drawn is False)
    res_c = verify.check_cover(cover_path, 8.5, 11.0, pages=117,
                               ink="black", paper="white", spine_text=False)
    check("117 pp cover check_cover 0 FAIL without spine text",
          count_fails(res_c) == 0,
          f"{count_fails(res_c)} FAIL: "
          f"{[r['message'] for r in res_c if r['level'] == 'FAIL']}")
    # 154 pages: the spine (0.347") is wide enough — spine text drawn.
    plan2 = book_builder.plan_book(
        title="The Big Puzzle Book", author="PLAYFULINK",
        sudoku=20, crossword=20, word_search=20, maze=20, seed=12)
    check("total pages 154", plan2["total_pages"] == 154,
          f"got {plan2['total_pages']}")
    cover2 = "/tmp/book-spine154-cover.pdf"
    _path, spine_drawn2 = book_builder.build_cover_pdf(plan2, cover2)
    check("154 pp: spine text was drawn", spine_drawn2 is True)
    res_c2 = verify.check_cover(cover2, 8.5, 11.0, pages=154,
                                ink="black", paper="white", spine_text=True)
    check("154 pp cover check_cover 0 FAIL with spine text",
          count_fails(res_c2) == 0,
          f"{count_fails(res_c2)} FAIL: "
          f"{[r['message'] for r in res_c2 if r['level'] == 'FAIL']}")
    cover_text = page_texts(cover2)[0]
    check("spine shows author + title",
          "PLAYFULINK" in cover_text
          and "The Big Puzzle Book" in cover_text)


def test_other_trims():
    print("other trims (10/10/10/10, seed 3):")
    for trim_w, trim_h in ((8.5, 8.5), (6, 9)):
        plan = book_builder.plan_book(
            title="The Big Puzzle Book", author="PLAYFULINK",
            trim_w=trim_w, trim_h=trim_h,
            sudoku=10, crossword=10, word_search=10, maze=10, seed=3)
        interior = f"/tmp/book-{trim_w}x{trim_h}-interior.pdf"
        cover_path = f"/tmp/book-{trim_w}x{trim_h}-cover.pdf"
        book_builder.build_interior_pdf(plan, interior)
        book_builder.build_cover_pdf(plan, cover_path)
        res_i = verify.check_interior(interior, trim_w, trim_h,
                                      pages=plan["total_pages"],
                                      bleed=False, ink="black",
                                      paper="white")
        check(f"{trim_w}x{trim_h} interior 0 FAIL",
              count_fails(res_i) == 0,
              f"{[r['message'] for r in res_i if r['level'] == 'FAIL']}")
        res_c = verify.check_cover(cover_path, trim_w, trim_h,
                                   pages=plan["total_pages"], ink="black",
                                   paper="white", spine_text=False)
        check(f"{trim_w}x{trim_h} cover 0 FAIL",
              count_fails(res_c) == 0,
              f"{[r['message'] for r in res_c if r['level'] == 'FAIL']}")
        with fitz.open(interior) as doc:
            bad = [i + 1 for i, p in enumerate(doc)
                   if abs(p.rect.width - trim_w * 72) > 1
                   or abs(p.rect.height - trim_h * 72) > 1]
        check(f"{trim_w}x{trim_h} every page is the trim size",
              not bad, f"bad pages: {bad[:5]}")


def test_flask_route():
    print("Flask route /build-book:")
    sys.path.insert(0, REPO)
    import app as app_mod
    client = app_mod.app.test_client()
    r = client.get("/build-book")
    check("GET /build-book 200", r.status_code == 200,
          f"got {r.status_code}")
    r = client.get("/")
    check("home lists Build a complete book",
          b"Build a complete book" in r.data)
    check("home lists 12 tools", r.data.count(b'class="card"') == 12,
          f"got {r.data.count(b'class=\"card\"')}")
    form = {
        "title": "The Big Puzzle Book",
        "subtitle": "Sudoku, Crosswords, Word Search, Mazes",
        "author": "PLAYFULINK", "trim": "8.5x11",
        "sudoku_count": "10", "sudoku_difficulty": "medium",
        "crossword_count": "10", "theme": "general",
        "wordsearch_count": "10", "maze_count": "10",
        "maze_difficulty": "medium",
        "back_text": book_builder.DEFAULT_BACK_TEXT,
    }
    r = client.post("/build-book", data=form)
    check("POST /build-book 200", r.status_code == 200,
          f"got {r.status_code}")
    html = r.data.decode("utf-8", "replace")
    check("report verdict is READY", "READY" in html)
    links = re.findall(r'href="(/download/[0-9a-f]+)"', html)
    check("report offers exactly 2 download links", len(links) == 2,
          str(links))
    for link in links:
        d = client.get(link)
        check(f"download {link} returns a PDF",
              d.status_code == 200
              and d.data[:4] == b"%PDF", f"got {d.status_code}")
    with fitz.open(stream=client.get(links[0]).data, filetype="pdf") as doc:
        check("downloaded interior has 79 pages", len(doc) == 79,
              f"got {len(doc)}")
    with fitz.open(stream=client.get(links[1]).data, filetype="pdf") as doc:
        check("downloaded cover has 1 page", len(doc) == 1)
    # Too-small mix must be refused, not built.
    small = dict(form, sudoku_count="2", crossword_count="0",
                 wordsearch_count="0", maze_count="0")
    r = client.post("/build-book", data=small)
    check("POST with 2 puzzles is refused (400 + 24-page message)",
          r.status_code == 400 and "24" in r.data.decode("utf-8", "replace"),
          f"got {r.status_code}")


def main():
    plan, interior, cover_path = test_mixed_book_structure()
    test_answers_match(plan)
    test_checks(plan, interior, cover_path)
    test_small_book_rejected()
    test_spine_text_book()
    test_other_trims()
    test_flask_route()
    print("ALL BOOK BUILDER TESTS PASSED")


if __name__ == "__main__":
    main()

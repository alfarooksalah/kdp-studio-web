"""Tests for the KDP Studio Book Builder (v1.6).

Run:  python3 tests/test_book_builder.py
Every check uses real numbers from the built files — no silent
fallback. Amazon's own review is always the final word.
"""
import os
import re
import sys
import time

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
    check("cover shows the book title (all words; may wrap to 2 lines)",
          all(w in cover_text for w in "The Big Puzzle Book".split()))
    check("cover shows the author", "PLAYFULINK" in cover_text)


def _kakuro_solution_ok(k):
    """Re-derive a Kakuro solution from its own clues: every run
    (maximal white run after a clue) must sum to its clue with no
    repeated digit. Uses only the contract shapes (clues + solution
    with None for non-white cells)."""
    sol = k["solution"]
    size = k["size"]
    clues = k["clues"]
    for (r, c), clue in clues.items():
        for key, (dr, dc) in (("across", (0, 1)), ("down", (1, 0))):
            target = clue.get(key)
            if target is None:
                continue
            cells = []
            rr, cc = r + dr, c + dc
            while (0 <= rr < size and 0 <= cc < size
                   and sol[rr][cc] is not None):
                cells.append(sol[rr][cc])
                rr += dr
                cc += dc
            assert 2 <= len(cells) <= 9, (key, len(cells))
            assert len(set(cells)) == len(cells), f"repeat in {key} run"
            assert sum(cells) == target, (key, sum(cells), target)
    return True


def test_new_types_book():
    print("mixed book with all 8 types (5 each = 40 puzzles, seed 9):")
    plan = book_builder.plan_book(
        title="The Big Puzzle Book", subtitle="Eight kinds of puzzles",
        author="PLAYFULINK",
        sudoku=5, crossword=5, word_search=5, maze=5,
        cryptogram=5, kakuro=5, word_scramble=5, bingo=5,
        sudoku_difficulty="medium", maze_difficulty="medium",
        cryptogram_difficulty="medium", kakuro_difficulty="medium",
        scramble_difficulty="medium", theme="general", seed=9)
    # 4 front matter + 40 puzzles + answers (Sudoku 3, Crossword 5,
    # Word Search 5, Maze 5, Cryptogram 5, Kakuro 5, Scramble 5,
    # Bingo 1 shared call-list page) = 78.
    check("total pages exactly 78 (4 + 40 + 34 answers)",
          plan["total_pages"] == 78, f"got {plan['total_pages']}")
    expected_starts = {"sudoku": 5, "crossword": 10, "word_search": 15,
                       "maze": 20, "cryptogram": 25, "kakuro": 30,
                       "word_scramble": 35, "bingo": 40}
    for s in plan["sections"]:
        check(f"section {s['type']} starts on page "
              f"{expected_starts[s['type']]}",
              s["start_page"] == expected_starts[s["type"]],
              f"got {s['start_page']}")
    check("answer key starts on page 45",
          plan["answer_key_start"] == 45, f"got {plan['answer_key_start']}")
    interior = os.path.join(SAMPLES, "sample-book-8types-interior.pdf")
    cover_path = os.path.join(SAMPLES, "sample-book-8types-cover.pdf")
    book_builder.build_interior_pdf(plan, interior)
    _path, spine_drawn = book_builder.build_cover_pdf(plan, cover_path)
    check("78 pp: spine text correctly NOT drawn", spine_drawn is False)
    texts = page_texts(interior)
    check("interior PDF has 78 pages", len(texts) == 78,
          f"got {len(texts)}")
    contents = texts[2]
    entries = {}
    for line in contents.splitlines():
        m = re.match(r"^(.*?)\s*\.+\s*(\d+)\s*$", line.strip())
        if m:
            entries[m.group(1).strip()] = int(m.group(2))
    for label, page in (("Sudoku (5 puzzles)", 5),
                        ("Crosswords (5 puzzles)", 10),
                        ("Word Search (5 puzzles)", 15),
                        ("Mazes (5 puzzles)", 20),
                        ("Cryptograms (5 puzzles)", 25),
                        ("Kakuro (5 puzzles)", 30),
                        ("Word Scrambles (5 puzzles)", 35),
                        ("Bingo (5 puzzles)", 40),
                        ("Answer Key", 45)):
        check(f"contents lists {label} on page {page}",
              entries.get(label) == page, str(entries))
    for needle, page in (("Sudoku #1 —", 5), ("Crossword #1 —", 10),
                         ("Word Search #1 —", 15), ("Maze #1 —", 20),
                         ("Cryptogram #1 —", 25), ("Kakuro #1 —", 30),
                         ("Word Scramble #1 —", 35),
                         ("Bingo Card #1", 40)):
        check(f"{needle} really is on page {page}",
              find_pages(texts, needle) == [page],
              str(find_pages(texts, needle)))
    check("first Answer Key page really is page 45",
          find_pages(texts, "Answer Key —")[0] == 45,
          str(find_pages(texts, "Answer Key —")[:3]))
    check("34 answer-key pages",
          len(find_pages(texts, "Answer Key —")) == 34,
          f"got {len(find_pages(texts, 'Answer Key —'))}")
    check("Bingo call list appears exactly once (shared, not per card)",
          len(find_pages(texts, "Answer Key — Bingo Call List")) == 1)
    # Sudoku solver ratings: one per puzzle, 1-5, and shown on the page.
    ratings = plan["sudoku_ratings"]
    check("5 Sudoku solver ratings, each 1-5",
          len(ratings) == 5 and all(isinstance(r, int) and 1 <= r <= 5
                                    for r in ratings), str(ratings))
    check("Sudoku #1 page shows its solver rating",
          f"Solver rating: {ratings[0]}/5" in texts[4],
          texts[4][:200])
    how_to_play = texts[3].replace("\n", " ")
    check("How to Play explains the solver rating honestly",
          "our own scale" in how_to_play
          and "not a standard" in how_to_play)
    # Answers re-derived from the puzzles themselves.
    for cg in plan["data"]["cryptogram"]:
        assert all(k != v for k, v in cg["key"].items()), \
            "cryptogram key is not a derangement"
        assert all(cg["decode_key"][v] == k
                   for k, v in cg["key"].items()), "key does not invert"
        # Re-derive the answer independently: keys are uppercase and
        # the cipher preserves the quote's case, so a lowercase cipher
        # letter decodes through decode_key[UPPER] then lowercases.
        decoded = "".join(
            (cg["decode_key"][ch.upper()] if ch.isupper()
             else cg["decode_key"][ch.upper()].lower())
            if ch.isalpha() and ch.isascii() else ch
            for ch in cg["cipher"])
        assert decoded == cg["quote"], \
            f"cipher does not decode to the quote: {decoded!r}"
        ok, problems = puzzles.verify_cryptogram(cg)
        assert ok, problems
    check("all 5 Cryptogram ciphers decode to their quotes", True)
    for k in plan["data"]["kakuro"]:
        assert _kakuro_solution_ok(k)
    check("all 5 Kakuro solutions satisfy every clue sum", True)
    for sc in plan["data"]["word_scramble"]:
        for w, s in zip(sc["words"], sc["scrambled"]):
            assert sorted(s) == sorted(w), f"{s} is not {w} scrambled"
            assert s != w, f"{s} was not scrambled"
    check("all 5 Word Scramble sets unscramble to their answers", True)
    bingo = plan["data"]["bingo"]
    cards = bingo["cards"]
    call = bingo["call_list"]
    sigs = [tuple(tuple(card[col]) for col in ("B", "I", "N", "G", "O"))
            for card in cards]
    check("all 5 Bingo cards are unique", len(set(sigs)) == 5)
    check("call list is exactly the 75 numbers, once each",
          sorted(call) == list(range(1, 76)), f"got {len(call)} numbers")
    for card in cards:
        assert card["N"][2] is None, "Bingo centre is not FREE"
        for col, (lo, hi) in (("B", (1, 15)), ("I", (16, 30)),
                              ("N", (31, 45)), ("G", (46, 60)),
                              ("O", (61, 75))):
            nums = [n for n in card[col] if n is not None]
            assert all(lo <= n <= hi for n in nums), (col, nums)
            assert len(set(nums)) == len(nums), (col, nums)
            assert all(n in call for n in nums)
    check("all 5 Bingo cards are valid (ranges, FREE centre, in call "
          "list)", True)
    # KDP checks on the 8-type book.
    res_i = verify.check_interior(interior, 8.5, 11.0, pages=78,
                                  bleed=False, ink="black", paper="white")
    check("8-type interior check_interior 0 FAIL",
          count_fails(res_i) == 0,
          f"{count_fails(res_i)} FAIL: "
          f"{[r['message'] for r in res_i if r['level'] == 'FAIL']}")
    res_c = verify.check_cover(cover_path, 8.5, 11.0, pages=78,
                               ink="black", paper="white", spine_text=False)
    check("8-type cover check_cover 0 FAIL (tied book = mixed teal)",
          count_fails(res_c) == 0,
          f"{count_fails(res_c)} FAIL: "
          f"{[r['message'] for r in res_c if r['level'] == 'FAIL']}")
    cover_text = page_texts(cover_path)[0]
    check("8-type cover badge shows the true count",
          "40 PUZZLES" in cover_text)


def test_big_book():
    print("big book (40/40/35/35 = 150 puzzles, seed 13):")
    t0 = time.time()
    plan = book_builder.plan_book(
        title="The Big Puzzle Book",
        subtitle="Sudoku • Crosswords • Word Search • Mazes",
        author="PLAYFULINK",
        sudoku=40, crossword=40, word_search=35, maze=35, seed=13)
    plan_secs = time.time() - t0
    # 4 + 150 + answers (Sudoku 20, Crossword 40, Word Search 35,
    # Maze 35 = 130) = 284 pages.
    check("total pages exactly 284 (4 + 150 + 130 answers)",
          plan["total_pages"] == 284, f"got {plan['total_pages']}")
    check("answer key starts on page 155",
          plan["answer_key_start"] == 155,
          f"got {plan['answer_key_start']}")
    interior = os.path.join(SAMPLES, "sample-big-book-interior.pdf")
    cover_path = os.path.join(SAMPLES, "sample-big-book-cover.pdf")
    t1 = time.time()
    book_builder.build_interior_pdf(plan, interior)
    _path, spine_drawn = book_builder.build_cover_pdf(plan, cover_path)
    build_secs = time.time() - t1
    total_secs = time.time() - t0
    check("150-puzzle plan + build finishes in under 120 s",
          total_secs < 120,
          f"plan {plan_secs:.1f}s + build {build_secs:.1f}s = "
          f"{total_secs:.1f}s")
    print(f"    (big-book timing: plan {plan_secs:.1f}s, build "
          f"{build_secs:.1f}s, total {total_secs:.1f}s)")
    texts = page_texts(interior)
    check("interior PDF has 284 pages", len(texts) == 284,
          f"got {len(texts)}")
    contents = texts[2]
    entries = {}
    for line in contents.splitlines():
        m = re.match(r"^(.*?)\s*\.+\s*(\d+)\s*$", line.strip())
        if m:
            entries[m.group(1).strip()] = int(m.group(2))
    for label, page in (("Sudoku (40 puzzles)", 5),
                        ("Crosswords (40 puzzles)", 45),
                        ("Word Search (35 puzzles)", 85),
                        ("Mazes (35 puzzles)", 120),
                        ("Answer Key", 155)):
        check(f"contents lists {label} on page {page}",
              entries.get(label) == page, str(entries))
    for needle, page in (("Sudoku #1 —", 5), ("Crossword #1 —", 45),
                         ("Word Search #1 —", 85), ("Maze #1 —", 120)):
        check(f"{needle} really is on page {page}",
              find_pages(texts, needle) == [page],
              str(find_pages(texts, needle)))
    check("first Answer Key page really is page 155",
          find_pages(texts, "Answer Key —")[0] == 155)
    check("130 answer-key pages",
          len(find_pages(texts, "Answer Key —")) == 130,
          f"got {len(find_pages(texts, 'Answer Key —'))}")
    check("284 pp: spine text was drawn", spine_drawn is True)
    res_i = verify.check_interior(interior, 8.5, 11.0, pages=284,
                                  bleed=False, ink="black", paper="white")
    check("big-book interior check_interior 0 FAIL",
          count_fails(res_i) == 0,
          f"{count_fails(res_i)} FAIL: "
          f"{[r['message'] for r in res_i if r['level'] == 'FAIL']}")
    res_c = verify.check_cover(cover_path, 8.5, 11.0, pages=284,
                               ink="black", paper="white", spine_text=True)
    check("big-book cover check_cover 0 FAIL with spine text",
          count_fails(res_c) == 0,
          f"{count_fails(res_c)} FAIL: "
          f"{[r['message'] for r in res_c if r['level'] == 'FAIL']}")
    w, h, spine_pt, _sp = cover_mod.dimensions(8.5, 11.0, 284, "black",
                                               "white")
    with fitz.open(cover_path) as doc:
        rect = doc[0].rect
        cover_text = doc[0].get_text()
    check("big-book cover size equals cover.dimensions() for 284 pages",
          abs(rect.width - w) < 1 and abs(rect.height - h) < 1,
          f"got {rect.width:.1f}x{rect.height:.1f} pt, "
          f"expected {w:.1f}x{h:.1f} pt (spine {spine_pt / 72:.4f}\")")
    check("big-book cover badge shows the true count",
          "150 PUZZLES" in cover_text)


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
    check("home lists 18 tools", r.data.count(b'class="card"') == 18,
          f"got {r.data.count(b'class=\"card\"')}")
    for route in ("/puzzle-cryptogram", "/puzzle-kakuro",
                  "/puzzle-scramble", "/puzzle-bingo"):
        r = client.get(route)
        check(f"GET {route} 200", r.status_code == 200,
              f"got {r.status_code}")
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
    # A book of only the four new types must also build and pass.
    new_types = {
        "title": "The Big Puzzle Book",
        "subtitle": "Cryptograms • Kakuro • Word Scrambles • Bingo",
        "author": "PLAYFULINK", "trim": "8.5x11",
        "sudoku_count": "0", "crossword_count": "0",
        "wordsearch_count": "0", "maze_count": "0",
        "cryptogram_count": "10", "cryptogram_difficulty": "medium",
        "kakuro_count": "5", "kakuro_difficulty": "medium",
        "word_scramble_count": "5", "scramble_difficulty": "medium",
        "bingo_count": "5",
        "back_text": book_builder.DEFAULT_BACK_TEXT,
    }
    r = client.post("/build-book", data=new_types)
    check("POST with only the 4 new types 200", r.status_code == 200,
          f"got {r.status_code}")
    html = r.data.decode("utf-8", "replace")
    check("new-types report verdict is READY", "READY" in html)
    links = re.findall(r'href="(/download/[0-9a-f]+)"', html)
    check("new-types report offers exactly 2 download links",
          len(links) == 2, str(links))
    with fitz.open(stream=client.get(links[0]).data, filetype="pdf") as doc:
        # 4 + 25 puzzles + answers (10 + 5 + 5 + 1) = 50 pages.
        check("new-types interior has 50 pages", len(doc) == 50,
              f"got {len(doc)}")


def main():
    plan, interior, cover_path = test_mixed_book_structure()
    test_answers_match(plan)
    test_checks(plan, interior, cover_path)
    test_new_types_book()
    test_big_book()
    test_small_book_rejected()
    test_spine_text_book()
    test_other_trims()
    test_flask_route()
    print("ALL BOOK BUILDER TESTS PASSED")


if __name__ == "__main__":
    main()

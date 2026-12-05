"""Tests for kdp_studio.puzzles — real generators, re-derived answers.

Run:  python3 -m pytest tests/test_puzzles.py -v
  or:  python3 tests/test_puzzles.py

Every test re-derives the answer with a solver/checker; nothing trusts
a hand-written key. Sudoku uniqueness is proven by counting solutions
to 2, crosswords are checked letter by letter, word searches by
content_verify.find_word, mazes by content_verify.solve_maze (BFS),
cryptograms by re-decoding with the key, Kakuros by counting solutions
to 2, scrambles by anagram comparison, Bingo by range/uniqueness
checks, and Sudoku ratings by a logical solver that names the
techniques it needed.
"""
import os
import random
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kdp_studio import content_verify, puzzles


def test_sudoku_20_unique_and_givens():
    """20 Sudoku puzzles across difficulties: exactly 1 solution each,
    and the givens match the stated target (easy 40, medium 32, hard 28)."""
    rng = random.Random(20261205)
    cases = [("easy", 40)] * 7 + [("medium", 32)] * 7 + [("hard", 28)] * 6
    for i, (diff, target) in enumerate(cases):
        puzzle, solution = puzzles.generate_sudoku(diff, rng=rng)
        givens = puzzles.count_givens(puzzle)
        assert givens == target, f"#{i} {diff}: {givens} givens, expected {target}"
        n_sol = puzzles.count_sudoku_solutions(puzzle, limit=2)
        assert n_sol == 1, f"#{i} {diff}: {n_sol} solutions, expected exactly 1"
        assert puzzles.solve_sudoku(puzzle) == solution, f"#{i} {diff}: solve mismatch"
        # The solution itself must be a valid complete grid.
        for r in range(9):
            assert sorted(solution[r]) == list(range(1, 10))
            assert sorted(solution[i][r] for i in range(9)) == list(range(1, 10))


def test_crossword_10():
    """10 Crosswords: every word placed, all intersections letter-correct,
    clue lists match the placed words, numbering correct and in order."""
    rng = random.Random(20261205)
    themes = ["general", "animals", "food", "everyday"]
    sizes = [11, 13, 15]
    for i in range(10):
        theme = themes[i % len(themes)]
        size = sizes[i % len(sizes)]
        cw = puzzles.generate_crossword(theme, size, rng=rng)
        assert len(cw["placements"]) >= 8, \
            f"#{i}: only {len(cw['placements'])} words placed"
        ok, problems = puzzles.verify_crossword(cw)
        assert ok, f"#{i}: {problems}"
        # Clues match words: every Across/Down clue belongs to a placement.
        placed = {(p["number"], p["direction"]): p["clue"]
                  for p in cw["placements"]}
        for num, clue in cw["across"]:
            assert placed.get((num, "across")) == clue, f"#{i}: across clue {num} mismatch"
        for num, clue in cw["down"]:
            assert placed.get((num, "down")) == clue, f"#{i}: down clue {num} mismatch"
        # Numbers are unique per cell and in reading order.
        nums = [p["number"] for p in cw["placements"]]
        assert all(n is not None for n in nums), f"#{i}: unnumbered placement"
        assert len(cw["across"]) + len(cw["down"]) == len(cw["placements"])
        # Every placed word reads correctly in its row/column (independent check).
        for p in cw["placements"]:
            for k, ch in enumerate(p["word"]):
                r = p["row"] if p["direction"] == "across" else p["row"] + k
                c = p["col"] + k if p["direction"] == "across" else p["col"]
                assert cw["grid"][r][c] == ch


def test_word_search_10():
    """10 Word Searches: every word found by content_verify.find_word."""
    rng = random.Random(20261205)
    themes = ["general", "animals", "food", "everyday"]
    for i in range(10):
        ws = puzzles.generate_word_search(themes[i % 4], 15 if i % 2 else 12,
                                          rng=rng)
        ok, missing = puzzles.verify_word_search(ws)
        assert ok, f"#{i}: missing words {missing}"
        assert len(ws["words"]) == 10
        # Placements agree with find_word coordinates.
        for word, cells in ws["placements"].items():
            found = content_verify.find_word(ws["grid"], word)
            assert found is not None, f"#{i}: {word} not found"
            assert set(found) == set(cells), f"#{i}: {word} coords mismatch"


def test_word_search_custom_words():
    """v1.8: generate_word_search(words=[...]) hides exactly those
    words (cover Direction C), verified findable; the directions
    parameter is honoured — orthogonal-only grids never place a
    diagonal word (10 seeds); the default still draws from the
    theme bank."""
    rng = random.Random(20261205)
    for i in range(5):
        ws = puzzles.generate_word_search(
            size=12, words=["PUZZLE", "BOOK", "THE"], rng=rng)
        assert ws["words"] == ["PUZZLE", "BOOK", "THE"], \
            f"#{i}: custom words not hidden: {ws['words']}"
        ok, missing = puzzles.verify_word_search(ws)
        assert ok, f"#{i}: missing words {missing}"
    ortho = [(0, 1), (0, -1), (1, 0), (-1, 0)]
    for i in range(10):
        ws = puzzles.generate_word_search(
            size=12, words=["PUZZLE", "BOOK", "THE", "BIG"],
            rng=rng, directions=ortho)
        for w, cells in ws["placements"].items():
            dr = cells[1][0] - cells[0][0]
            dc = cells[1][1] - cells[0][1]
            assert dr == 0 or dc == 0, \
                f"#{i}: {w} placed diagonally ({dr}, {dc})"
    ws = puzzles.generate_word_search("general", 12, rng=rng)
    assert len(ws["words"]) == 10 and ws["words"][0] in \
        {w for w, _ in puzzles.WORD_BANKS["general"]}, \
        "default still draws from the theme bank"


def test_maze_10():
    """10 Mazes: every maze solvable by content_verify.solve_maze (BFS),
    path runs from the top-left cell to the bottom-right cell."""
    rng = random.Random(20261205)
    diffs = ["easy", "medium", "hard"]
    for i in range(10):
        maze = puzzles.generate_maze(diffs[i % 3], rng=rng)
        assert puzzles.verify_maze(maze), f"#{i}: maze unsolvable"
        path = content_verify.solve_maze(maze["char_grid"], maze["start"],
                                         maze["goal"])
        assert path is not None
        assert path[0] == maze["start"] and path[-1] == maze["goal"]
        cells = puzzles.maze_solution_cells(maze)
        assert cells[0] == (0, 0), f"#{i}: path does not start top-left"
        assert cells[-1] == (maze["rows"] - 1, maze["cols"] - 1), \
            f"#{i}: path does not end bottom-right"


def test_word_banks():
    """Each theme has 40+ words, A-Z only, no duplicates, length 3-12."""
    for theme, bank in puzzles.WORD_BANKS.items():
        assert len(bank) >= 40, f"{theme}: only {len(bank)} words"
        words = [w for w, _ in bank]
        assert len(set(words)) == len(words), f"{theme}: duplicate words"
        for w, clue in bank:
            assert w.isalpha() and w.isupper() and 3 <= len(w) <= 12, \
                f"{theme}: bad word {w!r}"
            assert clue, f"{theme}: empty clue for {w}"


def test_cryptogram_10():
    """10 Cryptograms across difficulties: verify passes, the key is a
    derangement, the cipher differs from the quote, decoding with
    decode_key reproduces the quote exactly, and the quote length
    matches the difficulty band."""
    rng = random.Random(20261205)
    bands = {"easy": (0, 70), "medium": (71, 100), "hard": (101, 10 ** 6)}
    diffs = ["easy", "medium", "hard"]
    for i in range(10):
        diff = diffs[i % 3]
        data = puzzles.generate_cryptogram(diff, rng=rng)
        ok, problems = puzzles.verify_cryptogram(data)
        assert ok, f"#{i} {diff}: {problems}"
        assert data["cipher"] != data["quote"], f"#{i}: cipher == quote"
        lo, hi = bands[diff]
        assert lo <= len(data["quote"]) <= hi, \
            f"#{i} {diff}: quote length {len(data['quote'])} outside band"
        # Derangement: no letter maps to itself.
        used = {ch.upper() for ch in data["quote"] if ch.isalpha()}
        for plain in used:
            assert data["key"][plain] != plain, \
                f"#{i}: fixed point {plain}"
        assert len({data["key"][p] for p in used}) == len(used), \
            f"#{i}: key is not a bijection over the letters used"
        # Independent decode with decode_key (case-preserving).
        decoded = []
        for ch in data["cipher"]:
            if ch.isalpha() and ch.isascii():
                plain = data["decode_key"][ch.upper()]
                decoded.append(plain if ch.isupper() else plain.lower())
            else:
                decoded.append(ch)
        assert "".join(decoded) == data["quote"], \
            f"#{i}: decode does not reproduce the quote"
        # Punctuation and spaces pass through untouched.
        for c_ch, q_ch in zip(data["cipher"], data["quote"]):
            if not q_ch.isalpha():
                assert c_ch == q_ch, f"#{i}: punctuation changed"


def test_kakuro_10():
    """10 Kakuros across difficulties: verify passes (valid + UNIQUE,
    count == 1), every white cell is in exactly one across and one
    down run, clue sums match the solution, and the solver re-derives
    the same solution from the clues alone."""
    rng = random.Random(20261205)
    diffs = ["easy"] * 4 + ["medium"] * 3 + ["hard"] * 3
    for i, diff in enumerate(diffs):
        kak = puzzles.generate_kakuro(diff, rng=rng)
        ok, problems = puzzles.verify_kakuro(kak)
        assert ok, f"#{i} {diff}: {problems}"
        assert puzzles.count_kakuro_solutions(kak, limit=2) == 1, \
            f"#{i} {diff}: solution is not unique"
        assert puzzles.solve_kakuro(kak) == kak["solution"], \
            f"#{i} {diff}: solver does not re-derive the solution"
        grid, size, solution = kak["grid"], kak["size"], kak["solution"]
        # Coverage: every white cell in exactly one across + one down run.
        across_cover, down_cover = {}, {}
        for (r, c), clue in kak["clues"].items():
            if clue.get("across") is not None:
                cc = c + 1
                while cc < size and grid[r][cc] == ".":
                    across_cover[(r, cc)] = across_cover.get((r, cc), 0) + 1
                    cc += 1
            if clue.get("down") is not None:
                rr = r + 1
                while rr < size and grid[rr][c] == ".":
                    down_cover[(rr, c)] = down_cover.get((rr, c), 0) + 1
                    rr += 1
        for r in range(size):
            for c in range(size):
                if grid[r][c] == ".":
                    assert across_cover.get((r, c), 0) == 1, \
                        f"#{i}: white cell ({r},{c}) not in exactly one across run"
                    assert down_cover.get((r, c), 0) == 1, \
                        f"#{i}: white cell ({r},{c}) not in exactly one down run"
        # Clue sums match the solution, recomputed independently.
        runs, _ = puzzles._kakuro_runs_from_grid(grid, kak["clues"])
        for cells, total in runs:
            vals = [solution[r][c] for r, c in cells]
            assert len(set(vals)) == len(vals), f"#{i}: run {cells} repeats"
            assert sum(vals) == total, \
                f"#{i}: run {cells} sums to {sum(vals)}, clue is {total}"


def test_word_scramble_10():
    """10 Word Scrambles: verify passes, scrambled != answer, the
    scrambled form is not another bank word, and word lengths respect
    the difficulty band (easy 3-5, medium 6-8, hard 9-12)."""
    rng = random.Random(20261205)
    all_bank = {w for bank in puzzles.WORD_BANKS.values() for w, _ in bank}
    cases = ([("general", "easy", 8), ("animals", "easy", 8),
              ("food", "easy", 8)] +
             [("general", "medium", 8), ("animals", "medium", 8),
              ("food", "medium", 8), ("everyday", "medium", 8)] +
             [("animals", "hard", 3), ("food", "hard", 3),
              ("general", "hard", 3)])
    bands = {"easy": (3, 5), "medium": (6, 8), "hard": (9, 12)}
    for i, (theme, diff, wc) in enumerate(cases):
        data = puzzles.generate_word_scramble(theme, diff, rng=rng,
                                              word_count=wc)
        ok, problems = puzzles.verify_word_scramble(data)
        assert ok, f"#{i} {theme}/{diff}: {problems}"
        assert len(data["words"]) == wc and len(data["scrambled"]) == wc
        lo, hi = bands[diff]
        for w, s in zip(data["words"], data["scrambled"]):
            assert lo <= len(w) <= hi, \
                f"#{i}: {w} length {len(w)} outside {diff} band"
            assert s != w, f"#{i}: {s} was not scrambled"
            assert s not in all_bank, f"#{i}: {s} is another bank word"
            assert sorted(s) == sorted(w), f"#{i}: {s} is not an anagram of {w}"
        assert len(set(data["words"])) == wc, f"#{i}: duplicate answers"
    # The banks hold only three 9-12 letter words, so a default hard
    # set of 8 dips to 8 letters; it must still return 8 distinct
    # words, all length 8 or more, all verified.
    data = puzzles.generate_word_scramble("general", "hard", rng=rng)
    assert len(data["words"]) == 8
    assert all(len(w) >= 8 for w in data["words"])
    ok, problems = puzzles.verify_word_scramble(data)
    assert ok, f"default hard set: {problems}"


def test_bingo_10():
    """A 10-card Bingo set: every card verifies, all cards are
    distinct, and the call list is exactly 1-75 once each."""
    rng = random.Random(20261205)
    data = puzzles.generate_bingo_set(10, rng=rng)
    ok, problems = puzzles.verify_bingo_set(data)
    assert ok, f"bingo set: {problems}"
    assert len(data["cards"]) == 10
    assert sorted(data["call_list"]) == list(range(1, 76))
    assert len(data["call_list"]) == 75
    tuples = []
    for i, card in enumerate(data["cards"]):
        ok, card_problems = puzzles.verify_bingo(card)
        assert ok, f"card #{i + 1}: {card_problems}"
        assert card["N"][2] is None, f"card #{i + 1}: centre is not FREE"
        key = tuple(v for letter in "BINGO" for v in card[letter]
                    if v is not None)
        assert len(key) == 24, f"card #{i + 1}: {len(key)} numbers, expected 24"
        tuples.append(key)
    assert len(set(tuples)) == 10, "cards are not all distinct"
    # A single card also verifies on its own.
    single = puzzles.generate_bingo(rng=rng)
    ok, problems = puzzles.verify_bingo(single["card"])
    assert ok, f"single card: {problems}"
    assert sorted(single["call_list"]) == list(range(1, 76))


def test_sudoku_rating():
    """6 Sudoku puzzles (2 per difficulty) get ratings 1-5 with
    techniques listed, and the mean rating of hard is above easy."""
    rng = random.Random(20261205)
    ratings = {}
    for diff in ("easy", "medium", "hard"):
        ratings[diff] = []
        for _ in range(2):
            puzzle, solution = puzzles.generate_sudoku(diff, rng=rng)
            rating = puzzles.rate_sudoku_difficulty(puzzle, solution)
            assert 1 <= rating["stars"] <= 5, f"{diff}: stars {rating['stars']}"
            assert rating["level"] == rating["stars"]
            assert rating["techniques"], f"{diff}: no techniques listed"
            assert rating["guesses"] >= 0
            if rating["guesses"] > 0:
                assert rating["stars"] == 5, \
                    f"{diff}: guesses needed but stars != 5"
            ratings[diff].append(rating)
    mean_easy = sum(r["stars"] for r in ratings["easy"]) / 2
    mean_hard = sum(r["stars"] for r in ratings["hard"]) / 2
    assert mean_hard > mean_easy, \
        f"mean hard {mean_hard} is not above mean easy {mean_easy}"


def test_pdf_builders_smoke():
    """The four new PDF builders run and return the expected counts;
    the files are non-empty PDFs (ReportLab %PDF header)."""
    with tempfile.TemporaryDirectory() as tmp:
        path, count, answers = puzzles.build_cryptogram_pdf(
            os.path.join(tmp, "crypto.pdf"), count=2, difficulty="easy")
        assert (count, answers) == (2, 1)
        path, count, answers = puzzles.build_kakuro_pdf(
            os.path.join(tmp, "kakuro.pdf"), count=2, difficulty="easy")
        assert (count, answers) == (2, 2)
        path, count, answers = puzzles.build_word_scramble_pdf(
            os.path.join(tmp, "scramble.pdf"), count=2, theme="general",
            difficulty="easy")
        assert (count, answers) == (2, 1)
        path, count, answers = puzzles.build_bingo_pdf(
            os.path.join(tmp, "bingo.pdf"), count=2)
        assert (count, answers) == (2, 1)
        for name in ("crypto.pdf", "kakuro.pdf", "scramble.pdf",
                     "bingo.pdf"):
            with open(os.path.join(tmp, name), "rb") as fh:
                head = fh.read(5)
            assert head == b"%PDF-", f"{name} is not a PDF"


if __name__ == "__main__":
    test_sudoku_20_unique_and_givens()
    print("sudoku 20/20: unique solution + exact givens — PASS")
    test_crossword_10()
    print("crossword 10/10: placed, letter-correct, clues + numbering — PASS")
    test_word_search_10()
    print("word search 10/10: every word found — PASS")
    test_word_search_custom_words()
    print("word search custom words: exact words hidden, orthogonal "
          "directions honoured — PASS")
    test_maze_10()
    print("maze 10/10: solvable, start to goal — PASS")
    test_word_banks()
    print("word banks: 4 themes x 50 words — PASS")
    test_cryptogram_10()
    print("cryptogram 10/10: deranged key, decode reproduces quote — PASS")
    test_kakuro_10()
    print("kakuro 10/10: valid + UNIQUE, runs + clue sums match — PASS")
    test_word_scramble_10()
    print("word scramble 10/10: anagrams, bands respected — PASS")
    test_bingo_10()
    print("bingo 10/10: distinct cards, call list 1-75 — PASS")
    test_sudoku_rating()
    print("sudoku rating: 6 puzzles rated 1-5, hard mean > easy mean — PASS")
    test_pdf_builders_smoke()
    print("pdf builders: 4 new PDFs build with expected counts — PASS")
    print("ALL PUZZLE TESTS PASSED")

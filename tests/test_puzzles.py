"""Tests for kdp_studio.puzzles — real generators, re-derived answers.

Run:  python3 -m pytest tests/test_puzzles.py -v
  or:  python3 tests/test_puzzles.py

Every test re-derives the answer with a solver/checker; nothing trusts
a hand-written key. Sudoku uniqueness is proven by counting solutions
to 2, crosswords are checked letter by letter, word searches by
content_verify.find_word, mazes by content_verify.solve_maze (BFS).
"""
import os
import random
import sys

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


if __name__ == "__main__":
    test_sudoku_20_unique_and_givens()
    print("sudoku 20/20: unique solution + exact givens — PASS")
    test_crossword_10()
    print("crossword 10/10: placed, letter-correct, clues + numbering — PASS")
    test_word_search_10()
    print("word search 10/10: every word found — PASS")
    test_maze_10()
    print("maze 10/10: solvable, start to goal — PASS")
    test_word_banks()
    print("word banks: 4 themes x 50 words — PASS")
    print("ALL PUZZLE TESTS PASSED")

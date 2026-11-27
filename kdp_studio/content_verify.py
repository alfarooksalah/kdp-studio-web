"""KDP Studio — content verification helpers.

Generic, book-independent checkers for the puzzles that go into activity
books. Every checker returns True/False (or a count) and never trusts a
hand-written answer key — it re-derives the answer. Adapted from the
verification approach used on the PLAYFULINK Dinosaur book (mazes 20/20,
word searches 80/80) and the Detective Academy book (124 checks, 0 failed).
"""
from collections import deque
import itertools


def solve_maze(grid, start, goal):
    """BFS maze solver. grid: list of strings ('#'=wall, '.'=open).
    Returns the path as a list of (row, col), or None if unsolvable."""
    rows, cols = len(grid), len(grid[0])
    seen = {start}
    q = deque([(start, [start])])
    while q:
        (r, c), path = q.popleft()
        if (r, c) == goal:
            return path
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if (0 <= nr < rows and 0 <= nc < cols
                    and grid[nr][nc] != "#" and (nr, nc) not in seen):
                seen.add((nr, nc))
                q.append(((nr, nc), path + [(nr, nc)]))
    return None


def find_word(grid, word):
    """Find a word in a word-search grid (8 directions). Returns the list
    of (row, col) cells, or None."""
    rows, cols = len(grid), len(grid[0])
    word = word.upper()
    for r in range(rows):
        for c in range(cols):
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0),
                           (1, 1), (1, -1), (-1, 1), (-1, -1)):
                cells = []
                for k, ch in enumerate(word):
                    nr, nc = r + dr * k, c + dc * k
                    if not (0 <= nr < rows and 0 <= nc < cols):
                        break
                    if grid[nr][nc].upper() != ch:
                        break
                    cells.append((nr, nc))
                else:
                    return cells
    return None


def check_word_search(grid, words):
    """Returns (found, missing): every word must be findable."""
    found, missing = [], []
    for w in words:
        (found if find_word(grid, w) else missing).append(w)
    return found, missing


def count_spot_differences(img_a, img_b):
    """Count differing regions between two same-size images (PIL Images).
    Returns the number of connected difference regions."""
    import numpy as np
    a = np.asarray(img_a.convert("RGB")).astype(int)
    b = np.asarray(img_b.convert("RGB")).astype(int)
    diff = (np.abs(a - b).max(axis=2) > 30)
    # connected components (4-connectivity), simple BFS over the mask
    h, w = diff.shape
    seen = np.zeros_like(diff, dtype=bool)
    regions = 0
    for y in range(h):
        for x in range(w):
            if diff[y, x] and not seen[y, x]:
                regions += 1
                q = deque([(y, x)])
                seen[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx),
                                   (cy, cx - 1), (cy, cx + 1)):
                        if (0 <= ny < h and 0 <= nx < w
                                and diff[ny, nx] and not seen[ny, nx]):
                            seen[ny, nx] = True
                            q.append((ny, nx))
    return regions


def count_logic_solutions(variables, domains, constraints):
    """Brute-force a small logic puzzle. variables: names; domains: dict
    name -> possible values; constraints: list of callables taking an
    assignment dict and returning bool. Returns the number of solutions
    (cap the search at 2 — we only need to know 'exactly one' vs not)."""
    count = 0
    names = list(variables)
    for combo in itertools.product(*(domains[n] for n in names)):
        assign = dict(zip(names, combo))
        if all(c(assign) for c in constraints):
            count += 1
            if count > 1:
                return count
    return count


def check_matching(left_items, right_items, correct_pairs):
    """Validate a matching puzzle: every left item has exactly one correct
    right item, no duplicates, and the printed order is shuffled (no
    left[i] sitting directly across from its correct right[i])."""
    if len(left_items) != len(right_items):
        return False, "left/right counts differ"
    if len(set(correct_pairs)) != len(correct_pairs):
        return False, "duplicate correct pairs"
    if set(left_items) != {p[0] for p in correct_pairs}:
        return False, "a left item has no correct pair"
    if set(right_items) != {p[1] for p in correct_pairs}:
        return False, "a right item has no correct pair"
    straight = sum(1 for i, (l, r) in enumerate(zip(left_items, right_items))
                   if (l, r) in correct_pairs)
    if straight:
        return False, f"{straight} pair(s) printed straight across"
    return True, "OK"


def decode_substitution(encoded, key):
    """Decode a simple substitution cipher. key: dict cipher->plain."""
    return "".join(key.get(ch, ch) for ch in encoded)


def check_case_single_culprit(suspects, clues):
    """Fair-play case check. suspects: names; clues: list of callables
    suspect -> bool (True = suspect matches this clue). Returns the list
    of suspects matching ALL clues — must be exactly one."""
    return [s for s in suspects if all(c(s) for c in clues)]

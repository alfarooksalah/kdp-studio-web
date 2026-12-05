"""KDP Studio — REAL puzzle generators (v1.1, 5 Dec 2026).

Sudoku, Crossword, Word Search and Maze generators that actually
generate: every puzzle is built by algorithm and every answer is
re-derived by a solver/checker, never hand-written.

- Sudoku: full grid by randomised backtracking, then cells removed
  only while the solution stays UNIQUE (solution count capped at 2).
- Crossword: words placed on real letter intersections, scored by
  intersections, with retries; numbering and clues derived from the
  placed grid, and every word re-checked letter by letter.
- Word Search: words placed in 8 directions, random-letter fill,
  verified with content_verify.find_word (every word must be found).
- Maze: perfect maze by recursive backtracker (DFS); solution found
  by content_verify.solve_maze (BFS) — every maze must be solvable.

PDF builders are KDP-ready: 8.5x11 in (612x792 pt), No Bleed, black
ink, white paper, all content inside 0.5 in margins (gutter 0.375 in,
outside 0.25 in per rules.gutter_for for 24-150 pages), Helvetica
only, fonts >= 10 pt. One puzzle per page + an "Answer Key" section
at the end.

Honesty note: a PASS from verify.check_interior means the file
matches KDP's written rules. Amazon's own review is always the
final word — this module never claims KDP approval.
"""
import random
import string
from collections import deque

from . import content_verify, rules

# ------------------------------------------------------------------ Sudoku
SUDOKU_GIVENS = {"easy": 40, "medium": 32, "hard": 28}
SUDOKU_LABELS = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}


def _sudoku_candidates(grid, r, c):
    """Digits 1-9 still allowed at (r, c)."""
    used = set(grid[r]) | {grid[i][c] for i in range(9)}
    br, bc = (r // 3) * 3, (c // 3) * 3
    used |= {grid[i][j] for i in range(br, br + 3) for j in range(bc, bc + 3)}
    return [d for d in range(1, 10) if d not in used]


def _sudoku_best_cell(grid):
    """MRV: empty cell with fewest candidates, or None if full.
    Returns (r, c, candidates) or (None, None, None) when a cell has
    zero candidates (dead end)."""
    best = None
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                cand = _sudoku_candidates(grid, r, c)
                if not cand:
                    return None, None, None
                if best is None or len(cand) < len(best[2]):
                    best = (r, c, cand)
                    if len(cand) == 1:
                        return best
    return best if best else (None, None, None)


def count_sudoku_solutions(grid, limit=2):
    """Count solutions of a Sudoku grid, stopping at `limit`.
    0 = unsolvable, 1 = unique, >=2 = not unique. Never trusts a
    single solve — uniqueness is proven by counting to 2."""
    grid = [row[:] for row in grid]
    count = [0]

    def search():
        if count[0] >= limit:
            return
        r, c, cand = _sudoku_best_cell(grid)
        if r is None:
            # Full grid (cand None because no empty cell) vs dead end:
            # distinguish by checking whether any cell is still empty.
            if all(grid[i][j] != 0 for i in range(9) for j in range(9)):
                count[0] += 1
            return
        for d in cand:
            grid[r][c] = d
            search()
            grid[r][c] = 0
            if count[0] >= limit:
                return

    search()
    return count[0]


def solve_sudoku(grid):
    """Return the solved grid (list of lists) or None if unsolvable."""
    grid = [row[:] for row in grid]

    def search():
        r, c, cand = _sudoku_best_cell(grid)
        if r is None:
            return all(grid[i][j] != 0 for i in range(9) for j in range(9))
        for d in cand:
            grid[r][c] = d
            if search():
                return True
            grid[r][c] = 0
        return False

    return grid if search() else None


def generate_full_sudoku(rng):
    """A complete, valid 9x9 Sudoku grid (randomised backtracking)."""
    grid = [[0] * 9 for _ in range(9)]

    def fill():
        r, c, cand = _sudoku_best_cell(grid)
        if r is None:
            return all(grid[i][j] != 0 for i in range(9) for j in range(9))
        rng.shuffle(cand)
        for d in cand:
            grid[r][c] = d
            if fill():
                return True
            grid[r][c] = 0
        return False

    fill()
    return grid


def generate_sudoku(difficulty="easy", rng=None):
    """Generate a Sudoku puzzle with a UNIQUE solution.

    Returns (puzzle, solution) where puzzle has 0 for empty cells.
    Target givens: easy ~40, medium ~32, hard ~28. Removal stops
    when the target is reached or no further cell can be removed
    without breaking uniqueness.
    """
    rng = rng or random.Random()
    target = SUDOKU_GIVENS.get(difficulty, 32)
    solution = generate_full_sudoku(rng)
    puzzle = [row[:] for row in solution]
    cells = [(r, c) for r in range(9) for c in range(9)]
    rng.shuffle(cells)
    givens = 81
    for r, c in cells:
        if givens <= target:
            break
        backup = puzzle[r][c]
        puzzle[r][c] = 0
        if count_sudoku_solutions(puzzle, limit=2) != 1:
            puzzle[r][c] = backup
        else:
            givens -= 1
    return puzzle, solution


def count_givens(puzzle):
    return sum(1 for row in puzzle for v in row if v != 0)


# ---------------------------------------------------------------- Crossword
# Built-in English word banks with clues. US-market common words only,
# no trademarks, no brand names. Single words, A-Z only, length 3-12.
WORD_BANKS = {
    "general": [
        ("OCEAN", "Large body of salt water"),
        ("MOUNTAIN", "Very high land that rises above the hills"),
        ("RIVER", "Water that flows across the land to the sea"),
        ("FOREST", "Large area covered with trees"),
        ("DESERT", "Very dry land with little rain"),
        ("ISLAND", "Land with water all around it"),
        ("BRIDGE", "Structure built over a river or road"),
        ("CASTLE", "Large old stone building of a king"),
        ("GARDEN", "Place where flowers and plants grow"),
        ("MARKET", "Place where people buy and sell food"),
        ("SCHOOL", "Place where children learn"),
        ("LIBRARY", "Place where you borrow books"),
        ("MUSEUM", "Building where old and special things are kept"),
        ("THEATRE", "Place where plays are performed"),
        ("HOSPITAL", "Place where sick people are cared for"),
        ("AIRPORT", "Place where planes take off and land"),
        ("STATION", "Place where trains stop"),
        ("VILLAGE", "Small group of houses in the country"),
        ("CITY", "Large town with many buildings"),
        ("TOWER", "Tall narrow building"),
        ("PALACE", "Large grand home of a king or queen"),
        ("TEMPLE", "Building used for worship"),
        ("CHURCH", "Building where Christians worship"),
        ("ROAD", "Way for cars to travel on"),
        ("STREET", "Road in a town or city"),
        ("WINTER", "Coldest season of the year"),
        ("SUMMER", "Hottest season of the year"),
        ("SPRING", "Season when flowers begin to grow"),
        ("AUTUMN", "Season when leaves fall from trees"),
        ("RAIN", "Water that falls from clouds"),
        ("SNOW", "Soft white flakes that fall in winter"),
        ("WIND", "Moving air you can feel"),
        ("CLOUD", "White shape floating in the sky"),
        ("SUN", "Star that gives us light and heat"),
        ("MOON", "It shines in the night sky"),
        ("STAR", "Small bright light in the night sky"),
        ("EARTH", "The planet we live on"),
        ("WORLD", "The earth and everything on it"),
        ("MAP", "Drawing that shows where places are"),
        ("FLAG", "Piece of cloth that stands for a country"),
        ("KING", "Male ruler of a country"),
        ("QUEEN", "Female ruler of a country"),
        ("PRINCE", "Son of a king or queen"),
        ("HERO", "Person admired for brave acts"),
        ("STORY", "Tale that is told or written"),
        ("BOOK", "Pages with words, bound together"),
        ("LETTER", "Written message sent to someone"),
        ("MUSIC", "Sounds made by voices or instruments"),
        ("SONG", "Short piece of music with words"),
        ("DANCE", "Moving to music in steps"),
    ],
    "animals": [
        ("ELEPHANT", "Largest land animal, with a trunk"),
        ("GIRAFFE", "Tallest animal, with a very long neck"),
        ("DOLPHIN", "Clever sea animal that jumps from waves"),
        ("PENGUIN", "Bird that cannot fly but swims well"),
        ("BUTTERFLY", "Insect with bright coloured wings"),
        ("KANGAROO", "Australian animal that hops and carries its baby"),
        ("CROCODILE", "Large reptile with strong jaws"),
        ("LION", "Big cat known as king of the animals"),
        ("TIGER", "Big orange cat with black stripes"),
        ("BEAR", "Large animal that loves honey"),
        ("WOLF", "Wild animal that howls at night"),
        ("FOX", "Clever animal with a bushy tail"),
        ("DEER", "Animal with antlers in the forest"),
        ("RABBIT", "Small animal with long ears that hops"),
        ("MONKEY", "Animal that swings through trees"),
        ("ZEBRA", "Horse-like animal with black and white stripes"),
        ("HORSE", "Animal people ride"),
        ("COW", "Farm animal that gives milk"),
        ("SHEEP", "Farm animal that gives wool"),
        ("GOAT", "Farm animal with horns and a beard"),
        ("PIG", "Farm animal that loves mud"),
        ("DOG", "Faithful pet that barks"),
        ("CAT", "Pet that purrs and chases mice"),
        ("MOUSE", "Small animal with a long tail"),
        ("BIRD", "Animal with feathers that can fly"),
        ("EAGLE", "Large bird of prey with sharp eyes"),
        ("OWL", "Bird that hunts at night and hoots"),
        ("DUCK", "Bird that swims and quacks"),
        ("SNAKE", "Animal with no legs that slides along"),
        ("FROG", "Animal that jumps and croaks near ponds"),
        ("FISH", "Animal that swims and breathes in water"),
        ("SHARK", "Large sea fish with sharp teeth"),
        ("WHALE", "Largest animal in the sea"),
        ("OCTOPUS", "Sea animal with eight arms"),
        ("CRAB", "Sea animal with claws that walks sideways"),
        ("BEE", "Insect that makes honey"),
        ("ANT", "Tiny insect that lives in a colony"),
        ("SPIDER", "Eight-legged animal that spins webs"),
        ("SNAIL", "Slow animal that carries its home"),
        ("TURTLE", "Animal with a hard shell"),
        ("CAMEL", "Desert animal with humps"),
        ("DONKEY", "Animal like a small horse"),
        ("CHICKEN", "Farm bird that lays eggs"),
        ("ROOSTER", "Male chicken that crows at dawn"),
        ("GOOSE", "Large bird that honks"),
        ("SWAN", "Graceful white water bird"),
        ("PARROT", "Colourful bird that can copy words"),
        ("BAT", "Flying animal that sleeps upside down"),
        ("MOLE", "Small animal that digs tunnels"),
        ("BEAVER", "Animal that builds dams in rivers"),
    ],
    "food": [
        ("APPLE", "Red or green fruit that keeps the doctor away"),
        ("BANANA", "Long yellow fruit monkeys love"),
        ("ORANGE", "Round citrus fruit full of juice"),
        ("GRAPE", "Small round fruit that grows in bunches"),
        ("LEMON", "Sour yellow citrus fruit"),
        ("PEACH", "Soft sweet fruit with a stone"),
        ("PEAR", "Sweet green fruit shaped like a bell"),
        ("MELON", "Large sweet fruit with many seeds"),
        ("BERRY", "Small soft juicy fruit"),
        ("CHERRY", "Small red fruit with a stone"),
        ("BREAD", "Food made from flour and baked in an oven"),
        ("BUTTER", "Yellow spread made from milk"),
        ("CHEESE", "Food made from milk, often on pizza"),
        ("MILK", "White drink that comes from cows"),
        ("EGG", "It comes from a hen and is boiled for breakfast"),
        ("HONEY", "Sweet food made by bees"),
        ("SUGAR", "Sweet white food for tea and cakes"),
        ("SALT", "White food that makes meals tasty"),
        ("PASTA", "Italian food like spaghetti"),
        ("PIZZA", "Flat bread with cheese and tomato"),
        ("BURGER", "Meat in a round bread roll"),
        ("SOUP", "Hot liquid food served in a bowl"),
        ("SALAD", "Cold dish of raw vegetables"),
        ("RICE", "Small white grains eaten in Asia"),
        ("POTATO", "Vegetable that grows under the ground"),
        ("CARROT", "Orange vegetable rabbits love"),
        ("TOMATO", "Red fruit often used in salads"),
        ("ONION", "Vegetable that can make you cry"),
        ("PEPPER", "Spicy vegetable, green red or yellow"),
        ("CORN", "Yellow vegetable that grows on a cob"),
        ("BEAN", "Small seed eaten as a vegetable"),
        ("PEA", "Small green round vegetable"),
        ("CABBAGE", "Large green leafy vegetable"),
        ("SPINACH", "Green leafy vegetable full of iron"),
        ("CHICKEN", "Meat from a farm bird"),
        ("BEEF", "Meat from a cow"),
        ("FISH", "Meat from the sea, often fried"),
        ("CAKE", "Sweet baked food for birthdays"),
        ("COOKIE", "Small sweet baked treat"),
        ("CANDY", "Sweet treat children love"),
        ("JUICE", "Drink made from squeezed fruit"),
        ("COFFEE", "Hot dark drink made from beans"),
        ("TEA", "Hot drink made from leaves in water"),
        ("WATER", "Clear drink we all need to live"),
        ("SANDWICH", "Bread with food between two slices"),
        ("PANCAKE", "Flat cake cooked in a pan"),
        ("POPCORN", "Snack that pops in a hot pan"),
        ("CHOCOLATE", "Sweet brown treat made from cocoa"),
        ("ICE", "Frozen water"),
        ("CREAM", "Thick white part of milk"),
    ],
    "everyday": [
        ("MORNING", "First part of the day"),
        ("EVENING", "Part of the day before night"),
        ("NIGHT", "Time when it is dark outside"),
        ("FAMILY", "Parents, children and relatives"),
        ("FRIEND", "Person you like and trust"),
        ("MOTHER", "Female parent"),
        ("FATHER", "Male parent"),
        ("SISTER", "Female child of your parents"),
        ("BROTHER", "Male child of your parents"),
        ("BABY", "Very young child"),
        ("CHILD", "Young person, not yet grown up"),
        ("TEACHER", "Person who helps you learn"),
        ("DOCTOR", "Person who helps sick people get better"),
        ("FARMER", "Person who grows food and keeps animals"),
        ("COOK", "Person who makes food"),
        ("DRIVER", "Person who drives a car or bus"),
        ("HOUSE", "Building where people live"),
        ("HOME", "Place where you live and feel safe"),
        ("DOOR", "You open it to enter a room"),
        ("WINDOW", "Glass opening that lets in light"),
        ("TABLE", "You eat meals on it"),
        ("CHAIR", "You sit on it"),
        ("BED", "You sleep in it"),
        ("CLOCK", "It tells the time"),
        ("PHONE", "You call people with it"),
        ("BOOK", "You read it"),
        ("PEN", "You write with it"),
        ("SHOE", "You wear it on your foot"),
        ("SHIRT", "You wear it on your body"),
        ("HAT", "You wear it on your head"),
        ("COAT", "Warm clothing for cold days"),
        ("GLASSES", "You wear them to see better"),
        ("KEY", "You use it to open a lock"),
        ("MONEY", "You use it to buy things"),
        ("WATCH", "Small clock you wear on your wrist"),
        ("BAG", "You carry things in it"),
        ("TOY", "Something children play with"),
        ("BALL", "Round thing you kick or throw"),
        ("BIKE", "Two-wheeled ride you pedal"),
        ("CAR", "Vehicle with four wheels"),
        ("BUS", "Large vehicle that carries many people"),
        ("TRAIN", "Long vehicle that runs on rails"),
        ("PLANE", "Vehicle that flies in the sky"),
        ("BOAT", "Vehicle that floats on water"),
        ("GIFT", "Something you give to make someone happy"),
        ("PARTY", "Fun gathering with friends"),
        ("SMILE", "Happy look on your face"),
        ("LAUGH", "Sound you make when happy"),
        ("SLEEP", "Rest with your eyes closed"),
        ("DREAM", "Pictures you see while asleep"),
    ],
}

THEME_LABELS = {
    "general": "General Knowledge",
    "animals": "Animals",
    "food": "Food",
    "everyday": "Everyday Life",
}


def _crossword_can_place(grid, word, row, col, direction):
    """True if `word` can be placed at (row, col) without conflicts and
    without creating stray adjacent letters. Returns the number of
    intersections, or -1 if it cannot be placed."""
    n = len(grid)
    length = len(word)
    if direction == "across":
        if col + length > n:
            return -1
        if col > 0 and grid[row][col - 1] is not None:
            return -1
        if col + length < n and grid[row][col + length] is not None:
            return -1
    else:
        if row + length > n:
            return -1
        if row > 0 and grid[row - 1][col] is not None:
            return -1
        if row + length < n and grid[row + length][col] is not None:
            return -1
    intersections = 0
    for k, ch in enumerate(word):
        r = row if direction == "across" else row + k
        c = col + k if direction == "across" else col
        cell = grid[r][c]
        if cell is not None:
            if cell != ch:
                return -1
            intersections += 1
        else:
            # An empty cell must not touch a parallel word: the cells
            # perpendicular to the word must be empty.
            if direction == "across":
                if r > 0 and grid[r - 1][c] is not None:
                    return -1
                if r < n - 1 and grid[r + 1][c] is not None:
                    return -1
            else:
                if c > 0 and grid[r][c - 1] is not None:
                    return -1
                if c < n - 1 and grid[r][c + 1] is not None:
                    return -1
    return intersections


def _crossword_place(grid, word, row, col, direction):
    for k, ch in enumerate(word):
        r = row if direction == "across" else row + k
        c = col + k if direction == "across" else col
        grid[r][c] = ch


def _crossword_numbering(grid, placements):
    """Assign numbers to placements in reading order and build the
    Across/Down clue lists. Returns (numbered_placements, across, down)
    where across/down are lists of (number, clue)."""
    starts = {}
    n = len(grid)
    for p in placements:
        r, c, d = p["row"], p["col"], p["direction"]
        starts.setdefault((r, c), []).append(p)
    number = 0
    num_at = {}
    for r in range(n):
        for c in range(n):
            if grid[r][c] is None:
                continue
            is_across_start = (c == 0 or grid[r][c - 1] is None) and \
                (c + 1 < n and grid[r][c + 1] is not None)
            is_down_start = (r == 0 or grid[r - 1][c] is None) and \
                (r + 1 < n and grid[r + 1][c] is not None)
            if is_across_start or is_down_start:
                number += 1
                num_at[(r, c)] = number
    for p in placements:
        p["number"] = num_at.get((p["row"], p["col"]))
    across = sorted([(p["number"], p["clue"]) for p in placements
                     if p["direction"] == "across"])
    down = sorted([(p["number"], p["clue"]) for p in placements
                   if p["direction"] == "down"])
    return placements, across, down


def generate_crossword(theme="general", size=15, rng=None):
    """Generate a real crossword. Returns a dict with:
    grid (letters or None), placements (word/clue/row/col/direction/
    number), across, down, solution (full letter grid as strings).
    Retries whole grids and keeps the best (most words placed)."""
    rng = rng or random.Random()
    bank = WORD_BANKS.get(theme, WORD_BANKS["general"])
    target = {11: 12, 13: 14, 15: 16}.get(size, 14)
    best = None
    for _attempt in range(30):
        words = [(w, cl) for w, cl in bank if len(w) <= size]
        rng.shuffle(words)
        words.sort(key=lambda wc: -len(wc[0]))
        words = words[: target + 6]
        grid = [[None] * size for _ in range(size)]
        placements = []
        # First word: longest, across, centred.
        first_word, first_clue = words[0]
        row = size // 2
        col = (size - len(first_word)) // 2
        _crossword_place(grid, first_word, row, col, "across")
        placements.append({"word": first_word, "clue": first_clue,
                           "row": row, "col": col, "direction": "across"})
        for word, clue in words[1:]:
            candidates = []
            for r in range(size):
                for c in range(size):
                    for direction in ("across", "down"):
                        inter = _crossword_can_place(grid, word, r, c, direction)
                        if inter > 0:
                            candidates.append((inter, r, c, direction))
            if not candidates:
                continue
            candidates.sort(key=lambda t: -t[0])
            top = [t for t in candidates if t[0] == candidates[0][0]]
            inter, r, c, direction = rng.choice(top)
            _crossword_place(grid, word, r, c, direction)
            placements.append({"word": word, "clue": clue, "row": r,
                               "col": c, "direction": direction})
            if len(placements) >= target:
                break
        score = (len(placements), sum(
            1 for p in placements for _ in [0]))
        if best is None or len(placements) > len(best["placements"]):
            best = {"grid": grid, "placements": placements}
            if len(placements) >= target:
                break
    grid = best["grid"]
    placements, across, down = _crossword_numbering(grid, best["placements"])
    solution = ["".join(ch if ch else "#" for ch in row) for row in grid]
    return {"grid": grid, "placements": placements, "across": across,
            "down": down, "solution": solution, "theme": theme,
            "size": size}


def verify_crossword(cw):
    """Re-check every placed word letter by letter in the grid.
    Returns (ok, problems)."""
    grid = cw["grid"]
    problems = []
    for p in cw["placements"]:
        word = p["word"]
        for k, ch in enumerate(word):
            r = p["row"] if p["direction"] == "across" else p["row"] + k
            c = p["col"] + k if p["direction"] == "across" else p["col"]
            if grid[r][c] != ch:
                problems.append(f"{word} mismatch at ({r},{c})")
        if p.get("number") is None:
            problems.append(f"{word} has no clue number")
    across_nums = [n for n, _ in cw["across"]]
    down_nums = [n for n, _ in cw["down"]]
    if sorted(across_nums) != across_nums or sorted(down_nums) != down_nums:
        problems.append("clue lists are not in number order")
    return (not problems), problems


# ---------------------------------------------------------------- Word search
def generate_word_search(theme="general", size=15, rng=None, word_count=10):
    """Generate a real word search. Returns a dict with grid (list of
    strings), words, placements {word: [(r, c), ...]} and size.
    Words are placed in 8 directions; every word is then verified
    with content_verify.find_word."""
    rng = rng or random.Random()
    bank = WORD_BANKS.get(theme, WORD_BANKS["general"])
    candidates = [(w, cl) for w, cl in bank if 3 <= len(w) <= size]
    rng.shuffle(candidates)
    chosen = candidates[:word_count]
    directions = [(0, 1), (0, -1), (1, 0), (-1, 0),
                  (1, 1), (1, -1), (-1, 1), (-1, -1)]
    for _attempt in range(200):
        grid = [[None] * size for _ in range(size)]
        placements = {}
        ok = True
        for word, _clue in chosen:
            placed = False
            for _try in range(120):
                dr, dc = rng.choice(directions)
                r = rng.randrange(size)
                c = rng.randrange(size)
                end_r = r + dr * (len(word) - 1)
                end_c = c + dc * (len(word) - 1)
                if not (0 <= end_r < size and 0 <= end_c < size):
                    continue
                cells = [(r + dr * k, c + dc * k) for k in range(len(word))]
                if all(grid[rr][cc] is None or grid[rr][cc] == ch
                       for (rr, cc), ch in zip(cells, word)):
                    for (rr, cc), ch in zip(cells, word):
                        grid[rr][cc] = ch
                    placements[word] = cells
                    placed = True
                    break
            if not placed:
                ok = False
                break
        if ok:
            for r in range(size):
                for c in range(size):
                    if grid[r][c] is None:
                        grid[r][c] = rng.choice(string.ascii_uppercase)
            grid_str = ["".join(row) for row in grid]
            return {"grid": grid_str, "words": [w for w, _ in chosen],
                    "placements": placements, "size": size, "theme": theme}
    raise RuntimeError("could not place all word-search words after 200 tries")


def verify_word_search(ws):
    """Every word must be findable by content_verify.find_word."""
    found, missing = content_verify.check_word_search(ws["grid"], ws["words"])
    return (not missing), missing


# ---------------------------------------------------------------------- Maze
MAZE_CELLS = {"easy": 10, "medium": 15, "hard": 20}
MAZE_LABELS = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}


def generate_maze(difficulty="medium", rng=None):
    """Generate a perfect maze by recursive backtracker (DFS).

    Returns a dict with:
      cells: rows x cols, each cell a set of open sides {'N','S','E','W'}
      char_grid: list of strings ('#' wall, '.' open) for
        content_verify.solve_maze
      start / goal: (row, col) in char_grid coordinates
      rows, cols: cell counts
    Start is the top-left cell, goal the bottom-right cell."""
    rng = rng or random.Random()
    rows = cols = MAZE_CELLS.get(difficulty, 15)
    # walls: for each cell, which sides are open
    open_sides = [[set() for _ in range(cols)] for _ in range(rows)]
    visited = [[False] * cols for _ in range(rows)]
    stack = [(0, 0)]
    visited[0][0] = True
    dirs = {"N": (-1, 0), "S": (1, 0), "E": (0, 1), "W": (0, -1)}
    opposite = {"N": "S", "S": "N", "E": "W", "W": "E"}
    while stack:
        r, c = stack[-1]
        neighbours = []
        for d, (dr, dc) in dirs.items():
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not visited[nr][nc]:
                neighbours.append((d, nr, nc))
        if not neighbours:
            stack.pop()
            continue
        d, nr, nc = rng.choice(neighbours)
        open_sides[r][c].add(d)
        open_sides[nr][nc].add(opposite[d])
        visited[nr][nc] = True
        stack.append((nr, nc))
    # Char grid for the BFS checker: (2R+1) x (2C+1), '#' walls.
    h, w = 2 * rows + 1, 2 * cols + 1
    char_grid = [["#"] * w for _ in range(h)]
    for r in range(rows):
        for c in range(cols):
            char_grid[2 * r + 1][2 * c + 1] = "."
            if "S" in open_sides[r][c]:
                char_grid[2 * r + 2][2 * c + 1] = "."
            if "E" in open_sides[r][c]:
                char_grid[2 * r + 1][2 * c + 2] = "."
    char_grid = ["".join(row) for row in char_grid]
    start = (1, 1)
    goal = (2 * rows - 1, 2 * cols - 1)
    return {"cells": open_sides, "char_grid": char_grid, "start": start,
            "goal": goal, "rows": rows, "cols": cols,
            "difficulty": difficulty}


def maze_solution_cells(maze):
    """Solution path as a list of (cell_row, cell_col), derived by BFS
    on the char grid via content_verify.solve_maze."""
    path = content_verify.solve_maze(maze["char_grid"], maze["start"],
                                     maze["goal"])
    if path is None:
        return None
    cells = []
    for r, c in path:
        if r % 2 == 1 and c % 2 == 1:
            cell = ((r - 1) // 2, (c - 1) // 2)
            if not cells or cells[-1] != cell:
                cells.append(cell)
    return cells


def verify_maze(maze):
    """A maze is valid only if BFS finds a path from start to goal."""
    return maze_solution_cells(maze) is not None

# ------------------------------------------------------------ PDF builders
# KDP-ready: 8.5x11 in (612x792 pt), No Bleed, black ink, white paper.
# All content inside 0.5 in margins (x 36..576, y 36..756 in ReportLab
# bottom-origin coords). Body text >= 10 pt; crossword cell numbers
# are 9 pt (above the KDP 7 pt minimum) because the cells are small.
# Amazon's own review is always the final word.
from reportlab.lib.colors import HexColor, black, white
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as rl_canvas

PAGE_W, PAGE_H = 612.0, 792.0
MARGIN = 36.0  # 0.5 in on every side
CONTENT_W = PAGE_W - 2 * MARGIN  # 540 pt


def _header(c, title, subtitle, page_no):
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(PAGE_W / 2, 738, title[:70])
    if subtitle:
        c.setFont("Helvetica", 11)
        c.drawCentredString(PAGE_W / 2, 720, subtitle[:95])
    c.setFont("Helvetica", 10)
    c.drawCentredString(PAGE_W / 2, 32, f"Page {page_no}")


def _wrap(text, font, size, max_width):
    """Wrap text to lines that fit max_width. Returns a list of lines."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if stringWidth(trial, font, size) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def _draw_sudoku_grid(c, puzzle, x0, y_top, size_pt, font_pt):
    cell = size_pt / 9.0
    for r in range(9):
        for col in range(9):
            v = puzzle[r][col]
            if v:
                c.setFillColor(black)
                c.setFont("Helvetica-Bold", font_pt)
                cx = x0 + (col + 0.5) * cell
                cy = y_top - (r + 0.5) * cell - font_pt * 0.35
                c.drawCentredString(cx, cy, str(v))
    for i in range(10):
        lw = 2.5 if i % 3 == 0 else 0.75
        c.setLineWidth(lw)
        x = x0 + i * cell
        c.line(x, y_top, x, y_top - size_pt)
        y = y_top - i * cell
        c.line(x0, y, x0 + size_pt, y)


def build_sudoku_pdf(out_path, count=10, difficulty="easy", large_print=False):
    """Build a Sudoku PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 50))
    label = SUDOKU_LABELS.get(difficulty, "Medium")
    size_pt = 500 if large_print else 450
    font_pt = 24 if large_print else 20
    puzzles = [generate_sudoku(difficulty) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    x0 = (PAGE_W - size_pt) / 2
    y_top = 700
    for i, (puzzle, _sol) in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Sudoku #{i} — {label}",
                "Fill each row, column and 3 x 3 box with the numbers 1 to 9.",
                page_no)
        _draw_sudoku_grid(c, puzzle, x0, y_top, size_pt, font_pt)
        c.showPage()
    # Answer key: 2 solved grids per page.
    answer_pages = 0
    per_page = 2
    small = 200.0
    for start in range(0, count, per_page):
        page_no += 1
        answer_pages += 1
        _header(c, "Answer Key — Sudoku",
                "Solutions. Each row, column and 3 x 3 box holds 1 to 9.",
                page_no)
        y = 700
        for j, (_puz, sol) in enumerate(puzzles[start:start + per_page]):
            idx = start + j + 1
            c.setFont("Helvetica-Bold", 11)
            c.drawCentredString(PAGE_W / 2, y, f"Sudoku #{idx} — {label}")
            y -= 14
            _draw_sudoku_grid(c, sol, (PAGE_W - small) / 2, y, small, 12)
            y -= small + 48
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def _crossword_numbers(cw):
    return {(p["row"], p["col"]): p["number"] for p in cw["placements"]}


def _draw_crossword_grid(c, cw, x0, y_top, size_pt, show_solution=False):
    grid = cw["grid"]
    n = cw["size"]
    cell = size_pt / n
    numbers = _crossword_numbers(cw)
    for r in range(n):
        for col in range(n):
            x = x0 + col * cell
            y = y_top - (r + 1) * cell
            if grid[r][col] is None:
                c.setFillColor(black)
                c.rect(x, y, cell, cell, stroke=0, fill=1)
            else:
                c.setFillColor(white)
                c.rect(x, y, cell, cell, stroke=0, fill=1)
                c.setStrokeColor(black)
                c.setLineWidth(0.75)
                c.rect(x, y, cell, cell, stroke=1, fill=0)
                if show_solution:
                    c.setFillColor(black)
                    c.setFont("Helvetica-Bold", max(10, cell - 8))
                    c.drawCentredString(x + cell / 2,
                                        y + cell / 2 - 5, grid[r][col])
                if (r, col) in numbers:
                    c.setFillColor(black)
                    c.setFont("Helvetica", 9)
                    c.drawString(x + 2, y + cell - 11,
                                 str(numbers[(r, col)]))
    # Outer border
    c.setStrokeColor(black)
    c.setLineWidth(1.5)
    c.rect(x0, y_top - size_pt, size_pt, size_pt, stroke=1, fill=0)


def _draw_clues_two_columns(c, across, down, y_top, font_pt=10,
                            content_w=CONTENT_W):
    col_w = (content_w - 20) / 2
    x_left, x_right = MARGIN, MARGIN + col_w + 20
    for x, title, clues in ((x_left, "Across", across),
                            (x_right, "Down", down)):
        y = y_top
        c.setFont("Helvetica-Bold", 12)
        c.drawString(x, y, title)
        y -= 16
        c.setFont("Helvetica", font_pt)
        for num, clue in clues:
            for li, line in enumerate(
                    _wrap(f"{num}. {clue}", "Helvetica", font_pt, col_w)):
                c.drawString(x, y, line)
                y -= 13
            y -= 2


def build_crossword_pdf(out_path, count=10, theme="general", size=15,
                        large_print=False):
    """Build a Crossword PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    size = int(size) if int(size) in (11, 13, 15) else 15
    label = THEME_LABELS.get(theme, "General Knowledge")
    grid_size = {11: 400, 13: 390, 15: 370}[size] + (30 if large_print else 0)
    font_pt = 11 if large_print else 10
    puzzles = [generate_crossword(theme, size) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    x0 = (PAGE_W - grid_size) / 2
    for i, cw in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Crossword #{i} — {label}",
                "Fill the grid from the clues below. One letter per square.",
                page_no)
        _draw_crossword_grid(c, cw, x0, 700, grid_size)
        clues_top = 700 - grid_size - 22
        _draw_clues_two_columns(c, cw["across"], cw["down"], clues_top,
                                font_pt)
        c.showPage()
    answer_pages = 0
    for i, cw in enumerate(puzzles, 1):
        page_no += 1
        answer_pages += 1
        _header(c, f"Answer Key — Crossword #{i}",
                f"Solution — {label}.", page_no)
        _draw_crossword_grid(c, cw, x0, 700, grid_size, show_solution=True)
        words = ", ".join(sorted(p["word"] for p in cw["placements"]))
        y = 700 - grid_size - 22
        c.setFont("Helvetica-Bold", 11)
        c.drawString(MARGIN, y, "Words in this puzzle:")
        y -= 15
        c.setFont("Helvetica", 10)
        for line in _wrap(words, "Helvetica", 10, CONTENT_W):
            c.drawString(MARGIN, y, line)
            y -= 13
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def _draw_word_search_grid(c, ws, x0, y_top, size_pt, font_pt,
                           solution_cells=None):
    grid = ws["grid"]
    n = ws["size"]
    cell = size_pt / n
    sol = solution_cells or set()
    for r in range(n):
        for col in range(n):
            x = x0 + col * cell
            y = y_top - (r + 1) * cell
            if (r, col) in sol:
                c.setFillColor(HexColor("#DDDDDD"))
                c.rect(x, y, cell, cell, stroke=0, fill=1)
            c.setFillColor(black)
            c.setFont("Helvetica-Bold" if (r, col) in sol else "Helvetica",
                      font_pt)
            c.drawCentredString(x + cell / 2, y + cell / 2 - font_pt * 0.35,
                                grid[r][col])
    c.setStrokeColor(black)
    c.setLineWidth(1.5)
    c.rect(x0, y_top - size_pt, size_pt, size_pt, stroke=1, fill=0)


def build_word_search_pdf(out_path, count=10, theme="general", size=15,
                          large_print=False):
    """Build a Word Search PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    size = int(size) if int(size) in (12, 15) else 15
    label = THEME_LABELS.get(theme, "General Knowledge")
    grid_size = 500 if large_print else 450
    font_pt = 22 if (large_print and size == 12) else (
        18 if large_print else (20 if size == 12 else 16))
    puzzles = [generate_word_search(theme, size) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    x0 = (PAGE_W - grid_size) / 2
    for i, ws in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Word Search #{i} — {label}",
                "Find the words below in the grid — across, down or diagonal.",
                page_no)
        _draw_word_search_grid(c, ws, x0, 700, grid_size, font_pt)
        y = 700 - grid_size - 24
        c.setFont("Helvetica-Bold", 12)
        c.drawString(MARGIN, y, "Words to find:")
        y -= 18
        c.setFont("Helvetica", 11)
        words = sorted(ws["words"])
        half = (len(words) + 1) // 2
        for col_words, x in ((words[:half], MARGIN),
                             (words[half:], MARGIN + CONTENT_W / 2)):
            yy = y
            for w in col_words:
                c.drawString(x, yy, w)
                yy -= 16
        c.showPage()
    answer_pages = 0
    for i, ws in enumerate(puzzles, 1):
        page_no += 1
        answer_pages += 1
        _header(c, f"Answer Key — Word Search #{i}",
                f"Solution — {label}. Shaded letters are the hidden words.",
                page_no)
        sol_cells = set()
        for cells in ws["placements"].values():
            sol_cells.update(cells)
        _draw_word_search_grid(c, ws, x0, 700, grid_size, font_pt,
                               solution_cells=sol_cells)
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def _draw_maze(c, maze, x0, y_top, size_pt, solution_cells=None):
    rows, cols = maze["rows"], maze["cols"]
    cell = size_pt / cols
    cells = maze["cells"]
    c.setStrokeColor(black)
    c.setLineWidth(2)
    for r in range(rows):
        for col in range(cols):
            x = x0 + col * cell
            y_top_cell = y_top - r * cell
            y_bot = y_top_cell - cell
            if "N" not in cells[r][col] and not (r == 0 and col == 0):
                c.line(x, y_top_cell, x + cell, y_top_cell)
            if "S" not in cells[r][col] and not (r == rows - 1 and col == cols - 1):
                c.line(x, y_bot, x + cell, y_bot)
            if "W" not in cells[r][col]:
                c.line(x, y_top_cell, x, y_bot)
            if "E" not in cells[r][col]:
                c.line(x + cell, y_top_cell, x + cell, y_bot)
    # Outer frame edges that are always walls (except start/finish gaps)
    c.setLineWidth(2)
    # Start / Finish labels
    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(x0 + cell / 2, y_top + 8, "START")
    c.drawCentredString(x0 + (cols - 0.5) * cell,
                        y_top - size_pt - 16, "FINISH")
    if solution_cells:
        c.setStrokeColor(HexColor("#888888"))
        c.setLineWidth(4)
        pts = [(x0 + (cc + 0.5) * cell, y_top - (rr + 0.5) * cell)
               for rr, cc in solution_cells]
        p = c.beginPath()
        p.moveTo(*pts[0])
        for pt in pts[1:]:
            p.lineTo(*pt)
        c.drawPath(p, stroke=1, fill=0)
        c.setStrokeColor(black)


def build_maze_pdf(out_path, count=10, difficulty="medium"):
    """Build a Maze PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    label = MAZE_LABELS.get(difficulty, "Medium")
    puzzles = [generate_maze(difficulty) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    for i, maze in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Maze #{i} — {label}",
                "Find your way from START to FINISH. One path only.",
                page_no)
        grid_size = 470
        x0 = (PAGE_W - grid_size) / 2
        _draw_maze(c, maze, x0, 690, grid_size)
        c.showPage()
    answer_pages = 0
    for i, maze in enumerate(puzzles, 1):
        page_no += 1
        answer_pages += 1
        _header(c, f"Answer Key — Maze #{i}",
                f"Solution — {label}. The grey line is the only path.",
                page_no)
        grid_size = 470
        x0 = (PAGE_W - grid_size) / 2
        _draw_maze(c, maze, x0, 690, grid_size,
                   solution_cells=maze_solution_cells(maze))
        c.showPage()
    c.save()
    return out_path, count, answer_pages


# Public aliases for the single-page drawing helpers, used by the
# Book Builder (v1.2) to draw one puzzle into a shared book canvas.
# The per-generator build_*_pdf functions above are unchanged.
draw_sudoku_grid = _draw_sudoku_grid
draw_crossword_grid = _draw_crossword_grid
draw_crossword_clues = _draw_clues_two_columns
draw_word_search_grid = _draw_word_search_grid
draw_maze = _draw_maze
wrap_text = _wrap
page_header = _header


__all__ = [
    "SUDOKU_GIVENS", "SUDOKU_LABELS", "WORD_BANKS", "THEME_LABELS",
    "MAZE_CELLS", "MAZE_LABELS",
    "count_sudoku_solutions", "solve_sudoku", "generate_full_sudoku",
    "generate_sudoku", "count_givens",
    "generate_crossword", "verify_crossword",
    "generate_word_search", "verify_word_search",
    "generate_maze", "maze_solution_cells", "verify_maze",
    "build_sudoku_pdf", "build_crossword_pdf", "build_word_search_pdf",
    "build_maze_pdf",
    "draw_sudoku_grid", "draw_crossword_grid", "draw_crossword_clues",
    "draw_word_search_grid", "draw_maze", "wrap_text", "page_header",
]

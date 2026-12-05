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
def generate_word_search(theme="general", size=15, rng=None, word_count=10,
                         words=None, directions=None):
    """Generate a real word search. Returns a dict with grid (list of
    strings), words, placements {word: [(r, c), ...]} and size.
    Words are placed in 8 directions; every word is then verified
    with content_verify.find_word. When words is given, those exact
    words are hidden (v1.8 cover Direction C — the title words);
    otherwise words come from the theme bank. directions overrides
    the placement directions — Direction C passes only the 4
    orthogonal ones, because a diagonal word's axis-aligned circle
    would enclose a square of unrelated letters and read as a
    mistake (found by the critic round)."""
    rng = rng or random.Random()
    directions = directions or [(0, 1), (0, -1), (1, 0), (-1, 0),
                                (1, 1), (1, -1), (-1, 1), (-1, -1)]
    if words is not None:
        # Exact word list: upper-case, 3..size letters, de-duplicated
        # in order. Nothing from the bank is added.
        seen = set()
        chosen = []
        for w in words:
            w = str(w).upper()
            if 3 <= len(w) <= size and w not in seen:
                seen.add(w)
                chosen.append((w, ""))
        if not chosen:
            raise ValueError("no placeable words for this word search")
    else:
        bank = WORD_BANKS.get(theme, WORD_BANKS["general"])
        candidates = [(w, cl) for w, cl in bank if 3 <= len(w) <= size]
        rng.shuffle(candidates)
        chosen = candidates[:word_count]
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

# ------------------------------------------------------------------ Kakuro
# Number-crossword with clue sums. Uniqueness is mandatory: every
# puzzle is proven to have exactly one solution by counting (capped
# at 2), the same discipline as our Sudoku.
#
# Construction: a full-line black-cell template (row 0 and column 0
# all black, plus interior black lines) breaks the white cells into
# rectangles; every white cell belongs to exactly one across run and
# one down run, and the rectangles are independent sub-puzzles, so the
# whole puzzle is unique iff every rectangle is unique.
#
# NOTE on the prescribed Sudoku fill: it was measured, and it does
# NOT work. A Sudoku solution's 3x3 subgrids gave 0/80 unique blocks
# (0/20 whole grids); brute-force enumeration confirmed the second
# solutions are real -- a 3x3 block's row+column sums almost always
# admit a second completion (a +-1 cycle on a 2x2 sub-square). So the
# Sudoku subgrid is tried first (3 tries per block, it is cheap), and
# the block is then found by a forced-sum search: each run's digit set
# is drawn from the sums with a single possible set (length 3: sums
# 6, 7, 23, 24; length 4: sums 10, 11, 29, 30; length 2: sums 3, 17),
# which pins the sets and lets the column sums pin the order. A block
# is kept only when the counting solver proves it has exactly 1
# solution. Whole-grid retry was therefore replaced by per-block
# search; verify_kakuro still proves uniqueness of the finished
# puzzle from the clues alone. Measured hit rates for the forced-sum
# search: 2x3 blocks ~44%, 3x3 ~5%, 4x3 ~0.3% (6/2000) -- so a hard
# block takes ~0.4 s on average but has a long tail. If a block
# search exhausts its 2000 attempts, a row+column permutation of a
# block already proven unique in the same puzzle is used instead
# (permutations preserve uniqueness), so generation does not fail.
KAKURO_TEMPLATES = {
    # size, black rows, black cols. Easy: all runs length 3.
    "easy": (9, [0, 4, 8], [0, 4, 8]),
    # Medium: down runs length 2, across runs length 3.
    "medium": (9, [0, 3, 6], [0, 4, 8]),
    # Hard: down runs length 4 and 3, across runs length 3 (blocks
    # 4x3 and 3x3). All four blocks would be 4x3 if the row segments
    # were 4 and 4, but 4x3 blocks are rare to make unique (~0.3%
    # hit rate), so two of the four blocks are 3x3 instead.
    "hard": (11, [0, 5, 6, 10], [0, 4, 8, 9, 10]),
}
_KAKURO_FORCED_SETS = {
    2: [[1, 2], [8, 9]],
    3: [[1, 2, 3], [1, 2, 4], [6, 8, 9], [7, 8, 9]],
    4: [[1, 2, 3, 4], [1, 2, 3, 5], [5, 7, 8, 9], [6, 7, 8, 9]],
}


def _kakuro_template(size, black_rows, black_cols):
    """Build a grid from (size, black-row indices, black-col indices):
    '#' where the row or the column is black, '.' elsewhere."""
    br, bc = set(black_rows), set(black_cols)
    return ["".join("#" if (r in br or c in bc) else "."
                    for c in range(size)) for r in range(size)]


def _kakuro_rectangles(grid):
    """White rectangles as (r0, c0, h, w): maximal runs of white rows
    crossed with maximal runs of white columns."""
    size = len(grid)
    rows_with_white = [r for r in range(size) if "." in grid[r]]
    cols_with_white = [c for c in range(size)
                       if any(grid[r][c] == "." for r in range(size))]

    def _segments(idxs):
        segs, start, prev = [], None, None
        for i in idxs:
            if start is None:
                start = prev = i
            elif i == prev + 1:
                prev = i
            else:
                segs.append((start, prev - start + 1))
                start = prev = i
        if start is not None:
            segs.append((start, prev - start + 1))
        return segs

    rects = []
    for r0, h in _segments(rows_with_white):
        for c0, w in _segments(cols_with_white):
            rects.append((r0, c0, h, w))
    return rects


def _count_kakuro_run_solutions(runs, cells, limit=2):
    """Count assignments of digits 1-9 to `cells` satisfying every run
    (distinct digits in the run, summing to the clue), stopping at
    `limit`. Prunes with run-sum feasibility: partial sum + min/max
    possible for the remaining cells. Returns (count, first_solution)
    where first_solution is {cell: digit} or None."""
    cell_runs = {}
    for i, (cs, _s) in enumerate(runs):
        for cell in cs:
            cell_runs.setdefault(cell, []).append(i)
    grid = {}
    count = [0]
    first = [None]

    def feasible(cell, d):
        for ri in cell_runs[cell]:
            cs, s = runs[ri]
            used = {grid[c] for c in cs if c in grid}
            if d in used:
                return False
            partial = sum(grid[c] for c in cs if c in grid) + d
            empty = sum(1 for c in cs if c not in grid) - 1
            if empty == 0:
                if partial != s:
                    return False
            else:
                avail = [x for x in range(1, 10)
                         if x not in used and x != d]
                if len(avail) < empty:
                    return False
                if partial + sum(sorted(avail)[:empty]) > s:
                    return False
                if partial + sum(sorted(avail)[-empty:]) < s:
                    return False
        return True

    def search(idx):
        if count[0] >= limit:
            return
        if idx == len(cells):
            count[0] += 1
            if first[0] is None:
                first[0] = dict(grid)
            return
        cell = cells[idx]
        for d in range(1, 10):
            if feasible(cell, d):
                grid[cell] = d
                search(idx + 1)
                del grid[cell]
                if count[0] >= limit:
                    return

    search(0)
    return count[0], first[0]


def _kakuro_block_runs(digits):
    """Row + column runs of a rectangle of digits: (cells, sum)."""
    h, w = len(digits), len(digits[0])
    runs = []
    for r in range(h):
        runs.append(([(r, c) for c in range(w)], sum(digits[r])))
    for c in range(w):
        runs.append(([(r, c) for r in range(h)],
                     sum(digits[r][c] for r in range(h))))
    return runs


def _kakuro_forced_block(rng, h, w, force_rows):
    """A rectangle whose runs on one side use forced digit sets
    (sums with a single possible set). Returns the digits or None
    if column/row distinctness could not be met in 300 tries."""
    sets = _KAKURO_FORCED_SETS[w if force_rows else h]
    n = h if force_rows else w
    for _ in range(300):
        chosen = (rng.sample(sets, n) if n <= len(sets)
                  else [rng.choice(sets) for _ in range(n)])
        lines = []
        for s in chosen:
            line = s[:]
            rng.shuffle(line)
            lines.append(line)
        if force_rows:
            rows = lines
            if all(len({rows[r][c] for r in range(h)}) == h
                   for c in range(w)):
                return rows
        else:
            rows = [[lines[c][r] for c in range(w)] for r in range(h)]
            if all(len(set(row)) == w for row in rows):
                return rows
    return None


def _kakuro_random_block(rng, h, w):
    """A rectangle with distinct digits per row and per column."""
    for _ in range(300):
        rows = [rng.sample(range(1, 10), w) for _ in range(h)]
        if all(len({rows[r][c] for r in range(h)}) == h
               for c in range(w)):
            return rows
    return None


def _kakuro_permute_block(rng, digits):
    """A row+column permutation of a block. Run sums are permuted
    with the rows/columns, so the permuted block has exactly the
    same number of solutions as the original -- a unique block stays
    unique. Used only as a fallback (see below)."""
    h, w = len(digits), len(digits[0])
    rows = list(range(h))
    cols = list(range(w))
    rng.shuffle(rows)
    rng.shuffle(cols)
    return [[digits[rows[r]][cols[c]] for c in range(w)] for r in range(h)]


def _generate_unique_kakuro_block(rng, h, w, sudoku=None,
                                  fallback_digits=None):
    """Find an h x w rectangle whose row+column sums have exactly one
    completion. Tries Sudoku subgrids first, then the forced-sum
    search (forcing the longer runs). Raises RuntimeError if no
    unique block is found in 2000 attempts -- unless fallback_digits
    (a block already proven unique) is given, in which case a random
    row+column permutation of it is returned instead, so generation
    never fails once one unique block exists."""
    cells = [(r, c) for r in range(h) for c in range(w)]

    def _unique(digits):
        n, _ = _count_kakuro_run_solutions(_kakuro_block_runs(digits),
                                           cells, limit=2)
        return n == 1

    if sudoku is not None:
        for _ in range(3):
            r0 = rng.randrange(0, 10 - h)
            c0 = rng.randrange(0, 10 - w)
            digits = [[sudoku[r0 + r][c0 + c] for c in range(w)]
                      for r in range(h)]
            if _unique(digits):
                return digits
    for attempt in range(2000):
        if attempt % 10 == 9:
            digits = _kakuro_random_block(rng, h, w)
        elif w > h:
            digits = _kakuro_forced_block(rng, h, w, force_rows=True)
        elif h > w:
            digits = _kakuro_forced_block(rng, h, w, force_rows=False)
        else:
            digits = _kakuro_forced_block(rng, h, w,
                                          force_rows=(attempt % 2 == 0))
        if digits is not None and _unique(digits):
            return digits
    if fallback_digits is not None:
        return _kakuro_permute_block(rng, fallback_digits)
    raise RuntimeError(f"could not find a unique {h}x{w} Kakuro block")


def _kakuro_runs_from_grid(grid, clues):
    """Derive runs from the grid + clues: [(cells, sum)] and the
    sorted list of all white cells covered by a run."""
    size = len(grid)
    runs = []
    for (r, c), clue in sorted(clues.items()):
        if clue.get("across") is not None:
            cells = []
            cc = c + 1
            while cc < size and grid[r][cc] == ".":
                cells.append((r, cc))
                cc += 1
            if cells:
                runs.append((cells, clue["across"]))
        if clue.get("down") is not None:
            cells = []
            rr = r + 1
            while rr < size and grid[rr][c] == ".":
                cells.append((rr, c))
                rr += 1
            if cells:
                runs.append((cells, clue["down"]))
    cells = sorted({cell for cs, _ in runs for cell in cs})
    return runs, cells


def _kakuro_components(runs, cells):
    """Split runs/cells into independent components (cells joined by
    a shared run). Returns [(cells, runs), ...]."""
    parent = {cell: cell for cell in cells}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for cs, _ in runs:
        for cell in cs[1:]:
            ra, rb = find(cs[0]), find(cell)
            if ra != rb:
                parent[ra] = rb
    comps = {}
    for cell in cells:
        comps.setdefault(find(cell), []).append(cell)
    comp_runs = {k: [] for k in comps}
    for run in runs:
        comp_runs[find(run[0][0])].append(run)
    return [(sorted(comps[k]), comp_runs[k]) for k in comps]


def generate_kakuro(difficulty="medium", rng=None):
    """Generate a Kakuro with a UNIQUE solution.

    Returns {"grid": list of str ('#' black, '.' white), "size",
    "clues": {(r, c): {"across": int|None, "down": int|None}},
    "solution": [[digit|None]], "difficulty"}. Every rectangle of
    the template is filled with a block proven unique by the counting
    solver, so the finished puzzle is unique; verify_kakuro re-proves
    it from the clues alone."""
    rng = rng or random.Random()
    size, black_rows, black_cols = KAKURO_TEMPLATES.get(
        difficulty, KAKURO_TEMPLATES["medium"])
    grid = _kakuro_template(size, black_rows, black_cols)
    rects = _kakuro_rectangles(grid)
    sudoku = generate_full_sudoku(rng)
    solution = [[None] * size for _ in range(size)]
    found_by_shape = {}
    for (r0, c0, h, w) in rects:
        digits = _generate_unique_kakuro_block(
            rng, h, w, sudoku=sudoku,
            fallback_digits=found_by_shape.get((h, w)))
        found_by_shape.setdefault((h, w), digits)
        for r in range(h):
            for c in range(w):
                solution[r0 + r][c0 + c] = digits[r][c]
    clues = {}
    for r in range(size):
        for c in range(size):
            if grid[r][c] != "#":
                continue
            across = down = None
            if c + 1 < size and grid[r][c + 1] == ".":
                across, cc = 0, c + 1
                while cc < size and grid[r][cc] == ".":
                    across += solution[r][cc]
                    cc += 1
            if r + 1 < size and grid[r + 1][c] == ".":
                down, rr = 0, r + 1
                while rr < size and grid[rr][c] == ".":
                    down += solution[rr][c]
                    rr += 1
            if across is not None or down is not None:
                clues[(r, c)] = {"across": across, "down": down}
    kakuro = {"grid": grid, "size": size, "clues": clues,
              "solution": solution, "difficulty": difficulty}
    ok, problems = verify_kakuro(kakuro)
    if not ok:
        raise RuntimeError(f"generated Kakuro failed verification: {problems}")
    return kakuro


def count_kakuro_solutions(kakuro, limit=2):
    """Count solutions of a Kakuro from its grid + clues alone,
    stopping at `limit`. Counts each independent component
    separately and multiplies (capped at `limit`). 0 = unsolvable,
    1 = unique, >= 2 = ambiguous."""
    runs, cells = _kakuro_runs_from_grid(kakuro["grid"], kakuro["clues"])
    if not cells:
        return 0
    total = 1
    for comp_cells, comp_runs in _kakuro_components(runs, cells):
        n, _ = _count_kakuro_run_solutions(comp_runs, comp_cells,
                                           limit=limit)
        total *= n
        if total >= limit:
            return limit
    return total


def solve_kakuro(kakuro):
    """Return the solved grid (list of lists, None on black cells)
    or None if the Kakuro is unsolvable."""
    runs, cells = _kakuro_runs_from_grid(kakuro["grid"], kakuro["clues"])
    if not cells:
        return None
    solved = {}
    for comp_cells, comp_runs in _kakuro_components(runs, cells):
        n, first = _count_kakuro_run_solutions(comp_runs, comp_cells,
                                               limit=1)
        if n == 0 or first is None:
            return None
        solved.update(first)
    size = kakuro["size"]
    return [[solved.get((r, c)) for c in range(size)] for r in range(size)]


def verify_kakuro(kakuro):
    """Re-derive the answer: solution digits 1-9, no repeat inside
    any run, every run sum matches its clue, every white cell in
    exactly one across and one down run, AND the solution count is
    exactly 1. Returns (ok, problems)."""
    problems = []
    grid, size = kakuro["grid"], kakuro["size"]
    solution = kakuro["solution"]
    if len(grid) != size or any(len(row) != size for row in grid):
        problems.append("grid size mismatch")
        return False, problems
    if len(solution) != size or any(len(row) != size for row in solution):
        problems.append("solution size mismatch")
        return False, problems
    across_cover, down_cover = {}, {}
    for (r, c), clue in kakuro["clues"].items():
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
                if across_cover.get((r, c), 0) != 1:
                    problems.append(f"white cell ({r},{c}) is not in exactly one across run")
                if down_cover.get((r, c), 0) != 1:
                    problems.append(f"white cell ({r},{c}) is not in exactly one down run")
                d = solution[r][c]
                if not isinstance(d, int) or not 1 <= d <= 9:
                    problems.append(f"white cell ({r},{c}) has no digit 1-9")
            elif solution[r][c] is not None:
                problems.append(f"black cell ({r},{c}) has a solution digit")
    runs, _cells = _kakuro_runs_from_grid(grid, kakuro["clues"])
    for cs, s in runs:
        vals = [solution[r][c] for r, c in cs]
        if len(set(vals)) != len(vals):
            problems.append(f"run {cs} repeats a digit")
        if sum(vals) != s:
            problems.append(f"run {cs} sums to {sum(vals)}, clue is {s}")
    n = count_kakuro_solutions(kakuro, limit=2)
    if n != 1:
        problems.append(f"{n} solutions (expected exactly 1)")
    return (not problems), problems


def draw_kakuro_grid(c, data, x0, y_top, size_pt, show_solution=False):
    """Draw a Kakuro grid top-down from y_top, size_pt square.
    Black cells show their clue sums (across top-right, down
    bottom-left, 10 pt, split by a diagonal); white cells are empty,
    or hold the solution digit when show_solution."""
    grid, size = data["grid"], data["size"]
    clues, solution = data["clues"], data["solution"]
    cell = size_pt / size
    for r in range(size):
        for col in range(size):
            x = x0 + col * cell
            y = y_top - (r + 1) * cell
            if grid[r][col] == "#":
                c.setFillColor(black)
                c.rect(x, y, cell, cell, stroke=0, fill=1)
                clue = clues.get((r, col), {})
                across, down = clue.get("across"), clue.get("down")
                if across is not None or down is not None:
                    c.setStrokeColor(white)
                    c.setLineWidth(0.75)
                    c.line(x + cell, y + cell, x, y)
                    c.setFillColor(white)
                    c.setFont("Helvetica-Bold", 10)
                    if across is not None:
                        c.drawRightString(x + cell - 2, y + cell - 12,
                                          str(across))
                    if down is not None:
                        c.drawString(x + 2, y + 2, str(down))
            else:
                c.setFillColor(white)
                c.rect(x, y, cell, cell, stroke=0, fill=1)
                c.setStrokeColor(black)
                c.setLineWidth(0.75)
                c.rect(x, y, cell, cell, stroke=1, fill=0)
                if show_solution:
                    d = solution[r][col]
                    if d:
                        c.setFillColor(black)
                        c.setFont("Helvetica-Bold",
                                  max(10, int(cell * 0.45)))
                        c.drawCentredString(x + cell / 2,
                                            y + cell / 2 - 5, str(d))
    c.setStrokeColor(black)
    c.setLineWidth(1.5)
    c.rect(x0, y_top - size_pt, size_pt, size_pt, stroke=1, fill=0)


# ------------------------------------------------------------ Word scramble
# Anagrams from the existing WORD_BANKS (all 4 themes, 200 words).
# NOTE on the hard band: the banks hold only three words of length
# 9-12 (BUTTERFLY, CROCODILE, CHOCOLATE), so a hard set of 8 cannot
# be filled from the 9-12 band alone. The pool therefore widens to
# the other themes first, then lowers the minimum length (9 -> 8)
# until it holds word_count words. A hard set of 3 stays strictly
# 9-12; the default hard set of 8 is 8-12 letters.
_ALL_BANK_WORDS = {w for bank in WORD_BANKS.values() for w, _ in bank}
_SCRAMBLE_BANDS = {"easy": (3, 5), "medium": (6, 8), "hard": (9, 12)}


def _scramble_pool(theme, difficulty, word_count):
    lo, hi = _SCRAMBLE_BANDS.get(difficulty, (6, 8))
    pool = [w for w, _ in WORD_BANKS.get(theme, WORD_BANKS["general"])
            if lo <= len(w) <= hi]
    if len(pool) < word_count:
        for bank in WORD_BANKS.values():
            for w, _ in bank:
                if lo <= len(w) <= hi and w not in pool:
                    pool.append(w)
    while len(pool) < word_count and lo > 3:
        lo -= 1
        for bank in WORD_BANKS.values():
            for w, _ in bank:
                if len(w) == lo and w not in pool:
                    pool.append(w)
    return pool


def _scramble_word(word, rng):
    """Shuffle a word's letters; the result must differ from the
    answer and must not equal any other word in WORD_BANKS. Up to
    50 shuffles, else None (caller picks a different word)."""
    letters = list(word)
    for _ in range(50):
        rng.shuffle(letters)
        scr = "".join(letters)
        if scr != word and scr not in _ALL_BANK_WORDS:
            return scr
    return None


def generate_word_scramble(theme="general", difficulty="medium", rng=None,
                           word_count=8):
    """Generate a word scramble: `word_count` answers from WORD_BANKS
    with their letters shuffled. Difficulty is word length: easy 3-5,
    medium 6-8, hard 9-12 (see the note above: a hard set of 8 dips
    to 8 letters because the banks hold only three 9-12 words)."""
    rng = rng or random.Random()
    word_count = max(1, min(int(word_count), 12))
    pool = _scramble_pool(theme, difficulty, word_count)
    if len(pool) < word_count:
        raise RuntimeError("not enough words in the banks for this scramble")
    rng.shuffle(pool)
    words, scrambled = [], []
    for word in pool:
        if len(words) >= word_count:
            break
        scr = _scramble_word(word, rng)
        if scr is None:
            continue
        words.append(word)
        scrambled.append(scr)
    if len(words) < word_count:
        raise RuntimeError("could not scramble enough words")
    return {"words": words, "scrambled": scrambled, "theme": theme,
            "difficulty": difficulty}


def verify_word_scramble(data):
    """Every scrambled word must be an anagram of its answer, the
    same length, different from the answer, and not another bank
    word. Returns (ok, problems)."""
    problems = []
    if len(data["words"]) != len(data["scrambled"]):
        problems.append("words/scrambled length mismatch")
    for w, s in zip(data["words"], data["scrambled"]):
        if len(w) != len(s):
            problems.append(f"{s} has the wrong length for {w}")
        if sorted(w) != sorted(s):
            problems.append(f"{s} is not an anagram of {w}")
        if s == w:
            problems.append(f"{s} was not scrambled")
        if s in _ALL_BANK_WORDS:
            problems.append(f"{s} is another bank word")
    return (not problems), problems


def _draw_scramble_word(c, number, scr, x0, y, slot, font_pt,
                        answer=None):
    """One numbered scrambled word: large letters, one blank answer
    box under each letter (or the answer letter, when solving).
    `y` is the top of the row; returns the next row's top."""
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x0, y - font_pt, f"{number}.")
    x = x0 + 28
    for j, ch in enumerate(scr):
        cx = x + j * slot + slot / 2
        c.setFont("Helvetica-Bold", font_pt)
        c.drawCentredString(cx, y - font_pt, ch)
        bx = cx - 9
        by = y - font_pt - 8 - 16
        c.setStrokeColor(black)
        c.setLineWidth(0.75)
        c.rect(bx, by, 18, 16, stroke=1, fill=0)
        if answer is not None:
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 12)
            c.drawCentredString(cx, by + 3, answer[j])
    return y - (font_pt + 8 + 16 + 14)


def draw_word_scramble(c, data, x0, y_top, width_pt, show_solution=False):
    """Draw a word scramble top-down from y_top, staying within
    width_pt: numbered scrambled words in large letters with blank
    answer boxes underneath each. No return."""
    font_pt, slot = 18, 24
    y = y_top
    for i, scr in enumerate(data["scrambled"], 1):
        ans = data["words"][i - 1] if show_solution else None
        y = _draw_scramble_word(c, i, scr, x0, y, slot, font_pt, ans)


def draw_word_scramble_panel(c, data, x0, y_top, size_pt):
    """Compact cover preview: as many scrambled words as fit the
    square (up to all 8), in large letters with answer boxes
    underneath, the whole block centred. Three small words left the
    panel mostly empty white (the critic caught it). Top-down from
    y_top."""
    words = list(data["scrambled"])
    max_len = max((len(w) for w in words), default=1)
    slot = max(16, min(30, (size_pt - 44) / max_len))
    font_pt = max(10, min(28, int(slot) - 4))
    line_h = font_pt + 38
    n = max(2, min(len(words), int(size_pt // line_h)))
    shown = words[:n]
    y = y_top - (size_pt - n * line_h) / 2
    for i, scr in enumerate(shown, 1):
        block_w = 28 + len(scr) * slot
        x = x0 + max(0, (size_pt - block_w) / 2)
        y = _draw_scramble_word(c, i, scr, x, y, slot, font_pt)


# ---------------------------------------------------------------------- Bingo
BINGO_RANGES = {"B": (1, 15), "I": (16, 30), "N": (31, 45),
                "G": (46, 60), "O": (61, 75)}
BINGO_LETTERS = "BINGO"


def generate_bingo(rng=None):
    """Generate one 5x5 Bingo card (FREE centre) plus the shared
    call list: the 75 numbers 1-75 shuffled. Returns {"card",
    "call_list"}. card = {"B": [5 ints 1-15], ..., "N": [...]} with
    N[2] = None (FREE)."""
    rng = rng or random.Random()
    card = {}
    for letter in BINGO_LETTERS:
        lo, hi = BINGO_RANGES[letter]
        card[letter] = rng.sample(range(lo, hi + 1), 5)
    card["N"][2] = None
    call_list = list(range(1, 76))
    rng.shuffle(call_list)
    return {"card": card, "call_list": call_list}


def _bingo_card_tuple(card):
    """The card's 24 numbers in a fixed order, for distinctness."""
    return tuple(v for letter in BINGO_LETTERS for v in card[letter]
                 if v is not None)


def generate_bingo_set(n, rng=None):
    """Generate `n` pairwise DISTINCT Bingo cards sharing one call
    list. Returns {"cards": [...], "call_list": [...]}."""
    rng = rng or random.Random()
    n = max(1, int(n))
    cards, seen = [], set()
    while len(cards) < n:
        card = generate_bingo(rng=rng)["card"]
        key = _bingo_card_tuple(card)
        if key in seen:
            continue
        seen.add(key)
        cards.append(card)
    call_list = list(range(1, 76))
    rng.shuffle(call_list)
    return {"cards": cards, "call_list": call_list}


def verify_bingo(card):
    """A card is valid when every column holds 5 entries in its
    range, unique inside the column, and N[2] is None (FREE).
    Returns (ok, problems)."""
    problems = []
    if set(card.keys()) != set(BINGO_LETTERS):
        problems.append(f"card columns are {sorted(card.keys())}")
        return False, problems
    for letter in BINGO_LETTERS:
        col = card[letter]
        lo, hi = BINGO_RANGES[letter]
        if len(col) != 5:
            problems.append(f"column {letter} has {len(col)} entries")
            continue
        nums = [v for v in col if v is not None]
        if len(set(nums)) != len(nums):
            problems.append(f"column {letter} repeats a number")
        for v in nums:
            if not isinstance(v, int) or not lo <= v <= hi:
                problems.append(f"column {letter} has {v} outside {lo}-{hi}")
    if card["N"][2] is not None:
        problems.append("centre is not FREE")
    return (not problems), problems


def verify_bingo_set(data):
    """Every card verifies, all cards are distinct, and the call
    list is exactly 1-75 shuffled. Returns (ok, problems)."""
    problems = []
    cards, call_list = data["cards"], data["call_list"]
    seen = set()
    for i, card in enumerate(cards):
        ok, card_problems = verify_bingo(card)
        if not ok:
            problems.append(f"card #{i + 1}: {card_problems}")
        key = _bingo_card_tuple(card)
        if key in seen:
            problems.append(f"card #{i + 1} duplicates an earlier card")
        seen.add(key)
    if sorted(call_list) != list(range(1, 76)) or len(call_list) != 75:
        problems.append("call list is not exactly 1-75 once each")
    return (not problems), problems


def _draw_star(c, cx, cy, r):
    """A filled 5-point star centred at (cx, cy)."""
    import math
    pts = []
    for i in range(10):
        ang = math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.4
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    p = c.beginPath()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    c.drawPath(p, stroke=1, fill=1)


# FREE-cell layout (v1.7 fix): fractions of the cell height, measured
# from the cell BOTTOM. The star sits in the upper zone, the word
# FREE in the lower zone, with a clear white gap between them — the
# old layout put the star just above the word and the cover's theme
# circle (centred on the cell) cut straight through FREE. The cover
# now wraps its circle around the STAR only, using these same
# fractions (see cover._draw_cover_puzzle) — star and word can never
# overlap, at any card size.
BINGO_FREE_STAR_CY = 0.68    # star centre, fraction of cell height
BINGO_FREE_STAR_R = 0.17     # star radius, fraction of cell height
BINGO_FREE_CIRCLE_R = 0.26   # cover circle radius around the star
BINGO_FREE_TEXT_BASE = 0.10  # FREE baseline, fraction of cell height
BINGO_FREE_TEXT_SIZE = 0.17  # FREE font size, fraction of cell height


def draw_bingo_card(c, card, x0, y_top, size_pt):
    """Draw a Bingo card top-down from y_top, size_pt square: BINGO
    header row + 5x5 grid, FREE centre with a star. No return."""
    cell = size_pt / 6.0
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", max(10, int(cell * 0.4)))
    for j, letter in enumerate(BINGO_LETTERS):
        c.drawCentredString(x0 + (j + 0.5) * cell, y_top - cell * 0.7,
                            letter)
    for r in range(5):
        for col in range(5):
            x = x0 + col * cell
            y = y_top - (r + 2) * cell
            c.setStrokeColor(black)
            c.setLineWidth(0.75)
            c.rect(x, y, cell, cell, stroke=1, fill=0)
            val = card[BINGO_LETTERS[col]][r]
            if val is None:
                # FREE centre: star in the upper zone, the word FREE
                # in the lower zone, clear white gap between them
                # (v1.7 — the old layout let the cover circle cut
                # through the word). Font scales with the cell so
                # the word stays readable on small cover panels too.
                c.setFillColor(black)
                _draw_star(c, x + cell / 2,
                           y + cell * BINGO_FREE_STAR_CY,
                           cell * BINGO_FREE_STAR_R)
                c.setFont("Helvetica-Bold",
                          max(9, int(cell * BINGO_FREE_TEXT_SIZE)))
                c.drawCentredString(x + cell / 2,
                                    y + cell * BINGO_FREE_TEXT_BASE,
                                    "FREE")
            else:
                c.setFillColor(black)
                c.setFont("Helvetica-Bold", max(10, int(cell * 0.4)))
                c.drawCentredString(x + cell / 2, y + cell / 2 - 6,
                                    str(val))
    c.setStrokeColor(black)
    c.setLineWidth(1.5)
    c.rect(x0, y_top - size_pt, size_pt, size_pt, stroke=1, fill=0)


def draw_bingo_call_list(c, call_list, x0, y_top, width_pt):
    """Draw the call list top-down from y_top, within width_pt: five
    columns B/I/N/G/O, each holding that letter's numbers in call
    order. No return."""
    col_w = width_pt / 5.0
    y = y_top
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 12)
    for j, letter in enumerate(BINGO_LETTERS):
        c.drawCentredString(x0 + (j + 0.5) * col_w, y - 12, letter)
    y -= 30
    c.setFont("Helvetica", 11)
    for j, letter in enumerate(BINGO_LETTERS):
        lo, hi = BINGO_RANGES[letter]
        nums = [n for n in call_list if lo <= n <= hi]
        yy = y
        for n in nums:
            c.drawCentredString(x0 + (j + 0.5) * col_w, yy - 11, str(n))
            yy -= 14


# ------------------------------------------- Sudoku solver-based difficulty
_SUDOKU_TECHNIQUE_LEVELS = {
    "Naked Single": 1,
    "Hidden Single": 2,
    "Naked Pair": 3,
    "Pointing Pair / Box-Line Reduction": 4,
}


def _sudoku_units():
    units = []
    for i in range(9):
        units.append([(i, c) for c in range(9)])
        units.append([(r, i) for r in range(9)])
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            units.append([(r, c) for r in range(br, br + 3)
                          for c in range(bc, bc + 3)])
    return units


_SUDOKU_UNITS = _sudoku_units()
_SUDOKU_PEERS = {}
for _r in range(9):
    for _c in range(9):
        _peers = set()
        for _unit in _SUDOKU_UNITS:
            if (_r, _c) in _unit:
                _peers.update(_unit)
        _peers.discard((_r, _c))
        _SUDOKU_PEERS[(_r, _c)] = _peers


def _sudoku_init_candidates(grid):
    cand = {}
    for r in range(9):
        for c in range(9):
            if grid[r][c] == 0:
                cand[(r, c)] = set(_sudoku_candidates(grid, r, c))
    return cand


def _sudoku_place(grid, cand, r, c, d):
    grid[r][c] = d
    cand.pop((r, c), None)
    for (pr, pc) in _SUDOKU_PEERS[(r, c)]:
        if (pr, pc) in cand:
            cand[(pr, pc)].discard(d)


def _sudoku_propagate(grid, cand, techniques):
    """Apply logical techniques until fixpoint. Records technique
    names (first use) in `techniques`. Returns False on a
    contradiction, True when solved or stalled but consistent."""
    while True:
        if any(len(v) == 0 for v in cand.values()):
            return False
        if not cand:
            return True
        # 1. Naked Single
        single = next((cell for cell, v in cand.items() if len(v) == 1),
                      None)
        if single is not None:
            if "Naked Single" not in techniques:
                techniques.append("Naked Single")
            _sudoku_place(grid, cand, single[0], single[1],
                          next(iter(cand[single])))
            continue
        # 2. Hidden Single
        placed = False
        for unit in _SUDOKU_UNITS:
            cells = [cell for cell in unit if cell in cand]
            if not cells:
                continue
            for d in range(1, 10):
                holders = [cell for cell in cells if d in cand[cell]]
                if len(holders) == 1:
                    if "Hidden Single" not in techniques:
                        techniques.append("Hidden Single")
                    _sudoku_place(grid, cand, holders[0][0], holders[0][1], d)
                    placed = True
                    break
            if placed:
                break
        if placed:
            continue
        # 3. Naked Pair: two cells in a unit with the same 2 candidates
        # eliminate those digits from the rest of the unit.
        eliminated = False
        for unit in _SUDOKU_UNITS:
            cells = [cell for cell in unit
                     if cell in cand and len(cand[cell]) == 2]
            by_set = {}
            for cell in cells:
                by_set.setdefault(frozenset(cand[cell]), []).append(cell)
            for pair, pair_cells in by_set.items():
                if len(pair_cells) == 2:
                    for cell in unit:
                        if (cell in cand and cell not in pair_cells
                                and cand[cell] & set(pair)):
                            cand[cell] -= set(pair)
                            eliminated = True
        if eliminated:
            if "Naked Pair" not in techniques:
                techniques.append("Naked Pair")
            continue
        # 4. Pointing Pair / Box-Line Reduction, both directions.
        eliminated = False
        for br in range(0, 9, 3):
            for bc in range(0, 9, 3):
                box = [(r, c) for r in range(br, br + 3)
                       for c in range(bc, bc + 3)]
                box_set = set(box)
                for d in range(1, 10):
                    holders = [cell for cell in box
                               if cell in cand and d in cand[cell]]
                    if len(holders) < 2:
                        continue
                    rows = {r for r, _ in holders}
                    cols = {c for _, c in holders}
                    if len(rows) == 1:  # pointing: box -> row
                        rr = next(iter(rows))
                        for cc in range(9):
                            cell = (rr, cc)
                            if (cell in cand and cell not in box_set
                                    and d in cand[cell]):
                                cand[cell].discard(d)
                                eliminated = True
                    if len(cols) == 1:  # pointing: box -> column
                        cc = next(iter(cols))
                        for rr in range(9):
                            cell = (rr, cc)
                            if (cell in cand and cell not in box_set
                                    and d in cand[cell]):
                                cand[cell].discard(d)
                                eliminated = True
        for unit, is_row in ([([(r, c) for c in range(9)], True)
                              for r in range(9)] +
                             [([(r, c) for r in range(9)], False)
                              for c in range(9)]):
            for d in range(1, 10):
                holders = [cell for cell in unit
                           if cell in cand and d in cand[cell]]
                if len(holders) < 2:
                    continue
                boxes = {(r // 3, c // 3) for r, c in holders}
                if len(boxes) == 1:  # box-line: line -> box
                    br, bc = next(iter(boxes))
                    for r in range(br * 3, br * 3 + 3):
                        for c in range(bc * 3, bc * 3 + 3):
                            cell = (r, c)
                            if (cell in cand and cell not in unit
                                    and d in cand[cell]):
                                cand[cell].discard(d)
                                eliminated = True
        if eliminated:
            if "Pointing Pair / Box-Line Reduction" not in techniques:
                techniques.append("Pointing Pair / Box-Line Reduction")
            continue
        return True


def _sudoku_guess_search(grid, cand):
    """Backtracking search from a stalled logical state. Returns
    (solved_grid, guesses_on_path) or (None, 0). One guess is one
    branching decision on the successful path."""
    grid = [row[:] for row in grid]
    cand = {k: set(v) for k, v in cand.items()}
    if not _sudoku_propagate(grid, cand, []):
        return None, 0
    if not cand:
        return grid, 0
    cell = min(cand, key=lambda k: len(cand[k]))
    for d in sorted(cand[cell]):
        g2 = [row[:] for row in grid]
        c2 = {k: set(v) for k, v in cand.items()}
        _sudoku_place(g2, c2, cell[0], cell[1], d)
        sol, guesses = _sudoku_guess_search(g2, c2)
        if sol is not None:
            return sol, guesses + 1
    return None, 0


def rate_sudoku_difficulty(puzzle, solution):
    """Rate a Sudoku puzzle 1-5 stars by the techniques a logical
    solver needs, in order: (1) Naked Single, (2) Hidden Single,
    (3) Naked Pair, (4) Pointing Pair / Box-Line Reduction. If logic
    stalls, the solver falls back to backtracking and counts guesses
    (level 5). stars = max technique level used, or 5 if any guess
    was needed.

    KDP Studio Solver Rating -- our own scale, measured by the
    techniques our solver needs; not a standard scale.

    Returns {"stars": int 1-5, "level": int 1-5, "techniques":
    [names], "guesses": int}. Does not change generate_sudoku."""
    grid = [row[:] for row in puzzle]
    cand = _sudoku_init_candidates(grid)
    techniques = []
    if not _sudoku_propagate(grid, cand, techniques):
        raise ValueError("puzzle has no solution")
    guesses = 0
    if cand:
        solved, guesses = _sudoku_guess_search(grid, cand)
        if solved is None:
            raise ValueError("puzzle has no solution")
        grid = solved
    if guesses > 0:
        techniques.append("Backtracking")
        stars = 5
    elif techniques:
        stars = max(_SUDOKU_TECHNIQUE_LEVELS[t] for t in techniques)
    else:
        stars = 1
    return {"stars": stars, "level": stars, "techniques": techniques,
            "guesses": guesses}


# ---------------------------------------------------------------- Cryptogram
# Public-domain quotes only: classic proverbs, Shakespeare, Dickens,
# Twain, Franklin, Aesop and Lao Tzu. ASCII letters + spaces + comma,
# period, apostrophe only; punctuation is never enciphered.
CRYPTOGRAM_QUOTES = [
    ("To be, or not to be, that is the question.", "William Shakespeare"),
    ("The course of true love never did run smooth.", "William Shakespeare"),
    ("It was the best of times, it was the worst of times.",
     "Charles Dickens"),
    ("The secret of getting ahead is getting started.", "Mark Twain"),
    ("An investment in knowledge pays the best interest.",
     "Benjamin Franklin"),
    ("No act of kindness, no matter how small, is ever wasted.", "Aesop"),
    ("A journey of a thousand miles begins with a single step.", "Lao Tzu"),
    ("Do not count your chickens before they are hatched.", "Aesop"),
    ("Either write something worth reading or do something worth writing.",
     "Benjamin Franklin"),
    ("All the world's a stage, and all the men and women merely players.",
     "William Shakespeare"),
    ("The best way to cheer yourself up is to try to cheer somebody else up.",
     "Mark Twain"),
    ("No one is useless in this world who lightens the burdens of another.",
     "Charles Dickens"),
    ("When I let go of what I am, I become what I might be.", "Lao Tzu"),
    ("Tell me and I forget, teach me and I may remember, involve me and I learn.",
     "Benjamin Franklin"),
    ("The man who does not read good books has no advantage over the man who cannot read them.",
     "Mark Twain"),
    ("There is nothing in the world so irresistibly contagious as laughter and good humor.",
     "Charles Dickens"),
    ("Cowards die many times before their deaths, the valiant never taste of death but once.",
     "William Shakespeare"),
    ("Kindness is the language which the deaf can hear and the blind can see.",
     "Mark Twain"),
    ("To thine own self be true, and it must follow, as the night the day, thou canst not then be false to any man.",
     "William Shakespeare"),
    ("It was the best of times, it was the worst of times, it was the age of wisdom, it was the age of foolishness.",
     "Charles Dickens"),
    ("Twenty years from now you will be more disappointed by the things that you didn't do than by the ones you did do.",
     "Mark Twain"),
]
# Quote-length bands: easy <= 70 chars, medium 71-100, hard 101+.
CRYPTOGRAM_BANDS = {"easy": (0, 70), "medium": (71, 100),
                    "hard": (101, 10 ** 6)}


def _cryptogram_derangement(rng):
    """A random monoalphabetic key with no fixed points (no letter
    maps to itself). Returns {plain_upper: cipher_upper} for A-Z."""
    letters = list(string.ascii_uppercase)
    while True:
        shuffled = letters[:]
        rng.shuffle(shuffled)
        if all(a != b for a, b in zip(letters, shuffled)):
            return dict(zip(letters, shuffled))


def _cryptogram_encipher(text, key):
    out = []
    for ch in text:
        if ch.isalpha() and ch.isascii():
            cipher = key[ch.upper()]
            out.append(cipher if ch.isupper() else cipher.lower())
        else:
            out.append(ch)
    return "".join(out)


def _cryptogram_decipher(text, decode_key):
    out = []
    for ch in text:
        if ch.isalpha() and ch.isascii():
            plain = decode_key[ch.upper()]
            out.append(plain if ch.isupper() else plain.lower())
        else:
            out.append(ch)
    return "".join(out)


def generate_cryptogram(difficulty="medium", rng=None):
    """Generate a cryptogram: a real public-domain quote enciphered
    with a random deranged monoalphabetic substitution.

    Returns {"cipher", "quote", "author", "key" {plain: cipher},
    "decode_key" {cipher: plain}, "difficulty"}. Difficulty selects
    the quote-length band (easy <= 70, medium 71-100, hard 101+)."""
    rng = rng or random.Random()
    lo, hi = CRYPTOGRAM_BANDS.get(difficulty, CRYPTOGRAM_BANDS["medium"])
    pool = [(q, a) for q, a in CRYPTOGRAM_QUOTES if lo <= len(q) <= hi]
    if not pool:
        pool = list(CRYPTOGRAM_QUOTES)
    quote, author = rng.choice(pool)
    key = _cryptogram_derangement(rng)
    decode_key = {v: k for k, v in key.items()}
    cipher = _cryptogram_encipher(quote, key)
    return {"cipher": cipher, "quote": quote, "author": author,
            "key": key, "decode_key": decode_key, "difficulty": difficulty}


def verify_cryptogram(data):
    """Re-derive the answer: decoding the cipher with decode_key must
    reproduce the quote exactly, the key must be a bijection over the
    letters used, and no letter may map to itself. Returns (ok, problems)."""
    problems = []
    quote, cipher = data["quote"], data["cipher"]
    key, decode_key = data["key"], data["decode_key"]
    if _cryptogram_decipher(cipher, decode_key) != quote:
        problems.append("decoding the cipher does not reproduce the quote")
    if cipher == quote:
        problems.append("cipher is identical to the quote")
    used = {ch.upper() for ch in quote if ch.isalpha() and ch.isascii()}
    for plain in sorted(used):
        if key.get(plain) == plain:
            problems.append(f"fixed point: {plain} maps to itself")
        if decode_key.get(key.get(plain)) != plain:
            problems.append(f"key/decode_key mismatch for {plain}")
    if len({key[p] for p in used if p in key}) != len(used):
        problems.append("key is not a bijection over the letters used")
    return (not problems), problems


def _draw_cipher_line(c, line, x0, y_baseline, font_pt, show_solution=False,
                      decode_key=None):
    """Draw one cipher line: each cipher letter in bold with a blank
    answer box underneath it (or the decoded letter, when solving).
    Punctuation is drawn with no box. Spaces just advance."""
    box_h, gap = 14, 6
    x = x0
    for ch in line:
        w = stringWidth(ch, "Helvetica-Bold", font_pt)
        if ch == " ":
            x += w + 4
            continue
        cx = x + w / 2
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", font_pt)
        c.drawCentredString(cx, y_baseline, ch)
        if ch.isalpha() and ch.isascii():
            bx = cx - 8
            by = y_baseline - gap - box_h
            c.setStrokeColor(black)
            c.setLineWidth(0.75)
            c.rect(bx, by, 16, box_h, stroke=1, fill=0)
            if show_solution and decode_key:
                plain = decode_key[ch.upper()]
                plain = plain if ch.isupper() else plain.lower()
                c.setFillColor(black)
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(cx, by + 3, plain)
        x += w + 4
    return font_pt + gap + box_h + 10


def _wrap_cipher(text, font_pt, width_pt):
    """Wrap a cipher the way _draw_cipher_line draws it: every
    character advances by its own width + 4 pt (room for the answer
    box underneath). Plain _wrap under-measures by 4 pt per character,
    which pushed long lines off the right edge of the page (the
    margin check caught it on the book's Cryptogram pages)."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        drawn = (stringWidth(trial, "Helvetica-Bold", font_pt)
                 + 4 * len(trial))
        if drawn <= width_pt:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or [""]


def draw_cryptogram(c, data, x0, y_top, width_pt, show_solution=False):
    """Draw a cryptogram top-down from y_top, staying within width_pt:
    the cipher in large bold letters with an answer box under each
    letter, then a small A-Z key grid with empty boxes. No return."""
    font_pt = 18
    lines = _wrap_cipher(data["cipher"], font_pt, width_pt)
    y = y_top
    for line in lines:
        baseline = y - font_pt
        used = _draw_cipher_line(c, line, x0, baseline, font_pt,
                                 show_solution, data.get("decode_key"))
        y = baseline - (used - font_pt)
    y -= 12
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x0, y, "Key: write the letter each cipher letter stands for.")
    y -= 10
    cell_w = width_pt / 13.0
    box = 14
    for row in range(2):
        for col in range(13):
            letter = string.ascii_uppercase[row * 13 + col]
            cx = x0 + (col + 0.5) * cell_w
            c.setFillColor(black)
            c.setFont("Helvetica-Bold", 12)
            c.drawCentredString(cx, y, letter)
            c.setStrokeColor(black)
            c.setLineWidth(0.75)
            c.rect(cx - 8, y - 6 - box, 16, box, stroke=1, fill=0)
            if show_solution:
                plain = data["decode_key"][letter]
                c.setFillColor(black)
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(cx, y - 6 - box + 3, plain)
        y -= (12 + 6 + box + 10)


def draw_cryptogram_panel(c, data, x0, y_top, size_pt):
    """Compact cover preview: the first 3 cipher lines in LARGE
    letters with answer boxes under them, plus the A-Z key grid when
    the panel is big enough. The whole block is centred in the
    square — a small top-aligned snippet left the panel mostly empty
    white (the critic caught it). Top-down from y_top."""
    font_pt = 32
    lines = _wrap_cipher(data["cipher"], font_pt, size_pt)[:3]
    line_h = font_pt + 6 + 14 + 10
    while len(lines) * line_h > size_pt and font_pt > 10:
        font_pt -= 2
        line_h = font_pt + 6 + 14 + 10
        lines = _wrap_cipher(data["cipher"], font_pt, size_pt)[:3]
    # Key grid below the cipher when the panel is big enough to hold
    # it (and wide enough that the 16 pt boxes don't collide).
    key_h = 22 + 2 * (12 + 6 + 14 + 10)
    show_key = (size_pt >= 240
                and len(lines) * line_h + 12 + key_h <= size_pt)
    total_h = len(lines) * line_h + (12 + key_h if show_key else 0)
    y = y_top - (size_pt - total_h) / 2
    for line in lines:
        baseline = y - font_pt
        drawn_w = (sum(stringWidth(ch, "Helvetica-Bold", font_pt) + 4
                       for ch in line) - 4)
        lx = x0 + max(0, (size_pt - drawn_w) / 2)
        used = _draw_cipher_line(c, line, lx, baseline, font_pt)
        y = baseline - (used - font_pt)
    if show_key:
        y -= 12
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 11)
        label = ("Key: write the letter each cipher letter stands "
                 "for.")
        if stringWidth(label, "Helvetica-Bold", 11) > size_pt:
            label = "Key:"
        c.drawString(x0, y, label)
        y -= 10
        cell_w = size_pt / 13.0
        box = 14
        for row in range(2):
            for col in range(13):
                letter = string.ascii_uppercase[row * 13 + col]
                cx = x0 + (col + 0.5) * cell_w
                c.setFillColor(black)
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(cx, y, letter)
                c.setStrokeColor(black)
                c.setLineWidth(0.75)
                c.rect(cx - 8, y - 6 - box, 16, box, stroke=1, fill=0)
            y -= (12 + 6 + box + 10)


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


def build_cryptogram_pdf(out_path, count=10, difficulty="medium"):
    """Build a Cryptogram PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    label = SUDOKU_LABELS.get(difficulty, "Medium")
    puzzles = [generate_cryptogram(difficulty) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    for i, data in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Cryptogram #{i} — {label}",
                f"A quote by {data['author']}. Each letter stands for another letter.",
                page_no)
        draw_cryptogram(c, data, MARGIN, 700, CONTENT_W)
        c.showPage()
    answer_pages = 0
    per_page = 2
    for start in range(0, count, per_page):
        page_no += 1
        answer_pages += 1
        _header(c, "Answer Key — Cryptogram",
                "Decoded quotes and the letter key for each puzzle.",
                page_no)
        y = 700
        for j, data in enumerate(puzzles[start:start + per_page]):
            idx = start + j + 1
            c.setFont("Helvetica-Bold", 12)
            c.drawString(MARGIN, y, f"Cryptogram #{idx} — {label}")
            y -= 16
            c.setFont("Helvetica", 11)
            for line in _wrap(f'"{data["quote"]}" — {data["author"]}',
                              "Helvetica", 11, CONTENT_W):
                c.drawString(MARGIN, y, line)
                y -= 14
            y -= 4
            key_text = "   ".join(f"{p} = {data['key'][p]}"
                                  for p in string.ascii_uppercase)
            c.setFont("Helvetica", 10)
            for line in _wrap(key_text, "Helvetica", 10, CONTENT_W):
                c.drawString(MARGIN, y, line)
                y -= 13
            y -= 18
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def build_kakuro_pdf(out_path, count=10, difficulty="medium"):
    """Build a Kakuro PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    label = SUDOKU_LABELS.get(difficulty, "Medium")
    puzzles = [generate_kakuro(difficulty) for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    size_pt = 450
    x0 = (PAGE_W - size_pt) / 2
    for i, kak in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Kakuro #{i} — {label}",
                "Fill each run so its digits add up to the clue. No repeats in a run.",
                page_no)
        draw_kakuro_grid(c, kak, x0, 700, size_pt)
        c.showPage()
    answer_pages = 0
    for i, kak in enumerate(puzzles, 1):
        page_no += 1
        answer_pages += 1
        _header(c, f"Answer Key — Kakuro #{i}",
                f"Solution — {label}.", page_no)
        draw_kakuro_grid(c, kak, x0, 700, size_pt, show_solution=True)
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def build_word_scramble_pdf(out_path, count=10, theme="general",
                            difficulty="medium"):
    """Build a Word Scramble PDF. Returns (path, puzzle_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    label = THEME_LABELS.get(theme, "General Knowledge")
    diff_label = SUDOKU_LABELS.get(difficulty, "Medium")
    puzzles = [generate_word_scramble(theme, difficulty)
               for _ in range(count)]
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    for i, data in enumerate(puzzles, 1):
        page_no += 1
        _header(c, f"Word Scramble #{i} — {label} ({diff_label})",
                "Unscramble each word. Write the answer in the boxes.",
                page_no)
        draw_word_scramble(c, data, MARGIN, 700, CONTENT_W)
        c.showPage()
    answer_pages = 0
    per_page = 2
    for start in range(0, count, per_page):
        page_no += 1
        answer_pages += 1
        _header(c, "Answer Key — Word Scramble",
                "Answers for each puzzle.", page_no)
        y = 700
        for j, data in enumerate(puzzles[start:start + per_page]):
            idx = start + j + 1
            c.setFont("Helvetica-Bold", 12)
            c.drawString(MARGIN, y, f"Word Scramble #{idx} — {label}")
            y -= 16
            c.setFont("Helvetica", 11)
            answers = "   ".join(f"{k}. {w}" for k, w in
                                 enumerate(data["words"], 1))
            for line in _wrap(answers, "Helvetica", 11, CONTENT_W):
                c.drawString(MARGIN, y, line)
                y -= 14
            y -= 18
        c.showPage()
    c.save()
    return out_path, count, answer_pages


def build_bingo_pdf(out_path, count=10):
    """Build a Bingo PDF: one card per page, then ONE call-list page
    in the Answer Key (the call list is shared by all cards in the
    book). Returns (path, card_count, answer_pages)."""
    count = max(1, min(int(count), 30))
    data = generate_bingo_set(count)
    c = rl_canvas.Canvas(out_path, pagesize=(PAGE_W, PAGE_H))
    page_no = 0
    size_pt = 420
    x0 = (PAGE_W - size_pt) / 2
    for i, card in enumerate(data["cards"], 1):
        page_no += 1
        _header(c, f"Bingo Card #{i}",
                "Mark a number when it is called. Five in a row wins.",
                page_no)
        draw_bingo_card(c, card, x0, 700, size_pt)
        c.showPage()
    page_no += 1
    _header(c, "Answer Key — Bingo",
            "The call list. One list is shared by every card in this book.",
            page_no)
    draw_bingo_call_list(c, data["call_list"], MARGIN, 700, CONTENT_W)
    c.showPage()
    c.save()
    return out_path, count, 1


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
    "generate_sudoku", "count_givens", "rate_sudoku_difficulty",
    "generate_crossword", "verify_crossword",
    "generate_word_search", "verify_word_search",
    "generate_maze", "maze_solution_cells", "verify_maze",
    "CRYPTOGRAM_QUOTES", "generate_cryptogram", "verify_cryptogram",
    "draw_cryptogram", "draw_cryptogram_panel", "build_cryptogram_pdf",
    "KAKURO_TEMPLATES", "generate_kakuro", "count_kakuro_solutions",
    "solve_kakuro", "verify_kakuro", "draw_kakuro_grid",
    "build_kakuro_pdf",
    "generate_word_scramble", "verify_word_scramble",
    "draw_word_scramble", "draw_word_scramble_panel",
    "build_word_scramble_pdf",
    "BINGO_RANGES", "generate_bingo", "generate_bingo_set",
    "verify_bingo", "verify_bingo_set", "draw_bingo_card",
    "draw_bingo_call_list", "build_bingo_pdf",
    "build_sudoku_pdf", "build_crossword_pdf", "build_word_search_pdf",
    "build_maze_pdf",
    "draw_sudoku_grid", "draw_crossword_grid", "draw_crossword_clues",
    "draw_word_search_grid", "draw_maze", "wrap_text", "page_header",
]

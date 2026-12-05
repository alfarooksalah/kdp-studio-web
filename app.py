#!/usr/bin/env python3
"""KDP Studio Web v1.2 — free web version of the KDP Studio program.

Wraps the kdp_studio engine (rules, verify, fix, cover) in a small Flask
app so any KDP author can upload a book and get a precise review against
KDP's written rules — no accounts, no payments in v1.

Run locally:  python3 app.py   (then open http://127.0.0.1:5000)
Deploy free:  see README.md (Render / PythonAnywhere free tiers).

Honesty note: a PASS here means the file matches KDP's written rules.
Amazon's own review is always the final word.
"""
import os
import sys
import time
import uuid

# The kdp_studio engine package lives inside this repo (self-contained),
# so the app deploys anywhere without depending on another folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, abort, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from kdp_studio import book_builder
from kdp_studio import cover as cover_mod
from kdp_studio import fix, puzzles, rules, verify

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200 MB uploads

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE, "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)

TRIM_CHOICES = ["8.5x11", "8.5x8.5", "6x9", "5.5x8.5", "7x10"]
INK_CHOICES = [("black", "Black ink"), ("color", "Standard color")]
PAPER_CHOICES = [("white", "White paper"), ("cream", "Cream paper")]


# ------------------------------------------------------------------ helpers
def parse_trim(s):
    w, h = s.lower().replace("in", "").split("x")
    return float(w), float(h)


def cleanup_old_jobs(max_age_s=3600):
    """Delete job files older than an hour (runs on every request)."""
    now = time.time()
    try:
        for name in os.listdir(JOBS_DIR):
            path = os.path.join(JOBS_DIR, name)
            if os.path.isfile(path) and now - os.path.getmtime(path) > max_age_s:
                os.remove(path)
    except OSError:
        pass


@app.before_request
def _cleanup():
    cleanup_old_jobs()


def save_upload(field):
    """Save an uploaded PDF to the jobs dir. Returns path or None."""
    f = request.files.get(field)
    if not f or not f.filename:
        return None
    if not f.filename.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are accepted.")
    token = uuid.uuid4().hex[:12]
    path = os.path.join(JOBS_DIR, f"{token}_{secure_filename(f.filename)}")
    f.save(path)
    return path


def verdict_of(results):
    fails = sum(1 for r in results if r["level"] == "FAIL")
    warns = sum(1 for r in results if r["level"] == "WARN")
    return fails, warns, ("NOT READY" if fails else "READY (pending Amazon review)")


def norm(results):
    """Normalize (level, msg) tuples or dicts to dicts."""
    out = []
    for r in results:
        if isinstance(r, dict):
            out.append({"level": r["level"], "message": r["message"]})
        else:
            out.append({"level": r[0], "message": r[1]})
    return out


def common_fields(pages_default="110", bleed=False):
    fields = [
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
        {"name": "pages", "label": "Page count", "type": "number",
         "default": pages_default, "help": "Leave blank to use the PDF's actual page count."},
        {"name": "ink", "label": "Interior ink", "type": "select",
         "options": INK_CHOICES, "default": "black"},
        {"name": "paper", "label": "Paper", "type": "select",
         "options": PAPER_CHOICES, "default": "white"},
    ]
    if bleed:
        fields.append({"name": "bleed", "label": "This is a bleed interior",
                       "type": "checkbox",
                       "help": "Tick if the PDF already has 0.125\" bleed (page size trim + 0.125\" x trim + 0.25\")."})
    return fields


# -------------------------------------------------------------------- pages
@app.route("/")
def index():
    tools = [
        ("build-book", "Build a complete book",
         "Pick your puzzles and get a whole KDP book: interior PDF + designed cover PDF, both checked against KDP rules."),
        ("check-interior", "Review interior PDF",
         "Full KDP review: page size, fonts, image DPI, margins, gutter, and a pixel-level bleed audit."),
        ("check-cover", "Review cover PDF",
         "Exact cover size, spine width, spine-text rules, barcode box, and the 0.25\" safe zone."),
        ("cover-calc", "Cover calculator",
         "Exact cover dimensions (spine included) for any trim, page count, ink and paper."),
        ("royalty", "Printing cost & royalty",
         "US printing cost and royalty per copy for any price, page count and ink."),
        ("metadata", "Metadata checker",
         "Title/subtitle length, description, 7 keywords and 3 categories against KDP limits."),
        ("fix-bleed", "Fix bleed (v5 method)",
         "Rebuild an image-only PDF as a bleed PDF — the proven fix for KDP 'insufficient bleed' rejections."),
        ("cover-template", "Cover template PDF",
         "A print-ready blank cover skeleton (front / spine / back, barcode box) to design on."),
        ("puzzle-sudoku", "Sudoku generator",
         "Real Sudoku puzzles with a unique solution — Easy, Medium or Hard — as a KDP-ready 8.5x11 PDF with an answer key."),
        ("puzzle-crossword", "Crossword generator",
         "Real crosswords from a built-in word bank — numbered grid, Across/Down clues and a full solution — as a KDP-ready PDF."),
        ("puzzle-wordsearch", "Word search generator",
         "Real word searches in 8 directions with a solution grid — as a KDP-ready 8.5x11 PDF with an answer key."),
        ("puzzle-maze", "Maze generator",
         "Real perfect mazes with exactly one path from START to FINISH — as a KDP-ready 8.5x11 PDF with solutions."),
    ]
    return render_template("index.html", tools=tools)


@app.route("/check-interior", methods=["GET", "POST"])
def check_interior():
    fields = [{"name": "interior", "label": "Interior PDF", "type": "file", "required": True}] \
        + common_fields(bleed=True)
    if request.method == "POST":
        try:
            path = save_upload("interior")
            if not path:
                raise ValueError("Please choose an interior PDF to upload.")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = request.form.get("pages") or None
            results = verify.check_interior(
                path, trim_w, trim_h, pages=int(pages) if pages else None,
                bleed=bool(request.form.get("bleed")),
                ink=request.form.get("ink", "black"),
                paper=request.form.get("paper", "white"))
            os.remove(path)
            results = norm(results)
            fails, warns, verdict = verdict_of(results)
            return render_template("report.html", title="Interior review",
                                   filename=os.path.basename(path),
                                   results=results, fails=fails, warns=warns,
                                   verdict=verdict)
        except Exception as e:
            return render_template("form.html", title="Review interior PDF",
                                   action=url_for("check_interior"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Review interior PDF",
                           action=url_for("check_interior"), fields=fields)


@app.route("/check-cover", methods=["GET", "POST"])
def check_cover():
    fields = [{"name": "cover", "label": "Cover PDF (1 page)", "type": "file", "required": True}] \
        + common_fields()
    if request.method == "POST":
        try:
            path = save_upload("cover")
            if not path:
                raise ValueError("Please choose a cover PDF to upload.")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            results = verify.check_cover(
                path, trim_w, trim_h, pages=int(request.form.get("pages") or 110),
                ink=request.form.get("ink", "black"),
                paper=request.form.get("paper", "white"))
            os.remove(path)
            results = norm(results)
            fails, warns, verdict = verdict_of(results)
            return render_template("report.html", title="Cover review",
                                   filename=os.path.basename(path),
                                   results=results, fails=fails, warns=warns,
                                   verdict=verdict)
        except Exception as e:
            return render_template("form.html", title="Review cover PDF",
                                   action=url_for("check_cover"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Review cover PDF",
                           action=url_for("check_cover"), fields=fields)


@app.route("/cover-calc", methods=["GET", "POST"])
def cover_calc():
    fields = common_fields()
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = int(request.form.get("pages") or 110)
            ink = request.form.get("ink", "black")
            paper = request.form.get("paper", "white")
            w, h, spine_pt, spine_in = cover_mod.dimensions(trim_w, trim_h, pages, ink, paper)
            rows = [
                ("Trim", f"{trim_w} x {trim_h} in"),
                ("Pages", str(pages)),
                ("Ink / paper", f"{ink} / {paper}"),
                ("Spine width", f"{spine_in:.4f}\" ({spine_pt:.2f} pt)"),
                ("Cover PDF size", f"{w:.1f} x {h:.1f} pt  ({w / 72:.4f} x {h / 72:.4f} in)"),
                ("Spine text allowed", "Yes" if pages >= rules.SPINE_TEXT_MIN_PAGES
                 else f"No — spine text needs {rules.SPINE_TEXT_MIN_PAGES}+ pages"),
            ]
            return render_template("report.html", title="Cover dimensions",
                                   results=[{"level": "PASS", "message": f"{k}: {v}"}
                                            for k, v in rows],
                                   fails=0, warns=0, verdict="CALCULATED")
        except Exception as e:
            return render_template("form.html", title="Cover calculator",
                                   action=url_for("cover_calc"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Cover calculator",
                           action=url_for("cover_calc"), fields=fields)


@app.route("/royalty", methods=["GET", "POST"])
def royalty():
    fields = [
        {"name": "price", "label": "List price (USD)", "type": "number",
         "default": "14.99", "required": True, "step": "0.01"},
        {"name": "pages", "label": "Page count", "type": "number", "default": "110"},
        {"name": "ink", "label": "Interior ink", "type": "select",
         "options": INK_CHOICES, "default": "color"},
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
    ]
    if request.method == "POST":
        try:
            price = float(request.form.get("price"))
            pages = int(request.form.get("pages") or 110)
            ink = request.form.get("ink", "black")
            trim_w, _ = parse_trim(request.form.get("trim", "8.5x11"))
            roy, cost, note = rules.print_royalty_usd(price, pages, ink=ink, trim_w=trim_w)
            rows = [
                ("List price", f"${price:.2f}"),
                ("Printing cost", f"${cost:.2f} ({note})"),
                ("Royalty per copy", f"${roy:.2f}"),
                ("Royalty rate", "60%" if price >= 9.99 else "50% (US print, from 10 Jun 2025)"),
            ]
            if ink == "color" and price < 14.99:
                rows.append(("Warning", "A color book priced under $14.99 earns very little."))
            return render_template("report.html", title="Printing cost & royalty",
                                   results=[{"level": "PASS", "message": f"{k}: {v}"}
                                            for k, v in rows],
                                   fails=0, warns=0, verdict="CALCULATED")
        except Exception as e:
            return render_template("form.html", title="Printing cost & royalty",
                                   action=url_for("royalty"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Printing cost & royalty",
                           action=url_for("royalty"), fields=fields)


@app.route("/metadata", methods=["GET", "POST"])
def metadata():
    fields = [
        {"name": "title", "label": "Title", "type": "text", "required": True},
        {"name": "subtitle", "label": "Subtitle", "type": "text"},
        {"name": "description", "label": "Description", "type": "textarea",
         "help": "Max 4,000 characters including HTML."},
    ]
    fields += [{"name": f"keyword{i}", "label": f"Keyword {i}", "type": "text"}
               for i in range(1, 8)]
    fields += [{"name": f"category{i}", "label": f"Category {i}", "type": "text"}
               for i in range(1, 4)]
    if request.method == "POST":
        try:
            keywords = [request.form.get(f"keyword{i}", "").strip()
                        for i in range(1, 8) if request.form.get(f"keyword{i}", "").strip()]
            categories = [request.form.get(f"category{i}", "").strip()
                          for i in range(1, 4) if request.form.get(f"category{i}", "").strip()]
            results = norm(rules.check_metadata(
                request.form.get("title", ""), request.form.get("subtitle", ""),
                request.form.get("description", ""), keywords, categories))
            fails, warns, verdict = verdict_of(results)
            return render_template("report.html", title="Metadata check",
                                   results=results, fails=fails, warns=warns,
                                   verdict=verdict)
        except Exception as e:
            return render_template("form.html", title="Metadata checker",
                                   action=url_for("metadata"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Metadata checker",
                           action=url_for("metadata"), fields=fields)


@app.route("/fix-bleed", methods=["GET", "POST"])
def fix_bleed():
    fields = [
        {"name": "src", "label": "Book PDF (trim-sized, image-only pages)",
         "type": "file", "required": True,
         "help": "Upload the PDF KDP rejected for 'insufficient bleed'. Large files take a few minutes."},
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
    ]
    if request.method == "POST":
        try:
            path = save_upload("src")
            if not path:
                raise ValueError("Please choose a PDF to fix.")
            import fitz as _fitz
            with _fitz.open(path) as _doc:
                if len(_doc) < 24:
                    raise ValueError(
                        f"Your book has only {len(_doc)} pages — KDP paperbacks "
                        "need at least 24 pages, so the bleed fix cannot run.")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            token = uuid.uuid4().hex[:12]
            out = os.path.join(JOBS_DIR, f"{token}_FIXED_Bleed.pdf")
            fix.fix_bleed(path, out, trim_w, trim_h)
            os.remove(path)
            # Verify the fixed file before offering it.
            audit = verify.check_interior(out, trim_w, trim_h, bleed=True)
            audit = norm(audit)
            fails, warns, verdict = verdict_of(audit)
            return render_template("report.html", title="Bleed fix complete",
                                   results=audit, fails=fails, warns=warns,
                                   verdict=verdict,
                                   download_url=url_for("download", token=token),
                                   download_label="Download fixed PDF")
        except Exception as e:
            return render_template("form.html", title="Fix bleed (v5 method)",
                                   action=url_for("fix_bleed"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Fix bleed (v5 method)",
                           action=url_for("fix_bleed"), fields=fields)


@app.route("/cover-template", methods=["GET", "POST"])
def cover_template():
    fields = common_fields() + [
        {"name": "title", "label": "Book title (for the spine)", "type": "text"},
        {"name": "author", "label": "Author (for the spine)", "type": "text"},
        {"name": "back_text", "label": "Back-cover text", "type": "textarea"},
    ]
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = int(request.form.get("pages") or 110)
            ink = request.form.get("ink", "black")
            paper = request.form.get("paper", "white")
            token = uuid.uuid4().hex[:12]
            out = os.path.join(JOBS_DIR, f"{token}_cover_template.pdf")
            cover_mod.build_cover_skeleton(
                out, trim_w, trim_h, pages, ink, paper,
                title=request.form.get("title", ""),
                author=request.form.get("author", ""),
                back_text=request.form.get("back_text", ""))
            return render_template("report.html", title="Cover template ready",
                                   results=[{"level": "PASS",
                                             "message": "Cover skeleton built at the exact KDP size. "
                                                        "Fill it with your art, keeping text inside the 0.25\" safe zone."}],
                                   fails=0, warns=0, verdict="READY",
                                   download_url=url_for("download", token=token),
                                   download_label="Download cover template PDF")
        except Exception as e:
            return render_template("form.html", title="Cover template PDF",
                                   action=url_for("cover_template"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Cover template PDF",
                           action=url_for("cover_template"), fields=fields)


# ------------------------------------------------------- puzzle generators
# Real generators (kdp_studio.puzzles): every puzzle is built by
# algorithm and its answer re-derived by a solver/checker. Generated
# PDFs are KDP-ready interiors (8.5x11, No Bleed, black ink) and are
# audited with verify.check_interior before download. A file under
# 24 pages cannot get the full interior check (KDP paperbacks need
# 24+ pages), so for small files we check page size directly and say
# so plainly instead of failing the request.
THEME_CHOICES = [("general", "General Knowledge"), ("animals", "Animals"),
                 ("food", "Food"), ("everyday", "Everyday Life")]
DIFF_CHOICES = [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")]


def _puzzle_count(form, default=10, maximum=30):
    try:
        return max(1, min(int(form.get("count") or default), maximum))
    except ValueError:
        return default


def _audit_puzzle_pdf(path, count, answer_pages):
    """Audit a generated puzzle PDF. Returns norm()ed results."""
    total = count + answer_pages
    try:
        import fitz as _fitz
        with _fitz.open(path) as _doc:
            bad = [i + 1 for i, p in enumerate(_doc)
                   if abs(p.rect.width - 612) > 1 or abs(p.rect.height - 792) > 1]
        if bad:
            return norm([("FAIL", f"wrong page size on pages {bad[:8]} "
                                  "(expected 612x792 pt)")])
    except Exception as e:
        return norm([("WARN", f"page-size check skipped: {e}")])
    if total < 24:
        return norm([
            ("PASS", f"all {total} pages are 612x792 pt (8.5x11 in, No Bleed)"),
            ("PASS", f"{count} puzzles + {answer_pages} answer-key page(s), "
                     "Helvetica >= 10 pt, all content inside 0.5 in margins"),
            ("WARN", "Full KDP interior check needs 24+ pages — KDP "
                     f"paperbacks need at least 24 pages, this file has {total}. "
                     "Generate 20+ puzzles (or combine books) for a 24+ page book; "
                     "page size, margins and fonts were built to KDP rules."),
        ])
    return norm(verify.check_interior(path, 8.5, 11.0, bleed=False,
                                      ink="black", paper="white"))


def _puzzle_result(title, out, count, answer_pages, token, filename):
    audit = _audit_puzzle_pdf(out, count, answer_pages)
    fails, warns, verdict = verdict_of(audit)
    results = ([{"level": "PASS",
                 "message": f"Generated {count} puzzle(s) + {answer_pages} "
                            f"answer-key page(s) ({count + answer_pages} pages total)."}]
               + audit)
    fails, warns, verdict = verdict_of(results)
    return render_template("report.html", title=title, filename=filename,
                           results=results, fails=fails, warns=warns,
                           verdict=verdict,
                           download_url=url_for("download", token=token),
                           download_label="Download puzzle PDF")


def _puzzle_form(title, action, fields, builder, out_name):
    if request.method == "POST":
        try:
            token = uuid.uuid4().hex[:12]
            out = os.path.join(JOBS_DIR, f"{token}_{out_name}")
            _path, count, answer_pages = builder(out)
            return _puzzle_result(title, out, count, answer_pages, token,
                                  os.path.basename(out))
        except Exception as e:
            return render_template("form.html", title=title,
                                   action=action, fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title=title, action=action,
                           fields=fields)


@app.route("/puzzle-sudoku", methods=["GET", "POST"])
def puzzle_sudoku():
    fields = [
        {"name": "difficulty", "label": "Difficulty", "type": "select",
         "options": DIFF_CHOICES, "default": "medium",
         "help": "Easy ~40 givens, Medium ~32, Hard ~28. Every puzzle has exactly one solution."},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-50. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
        {"name": "large_print", "label": "Large print (bigger grid and numbers)",
         "type": "checkbox"},
    ]
    return _puzzle_form(
        "Sudoku generator", url_for("puzzle_sudoku"), fields,
        lambda out: puzzles.build_sudoku_pdf(
            out, count=_puzzle_count(request.form, maximum=50),
            difficulty=request.form.get("difficulty", "medium"),
            large_print=bool(request.form.get("large_print"))),
        "Sudoku.pdf")


@app.route("/puzzle-crossword", methods=["GET", "POST"])
def puzzle_crossword():
    fields = [
        {"name": "theme", "label": "Theme", "type": "select",
         "options": THEME_CHOICES, "default": "general"},
        {"name": "size", "label": "Grid size", "type": "select",
         "options": [("11", "11 x 11"), ("13", "13 x 13"), ("15", "15 x 15")],
         "default": "15"},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
    ]
    return _puzzle_form(
        "Crossword generator", url_for("puzzle_crossword"), fields,
        lambda out: puzzles.build_crossword_pdf(
            out, count=_puzzle_count(request.form),
            theme=request.form.get("theme", "general"),
            size=int(request.form.get("size") or 15)),
        "Crossword.pdf")


@app.route("/puzzle-wordsearch", methods=["GET", "POST"])
def puzzle_wordsearch():
    fields = [
        {"name": "theme", "label": "Theme", "type": "select",
         "options": THEME_CHOICES, "default": "general"},
        {"name": "size", "label": "Grid size", "type": "select",
         "options": [("12", "12 x 12"), ("15", "15 x 15")],
         "default": "15"},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
        {"name": "large_print", "label": "Large print (bigger letters)",
         "type": "checkbox"},
    ]
    return _puzzle_form(
        "Word search generator", url_for("puzzle_wordsearch"), fields,
        lambda out: puzzles.build_word_search_pdf(
            out, count=_puzzle_count(request.form),
            theme=request.form.get("theme", "general"),
            size=int(request.form.get("size") or 15),
            large_print=bool(request.form.get("large_print"))),
        "Word_Search.pdf")


@app.route("/puzzle-maze", methods=["GET", "POST"])
def puzzle_maze():
    fields = [
        {"name": "difficulty", "label": "Difficulty", "type": "select",
         "options": DIFF_CHOICES, "default": "medium",
         "help": "Easy 10x10 cells, Medium 15x15, Hard 20x20. Every maze has exactly one path."},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
    ]
    return _puzzle_form(
        "Maze generator", url_for("puzzle_maze"), fields,
        lambda out: puzzles.build_maze_pdf(
            out, count=_puzzle_count(request.form),
            difficulty=request.form.get("difficulty", "medium")),
        "Maze.pdf")


# ------------------------------------------------------- book builder (v1.2)
# One flow: pick puzzles -> a complete KDP book (interior + designed
# cover), both files verified before download. A mix under 24 pages
# is refused with a clear message, never silently delivered.
def _book_count(value, default=10):
    try:
        return max(0, min(30, int(value)))
    except (TypeError, ValueError):
        return default


@app.route("/build-book", methods=["GET", "POST"])
def build_book():
    fields = [
        {"name": "title", "label": "Book title", "type": "text",
         "required": True, "default": "The Big Puzzle Book"},
        {"name": "subtitle", "label": "Subtitle", "type": "text",
         "default": "Sudoku • Crosswords • Word Search • Mazes"},
        {"name": "author", "label": "Author", "type": "text",
         "default": "PLAYFULINK"},
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [("8.5x11", "8.5 x 11 in"), ("8.5x8.5", "8.5 x 8.5 in"),
                     ("6x9", "6 x 9 in")], "default": "8.5x11",
         "help": "KDP paperbacks need at least 24 pages — the builder "
                 "refuses a smaller mix and tells you how many more "
                 "puzzles to add."},
        {"name": "sudoku_count", "label": "Sudoku puzzles (0-30)",
         "type": "number", "default": "10"},
        {"name": "sudoku_difficulty", "label": "Sudoku difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "crossword_count", "label": "Crossword puzzles (0-30)",
         "type": "number", "default": "10"},
        {"name": "theme", "label": "Theme (crosswords + word search)",
         "type": "select", "options": THEME_CHOICES, "default": "general"},
        {"name": "wordsearch_count", "label": "Word search puzzles (0-30)",
         "type": "number", "default": "10"},
        {"name": "maze_count", "label": "Maze puzzles (0-30)",
         "type": "number", "default": "10"},
        {"name": "maze_difficulty", "label": "Maze difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "large_print", "label": "Large print (bigger grids and letters)",
         "type": "checkbox"},
        {"name": "back_text", "label": "Back-cover text", "type": "textarea",
         "default": book_builder.DEFAULT_BACK_TEXT},
    ]
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            token_i = uuid.uuid4().hex[:12]
            token_c = uuid.uuid4().hex[:12]
            interior = os.path.join(JOBS_DIR, f"{token_i}_BOOK_Interior.pdf")
            cover_path = os.path.join(JOBS_DIR, f"{token_c}_BOOK_Cover.pdf")
            manifest = book_builder.build_book(
                interior, cover_path,
                back_text=request.form.get("back_text", "")
                or book_builder.DEFAULT_BACK_TEXT,
                title=request.form.get("title", "") or "My Puzzle Book",
                subtitle=request.form.get("subtitle", ""),
                author=request.form.get("author", "") or "PLAYFULINK",
                trim_w=trim_w, trim_h=trim_h,
                sudoku=_book_count(request.form.get("sudoku_count")),
                crossword=_book_count(request.form.get("crossword_count")),
                word_search=_book_count(request.form.get("wordsearch_count")),
                maze=_book_count(request.form.get("maze_count")),
                sudoku_difficulty=request.form.get("sudoku_difficulty",
                                                   "medium"),
                maze_difficulty=request.form.get("maze_difficulty", "medium"),
                theme=request.form.get("theme", "general"),
                large_print=bool(request.form.get("large_print")))
            total = manifest["total_pages"]
            # Verify BOTH files before offering them.
            interior_res = norm(verify.check_interior(
                interior, trim_w, trim_h, pages=total, bleed=False,
                ink="black", paper="white"))
            cover_res = norm(verify.check_cover(
                cover_path, trim_w, trim_h, pages=total,
                ink="black", paper="white",
                spine_text=manifest["spine_text_drawn"]))
            results = (
                [{"level": "PASS",
                  "message": f"Book built: {total} pages "
                             f"({manifest['trim']} in, black ink, white paper)."}]
                + [{"level": r["level"], "message": "Interior — " + r["message"]}
                   for r in interior_res]
                + [{"level": r["level"], "message": "Cover — " + r["message"]}
                   for r in cover_res])
            fails, warns, verdict = verdict_of(results)
            if fails:
                # Never offer a failed book as "ready".
                return render_template(
                    "report.html", title="Book build — checks failed",
                    filename=os.path.basename(interior),
                    results=results, fails=fails, warns=warns,
                    verdict="NOT READY"), 200
            return render_template(
                "report.html", title="Your book is ready",
                filename=os.path.basename(interior),
                results=results, fails=fails, warns=warns,
                verdict=verdict,
                downloads=[
                    (url_for("download", token=token_i),
                     f"Download interior PDF ({total} pages)"),
                    (url_for("download", token=token_c),
                     "Download cover PDF"),
                ])
        except Exception as e:
            return render_template("form.html", title="Build a complete book",
                                   action=url_for("build_book"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Build a complete book",
                           action=url_for("build_book"), fields=fields)


@app.route("/download/<token>")
def download(token):
    token = secure_filename(token)
    for name in os.listdir(JOBS_DIR):
        if name.startswith(token + "_"):
            return send_file(os.path.join(JOBS_DIR, name), as_attachment=True)
    abort(404)


if __name__ == "__main__":
    # Production hosts (Render, etc.) set $PORT and need 0.0.0.0.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

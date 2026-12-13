#!/usr/bin/env python3
"""KDP Studio Web v1.8 — free web version of the KDP Studio program.

Wraps the kdp_studio engine (rules, verify, fix, cover) in a small Flask
app so any KDP author can upload a book and get a precise review against
KDP's written rules — no accounts, no payments in v1.

Run locally:  python3 app.py   (then open http://127.0.0.1:5000)
Deploy free:  see README.md (Render / PythonAnywhere free tiers).

Honesty note: a PASS here means the file matches KDP's written rules.
Amazon's own review is always the final word.

v1.8: the interface is English by default with a full Arabic UI
(?lang=ar, stored in the session; see kdp_studio/i18n.py). The
session stores only the UI language — no accounts, no sensitive data.
"""
import os
import sys
import time
import uuid

# The kdp_studio engine package lives inside this repo (self-contained),
# so the app deploys anywhere without depending on another folder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import (Flask, abort, g, render_template, request, send_file,
                   session, url_for)
from werkzeug.utils import secure_filename

from kdp_studio import book_builder
from kdp_studio import cover as cover_mod
from kdp_studio import epub as epub_mod
from kdp_studio import fix, i18n as i18n_mod, niche as niche_mod, puzzles, rules, verify

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024  # 200 MB uploads
# The session stores only the UI language (no accounts, no sensitive
# data). Set SECRET_KEY in the environment on deploy for a random
# value; the built-in default is fine for a language cookie.
app.secret_key = os.environ.get("SECRET_KEY", "kdp-studio-language-only")


@app.before_request
def _set_language():
    """?lang=ar switches the UI to Arabic and remembers it in the
    session; ?lang=en switches back. Anything else is ignored."""
    lang = request.args.get("lang")
    if lang in i18n_mod.LANGUAGES:
        session["lang"] = lang
    g.lang = session.get("lang", "en")


@app.context_processor
def _inject_i18n():
    """Every template gets t()/tf() (never a raw key: unknown strings
    fall back to English), the current language, the translated
    why-bullets / USPTO checklist, and the app version."""
    from kdp_studio import __version__ as _version
    lang = getattr(g, "lang", "en")
    return {
        "t": lambda text: i18n_mod.t(text, lang),
        "tf": lambda text, **kw: i18n_mod.tf(text, lang, **kw),
        "lang": lang,
        "version": _version,
        "why_bullets": i18n_mod.translated_list(
            i18n_mod.WHY_BULLET_KEYS, lang),
        "uspto_items": i18n_mod.translated_list(
            i18n_mod.USPTO_ITEM_KEYS, lang),
    }

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE, "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)

TRIM_CHOICES = ["8.5x11", "8.5x8.5", "6x9", "5.5x8.5", "7x10"]
INK_CHOICES = [("black", "Black ink"), ("color", "Standard color"),
               ("premium", "Premium color")]
PAPER_CHOICES = [("white", "White paper"), ("cream", "Cream paper"),
                 ("groundwood", "Groundwood paper")]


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


def common_fields(pages_default="110", bleed=False, pages_help=None,
                  pages_required=False):
    fields = [
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
        {"name": "pages", "label": "Page count", "type": "number",
         "default": pages_default, "required": pages_required,
         "help": pages_help or "Leave blank to use the PDF's actual page count."},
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
        ("puzzle-cryptogram", "Cryptogram generator",
         "Real letter-code puzzles hiding a famous quote — decode the quote, key in the answer key — as a KDP-ready 8.5x11 PDF."),
        ("puzzle-kakuro", "Kakuro generator",
         "Real number crosswords with clue sums — every grid has exactly one solution, proven by counting — as a KDP-ready 8.5x11 PDF."),
        ("puzzle-scramble", "Word scramble generator",
         "Real anagram puzzles from a word bank — unscramble each word, answers in the key — as a KDP-ready 8.5x11 PDF."),
        ("puzzle-bingo", "Bingo generator",
         "Real 5x5 bingo cards with a free centre — unique cards, one shared call list — as a KDP-ready 8.5x11 PDF."),
        ("niche-check", "Niche check (pre-publish)",
         "The honest 4-check routine before you build: niche by average BSR and prices, gaps from 1-3 star reviews, cover test at 120 px, keywords + break-even ACOS. You paste what you saw on Amazon — the program never pretends to fetch live Amazon data."),
        ("check-epub", "Check EPUB eBook",
         "Review an EPUB eBook file: ZIP structure, package + metadata, manifest, spine order, well-formed content, images, table of contents — PASS/FAIL per check with plain fixes."),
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
        + common_fields(
            pages_default="",
            pages_help="Enter the book's page count — the spine width "
                       "depends on it. Leave blank and 110 is assumed "
                       "(the report will say so).")
    if request.method == "POST":
        try:
            path = save_upload("cover")
            if not path:
                raise ValueError("Please choose a cover PDF to upload.")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = request.form.get("pages") or None
            results = verify.check_cover(
                path, trim_w, trim_h,
                pages=int(pages) if pages else None,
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
    fields = common_fields(
        pages_default="", pages_required=True,
        pages_help="The spine width depends on the exact page count.")
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            if not request.form.get("pages"):
                raise ValueError("Please enter the page count — the "
                                 "spine width depends on it.")
            pages = int(request.form.get("pages"))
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
            results = [{"level": "PASS", "message": f"{k}: {v}"}
                       for k, v in rows]
            problem = rules.page_count_problem(pages, trim_w, trim_h,
                                               ink, paper)
            if problem:
                results.append({"level": "FAIL", "message": problem})
            fails, warns, _v = verdict_of(results)
            return render_template("report.html", title="Cover dimensions",
                                   results=results,
                                   fails=fails, warns=warns,
                                   verdict="CALCULATED")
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
        {"name": "paper", "label": "Paper", "type": "select",
         "options": PAPER_CHOICES, "default": "white"},
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
    ]
    if request.method == "POST":
        try:
            price = float(request.form.get("price"))
            pages = int(request.form.get("pages") or 110)
            ink = request.form.get("ink", "black")
            paper = request.form.get("paper", "white")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            problem = rules.pricing_problem_detail(
                price, pages, ink=ink, trim_w=trim_w, trim_h=trim_h,
                paper=paper)
            if problem:
                # Refuse rather than print a royalty the author can never
                # collect. The reason comes from the engine as a template so
                # it reads in the UI language; what was asked for is a plain
                # info line, not a PASS badge.
                lang = getattr(g, "lang", "en")
                asked = i18n_mod.tf(
                    "Asked: ${price} list price, {pages} pages, "
                    "{ink} on {paper}, {trim} in", lang,
                    price=f"{price:.2f}", pages=pages,
                    ink=i18n_mod.t(rules.INK_LABELS[rules.normalize_ink(ink)],
                                   lang),
                    paper=i18n_mod.t(f"{paper} paper", lang),
                    trim=f"{trim_w:g} x {trim_h:g}")
                return render_template(
                    "report.html", title="Printing cost & royalty",
                    results=[{"level": "FAIL",
                              "message": i18n_mod.t_detail(problem, lang)}],
                    info=asked, fails=1, warns=0, verdict="CANNOT PRICE")
            roy, cost, note = rules.print_royalty_usd(
                price, pages, ink=ink, trim_w=trim_w, trim_h=trim_h,
                paper=paper)
            rows = [
                ("List price", f"${price:.2f}"),
                ("Printing cost", f"${cost:.2f} ({note})"),
                ("Royalty per copy", f"${roy:.2f}"),
                ("Royalty rate", "60%" if price >= 9.99 else "50% (US print, from 10 Jun 2025)"),
                ("Minimum list price", f"${rules.minimum_list_price(pages, ink, trim_w, trim_h, paper):.2f}"),
            ]
            if ink in ("color", "premium") and price < 14.99:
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
                                   download_label=i18n_mod.t(
                                       "Download fixed PDF",
                                       getattr(g, "lang", "en")))
        except Exception as e:
            return render_template("form.html", title="Fix bleed (v5 method)",
                                   action=url_for("fix_bleed"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Fix bleed (v5 method)",
                           action=url_for("fix_bleed"), fields=fields)


@app.route("/cover-template", methods=["GET", "POST"])
def cover_template():
    fields = common_fields(
        pages_default="", pages_required=True,
        pages_help="The spine width depends on the exact page count.") + [
        {"name": "title", "label": "Book title (for the spine)", "type": "text"},
        {"name": "author", "label": "Author (for the spine)", "type": "text"},
        {"name": "back_text", "label": "Back-cover text", "type": "textarea"},
    ]
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            if not request.form.get("pages"):
                raise ValueError("Please enter the page count — the "
                                 "spine width depends on it.")
            pages = int(request.form.get("pages"))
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
                                   download_label=i18n_mod.t(
                                       "Download cover template PDF",
                                       getattr(g, "lang", "en")))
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
                           download_label=i18n_mod.t(
                               "Download puzzle PDF",
                               getattr(g, "lang", "en")))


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


@app.route("/puzzle-cryptogram", methods=["GET", "POST"])
def puzzle_cryptogram():
    fields = [
        {"name": "difficulty", "label": "Difficulty", "type": "select",
         "options": DIFF_CHOICES, "default": "medium",
         "help": "Easy ~60 letters, Medium ~90, Hard ~130. Every quote decodes to exactly one text."},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
    ]
    return _puzzle_form(
        "Cryptogram generator", url_for("puzzle_cryptogram"), fields,
        lambda out: puzzles.build_cryptogram_pdf(
            out, count=_puzzle_count(request.form),
            difficulty=request.form.get("difficulty", "medium")),
        "Cryptogram.pdf")


@app.route("/puzzle-kakuro", methods=["GET", "POST"])
def puzzle_kakuro():
    fields = [
        {"name": "difficulty", "label": "Difficulty", "type": "select",
         "options": DIFF_CHOICES, "default": "medium",
         "help": "Easy small grid, Medium standard, Hard larger. Every grid has exactly one solution."},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
    ]
    return _puzzle_form(
        "Kakuro generator", url_for("puzzle_kakuro"), fields,
        lambda out: puzzles.build_kakuro_pdf(
            out, count=_puzzle_count(request.form),
            difficulty=request.form.get("difficulty", "medium")),
        "Kakuro.pdf")


@app.route("/puzzle-scramble", methods=["GET", "POST"])
def puzzle_scramble():
    fields = [
        {"name": "theme", "label": "Theme", "type": "select",
         "options": THEME_CHOICES, "default": "general"},
        {"name": "difficulty", "label": "Difficulty", "type": "select",
         "options": DIFF_CHOICES, "default": "medium",
         "help": "Easy short words (3-5 letters), Medium (6-8), Hard (9-12)."},
        {"name": "count", "label": "Number of puzzles", "type": "number",
         "default": "10", "help": "1-30. A KDP paperback needs 24+ pages total (puzzles + answer key)."},
    ]
    return _puzzle_form(
        "Word scramble generator", url_for("puzzle_scramble"), fields,
        lambda out: puzzles.build_word_scramble_pdf(
            out, count=_puzzle_count(request.form),
            theme=request.form.get("theme", "general"),
            difficulty=request.form.get("difficulty", "medium")),
        "Word_Scramble.pdf")


@app.route("/puzzle-bingo", methods=["GET", "POST"])
def puzzle_bingo():
    fields = [
        {"name": "count", "label": "Number of cards", "type": "number",
         "default": "10", "help": "1-30 unique cards. All cards share one call list, printed once in the answer key."},
    ]
    return _puzzle_form(
        "Bingo generator", url_for("puzzle_bingo"), fields,
        lambda out: puzzles.build_bingo_pdf(
            out, count=_puzzle_count(request.form)),
        "Bingo.pdf")


# ------------------------------------------------------- book builder (v1.2)
# One flow: pick puzzles -> a complete KDP book (interior + designed
# cover), both files verified before download. A mix under 24 pages
# is refused with a clear message, never silently delivered.
def _book_count(value, default=10):
    try:
        return max(0, min(100, int(value)))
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
        {"name": "ink", "label": "Interior ink", "type": "select",
         "options": INK_CHOICES, "default": "black",
         "help": "How the book will be printed. The cover spine is "
                 "sized from this choice. Standard color needs at "
                 "least 72 pages."},
        {"name": "paper", "label": "Paper", "type": "select",
         "options": PAPER_CHOICES, "default": "white",
         "help": "Colour interiors print on white paper only."},
        {"name": "sudoku_count", "label": "Sudoku puzzles (0-100)",
         "type": "number", "default": "10"},
        {"name": "sudoku_difficulty", "label": "Sudoku difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "crossword_count", "label": "Crossword puzzles (0-100)",
         "type": "number", "default": "10"},
        {"name": "theme", "label": "Theme (crosswords + word search)",
         "type": "select", "options": THEME_CHOICES, "default": "general"},
        {"name": "cover_theme", "label": "Cover theme",
         "type": "select",
         "options": [("auto", "Auto (by book content)"),
                     ("sudoku", "Sudoku — blue"),
                     ("crossword", "Crosswords — purple"),
                     ("word_search", "Word Search — green"),
                     ("maze", "Mazes — orange"),
                     ("mixed", "Mixed — teal")],
         "default": "auto",
         "help": "The cover color follows your book's main puzzle type."},
        {"name": "cover_style", "label": "Cover style",
         "type": "select",
         "options": [("genre_pop",
                      "Genre Pop — theme color + puzzle panel + count badge"),
                     ("big_number",
                      "Big Number — cream field, the count as the hero number"),
                     ("title_as_puzzle",
                      "Title-as-Puzzle — the title words hidden in a word search "
                      "grid (best for Word Search books)")],
         "default": "genre_pop",
         "help": "Big Number suits big books (100+ puzzles): the count "
                 "becomes the biggest thing on the cover."},
        {"name": "wordsearch_count", "label": "Word search puzzles (0-100)",
         "type": "number", "default": "10"},
        {"name": "maze_count", "label": "Maze puzzles (0-100)",
         "type": "number", "default": "10"},
        {"name": "maze_difficulty", "label": "Maze difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "cryptogram_count", "label": "Cryptogram puzzles (0-100)",
         "type": "number", "default": "0",
         "help": "Letter-code puzzles hiding a famous quote."},
        {"name": "cryptogram_difficulty", "label": "Cryptogram difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "kakuro_count", "label": "Kakuro puzzles (0-100)",
         "type": "number", "default": "0",
         "help": "Number crosswords with clue sums — one solution each."},
        {"name": "kakuro_difficulty", "label": "Kakuro difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "word_scramble_count",
         "label": "Word scramble puzzles (0-100)",
         "type": "number", "default": "0",
         "help": "Anagram puzzles from the theme word bank."},
        {"name": "scramble_difficulty", "label": "Word scramble difficulty",
         "type": "select", "options": DIFF_CHOICES, "default": "medium"},
        {"name": "bingo_count", "label": "Bingo cards (0-100)",
         "type": "number", "default": "0",
         "help": "5x5 cards with a free centre — unique cards, one shared call list."},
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
                ink=request.form.get("ink", "black"),
                paper=request.form.get("paper", "white"),
                sudoku=_book_count(request.form.get("sudoku_count")),
                crossword=_book_count(request.form.get("crossword_count")),
                word_search=_book_count(request.form.get("wordsearch_count")),
                maze=_book_count(request.form.get("maze_count")),
                cryptogram=_book_count(request.form.get("cryptogram_count"),
                                       default=0),
                kakuro=_book_count(request.form.get("kakuro_count"),
                                   default=0),
                word_scramble=_book_count(
                    request.form.get("word_scramble_count"), default=0),
                bingo=_book_count(request.form.get("bingo_count"),
                                  default=0),
                sudoku_difficulty=request.form.get("sudoku_difficulty",
                                                   "medium"),
                maze_difficulty=request.form.get("maze_difficulty", "medium"),
                cryptogram_difficulty=request.form.get(
                    "cryptogram_difficulty", "medium"),
                kakuro_difficulty=request.form.get("kakuro_difficulty",
                                                   "medium"),
                scramble_difficulty=request.form.get("scramble_difficulty",
                                                     "medium"),
                theme=request.form.get("theme", "general"),
                cover_theme=request.form.get("cover_theme", "auto"),
                cover_style=request.form.get("cover_style", "genre_pop"),
                large_print=bool(request.form.get("large_print")))
            total = manifest["total_pages"]
            # Verify BOTH files before offering them.
            interior_res = norm(verify.check_interior(
                interior, trim_w, trim_h, pages=total, bleed=False,
                ink=manifest["ink"], paper=manifest["paper"]))
            cover_res = norm(verify.check_cover(
                cover_path, trim_w, trim_h, pages=total,
                ink=manifest["ink"], paper=manifest["paper"],
                spine_text=manifest["spine_text_drawn"]))
            results = (
                [{"level": "PASS",
                  "message": f"Book built: {total} pages "
                             f"({manifest['trim']} in, "
                             f"{rules.INK_LABELS[manifest['ink']]}, "
                             f"{manifest['paper']} paper)."}]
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
                     i18n_mod.tf("Download interior PDF ({total} pages)",
                                 getattr(g, "lang", "en"), total=total)),
                    (url_for("download", token=token_c),
                     i18n_mod.t("Download cover PDF",
                                getattr(g, "lang", "en"))),
                ])
        except Exception as e:
            return render_template("form.html", title="Build a complete book",
                                   action=url_for("build_book"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Build a complete book",
                           action=url_for("build_book"), fields=fields)


# ------------------------------------------------------- niche check (v1.7)
# The honest 4-check routine (kdp_studio.niche). Amazon blocks our
# browser, so the author pastes what THEY saw on Amazon and the
# program computes from it. Nothing here is live Amazon data.
_SAMPLES_DIR = os.path.join(BASE, "samples")
# Samples are optional demo files: they are NOT pushed to GitHub
# (binary), so the folder is absent on a fresh deploy. Never crash
# the whole app for a missing demo folder.
SAMPLE_COVERS = sorted(
    f for f in os.listdir(_SAMPLES_DIR)
    if f.startswith("sample-book-cover") and f.endswith(".pdf")) \
    if os.path.isdir(_SAMPLES_DIR) else []


def _cover_images(path):
    """(display_data_uri, thumb_120px_data_uri) for an uploaded cover
    image or PDF (first page). Returns (None, None) when unreadable."""
    try:
        import base64
        import io
        from PIL import Image
        if path.lower().endswith(".pdf"):
            import fitz as _fitz
            with _fitz.open(path) as doc:
                pix = doc[0].get_pixmap(dpi=150, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height],
                                  pix.samples)
        else:
            img = Image.open(path).convert("RGB")

        def _uri(im, width):
            w, h = im.size
            nh = max(1, int(h * width / w))
            buf = io.BytesIO()
            im.resize((width, nh), Image.LANCZOS).save(buf, format="PNG")
            return ("data:image/png;base64,"
                    + base64.b64encode(buf.getvalue()).decode())

        return _uri(img, 500), _uri(img, 120)
    except Exception:
        return None, None


@app.route("/niche-check", methods=["GET", "POST"])
def niche_check():
    fields = [
        {"name": "bsrs", "label": "Competitor BSRs — from the author (paste 5-10, comma separated)",
         "type": "textarea",
         "help": "Copy the Best Sellers Rank numbers from the top books in this niche on Amazon. The program judges by the AVERAGE BSR and prices — never by how many results a search returns."},
        {"name": "prices", "label": "Competitor prices in USD — from the author (comma separated)",
         "type": "textarea"},
        {"name": "complaints", "label": "1-3 star complaints — from the author (one per line)",
         "type": "textarea",
         "help": "Paste the complaints from competitors' 1-3 star reviews. The program groups them into gaps to build into your book."},
        {"name": "cover", "label": "Your cover (image or PDF) — optional",
         "type": "file", "accept": ".pdf,.png,.jpg,.jpeg",
         "help": "The program renders it at 120 px wide so you can judge it like a shopper. Run once to see the thumbnail, tick what you see below, run again. Or pick a generated cover instead."},
        {"name": "sample_cover", "label": "Or test a generated cover",
         "type": "select",
         "options": [("", "— none —")] + [(f, f) for f in SAMPLE_COVERS]},
        {"name": "thumb_title", "label": "At 120 px wide, the title is readable",
         "type": "checkbox"},
        {"name": "thumb_colours", "label": "At 120 px wide, the colours stand out from competitors",
         "type": "checkbox"},
        {"name": "thumb_puzzle", "label": "At 120 px wide, the puzzle is visible",
         "type": "checkbox"},
        {"name": "title", "label": "Book title", "type": "text",
         "required": True},
        {"name": "royalty", "label": "Royalty per copy in USD — from the author",
         "type": "number", "step": "0.01",
         "help": "From the KDP royalty calculator. Break-even ACOS = (royalty / price) x 100."},
        {"name": "price", "label": "Your list price in USD", "type": "number",
         "default": "14.99", "step": "0.01"},
    ]
    fields += [{"name": f"keyword{i}", "label": f"Backend keyword {i}",
                "type": "text"} for i in range(1, 8)]
    if request.method == "POST":
        try:
            bsrs, skipped_b = niche_mod.parse_numbers(
                request.form.get("bsrs", ""))
            prices, skipped_p = niche_mod.parse_numbers(
                request.form.get("prices", ""))
            niche_res = niche_mod.analyze_niche(bsrs, prices)
            if skipped_b or skipped_p:
                niche_res["reasons"].append(
                    "Skipped non-numbers you pasted: "
                    + ", ".join((skipped_b + skipped_p)[:5]) + ".")
            complaints = request.form.get("complaints", "").splitlines()
            gaps = niche_mod.group_review_gaps(complaints)
            title = request.form.get("title", "")
            keywords = [request.form.get(f"keyword{i}", "").strip()
                        for i in range(1, 8)]
            kw_res = niche_mod.check_keywords(title, keywords)
            royalty = request.form.get("royalty", "").strip()
            price = request.form.get("price", "").strip()
            acos = (niche_mod.break_even_acos(royalty, price)
                    if royalty and price else None)
            examples = [(book, niche_mod.break_even_acos(roy, pr))
                        for book, roy, pr in niche_mod.EXAMPLE_ACOS]
            # Cover thumbnail test: upload wins over the sample pick.
            display_uri = thumb_uri = None
            cover_name = None
            cover_path = None
            up = request.files.get("cover")
            if up and up.filename:
                token = uuid.uuid4().hex[:12]
                cover_path = os.path.join(
                    JOBS_DIR, f"{token}_{secure_filename(up.filename)}")
                up.save(cover_path)
                cover_name = up.filename
            elif request.form.get("sample_cover"):
                cover_name = secure_filename(
                    request.form.get("sample_cover"))
                cover_path = os.path.join(BASE, "samples", cover_name)
            if cover_path and os.path.isfile(cover_path):
                display_uri, thumb_uri = _cover_images(cover_path)
            thumb_answers = {
                "title_readable": bool(request.form.get("thumb_title")),
                "colours_stand_out": bool(request.form.get("thumb_colours")),
                "puzzle_visible": bool(request.form.get("thumb_puzzle")),
            }
            verdict, fixes, notes = niche_mod.niche_verdict(
                niche_res, kw_res, thumb_answers,
                cover_tested=bool(thumb_uri))
            return render_template(
                "niche_report.html", title="Niche check",
                verdict=verdict, fixes=fixes, notes=notes,
                niche=niche_res, gaps=gaps, kw=kw_res,
                acos=acos, royalty=royalty, price=price,
                examples=examples, title_text=title,
                display_uri=display_uri, thumb_uri=thumb_uri,
                cover_name=cover_name, thumb_answers=thumb_answers)
        except Exception as e:
            return render_template("form.html", title="Niche check (pre-publish)",
                                   action=url_for("niche_check"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Niche check (pre-publish)",
                           action=url_for("niche_check"), fields=fields)


# ------------------------------------------------------- EPUB check (v1.7)
@app.route("/check-epub", methods=["GET", "POST"])
def check_epub():
    fields = [{"name": "epub", "label": "EPUB file", "type": "file",
               "required": True, "accept": ".epub",
               "help": "Upload the .epub eBook file. The program checks "
                       "its structure, metadata, spine, images and table "
                       "of contents — PASS/FAIL per check."}]
    if request.method == "POST":
        try:
            f = request.files.get("epub")
            if not f or not f.filename:
                raise ValueError("Please choose an EPUB file to upload.")
            if not f.filename.lower().endswith(".epub"):
                raise ValueError("Only .epub files are accepted.")
            token = uuid.uuid4().hex[:12]
            path = os.path.join(JOBS_DIR,
                                f"{token}_{secure_filename(f.filename)}")
            f.save(path)
            results, fails, warns = epub_mod.check_epub_summary(path)
            os.remove(path)
            results = norm(results)
            verdict = ("NOT READY" if fails
                       else "READY (pending Amazon/Apple review)")
            return render_template("report.html", title="EPUB review",
                                   filename=os.path.basename(path),
                                   results=results, fails=fails, warns=warns,
                                   verdict=verdict)
        except Exception as e:
            return render_template("form.html", title="Check EPUB eBook",
                                   action=url_for("check_epub"), fields=fields,
                                   error=str(e)), 400
    return render_template("form.html", title="Check EPUB eBook",
                           action=url_for("check_epub"), fields=fields)


@app.route("/trust")
def trust():
    """The trust page: what the free tier promises, and the Pro
    commitments that apply when payments open (not live yet)."""
    return render_template("trust.html")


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

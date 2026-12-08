#!/usr/bin/env python3
"""KDP Studio Web v1.0 — free web version of the KDP Studio program.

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

from kdp_studio import cover as cover_mod
from kdp_studio import fix, rules, verify

app = Flask(__name__)
# Upload cap. 200 MB locally; on a free host set KDP_MAX_UPLOAD_MB lower
# (40 is a safe start) so one upload cannot fill the disk quota.
MAX_UPLOAD_MB = int(os.environ.get("KDP_MAX_UPLOAD_MB", "200"))
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS_DIR = os.path.join(BASE, "jobs")
os.makedirs(JOBS_DIR, exist_ok=True)

TRIM_CHOICES = ["8.5x11", "8.5x8.5", "6x9", "5.5x8.5", "7x10"]
INK_CHOICES = [("black", "Black ink"), ("color", "Standard color")]
PAPER_CHOICES = [("white", "White paper"), ("cream", "Cream paper")]


# ------------------------------------------------------------------ helpers
def required_pages(form, what):
    """The page count, or a plain message asking for it.

    Spine width, cover size, printing cost and royalty all change with the
    page count, so a blank field used to produce a cover and a price for a
    110-page book that did not exist.
    """
    raw = (form.get("pages") or "").strip()
    if not raw:
        raise ValueError(f"Enter the book's page count. {what} needs it: the "
                         "spine width, the cover size and the printing cost "
                         "all change with it.")
    try:
        pages = int(raw)
    except ValueError:
        raise ValueError(f"Page count must be a whole number, not {raw!r}.")
    if pages < 1:
        raise ValueError("Page count must be at least 1.")
    return pages


def optional_pages(form):
    """The page count if given, else None so the report can say what it
    assumed."""
    raw = (form.get("pages") or "").strip()
    if not raw:
        return None
    try:
        pages = int(raw)
    except ValueError:
        raise ValueError(f"Page count must be a whole number, not {raw!r}.")
    if pages < 1:
        raise ValueError("Page count must be at least 1.")
    return pages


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


COLOR_MODE_CHOICES = [("standard", "Standard color (0.002252\"/page)"),
                      ("premium", "Premium color (0.002347\"/page)")]


PAGES_HELP_INTERIOR = "Leave blank to use the PDF's actual page count."
PAGES_HELP_REQUIRED = ("Required. The spine width, the cover size and the "
                       "printing cost are all calculated from it.")
PAGES_HELP_COVER = ("Required for the spine width. Left blank, the review "
                    "assumes 110 pages and says so.")


def common_fields(pages_default="110", bleed=False, color=False,
                  pages_help=PAGES_HELP_INTERIOR):
    fields = [
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
        {"name": "pages", "label": "Page count", "type": "number",
         "default": pages_default, "help": pages_help},
        {"name": "ink", "label": "Interior ink", "type": "select",
         "options": INK_CHOICES, "default": "black"},
        {"name": "paper", "label": "Paper", "type": "select",
         "options": PAPER_CHOICES, "default": "white"},
    ]
    if color:
        fields.append({"name": "color_mode", "label": "Color mode",
                       "type": "select", "options": COLOR_MODE_CHOICES,
                       "default": "standard",
                       "help": "Only used for color ink. KDP offers color on white paper only."})
    if bleed:
        fields.append({"name": "bleed", "label": "This is a bleed interior",
                       "type": "checkbox",
                       "help": "Tick if the PDF already has 0.125\" bleed (page size trim + 0.125\" x trim + 0.25\")."})
    return fields


# -------------------------------------------------------------------- pages
@app.route("/")
def index():
    tools = [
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
        + common_fields(color=True, pages_help=PAGES_HELP_COVER)
    if request.method == "POST":
        try:
            path = save_upload("cover")
            if not path:
                raise ValueError("Please choose a cover PDF to upload.")
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            results = verify.check_cover(
                path, trim_w, trim_h, pages=optional_pages(request.form),
                ink=request.form.get("ink", "black"),
                paper=request.form.get("paper", "white"),
                color_mode=request.form.get("color_mode", "standard"))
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
    fields = common_fields(color=True, pages_help=PAGES_HELP_REQUIRED)
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = required_pages(request.form, "The cover calculator")
            ink = request.form.get("ink", "black")
            paper = request.form.get("paper", "white")
            color_mode = request.form.get("color_mode", "standard")
            w, h, spine_pt, spine_in = cover_mod.dimensions(
                trim_w, trim_h, pages, ink, paper, color_mode)
            rows = [
                ("Trim", f"{trim_w} x {trim_h} in"),
                ("Pages", str(pages)),
                ("Ink / paper", f"{ink} / {paper}"),
                ("Color mode", color_mode if ink == "color" else "not used"),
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
        {"name": "pages", "label": "Page count", "type": "number",
         "default": "110", "help": PAGES_HELP_REQUIRED},
        {"name": "ink", "label": "Interior ink", "type": "select",
         "options": INK_CHOICES, "default": "color"},
        {"name": "trim", "label": "Trim size", "type": "select",
         "options": [(t, f"{t} in") for t in TRIM_CHOICES], "default": "8.5x11"},
    ]
    if request.method == "POST":
        try:
            price = float(request.form.get("price"))
            pages = required_pages(request.form, "The royalty estimate")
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
    fields = common_fields(color=True, pages_help=PAGES_HELP_REQUIRED) + [
        {"name": "title", "label": "Book title (for the spine)", "type": "text"},
        {"name": "author", "label": "Author (for the spine)", "type": "text"},
        {"name": "back_text", "label": "Back-cover text", "type": "textarea"},
    ]
    if request.method == "POST":
        try:
            trim_w, trim_h = parse_trim(request.form.get("trim", "8.5x11"))
            pages = required_pages(request.form, "The cover template")
            ink = request.form.get("ink", "black")
            paper = request.form.get("paper", "white")
            token = uuid.uuid4().hex[:12]
            out = os.path.join(JOBS_DIR, f"{token}_cover_template.pdf")
            cover_mod.build_cover_skeleton(
                out, trim_w, trim_h, pages, ink, paper,
                title=request.form.get("title", ""),
                author=request.form.get("author", ""),
                back_text=request.form.get("back_text", ""),
                color_mode=request.form.get("color_mode", "standard"))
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

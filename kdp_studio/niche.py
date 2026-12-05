"""KDP Studio — niche-check tool (v1.7): the honest 4-check
pre-publish routine.

Amazon blocks our browser, so this tool NEVER pretends to fetch live
Amazon data. The author pastes what THEY observed on Amazon (BSRs,
prices, 1-3 star complaints, keywords), and the program computes and
judges from those inputs. Every input is labelled "from the author",
every computed value is labelled "computed" — nothing here is live
Amazon data.

The four checks (from the article Salah sent 4 Dec 2026):
  1. Niche + Trademark — judged by AVERAGE BSR and prices, not by
     result count alone. USPTO is a reminder checklist: the program
     cannot query USPTO itself.
  2. Competitor reviews — 1-3 star complaints grouped into gaps,
     each with the answer to build into our book.
  3. Cover thumbnail test — the cover rendered at 120 px wide next
     to full size, with a readability checklist the author ticks.
  4. Backend keywords + break-even ACOS — no keyword repeats
     another, no keyword repeats a title word (Amazon already
     indexes the title); ACOS = (royalty per copy / price) x 100.
"""
import math
import re

# ------------------------------------------------------------------ check 1
# BSR bands (Amazon Best Sellers Rank — lower is better selling).
# A niche is judged by the AVERAGE BSR of its top competitors and by
# their prices, never by how many results a search returns.
BSR_STRONG = 100_000      # average BSR at or below this: strong demand
BSR_WEAK = 400_000        # average BSR above this: weak demand
PRICE_ROOMY = 9.99        # average price at/above: room to price well
PRICE_THIN = 6.00         # average price below: thin margins

USPTO_REMINDER = [
    "Search the exact title phrase on the USPTO trademark database "
    "(TESS) — the program cannot run this search itself.",
    "Search close variants too (singular/plural, word order, synonyms).",
    "Check Class 16 (printed books) and Class 9 (downloadable books).",
    "A live mark in the same class for the same kind of book means "
    "pick another title — do not upload and hope.",
    "Record the search date: a clear result today is not a promise "
    "for tomorrow.",
]


def parse_numbers(text):
    """Parse comma/space separated numbers. Returns (values, skipped)."""
    values, skipped = [], []
    for tok in re.split(r"[\s,;]+", (text or "").strip()):
        if not tok:
            continue
        try:
            values.append(float(tok))
        except ValueError:
            skipped.append(tok)
    return values, skipped


def analyze_niche(bsrs, prices):
    """Judge a niche from the author's pasted BSRs and prices.

    Returns a dict: averages, demand/price judgements, overall
    verdict ('strong' / 'promising' / 'weak') and plain reasons.
    """
    out = {"bsr_count": len(bsrs), "price_count": len(prices),
           "avg_bsr": None, "avg_price": None,
           "demand": None, "price_room": None,
           "verdict": "weak", "reasons": []}
    if not bsrs:
        out["reasons"].append(
            "No competitor BSRs pasted — paste at least 3 BSRs from "
            "the top books in this niche, or the niche cannot be judged.")
        return out
    out["avg_bsr"] = sum(bsrs) / len(bsrs)
    out["min_bsr"] = min(bsrs)
    out["max_bsr"] = max(bsrs)
    if len(bsrs) < 3:
        out["reasons"].append(
            f"Only {len(bsrs)} BSR(s) pasted — the average is shaky. "
            "Paste 5-10 BSRs from the top books for a fair average.")
    if out["avg_bsr"] <= BSR_STRONG:
        out["demand"] = "strong"
        out["reasons"].append(
            f"Average BSR {out['avg_bsr']:,.0f} — strong demand: the "
            "top books in this niche sell well.")
    elif out["avg_bsr"] <= BSR_WEAK:
        out["demand"] = "moderate"
        out["reasons"].append(
            f"Average BSR {out['avg_bsr']:,.0f} — moderate demand: "
            "the niche sells, but slowly. Your book must stand out "
            "to earn its place.")
    else:
        out["demand"] = "weak"
        out["reasons"].append(
            f"Average BSR {out['avg_bsr']:,.0f} — weak demand: the "
            "top books barely sell. Think twice before building here.")
    if prices:
        out["avg_price"] = sum(prices) / len(prices)
        if out["avg_price"] >= PRICE_ROOMY:
            out["price_room"] = "roomy"
            out["reasons"].append(
                f"Average price ${out['avg_price']:.2f} — room to "
                "price your book well and still earn a royalty.")
        elif out["avg_price"] >= PRICE_THIN:
            out["price_room"] = "thin"
            out["reasons"].append(
                f"Average price ${out['avg_price']:.2f} — thin: "
                "check your royalty at that price before you commit.")
        else:
            out["price_room"] = "low"
            out["reasons"].append(
                f"Average price ${out['avg_price']:.2f} — very low: "
                "buyers in this niche expect cheap books, so your "
                "royalty per copy will be small.")
    else:
        out["reasons"].append(
            "No competitor prices pasted — paste the prices too, so "
            "the program can judge whether the niche pays.")
    if out["demand"] == "strong" and out["price_room"] != "low":
        out["verdict"] = "strong"
    elif out["demand"] == "weak":
        out["verdict"] = "weak"
    else:
        out["verdict"] = "promising"
    return out


# ------------------------------------------------------------------ check 2
# Complaint keyword -> (gap label, the answer to build into our book).
REVIEW_GAP_BUCKETS = [
    (("too easy", "too simple", "too basic", "for kids", "childish"),
     "Difficulty too low",
     "Add harder puzzles and a real difficulty range (Easy to Hard), "
     "and say the range on the cover."),
    (("too hard", "too difficult", "impossible", "could not solve",
      "unsolvable", "no solution"),
     "Difficulty too high / unsolvable",
     "Add an Easy section and a How to Play page; solver-verify every "
     "puzzle (unique solution) before upload."),
    (("answer key", "answers", "no key", "no solution", "solutions"),
     "Missing answer key",
     "Put a full answer key at the back — and say so on the cover."),
    (("small print", "too small", "tiny", "hard to read", "large print"),
     "Print too small",
     "Offer a large-print edition: bigger grids, bigger letters."),
    (("repetitive", "same", "repeat", "boring", "all alike"),
     "Puzzles feel repetitive",
     "More puzzle types and varied themes; every puzzle generated fresh, "
     "never copied twice."),
    (("paper", "print quality", "blurry", "faded", "ink"),
     "Print quality",
     "Check image DPI (300+) and run the interior review before upload."),
    (("too few", "not enough", "too short", "few puzzles"),
     "Too few puzzles",
     "Build a bigger book (100-300 puzzles) and put the count on the cover."),
    (("mistake", "error", "wrong", "incorrect"),
     "Errors in the book",
     "Solver-verify every puzzle before upload — Sudoku unique solution, "
     "crossword letters checked, maze solved by BFS."),
    (("price", "expensive", "overpriced", "not worth"),
     "Price complaints",
     "Check the break-even ACOS and the royalty at your price, and price "
     "against the average competitor price."),
    (("cover",),
     "Cover complaints",
     "Redesign the cover with the trend brief + critic check, and test it "
     "at 120 px wide before you publish."),
]


def group_review_gaps(complaints):
    """Group pasted 1-3 star complaints into gaps.

    complaints: list of strings (one complaint per line, as pasted).
    Returns a list of {gap, complaints, our_answer} — one entry per
    gap that matched, plus an "Other" entry for unmatched lines.
    """
    grouped = {}
    other = []
    for line in complaints:
        text = (line or "").strip()
        if not text:
            continue
        low = text.lower()
        hit = None
        for keywords, gap, answer in REVIEW_GAP_BUCKETS:
            if any(k in low for k in keywords):
                hit = (gap, answer)
                break
        if hit is None:
            other.append(text)
        else:
            grouped.setdefault(hit, []).append(text)
    out = [{"gap": gap, "complaints": lines, "our_answer": answer}
           for (gap, answer), lines in grouped.items()]
    if other:
        out.append({"gap": "Other — read it yourself",
                    "complaints": other,
                    "our_answer": "No bucket matched these lines. Read "
                    "them yourself — they may hide a real gap the "
                    "buckets miss."})
    return out


# ------------------------------------------------------------------ check 4
def _words(text):
    return [w for w in re.split(r"[^a-z0-9]+", (text or "").lower())
            if w]


def check_keywords(title, keywords):
    """Check 7 backend keywords against KDP's rules.

    - no keyword longer than 50 characters;
    - no word repeated across two different keywords;
    - no word repeated from the title (Amazon already indexes it).
    Returns {per_keyword, issues, passed, fixes}.
    """
    title_words = set(_words(title))
    seen = {}  # word -> first keyword index that used it
    per_keyword = []
    issues = []
    for i, kw in enumerate(keywords):
        kw = (kw or "").strip()
        entry = {"keyword": kw, "issues": []}
        if not kw:
            entry["issues"].append("empty — fill it or leave it out")
            per_keyword.append(entry)
            continue
        if len(kw) > 50:
            entry["issues"].append(
                f"{len(kw)} characters — Amazon allows 50 per keyword")
        words = _words(kw)
        if len(words) != len(set(words)):
            entry["issues"].append("a word repeats inside this keyword")
        for w in set(words):
            if w in title_words:
                entry["issues"].append(
                    f"word '{w}' is already in the title — Amazon "
                    "already indexes the title, so this wastes a keyword")
            elif w in seen:
                entry["issues"].append(
                    f"word '{w}' is already in keyword {seen[w] + 1} — "
                    "do not repeat a word across keywords")
            else:
                seen[w] = i
        per_keyword.append(entry)
    filled = [e for e in per_keyword if e["keyword"]]
    if len(filled) < 7:
        issues.append(f"only {len(filled)} keyword(s) filled — Amazon "
                      "allows 7, use them all")
    for i, e in enumerate(per_keyword):
        for msg in e["issues"]:
            issues.append(f"Keyword {i + 1} "
                          f"('{e['keyword']}'): {msg}")
    return {"per_keyword": per_keyword, "issues": issues,
            "passed": not issues,
            "fixes": issues}


def break_even_acos(royalty, price):
    """Break-even ACOS = (royalty per copy / price) x 100.

    Above this ACOS an ad loses money; below it, it earns. Returns a
    float rounded to 1 decimal, or None when the price is not usable.
    """
    try:
        royalty = float(royalty)
        price = float(price)
    except (TypeError, ValueError):
        return None
    if price <= 0 or royalty < 0:
        return None
    return round(royalty / price * 100, 1)


# Examples from our own books (labelled as examples, NOT live data):
# (book, royalty per copy, price) — ACOS computed by break_even_acos.
EXAMPLE_ACOS = [
    ("Detective Academy", 3.57, 14.99),
    ("Word Search", 5.55, 13.99),
    ("Color Quest Collection", 5.10, 14.99),
]


# ------------------------------------------------------------------ verdict
def niche_verdict(niche, keyword_result, thumb_answers,
                  cover_tested=False):
    """Overall verdict: READY only when the niche is not weak, the
    keywords pass, and — when a cover was tested — the author ticked
    every thumbnail check. Returns (verdict, fix_list, notes)."""
    fixes = []
    notes = []
    if niche["verdict"] == "weak":
        fixes.append("Niche is weak — reconsider the niche, or prove "
                     "with better BSRs that the demand is there.")
    elif niche["verdict"] == "promising":
        fixes.append("Niche is only promising — sharpen the book "
                     "(difficulty range, answer key, cover) so it "
                     "beats the books already there.")
    if not keyword_result["passed"]:
        fixes.extend(keyword_result["fixes"])
    if cover_tested:
        for key, label in (("title_readable", "title readable at 120 px"),
                           ("colours_stand_out",
                            "colours stand out from competitors"),
                           ("puzzle_visible", "puzzle visible at 120 px")):
            if not thumb_answers.get(key):
                fixes.append(f"Cover thumbnail: {label} — not ticked. "
                             "Fix the cover, then re-test it at 120 px.")
    else:
        notes.append("Cover thumbnail: no cover uploaded — upload your "
                     "cover (or pick a generated one) to test it at "
                     "120 px wide.")
    verdict = "READY" if not fixes else "NEEDS WORK"
    return verdict, fixes, notes

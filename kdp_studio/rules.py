"""KDP Studio — rules engine.

Every rule here comes from the Amazon KDP Help study completed 20 Nov 2026
(~/workspace/research_notes/amazon-kdp-complete-study-20261120-1615/report.md)
and the design checklist ~/workspace/kdp-design-checklist.md, plus corrections
learned since (noted inline with dates).

IMPORTANT: Amazon's own review is always the final word. Figures marked
"estimate" must be confirmed on KDP's pricing page before publishing.

v1.8.3 (9 Dec 2026): spine rates, page-count limits and the US
printing-cost table were corrected against KDP's published figures
after a review of another assistant's branch found real errors here
(standard colour was using the premium-colour spine factor, and the
printing-cost formula was approximate). See
docs/review-other-assistant-main.md.
"""
import re
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from . import i18n

# ---------------------------------------------------------------- constants
BLEED_IN = 0.125          # bleed on top/bottom/outside only — never gutter
SAFE_ZONE_IN = 0.25       # keep non-bleed content this far from every edge
MIN_FONT_PT = 7.0
MIN_DPI = 300
MAX_DPI = 600
MAX_PDF_MB = 650
MAX_TITLE_CHARS = 200     # title + subtitle together
MAX_DESC_CHARS = 4000
MAX_KEYWORDS = 7
MAX_KEYWORD_CHARS = 50
MAX_CATEGORIES = 3
SPINE_TEXT_MIN_PAGES = 80  # KDP: >79 pages; use 80 as the safe rule
SPINE_TEXT_CLEARANCE_IN = 0.0625
BARCODE_W_IN, BARCODE_H_IN = 2.0, 1.2

# Gutter (inside margin) by page count, and outside/top/bottom minimums.
# (page range) -> (gutter, outside_no_bleed, outside_with_bleed) in inches
GUTTER_TABLE = [
    ((24, 150), 0.375, 0.25, 0.375),
    ((151, 300), 0.5, 0.25, 0.375),
    ((301, 500), 0.625, 0.25, 0.375),
    ((501, 700), 0.75, 0.25, 0.375),
    ((701, 828), 0.875, 0.25, 0.375),
]

# Spine thickness per page (inches), KDP's published factors.
# CORRECTED v1.8.3: standard colour uses the SAME factor as black ink
# on white paper (0.002252"); only PREMIUM colour is thicker
# (0.002347"). Before this fix every standard-colour cover we sized
# was too wide by 0.000095"/page (0.0105" at 110 pages, growing with
# page count). Colour interiors print on white paper only — KDP does
# not offer colour on cream or groundwood.
SPINE_RATE = {
    ("black", "white"): 0.002252,
    ("black", "cream"): 0.0025,
    ("black", "groundwood"): 0.00235,
    ("color", "white"): 0.002252,    # standard colour
    ("premium", "white"): 0.002347,  # premium colour
}

INK_LABELS = {
    "black": "black ink",
    "color": "standard colour",
    "premium": "premium colour",
}


def normalize_ink(ink):
    """Canonical ink name: 'black' | 'color' (standard) | 'premium'."""
    ink = (ink or "black").strip().lower().replace("-", "_")
    if ink in ("color", "colour", "standard", "standard_color",
               "standard_colour"):
        return "color"
    if ink in ("premium", "premium_color", "premium_colour"):
        return "premium"
    if ink in ("black", "bw", "b_w", "black_white"):
        return "black"
    raise ValueError(f"unknown ink {ink!r} — use black, color "
                     "(standard colour) or premium (premium colour)")


# Page-count limits (paperback unless noted)
PAGE_LIMITS = {
    "paperback": (24, 828),
    "paperback_large_trim": (24, 590),   # 8.5x8.5 / 8.5x11 cap
    "hardcover": (75, 550),
    "color_standard": (72, 600),
}

# Paperback page ranges by trim class and ink/paper, from KDP's
# published trim-size table (checked Dec 2026). Keys are
# (ink, paper); colour is white-paper only.
_BASELINE_LIMITS = {           # most trims, 5x8 through 8x10
    ("black", "white"): (24, 828),
    ("black", "cream"): (24, 776),
    ("black", "groundwood"): (24, 812),
    ("color", "white"): (72, 600),
    ("premium", "white"): (24, 828),
}
_TRIM_LIMITS = [
    # ((trim_w, trim_h), limits) — trims that differ from the baseline
    ((8.25, 6.0), {("black", "white"): (24, 800),
                   ("black", "cream"): (24, 750),
                   ("black", "groundwood"): (24, 784),
                   ("color", "white"): (72, 600),
                   ("premium", "white"): (24, 800)}),
    ((8.25, 8.25), {("black", "white"): (24, 800),
                    ("black", "cream"): (24, 750),
                    ("black", "groundwood"): (24, 784),
                    ("color", "white"): (72, 600),
                    ("premium", "white"): (24, 800)}),
    ((8.5, 8.5), {("black", "white"): (24, 590),
                  ("black", "cream"): (24, 550),
                  ("black", "groundwood"): (24, 578),
                  ("color", "white"): (72, 600),
                  ("premium", "white"): (24, 590)}),
    ((8.5, 11.0), {("black", "white"): (24, 590),
                   ("black", "cream"): (24, 550),
                   ("black", "groundwood"): (24, 578),
                   ("color", "white"): (72, 600),
                   ("premium", "white"): (24, 590)}),
    ((8.27, 11.69), {("black", "white"): (24, 780),   # A4: no std colour
                     ("black", "cream"): (24, 730),
                     ("black", "groundwood"): (24, 764),
                     ("premium", "white"): (24, 590)}),
]


def page_limits(trim_w, trim_h, ink="black", paper="white"):
    """(min_pages, max_pages) KDP accepts for this paperback, or None
    when KDP does not offer the combination (colour on cream /
    groundwood, standard colour on A4)."""
    ink = normalize_ink(ink)
    paper = (paper or "white").strip().lower()
    table = _BASELINE_LIMITS
    for (tw, th), limits in _TRIM_LIMITS:
        if abs(trim_w - tw) < 0.02 and abs(trim_h - th) < 0.02:
            table = limits
            break
    return table.get((ink, paper))


def page_count_problem(pages, trim_w, trim_h, ink="black", paper="white"):
    """Plain-language problem with this page count, or None if KDP
    accepts it. Used by the interior/cover checks and the builder."""
    ink = normalize_ink(ink)
    paper = (paper or "white").strip().lower()
    limits = page_limits(trim_w, trim_h, ink, paper)
    combo = f"{INK_LABELS[ink]} on {paper} paper"
    if limits is None:
        if ink != "black" and paper != "white":
            return (f"KDP does not offer colour interiors on {paper} "
                    "paper — colour books print on white paper. "
                    "Choose white paper or black ink.")
        return (f"KDP does not offer {combo} at "
                f"{trim_w:g}x{trim_h:g} in.")
    lo, hi = limits
    if pages < lo:
        return (f"{pages} pages is below KDP's minimum for {combo} at "
                f"{trim_w:g}x{trim_h:g} in: {lo}-{hi} pages.")
    if pages > hi:
        return (f"{pages} pages is above KDP's maximum for {combo} at "
                f"{trim_w:g}x{trim_h:g} in: {lo}-{hi} pages.")
    return None

# KDP weekly title limits (from 21 Sep / 5 Oct 2026)
WEEKLY_CREATE_LIMIT = 2
WEEKLY_SUBMIT_LIMIT = 2

# Metadata
ALLOWED_DESC_TAGS = {"br", "p", "b", "em", "i", "u", "h4", "h5", "h6",
                     "ol", "ul", "li"}

# ---------------------------------------------------------------- lookups
def gutter_for(pages, bleed=False):
    """Return (gutter_in, outside_min_in) for a page count.

    Counts outside the table are clamped to the nearest row instead
    of raising: the page-limit check reports the real problem, and a
    margin check on a too-short/too-long book should still run."""
    pages = max(GUTTER_TABLE[0][0][0], min(pages, GUTTER_TABLE[-1][0][1]))
    for (lo, hi), gutter, out_nb, out_b in GUTTER_TABLE:
        if lo <= pages <= hi:
            return gutter, (out_b if bleed else out_nb)
    raise AssertionError("unreachable: clamped page count")


def spine_rate(ink, paper):
    """Spine thickness per page in inches.

    ink: 'black' | 'color' (standard colour) | 'premium'."""
    ink = normalize_ink(ink)
    paper = (paper or "white").strip().lower()
    try:
        return SPINE_RATE[(ink, paper)]
    except KeyError:
        if ink != "black" and paper != "white":
            raise ValueError(
                f"KDP does not offer colour interiors on {paper} "
                "paper — colour books print on white paper. "
                "Choose white paper or black ink.")
        raise ValueError(f"no spine rate for ink={ink!r} paper={paper!r}")


def spine_width_in(pages, ink="black", paper="white"):
    return pages * spine_rate(ink, paper)


def cover_dimensions_in(trim_w, trim_h, pages, ink="black", paper="white",
                        bleed=True):
    """Full cover size in inches: (width, height, spine_width).

    Width  = bleed + back + spine + front + bleed
    Height = bleed + trim + bleed
    """
    b = BLEED_IN if bleed else 0.0
    spine = spine_width_in(pages, ink, paper)
    return (b + trim_w + spine + trim_w + b, b + trim_h + b, spine)


def cover_dimensions_pt(trim_w, trim_h, pages, ink="black", paper="white",
                        bleed=True):
    w, h, s = cover_dimensions_in(trim_w, trim_h, pages, ink, paper, bleed)
    return (w * 72.0, h * 72.0, s * 72.0)


def bleed_page_size_pt(trim_w, trim_h):
    """Page size of a bleed PDF: +0.125\" wide, +0.25\" tall vs trim."""
    return ((trim_w + BLEED_IN) * 72.0, (trim_h + 2 * BLEED_IN) * 72.0)


# ---------------------------------------------------------------- pricing
# US (Amazon.com) paperback printing cost, KDP's published table
# (Paperback Printing Cost help page; re-verified Dec 2026 against
# several independent reproductions of the table). A trim is LARGE
# when wider than 6.12" or taller than 9". Short black-ink and
# premium-colour books pay a flat fee with no per-page charge.
# Anchors: black large 110pp = $2.84 flat (royalty $3.15 at $9.99);
# standard colour large 110pp = $1 + 110x$0.0402 = $5.42
# (royalty $3.57 at $14.99); black regular 24pp = $2.30 flat.
def is_large_trim(trim_w, trim_h=None):
    return trim_w > 6.12 or (trim_h is not None and trim_h > 9.0)


def printing_cost_usd(pages, ink="black", trim_w=8.5, trim_h=None,
                      paper="white"):
    """US printing cost from KDP's table. Returns (cost, note).

    ink: 'black' | 'color' (standard) | 'premium'. Cost is rounded
    to the cent, as KDP rounds it."""
    ink = normalize_ink(ink)
    paper = (paper or "white").strip().lower()
    large = is_large_trim(trim_w, trim_h)
    size = "large trim" if large else "regular trim"
    if ink == "black" and paper == "groundwood":
        if pages <= 112:
            cost, how = (2.75 if large else 2.23), "flat, 24-112 pages"
        else:
            rate = 0.0162 if large else 0.0114
            cost, how = Decimal(1) + Decimal(str(rate)) * pages, f"$1.00 + ${rate}/page"
        note = f"black ink, groundwood, {size}: {how}"
    elif ink == "black":
        if pages <= 110:
            cost, how = (2.84 if large else 2.30), "flat, 24-110 pages"
        else:
            rate = 0.017 if large else 0.012
            cost, how = Decimal(1) + Decimal(str(rate)) * pages, f"$1.00 + ${rate}/page"
        note = f"black ink, {size}: {how}"
    elif ink == "color":
        if paper != "white":
            raise ValueError(
                f"KDP does not offer colour interiors on {paper} "
                "paper — colour books print on white paper.")
        rate = 0.0402 if large else 0.0255
        cost = Decimal(1) + Decimal(str(rate)) * pages
        note = f"standard colour, {size}: $1.00 + ${rate}/page (72-600 pages)"
    else:  # premium colour
        if paper != "white":
            raise ValueError(
                f"KDP does not offer colour interiors on {paper} "
                "paper — colour books print on white paper.")
        if pages <= 40:
            cost, how = (4.20 if large else 3.60), "flat, 24-40 pages"
        else:
            rate = 0.08 if large else 0.065
            cost, how = Decimal(1) + Decimal(str(rate)) * pages, f"$1.00 + ${rate}/page"
        note = f"premium colour, {size}: {how}"
    # KDP rounds to the cent, half up (150pp standard colour regular
    # is $4.825 -> $4.83; Python's round() would give $4.82).
    return float(Decimal(cost).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)), note


# KDP sets a minimum list price "to ensure the royalties you earn are always
# enough to cover the cost to print your book", and caps the list price at
# 250 USD on Amazon.com (Paperback Royalty help page, G201834330). The rate
# is 50% at or below $9.98 and 60% at or above $9.99.
PRICE_MAX_USD = 250.00
ROYALTY_RATE_LOW = 0.50
ROYALTY_RATE_HIGH = 0.60
ROYALTY_RATE_HIGH_FROM = 9.99


def royalty_rate_for(price):
    """The royalty rate KDP pays on this list price (Amazon.com)."""
    return (ROYALTY_RATE_HIGH if price >= ROYALTY_RATE_HIGH_FROM
            else ROYALTY_RATE_LOW)


def minimum_list_price(pages, ink="black", trim_w=8.5, trim_h=None,
                       paper="white"):
    """Lowest list price KDP allows: the one where the royalty covers
    printing, in whichever rate band that price falls into."""
    cost, _note = printing_cost_usd(pages, ink, trim_w, trim_h, paper)
    cents = Decimal(str(cost))
    low = float((cents / Decimal(str(ROYALTY_RATE_LOW))).quantize(
        Decimal("0.01"), rounding=ROUND_CEILING))
    if low <= ROYALTY_RATE_HIGH_FROM - 0.01:
        return low
    high = float((cents / Decimal(str(ROYALTY_RATE_HIGH))).quantize(
        Decimal("0.01"), rounding=ROUND_CEILING))
    return max(high, ROYALTY_RATE_HIGH_FROM)


def page_count_problem_detail(pages, trim_w, trim_h, ink="black",
                              paper="white"):
    """page_count_problem() as a translatable (template, params) message.

    Same branches and same English wording, kept as a template so a page
    can show the reason in the reader's language (i18n.t_detail)."""
    ink = normalize_ink(ink)
    paper = (paper or "white").strip().lower()
    limits = page_limits(trim_w, trim_h, ink, paper)
    trim = f"{trim_w:g}x{trim_h:g}"
    ink_paper = {"ink": INK_LABELS[ink], "paper": f"{paper} paper"}
    if limits is None:
        if ink != "black" and paper != "white":
            return ("KDP does not offer colour interiors on {paper} \u2014 "
                    "colour books print on white paper. Choose white paper "
                    "or black ink.", {"paper": f"{paper} paper"})
        return ("KDP does not offer {ink} on {paper} at {trim} in.",
                {**ink_paper, "trim": trim})
    lo, hi = limits
    params = {**ink_paper, "trim": trim, "pages": pages,
              "lo": lo, "hi": hi}
    if pages < lo:
        return ("{pages} pages is below KDP's minimum for {ink} on {paper} "
                "at {trim} in: {lo}-{hi} pages.", params)
    if pages > hi:
        return ("{pages} pages is above KDP's maximum for {ink} on {paper} "
                "at {trim} in: {lo}-{hi} pages.", params)
    return None


def pricing_problem_detail(price, pages, ink="black", trim_w=8.5,
                           trim_h=None, paper="white"):
    """pricing_problem() as a translatable (template, params) message.

    The templates are the English source strings, which are also the keys
    of the Arabic table in kdp_studio/i18n.py, so the royalty page can show
    the whole refusal in the UI language.
    """
    # The printability check needs both trim dimensions; callers that only
    # know the width still get the price checks below.
    if trim_h is not None:
        unprintable = page_count_problem_detail(pages, trim_w, trim_h,
                                                ink, paper)
        if unprintable:
            return ("KDP cannot print this book, so there is no royalty to "
                    "estimate: {reason}", {"reason": unprintable})
    if price is None or price <= 0:
        return ("Enter a list price above $0.00.", {})
    if price > PRICE_MAX_USD:
        return ("${price} is above KDP's maximum list price of ${max} "
                "for Amazon.com.",
                {"price": f"{price:.2f}", "max": f"{PRICE_MAX_USD:.2f}"})
    floor = minimum_list_price(pages, ink, trim_w, trim_h, paper)
    if price < floor - 1e-9:
        cost, _note = printing_cost_usd(pages, ink, trim_w, trim_h, paper)
        rate = royalty_rate_for(price)
        loss = -round(rate * price - cost, 2)
        at_floor = round(royalty_rate_for(floor) * floor - cost, 2)
        return ("${price} is below the lowest price KDP allows for this "
                "book. Printing it costs ${cost} a copy, so at ${price} "
                "you would lose ${loss} on every sale. KDP sets a minimum "
                "list price that covers the printing cost: ${floor} or "
                "more ({rate_pct}% of ${floor} is ${floor_royalty}, less "
                "${cost} to print, leaves ${at_floor}).",
                {"price": f"{price:.2f}", "cost": f"{cost:.2f}",
                 "loss": f"{loss:.2f}", "floor": f"{floor:.2f}",
                 "rate_pct": int(round(royalty_rate_for(floor) * 100)),
                 "floor_royalty": f"{round(royalty_rate_for(floor) * floor, 2):.2f}",
                 "at_floor": f"{at_floor:.2f}"})
    return None


def pricing_problem(price, pages, ink="black", trim_w=8.5, trim_h=None,
                    paper="white"):
    """Plain-language reason this book cannot be sold at this price, or None.

    The three ways a royalty estimate becomes a number the author can never
    collect: a page count KDP will not print, a list price above KDP's
    maximum, and a list price below the minimum that covers printing.
    """
    return i18n.t_detail(
        pricing_problem_detail(price, pages, ink, trim_w, trim_h, paper))


def print_royalty_usd(price, pages, ink="black", trim_w=8.5,
                      trim_h=None, paper="white"):
    """US print royalty. 60% at $9.99+, 50% at $9.98 and below (10 Jun 2025).

    Raises ValueError with the reason when KDP would not print the book or
    would not allow the price, so no surface can print a royalty the author
    could never collect."""
    problem = pricing_problem(price, pages, ink, trim_w, trim_h, paper)
    if problem:
        raise ValueError(problem)
    cost, note = printing_cost_usd(pages, ink, trim_w, trim_h, paper)
    rate = royalty_rate_for(price)
    return round(rate * price - cost, 2), cost, note


def ebook_royalty_usd(price, delivery_mb=0.0):
    """Kindle eBook royalty, Amazon.com. 70% band $2.99-$12.99 (7 Jul 2026);
    35% outside the band; delivery $0.15/MB."""
    rate = 0.70 if 2.99 <= price <= 12.99 else 0.35
    return round(rate * price - 0.15 * delivery_mb, 2)


# ---------------------------------------------------------------- metadata
def check_metadata(title, subtitle="", description="", keywords=(),
                   categories=()):
    """Check KDP metadata limits. Returns a list of (level, message)."""
    out = []
    total = len(title) + len(subtitle)
    if total >= MAX_TITLE_CHARS:
        out.append(("FAIL", f"title+subtitle is {total} chars, "
                            f"must be under {MAX_TITLE_CHARS}"))
    else:
        out.append(("PASS", f"title+subtitle {total} chars (< {MAX_TITLE_CHARS})"))
    if len(description) > MAX_DESC_CHARS:
        out.append(("FAIL", f"description is {len(description)} chars, "
                            f"max {MAX_DESC_CHARS}"))
    else:
        out.append(("PASS", f"description {len(description)} chars "
                            f"(<= {MAX_DESC_CHARS})"))
    for bad in ("http://", "https://", "www."):
        if bad in description:
            out.append(("FAIL", f"description contains a URL ({bad!r})"))
            break
    if len(keywords) > MAX_KEYWORDS:
        out.append(("FAIL", f"{len(keywords)} keywords, max {MAX_KEYWORDS}"))
    else:
        out.append(("PASS", f"{len(keywords)} keywords (max {MAX_KEYWORDS})"))
    for kw in keywords:
        if len(kw) > MAX_KEYWORD_CHARS:
            out.append(("FAIL", f"keyword too long ({len(kw)} chars): {kw!r}"))
    if len(categories) > MAX_CATEGORIES:
        out.append(("FAIL", f"{len(categories)} categories, "
                            f"max {MAX_CATEGORIES}"))
    else:
        out.append(("PASS", f"{len(categories)} categories "
                            f"(max {MAX_CATEGORIES})"))
    out.extend(_metadata_content_checks(
        title, subtitle, description, keywords))
    return out


# Content KDP rejects in metadata even when lengths are fine
# (v1.8.3, adopted from the other assistant's review): testimonial
# quotes and review requests in the description, prices/promotions,
# contact details, emoji, and sales-rank claims in title/keywords.
# Bare "free" / "price" are only a WARN — both can be innocent in a
# puzzle-book description ("free your mind", "price" as a topic).
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE_RE = re.compile(r"(?:\+?\d[\s().-]?){7,}\d")
_MONEY_RE = re.compile(
    r"[$£€]\s?\d|\b\d+(?:\.\d{2})?\s?(?:USD|dollars?|pounds?|euros?)\b",
    re.IGNORECASE)
_RANK_RE = re.compile(
    r"best[\s-]?seller|best[\s-]?selling|#\s?1\s+best|"
    r"number\s+one\s+best|amazon\s+best", re.IGNORECASE)
_REVIEW_REQUEST_RE = re.compile(
    r"leave\s+(?:a|an|your|us\s+a)\s+(?:\w+\s+)?review|"
    r"please\s+(?:leave|write|post)\s+(?:a\s+)?review|"
    r"rate\s+(?:this|the)\s+book|review\s+on\s+amazon|"
    r"honest\s+review\s+(?:please|appreciated|welcome)", re.IGNORECASE)
_TESTIMONIAL_RE = re.compile(
    r"readers?\s+(?:say|love|rave)|reviewers?\s+say|praise\s+for|"
    r"\b5[\s-]?star(?:s|red)?\s+reviews?\b|"
    r"[\"“][^\"”]{10,}[\"”]\s*(?:—|--|-|–)\s*[A-Z]",
    re.IGNORECASE)
_PROMO_RE = re.compile(
    r"\d+\s?%\s*off|limited[\s-]?time|buy\s+now|order\s+now|"
    r"on\s+sale|discount(?:ed)?\s+(?:price|offer)|special\s+offer",
    re.IGNORECASE)


def _metadata_content_checks(title, subtitle, description, keywords):
    out = []
    title_text = f"{title} {subtitle}".strip()
    keyword_text = " ".join(keywords)
    plain_desc = re.sub(r"<[^>]+>", " ", description or "")

    def scan(level, pattern, text, where, what):
        m = pattern.search(text or "")
        if m:
            out.append((level, f"{where} contains {what}: "
                               f"{m.group(0)!r} — KDP rejects this; "
                               "remove it"))
            return True
        return False

    scan("FAIL", _RANK_RE, title_text, "title/subtitle",
         "a sales-rank claim")
    scan("FAIL", _RANK_RE, keyword_text, "keywords",
         "a sales-rank claim")
    scan("WARN", _RANK_RE, plain_desc, "description",
         "a sales-rank claim")
    scan("FAIL", _EMOJI_RE, title_text, "title/subtitle", "an emoji")
    scan("FAIL", _EMOJI_RE, plain_desc, "description", "an emoji")
    scan("FAIL", _EMOJI_RE, keyword_text, "keywords", "an emoji")
    scan("FAIL", _MONEY_RE, title_text, "title/subtitle", "a price")
    scan("FAIL", _MONEY_RE, plain_desc, "description", "a price")
    scan("FAIL", _PROMO_RE, title_text, "title/subtitle",
         "promotional wording")
    scan("FAIL", _PROMO_RE, plain_desc, "description",
         "promotional wording")
    scan("FAIL", _REVIEW_REQUEST_RE, plain_desc, "description",
         "a request for reviews")
    scan("FAIL", _TESTIMONIAL_RE, plain_desc, "description",
         "a testimonial/review quote")
    scan("FAIL", _EMAIL_RE, plain_desc, "description",
         "an email address")
    scan("FAIL", _PHONE_RE, plain_desc, "description",
         "a phone number")
    for word in ("free", "price"):
        if re.search(rf"\b{word}\b", plain_desc, re.IGNORECASE):
            out.append(("WARN", f"description uses the word {word!r} — "
                                "fine if it is part of the content, but "
                                "KDP rejects pricing/promotion wording; "
                                "double-check the sentence"))
    if not any(level == "FAIL" for level, _ in out):
        out.append(("PASS", "metadata content: no rank claims, prices, "
                            "promotions, review requests, testimonials, "
                            "contact details or emoji found"))
    return out


AI_DISCLOSURE = (
    "AI-generated text/images/translations must be disclosed per format, "
    "even after substantial edits. AI-assisted content needs no disclosure. "
    "KDP form: Yes -> Texts / Images / Translations each: None | Some "
    "sections, minimal/extensive editing | Entire work, minimal/extensive "
    "editing. Then tick the confirmation checkbox."
)

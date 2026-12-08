import re

"""KDP Studio — rules engine.

Every rule here comes from the Amazon KDP Help study completed 20 Nov 2026
(~/workspace/research_notes/amazon-kdp-complete-study-20261120-1615/report.md)
and the design checklist ~/workspace/kdp-design-checklist.md, plus corrections
learned since (noted inline with dates).

IMPORTANT: Amazon's own review is always the final word. Figures marked
"estimate" must be confirmed on KDP's pricing page before publishing.
"""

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
# A cover built from KDP's own numbers lands within a few hundredths of a
# point of the computed wrap (the published 110-page wrap is 0.006 pt off),
# so 0.1 pt separates rounding from a real error. The old 1 pt tolerance
# let a 0.75 pt error pass as "exact".
COVER_SIZE_TOLERANCE_PT = 0.1
# The same tenth of a point for an interior page. A page written as 611.98 pt
# is rounding; a page written as 612.5 pt is half a point of ink in the wrong
# place, and the old 1 pt tolerance waved it through.
PAGE_SIZE_TOLERANCE_PT = 0.1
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

# Spine thickness per page (inches), from KDP's Create a Paperback Cover
# page (checked 8 Dec 2026). The rate depends on ink, paper and, for color
# ink, the color mode:
#   black ink, white paper       0.002252
#   black ink, cream paper       0.0025
#   black ink, groundwood paper  0.00235
#   Standard Color, white paper  0.002252
#   Premium Color, white paper   0.002347
# Color interiors are printed on white paper only, so there is no color
# rate for cream or groundwood.
SPINE_RATE = {
    ("black", "white"): 0.002252,
    ("black", "cream"): 0.0025,
    ("black", "groundwood"): 0.00235,
}
SPINE_RATE_COLOR = {
    ("standard", "white"): 0.002252,
    ("premium", "white"): 0.002347,
}

# Page-count limits, paperback. The cap is not one number: 8.5x11 black ink
# stops at 590 pages while 7x10 allows 828, so the trim decides. Table read
# from KDP's trim size specifications (Amazon.com, checked 8 Dec 2026).
# Keyed by (ink, paper); color ink is printed on white paper only, and
# standard color is a different press with its own floor of 72 pages.
PAGE_LIMIT_DEFAULT = {
    ("black", "white"): (24, 828),
    ("black", "cream"): (24, 776),
    ("black", "groundwood"): (24, 812),
    ("color", "white"): (72, 600),        # standard color
    ("premium", "white"): (24, 828),      # premium color
}

# Trims whose limits differ from the default row. None means KDP does not
# offer that combination at all.
PAGE_LIMIT_BY_TRIM = {
    (8.25, 6.0): {
        ("black", "white"): (24, 800),
        ("black", "cream"): (24, 750),
        ("black", "groundwood"): (24, 784),
        ("color", "white"): (72, 600),
        ("premium", "white"): (24, 800),
    },
    (8.25, 8.25): {
        ("black", "white"): (24, 590),
        ("black", "cream"): (24, 550),
        ("black", "groundwood"): (24, 578),
        ("color", "white"): (72, 600),
        ("premium", "white"): (24, 590),
    },
    (8.5, 8.5): {
        ("black", "white"): (24, 590),
        ("black", "cream"): (24, 550),
        ("black", "groundwood"): (24, 578),
        ("color", "white"): (72, 600),
        ("premium", "white"): (24, 590),
    },
    (8.5, 11.0): {
        ("black", "white"): (24, 590),
        ("black", "cream"): (24, 550),
        ("black", "groundwood"): (24, 578),
        ("color", "white"): (72, 600),
        ("premium", "white"): (24, 590),
    },
    (8.27, 11.69): {                      # A4
        ("black", "white"): (24, 780),
        ("black", "cream"): (24, 730),
        ("black", "groundwood"): (24, 764),
        ("color", "white"): None,         # standard color not available
        ("premium", "white"): (24, 590),
    },
}

# Trims KDP lists for paperback in the US store, so a trim outside this set
# can be reported as one KDP does not publish.
PAGE_LIMIT_TRIMS = [
    (5.0, 8.0), (5.06, 7.81), (5.25, 8.0), (5.5, 8.5), (6.0, 9.0),
    (6.14, 9.21), (6.69, 9.61), (7.0, 10.0), (7.44, 9.69), (7.5, 9.25),
    (8.0, 10.0), (8.25, 6.0), (8.25, 8.25), (8.5, 8.5), (8.5, 11.0),
    (8.27, 11.69),
]

# KDP weekly title limits (from 21 Sep / 5 Oct 2026)
WEEKLY_CREATE_LIMIT = 2
WEEKLY_SUBMIT_LIMIT = 2

# Metadata
ALLOWED_DESC_TAGS = {"br", "p", "b", "em", "i", "u", "h4", "h5", "h6",
                     "ol", "ul", "li"}

# ---------------------------------------------------------------- lookups
def gutter_for(pages, bleed=False):
    """Return (gutter_in, outside_min_in) for a page count."""
    for (lo, hi), gutter, out_nb, out_b in GUTTER_TABLE:
        if lo <= pages <= hi:
            return gutter, (out_b if bleed else out_nb)
    raise ValueError(f"page count {pages} outside KDP paperback range 24-828")


def page_limits(trim_w, trim_h, ink="black", paper="white",
                color_mode="standard"):
    """(min_pages, max_pages, note) that KDP allows for this trim and ink.

    (None, None, note) means KDP does not offer that combination at all.
    ink: 'black' or 'color'; color_mode picks the standard or premium press.
    """
    if ink == "color":
        key = ("premium" if color_mode == "premium" else "color", paper)
    else:
        key = ("black", paper)
    trim = (round(float(trim_w), 2), round(float(trim_h), 2))
    label = f'{trim[0]:g}" x {trim[1]:g}" {ink} ink on {paper} paper'

    if key[0] != "black" and paper != "white":
        return None, None, f"{label}: KDP prints color interiors on white paper only"

    overrides = PAGE_LIMIT_BY_TRIM.get(trim, {})
    if key in overrides:
        limits = overrides[key]
        if limits is None:
            return None, None, f"{label}: not available"
        return limits[0], limits[1], label

    limits = PAGE_LIMIT_DEFAULT.get(key)
    if limits is None:
        return None, None, f"{label}: not a KDP ink and paper combination"
    if trim not in PAGE_LIMIT_TRIMS:
        label += " (trim not in KDP's paperback table, general range)"
    return limits[0], limits[1], label


def spine_rate(ink, paper, color_mode="standard"):
    """Spine thickness per page in inches.

    ink: 'black' or 'color'. color_mode: 'standard' or 'premium', used only
    for color ink. KDP prints color interiors on white paper only.
    """
    if ink == "color":
        if paper != "white":
            raise ValueError(
                f"KDP does not offer color ink on {paper} paper — color "
                "interiors are printed on white paper only. Choose white "
                "paper, or black ink for cream or groundwood.")
        try:
            return SPINE_RATE_COLOR[(color_mode, paper)]
        except KeyError:
            raise ValueError(
                f"unknown color mode {color_mode!r} — use 'standard' or "
                "'premium'")
    try:
        return SPINE_RATE[(ink, paper)]
    except KeyError:
        raise ValueError(f"no spine rate for ink={ink!r} paper={paper!r}")


def spine_width_in(pages, ink="black", paper="white", color_mode="standard"):
    return pages * spine_rate(ink, paper, color_mode)


def cover_dimensions_in(trim_w, trim_h, pages, ink="black", paper="white",
                        bleed=True, color_mode="standard"):
    """Full cover size in inches: (width, height, spine_width).

    Width  = bleed + back + spine + front + bleed
    Height = bleed + trim + bleed
    """
    b = BLEED_IN if bleed else 0.0
    spine = spine_width_in(pages, ink, paper, color_mode)
    return (b + trim_w + spine + trim_w + b, b + trim_h + b, spine)


def cover_dimensions_pt(trim_w, trim_h, pages, ink="black", paper="white",
                        bleed=True, color_mode="standard"):
    w, h, s = cover_dimensions_in(trim_w, trim_h, pages, ink, paper, bleed,
                                  color_mode)
    return (w * 72.0, h * 72.0, s * 72.0)


def bleed_page_size_pt(trim_w, trim_h):
    """Page size of a bleed PDF: +0.125\" wide, +0.25\" tall vs trim."""
    return ((trim_w + BLEED_IN) * 72.0, (trim_h + 2 * BLEED_IN) * 72.0)


# ---------------------------------------------------------------- pricing
# Printing-cost formulas from KDP's Paperback Printing Cost page, Amazon.com,
# USD (checked 8 Dec 2026). A large trim is wider than 6.12" or taller than
# 9"; no KDP trim size is one without the other, so width alone decides.
#   black ink, large trim, 24-110 pages:  flat $2.84, no per-page charge
#   black ink, large trim, 111+ pages:    $1.00 + $0.017/page
#   black ink, regular trim:              $1.00 + $0.012/page
#   standard color, regular trim:         $1.00 + $0.0255/page
#   standard color, large trim:           $1.00 + $0.0402/page
# A large trim is wider than 6.12" or taller than 9". Colour is a different
# press with its own rate per trim, so a 6x9 colour book must not be priced
# at the 8.5x11 rate.
# Anchors verified against real royalty math:
#   B/W 8.5x11 110pp = $2.84  (royalty $3.15 at $9.99)
#   Standard color 8.5x11 110pp = $5.42 (royalty $3.57 at $14.99)
def printing_cost_usd(pages, ink="black", trim_w=8.5):
    """US printing cost, Amazon.com. Returns (cost, note)."""
    large = trim_w > 6.12
    if ink == "color":
        # Standard color: $1.00 fixed, then the per-page rate for the trim.
        rate = 0.0402 if large else 0.0255
        where = "large trim" if large else "regular trim"
        return 1.00 + rate * pages, f"standard color, {where} (verified)"
    if large:
        if pages <= 110:
            return 2.84, "black ink, large trim, 24-110 pages: flat rate"
        return 1.00 + 0.017 * pages, "black ink, large trim, 111+ pages"
    return 1.00 + 0.012 * pages, "black ink, regular trim"


def print_royalty_usd(price, pages, ink="black", trim_w=8.5):
    """US print royalty. 60% at $9.99+, 50% at $9.98 and below (10 Jun 2025)."""
    cost, note = printing_cost_usd(pages, ink, trim_w)
    rate = 0.60 if price >= 9.99 else 0.50
    return round(rate * price - cost, 2), cost, note


def ebook_royalty_usd(price, delivery_mb=0.0):
    """Kindle eBook royalty, Amazon.com. 70% band $2.99-$12.99 (7 Jul 2026);
    35% outside the band; delivery $0.15/MB."""
    rate = 0.70 if 2.99 <= price <= 12.99 else 0.35
    return round(rate * price - 0.15 * delivery_mb, 2)


# ---------------------------------------------------------------- metadata
# Content rules for metadata, from KDP's Metadata Guidelines (checked
# 8 Dec 2026). A description may not carry reviews, quotes or testimonials,
# requests for reviews, promotions, prices, availability or ordering
# information, contact details or emojis. A title or keyword may not call a
# book bestselling, free or on sale. These are the ones a script can see.
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
_TESTIMONIAL = re.compile(r'["\u201c][^"\u201d]{4,}["\u201d]\s*[-\u2013\u2014]\s*\w')
_REVIEW_REQUEST = re.compile(
    r"\b(leave|write|post|add|share)\s+(a|an|your)\s+review\b"
    r"|\breviews?\s+welcome\b|\bplease\s+review\b", re.I)
_PROMO = re.compile(
    r"(?<![\w-])(free|on sale|sale price|discount|coupon|% off|\d+%\s*off"
    r"|buy now|order now|available now)(?![\w-])", re.I)
_PRICE = re.compile(r"\$\s?\d|\bprice[sd]?\b", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]{2,}")
_PHONE = re.compile(r"\+\d{8,15}\b|\(\d{3}\)\s*\d{3}[-.\s]?\d{4}"
                    r"|\b\d{3}[-.]\d{3}[-.]\d{4}\b")
_RANK = re.compile(r"\b(best\s?-?sell(er|ing)|#1|number one|no\.\s?1)\b", re.I)

_DESCRIPTION_RULES = [
    (_TESTIMONIAL, "has a review quote or testimonial"),
    (_REVIEW_REQUEST, "asks for a review"),
    (_EMOJI, "contains an emoji"),
    (_PROMO, "refers to a promotion"),
    (_PRICE, "mentions a price"),
    (_EMAIL, "contains an email address"),
    (_PHONE, "contains a phone number"),
]
_TITLE_RULES = [
    (_RANK, "claims a sales rank"),
    (_PROMO, "refers to a promotion"),
    (_EMOJI, "contains an emoji"),
]


def _content_rules(text, where, ruleset):
    out = []
    for pattern, label in ruleset:
        hit = pattern.search(text or "")
        if hit:
            out.append(("FAIL", f"{where} {label}: {hit.group(0)[:40]!r}"))
    return out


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
    out.extend(_content_rules(title + " " + subtitle, "title", _TITLE_RULES))
    out.extend(_content_rules(description, "description", _DESCRIPTION_RULES))
    for kw in keywords:
        out.extend(_content_rules(kw, "keyword", _TITLE_RULES))
    if not any(level == "FAIL" for level, _ in out):
        out.append(("PASS", "no reviews, prices, promotions, contact details "
                            "or emojis where KDP forbids them"))
    return out


AI_DISCLOSURE = (
    "AI-generated text/images/translations must be disclosed per format, "
    "even after substantial edits. AI-assisted content needs no disclosure. "
    "KDP form: Yes -> Texts / Images / Translations each: None | Some "
    "sections, minimal/extensive editing | Entire work, minimal/extensive "
    "editing. Then tick the confirmation checkbox."
)

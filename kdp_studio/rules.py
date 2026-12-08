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

# Page-count limits (paperback unless noted)
PAGE_LIMITS = {
    "paperback": (24, 828),
    "paperback_large_trim": (24, 590),   # 8.5x8.5 / 8.5x11 cap
    "hardcover": (75, 550),
    "color_standard": (72, 600),
}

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
#   standard color, large trim:           $1.00 + $0.0402/page
# Anchors verified against real royalty math:
#   B/W 8.5x11 110pp = $2.84  (royalty $3.15 at $9.99)
#   Standard color 8.5x11 110pp = $5.42 (royalty $3.57 at $14.99)
def printing_cost_usd(pages, ink="black", trim_w=8.5):
    """US printing cost, Amazon.com. Returns (cost, note)."""
    if ink == "color":
        # Standard color, large trim: $1.00 + $0.0402/page.
        return 1.00 + 0.0402 * pages, "standard color, large trim (verified)"
    if trim_w > 6.12:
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
    return out


AI_DISCLOSURE = (
    "AI-generated text/images/translations must be disclosed per format, "
    "even after substantial edits. AI-assisted content needs no disclosure. "
    "KDP form: Yes -> Texts / Images / Translations each: None | Some "
    "sections, minimal/extensive editing | Entire work, minimal/extensive "
    "editing. Then tick the confirmation checkbox."
)

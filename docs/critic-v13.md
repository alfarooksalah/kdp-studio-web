# Critic Report — v1.3 "Genre Pop" cover (5 Dec 2026)

**Rule (Salah, 5 Dec 2026):** no work reaches the client until it
passes our own critic first — compared against professionals' work,
flaws found and fixed, judged by the bar *"whoever sees it says a
professional team made it, not an amateur."*

**Verdict on v1.3: FAIL.** Clean, correct, and much better than v1.2 —
but it reads as a neat template, not a designed cover. It would not
stand next to the Amazon US bestsellers. The client was right.

Pro covers studied for comparison (patterns only, nothing copied):
Amazon Sudoku bestsellers (3000 / 500+ / 1000+ / 1200 puzzles) and
Large Print Word Search bestsellers — see docs/cover-trend-brief.md
for the full brief. What the pros share that v1.3 lacks: a background
device (faint numbers / rays / diamond grid / faint letters), a
"puzzle being solved" moment (highlighted cells, a pencil across the
grid, a hand writing a digit, circled words), colour-layered type,
and a back cover that is designed, not left over.

## Flaw list

### FRONT

- **F1 — Flat field, no texture or depth (SEVERE).** The theme colour
  is a 100% flat fill. Every pro cover has a background device:
  faint oversized numbers, radiating rays, a neon diamond grid,
  faint alphabet letters, gold swirls, a dotted/chevron pattern.
  Ours has nothing — a solid colour block from a template.
- **F2 — The puzzle panel is sterile (SEVERE).** A plain grid with
  uniform black digits: no highlighted cells, no solved row, no
  pencil, no "in-progress" moment. Pros always show the puzzle
  being solved (digits highlighted in red, a pencil diagonally
  across the grid, a hand writing a digit, words circled). Our grid
  could be a screenshot; nothing invites the buyer to imagine
  solving it.
- **F3 — Typography has no personality (HIGH).** Plain Helvetica-Bold
  throughout — title, subtitle, badge, back. The only "design" move
  is a 2 pt drop shadow. Pros layer colour: orange SUDOKU with a
  black outline on a cyan banner, yellow LARGE PRINT with a black
  outline, cream + gold. Our title is one weight, one colour, one
  shadow — the default look of any program-generated cover.
- **F4 — Centred-stack composition, no depth (HIGH).** Label, title,
  subtitle, panel, badge, key line, author — all centred, all flat.
  No diagonal, no overlap, no element breaking the grid. The white
  panel has a thin border and NO drop shadow, so it floats on flat
  colour with no weight. The eye has no path, just a vertical list.
- **F5 — The badge is a plain pill (MEDIUM).** Yellow pill + black
  Helvetica Bold. Pros use starbursts, circular badges, and banners
  across the cover ("3000 PUZZLES" as a red banner). Ours is fine
  but forgettable — and the count (30/40) is small next to pro
  covers where the count is the hero number.

### BACK — the weakest part

- **F6 — The back is unfinished (SEVERE).** Roughly 60% of the back
  below the band is dead white: the right side is entirely empty
  (the barcode box is invisible white-on-white, and the void around
  it is far bigger than a barcode). Everything hugs the left edge;
  the layout is unbalanced. At thumbnail size the back reads as a
  blank page with a tiny grid in the corner.
- **F7 — Bullets are plain text (HIGH).** "• 40 puzzles — ..." in
  12.5 pt Helvetica: no boxes, no chips, no icons, no hierarchy.
  Reads like a Word document, not a designed back cover.
- **F8 — The sample puzzle is too small and stranded (HIGH).** A
  190 pt grid in the bottom-left corner, floating in white space,
  with no panel, border, or background to anchor it. The back does
  not sell the product — it apologises for it.
- **F9 — The footer is tiny and lost (MEDIUM).** "PLAYFULINK /
  Puzzles • Answers included" in 10–12 pt at the bottom-left: no
  rule, no band, no weight. The brand disappears on the back.
- **F10 — The band headline is generic (LOW).** "HOURS OF
  BRAIN-TRAINING FUN" is marketing filler, and the band is a plain
  rectangle with no accent (no yellow rule, no motif).

### GENERAL

- **F11 — No series system beyond the label (MEDIUM).** Pros repeat
  one element (badge position, masthead, pencil). Ours repeats the
  label and the pill, but the back carries none of that language —
  front and back feel like two different designs.

### Checked and cleared (NOT flaws)

- **★ / ✓ glyphs in Helvetica-Bold:** verified by direct render
  (5 Dec 2026) — ★ prints as a proper star and ✓ as a proper
  check. PyMuPDF text extraction maps them to '#' / '\x13', which
  is a text-layer artefact only, invisible in print. The v1.4
  badge still uses vector-drawn stars (crisper at small sizes), but
  the glyphs themselves are safe.

## Fixes ordered for v1.4

1. Faint background motif per theme (oversized digits / letters /
   squares at ~8% white) on the front; a very light grey motif on
   the back.
2. Livelier puzzle: Sudoku — a row of just-solved cells highlighted
   in yellow with the solution digits in the dark theme colour;
   Crossword — the longest across word highlighted in yellow with
   its letters shown; Word Search — bolder circles (5 pt); Maze —
   the solution path drawn in the theme colour. A vector pencil
   diagonally across the panel on every theme.
3. Typography: two-tone title (last word in yellow), a yellow
   underline bar under the title, a stronger shadow.
4. Panel depth: a drop shadow + a thicker border.
5. Badge: slightly bigger, with vector stars flanking the count.
6. Back rebuilt: smaller band with a yellow underline, three
   benefit BOXES (tinted, with a theme chip + vector check), a
   full-width "TRY ONE NOW!" card with a much larger sample puzzle
   (~265 pt on 8.5x11, was 190 pt), a footer rule, and a bigger
   PLAYFULINK.

## v1.4 re-check — VERDICT: PASS (5 Dec 2026)

All 6 fixes were built, then the critic looked again at all five
themes (mixed, sudoku, crossword, wordsearch, maze) at full size
AND at ~150 px thumbnail size. The covers now read like real
commercial covers next to the bestsellers: the motif textures the
field, the puzzle looks solved, the pencil is the "in-progress"
moment, the two-tone title + rule gives the type a voice, and the
back is a designed selling surface (boxes + two-puzzle card).

Two real bugs were caught by looking (not by the automated tests)
and fixed in the same round:
- **The alpha-order bug:** ReportLab resets the fill alpha when
  `setFillColor` is called, so `setFillAlpha` BEFORE `setFillColor`
  silently does nothing. The benefit boxes and the back card shipped
  SOLID theme colour on the first v1.4 render — the back puzzles'
  grid lines (drawn in theme colour) were invisible on the solid
  card, and the caption was unreadable. Fixed by calling
  `setFillColor` first, then `setFillAlpha`; a pixel test now guards
  it (boxes and card must be pale tints, channel sum > 600).
- **Maze START/FINISH collision on the back card:** the maze labels
  sit outside the grid, so START collided with the card's own
  "TRY ONE NOW!" label and FINISH sat on the card's bottom border.
  Fixed with maze-aware room in the card layout (extra gap above,
  reserve below); the front panel already had room and was fine.

Honest remaining nits (not blocking): the type is still Helvetica
Bold — the two-tone + rule + shadow give it as much personality as
Helvetica allows; a custom display font would be the next step but
needs a licence check. The count (30/40) is small next to pro
covers' 300+/1000 — but it is the real book size, and the badge is
honest about it. The back's bottom-right stays quiet on purpose:
that is the barcode zone.

## Next step — display font (researched 5 Dec 2026, NOT yet built)

- Mechanism PROVEN: ReportLab `TTFont` registers a TTF and embeds
  it (verified locally with DejaVu Sans Bold: registered OK,
  stringWidth works). Embedding a display font in the cover PDFs
  is technically ready.
- Top candidate: **Archivo Black** (Omnibus-Type, Google Fonts) —
  heavy grotesque display face, one weight, built for headlines.
  Licence **SIL OFL 1.1**: free for commercial use incl. print and
  products, no attribution required, cannot sell the font file
  itself. Confirmed by multiple sources 5 Dec 2026.
- Other OFL candidates (same licence family, Google Fonts): Anton
  (tall tight headlines), Alfa Slab One (slab-serif posters),
  Bebas Neue (clean all-caps titles).
- Before using any of them: download the TTF from Google Fonts,
  ship it with the program (with its OFL licence text), register
  it in cover.py, re-run the cover tests + visual check at
  thumbnail size, and confirm the title auto-fit still holds with
  the wider glyphs. Do NOT use a font from any other source
  without checking its licence first.

# Font Head-to-Head — v1.5 (5 Dec 2026)

**Method:** the same two real v1.4 covers as the earlier round — the
mixed teal book ("The Big Puzzle Book", 40 puzzles, seed 7) and the
sudoku blue book ("Sudoku Puzzles", 30 puzzles, seed 21) — rendered
with each candidate as the TITLE font only (ReportLab TTFont, via the
same 28–70 pt monkeypatch band as the earlier round). Judged at full
size AND at ~150 px thumbnail. Renders:
`samples/font-tests/v15/covers/` (PDF + PNG + thumbnail PNG per font
per book), contact sheets `sheet-mixed.jpg`, `sheet-sudoku.jpg`,
`sheet-mixed-thumb.jpg`, `sheet-sudoku-thumb.jpg`, specimen
`specimen.pdf`, raw data `results.json`. Harness:
`samples/font-tests/v15/run_headtohead.py`.

**Patch-band note (honest):** the back headline ("HOURS OF
BRAIN-TRAINING FUN", fitted from 30 pt) also falls in the 28–70 pt
band, so in THESE TEST renders it is set in the test font too — the
same as the earlier round. With Archivo Black it wraps to two lines
("HOURS OF BRAIN-TRAINING" / "FUN"), still contained in the band.
This is a TEST-HARNESS artefact, not a property of the font: when a
font is wired into the program, ONLY the front title uses it and the
back headline stays Helvetica-Bold on one line, exactly as in v1.4.

## Results — all 5 pass technically

| Font | Fitted title size (mixed / sudoku) | check_cover | Title extracts (no silent substitution) | Missing glyphs |
|---|---|---|---|---|
| Archivo Black | 64 / 64 (no shrink) | 0 FAIL / 0 FAIL | yes / yes | none (A-Z, a-z, 0-9 all present) |
| Anton | 64 / 64 | 0 FAIL / 0 FAIL | yes / yes | none |
| Alfa Slab One | 64 / 64 | 0 FAIL / 0 FAIL | yes / yes | none |
| Bebas Neue | 64 / 64 | 0 FAIL / 0 FAIL | yes / yes | none |
| Expo Black SSi Black | 64 / 64 | 0 FAIL / 0 FAIL | yes / yes | none |

All five are TrueType `glyf`, all register in ReportLab, no missing
digits or title characters in any of them.

## Ranking (visual, full size + thumbnail)

1. **Expo Black SSi Black** — visual #1 by a hair: the heaviest,
   most even presence; the cleanest spacing (title bbox starts 2.6 pt
   below the series label). Closest to a real bestseller cover.
   **But LOCKED: © Southern Software 1992, "All Rights Reserved",
   no licence file. Must never ship as the default.**
2. **Archivo Black** — visual #2 and the WINNER FOR WIRING. Heavy,
   clean, even, professional at full size and at thumbnail; true
   mixed case (unlike Bebas Neue); no collision with the series
   label; the closest OFL analogue to Expo Black. Licence-clear
   (OFL 1.1, see below).
3. **Alfa Slab One** — the most distinctive voice: slab-serif
   premium-poster feel, excellent at thumbnail, no collision. The
   best "character" option; slightly less bestseller-neutral than
   Archivo/Expo. OFL 1.1 (Reserved Font Name "Alfa Slab" — fine for
   embedding; the name only restricts modified versions).
4. **Anton** — striking tall condensed look, BUT DEFECTIVE on this
   layout: the title COLLIDES with the series label. Measured with
   PyMuPDF span bboxes on the sudoku cover: the title spans start
   6.5 pt ABOVE the top of the series label and overlap its band by
   ~23 pt — the tall glyphs paint over "PLAYFULINK PUZZLE BOOKS"
   (visible in `covers/anton-sudoku.png`). Anton's caps are so tall
   that at 64 pt the title reaches the label line. It would need a
   layout change (smaller title start size or a lower title) to use
   safely. Not suitable as the default without rework.
5. **Bebas Neue** — clean but the lightest of the five and the
   weakest presence at thumbnail; all-caps only (no lowercase), so it
   rewrites the author's title in caps ("THE BIG PUZZLE BOOK").
   Fine as a style option, not as the default.

## Licence table

| Font | Licence | Shippable in the public program? |
|---|---|---|
| Archivo Black | SIL OFL 1.1 (licence file in fonts-staging/) | YES — embedding + redistribution allowed |
| Anton | SIL OFL 1.1 | YES |
| Alfa Slab One | SIL OFL 1.1 (Reserved Font Name "Alfa Slab") | YES |
| Bebas Neue | SIL OFL 1.1 | YES |
| Expo Black SSi Black | © 1992 Southern Software, "All Rights Reserved", no licence file | NO — LOCKED pending purchase proof / licence from Salah |

## Recommendation

**Wire Archivo Black as the default title font (v1.5).** It is the
best licence-clear font, visually a near-tie with Expo Black, and it
passes the critic bar at thumbnail size. Expo Black stays LOCKED as
a picker option pending licence proof from Salah — a visual win does
not override a licence block. Anton stays out unless the title layout
is reworked for its height. Alfa Slab One and Bebas Neue are good
future theme/picker options.

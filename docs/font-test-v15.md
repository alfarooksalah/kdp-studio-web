# KDP Studio v1.5 — Cover-Font Test Round (TEST ONLY)

**Date:** 5 Dec 2026. **Status: TEST ONLY — no font ships.**
No change to `kdp_studio/cover.py`, no push, no deploy, no font file
committed to GitHub. The licence gate stands: the library status is
**0 fonts confirmed for the public program**.

## Method

- 10 title candidates from the per-batch "best" lists; every one
  verified with fontTools (full A–Z / a–z / 0–9 + all title
  characters present) and registered with ReportLab `TTFont`
  (all 10 OK, all TrueType `glyf` outlines — no CFF in this round).
- Real v1.4 covers rendered with each font as the TITLE font only:
  the mixed teal book ("The Big Puzzle Book", 40 puzzles, seed 7)
  and the sudoku blue book ("Sudoku Puzzles", 30 puzzles, seed 21),
  same book plans reused for all 10 so only the title font changes.
  Swap done by a size-band monkeypatch (28–70 pt catches the title
  at 24–64 pt; badge is 26 pt, motif glyphs 72–96 pt, everything
  else ≤ 16 pt) — `cover.py` untouched.
- Every rendered cover: `verify.check_cover` **0 FAIL** (all 10 × 2).
- Judged at full size AND at ~150 px thumbnail, against the
  professional bestseller pattern (huge title, puzzle is the
  picture, one saturated colour + yellow badge).
- Specimen sheet: `samples/font-tests/specimen.pdf` (one page per
  font: SUDOKU @60, "The Big Puzzle Book" @44, A–Z/a–z/0–9 @20,
  SUDOKU @12 for small-size legibility) + contact sheets
  `sheet-sudoku-fronts.jpg`, `sheet-mixed-fronts.jpg`,
  `sheet-sudoku-thumbs.jpg`, `sheet-specimen.jpg`.
- Renders: `samples/font-tests/covers/<font>-{mixed,sudoku}.{pdf,png}`
  + `-thumb.png`. Harness: `samples/font-tests/run_font_tests.py`,
  raw measurements in `results.json`.

## Ranking (critic verdict)

| Rank | Font | SUDOKU @60 width | Fitted title (mixed/sudoku) | Verdict |
|---|---|---|---|---|
| 1 | **Expo Black SSi Black** (batch 07, TTF) | 262 pt | 64 / 64 | Best overall. Heaviest, cleanest, most professional — the closest to a real bestseller cover. Perfect at thumbnail. Best for adult/bestseller-style covers. |
| 2 | **Bastro** (batch 02, TTF) | 344 pt | 60 / 64 | Most distinctive voice: premium heavy serif. Very wide — long titles shrink one step (mixed fitted at 60). Best for a "premium" line. |
| 3 | **Classic Vintage Solid** (batch 04, TTF) | 210 pt | 64 / 64 | Condensed vintage poster; narrow so titles stay huge; excellent at thumbnail. Note: lowercase renders as caps-style glyphs (no true lowercase) — a style, not a failure. |
| 4 | Graduation (batch 01, TTF) | 160 pt | 64 / 64 | Clean, narrow, very readable. Safest all-rounder; least distinctive of the top 4. |
| 5 | Dino Park (batch 01, TTF) | 196 pt | 64 / 64 | Best kids' title: heavy rounded. Kids' books only. (The batch-06 OTF twin is CFF-only and does NOT work with ReportLab — the tested TTF copy is a different file and works.) |
| 6 | Fat Serif Regular (batch 04, TTF) | 175 pt | 64 / 64 | Friendly heavy serif. Solid, but less punch at thumbnail than 1–3. |
| 7 | Chibi Love (batch 04, TTF) | 257 pt | 64 / 64 | Fun bubble letters; very wide — long titles wrap to 2 lines. Kids only. |
| 8 | Boldo Boldie (batch 04, TTF) | 153 pt | 64 / 64 | Clean friendly round, but weakest title presence: narrowest font, title reads smallest at thumbnail. |
| 9 | Rockidz (batch 02, TTF) | 154 pt | 64 / 64 | Distressed/uneven letterforms; readable but the roughness reads as noise at thumbnail. Niche (rock/kids). |
| 10 | Cartoon Family Bold (batch 04, TTF) | 169 pt | 64 / 64 | Playful, but the dotted/decorated O's and quirky letterforms hurt small-size legibility — the SUDOKU @12 specimen line is garbled. Weakest for a professional cover. |

**Best 3: Expo Black SSi Black, Bastro, Classic Vintage Solid.**
All three pass the critic bar visually ("a professional team made
this") — pending licence proof, which none of them has yet.

## Failures / legibility notes

- **No registration failures.** All 10 registered in ReportLab.
- **No missing glyphs.** All 10 have full A–Z, a–z, 0–9 and every
  character of both test titles. No broken glyphs found at full size.
- **No silent substitutions.** Every cover was rendered with its
  own font (verified by the distinct title shapes in the renders).
- Cartoon Family Bold: small-size legibility failure (SUDOKU @12
  garbled; dotted O's confuse at thumbnail) — rank 10.
- Boldo Boldie: no failure, but title presence is the weakest
  (narrowest widths: 153 pt @60) — rank 8.
- Rockidz: no failure, but distressed letterforms read as noise
  at thumbnail — rank 9.
- Classic Vintage Solid: lowercase has no true lowercase glyphs
  (renders as caps-style) — noted, not a failure.
- Bastro: width failure of a kind — at 656 pt "The Big Puzzle
  Book" @44 overflows a 612 pt page in the specimen; on real
  covers the auto-fit shrinks it (mixed fitted at 60 pt). Fine,
  but long titles will always render one step smaller in Bastro.

## Licence evidence — top 10 only (verbatim, NO clearance claimed)

No licence file exists for ANY of these 10 fonts. `licenses/` in
the library holds only `LICENCE_SHORTLIST.md` and
`maginors-license.pdf` (Maginors — not in this round). The table
below is in-font name-table evidence only (fontTools, name IDs
0/13/14). **None of these fonts is cleared for the public program.**
Salah's verbal confirmation that the fonts are commercial is
recorded in MEMORY.md but is not licence evidence for shipping.

| Font | In-font copyright (name ID 0) | Licence desc (13) / URL (14) | Licence file? | Cleared? |
|---|---|---|---|---|
| Expo Black SSi Black | "Copyright c 1992 Southern Software, Inc. All Rights Reserved" | — / — | No. Its readme is a Fontsgeek download page, not a licence. | **NO** |
| Bastro | "© HansCo 2021. All Rights Reserved" | — / — | No | **NO** |
| Classic Vintage Solid | "Classic Vintage © 7NTypes. 2023. All Rights Reserved" | — / — | No | **NO** |
| Fat Serif Regular | (none in font) | — / — | No | **NO** |
| Graduation | (none in font) | — / — | No | **NO** |
| Dino Park | (none in font) | — / — | No | **NO** |
| Boldo Boldie | (none in font) | — / — | No | **NO** |
| Cartoon Family Bold | "@Ake2021" | — / — | No | **NO** |
| Chibi Love | "Chibi Love © 7NTypes. 2024. All Rights Reserved" | — / — | No | **NO** |
| Rockidz | "Rockidz" | — / — | No | **NO** |

Library context: 0 fonts confirmed for the public program; the one
real licence file found anywhere in the library (Maginors)
explicitly FORBIDS embedding in a public program (books only).
"All Rights Reserved" inside a font file is the opposite of a
clearance — it means the foundry kept all rights. What would clear
a font: the purchase receipt / store name / licence file from
Salah, checked against what it actually permits (embedding +
redistribution inside a program the public downloads).

## What was NOT done

- `cover.py` not modified; no font wired into the program.
- No push, no deploy, no font file committed anywhere.
- OTF/CFF-only fonts were not tested in this round (none of the
  top 10 is CFF; Famous Varsity OTF is glyf-flavoured and works,
  but was not in the top 10 — it stays an alternate, as do Kiddie
  Land, Sanford Region Extra Bold, Boldest).

## Recommendation

If Salah can produce licence proof for any of the best 3, wire ONE
in as the default title font (Expo Black first), keep Bastro and
Classic Vintage Solid as theme options, and keep Helvetica-Bold as
the fallback for titles that don't fit. Until proof arrives, the
v1.4 Helvetica-Bold covers stay the shipped version.

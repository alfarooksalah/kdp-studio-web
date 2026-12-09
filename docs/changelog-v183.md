# v1.8.3 — maintenance fixes (9 December 2026)

These fixes were adopted from a review of another assistant's work on
branch `main` (see `docs/review-other-assistant-main.md`). Credit
where due: that review found real errors in our numbers. Every fix
here was reimplemented in our own code from KDP's published figures,
not copied.

## What changed

1. **Standard-colour spine width (urgent).** Standard colour now uses
   0.002252"/page (same as black ink on white); only premium colour
   is 0.002347". Before, every standard-colour cover was too wide
   (0.0105" at 110 pages). Ink choice is now Black / Standard color /
   Premium color in the cover calculator, cover template, cover
   review, royalty tool, book builder and CLI. Colour on cream or
   groundwood paper is refused with a plain sentence (KDP prints
   colour on white only).
2. **Printing cost & royalty** now use KDP's US table exactly:
   flat fees for short black-ink ($2.30 regular / $2.84 large,
   24–110 pp) and premium-colour ($3.60 / $4.20, 24–40 pp) books,
   per-page rates after that, regular vs large trim (wider than
   6.12" or taller than 9"), groundwood rates, premium colour
   included, half-up cent rounding.
3. **Page-count limits by trim + ink + paper** in the interior
   review, cover review, cover calculator, royalty tool and book
   builder (8.5x11 black ink stops at 590 pages; standard colour is
   72–600; cream stops at 776/550 by trim; etc.).
4. **Fewer false positives in checks:** interior margins measured on
   actual ink inside image boxes (white-background art passes);
   cover fold/barcode/safe-zone rules judge text only, not raster
   art; barcode area only needs to be text-free (tint allowed);
   spine text is detected from the file instead of assumed;
   assumed 110 pages is announced; page-size tolerance 0.1 pt with
   measured-vs-expected messages; small font / low DPI are WARN
   (KDP recommends, does not reject); bleed audit guards trim-sized
   input and no longer claims a zero-width "gutter strip" audit.
5. **Metadata content checks:** sales-rank claims, prices,
   promotions, review requests, testimonial quotes, email/phone and
   emoji in title/description/keywords; bare "free"/"price" is a
   WARN only.
6. **Bleed fix refuses books with real text** instead of silently
   rasterising them, and explains the re-export alternative.
7. **Cover template** uses embedded DejaVu Sans/Bold (Bitstream Vera
   licence, `kdp_studio/fonts/LICENSE-DejaVu.txt`) instead of
   non-embedded Helvetica; spine-text size is derived from the
   actual spine width with fold clearances and length truncation;
   title fitted, back text wrapped.
8. **Tests:** `tests/test_v183_fixes.py` covers every fix above.
   All five existing suites still pass.

Arabic UI entries were added for every new label/help string
(coverage stays 100%); engine check messages remain English, as in
v1.8.

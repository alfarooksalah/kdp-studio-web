# Competitor Analysis — KDP Studio vs the Market (Dec 2026)

**Date:** 5 Dec 2026. **Status:** RESEARCH + PLAN ONLY. No code changed,
no signups, no payments, no paywalls bypassed. All facts below come from
PUBLIC sources only (vendor pricing/feature pages, independent reviews,
Trustpilot, Reddit threads quoted in reviews, user-posted outputs).
Where a fact comes only from the vendor's own pages, it is labelled
**vendor claim**. Where a page blocked us, it is listed under
Unverified — never filled in by guessing.

**Mandate (Salah, 5 Dec 2026):** make KDP Studio beat EVERY competing
program. Do not wait for recommendations — study the competitors,
avoid their weaknesses, beat their strengths.

## Our baseline — KDP Studio v1.4 (what we are comparing FROM)

- 12 tools, web-based (Flask), no accounts, no payments yet.
- **7 original review/fix tools:** interior/cover verification against
  KDP's written rules (bleed, margins, safe zone, spine, barcode box),
  bleed fix, spine/price calculators. Nothing ships unless it passes
  `check_interior` / `check_cover` — 0 FAIL is the gate.
- **4 REAL puzzle generators (v1.1):** Sudoku (randomised backtracking,
  cells removed ONLY while the solution stays UNIQUE — counted to 2;
  Easy 40 / Medium 32 / Hard 28 givens), Crossword (4 themes × 50
  words, real letter intersections, numbered grid + clues + solution),
  Word Search (12×12/15×15, 8 directions, every word verified placed),
  Maze (perfect maze, BFS-solved). All KDP-ready PDFs with Answer Keys.
- **Book Builder (v1.2):** one flow → complete book: interior
  (title/copyright/contents with REAL page numbers/How to Play/numbered
  puzzles/Answer Key) + designed cover, 24-page minimum enforced.
- **Genre Pop covers (v1.3) + critic round (v1.4):** theme colour per
  genre, real puzzle panel drawn ALIVE (solved row, traced maze path,
  circled words), vector pencil, two-tone title, yellow count badge,
  rebuilt selling back. Critic-gated: 11 flaws found and fixed in v1.4;
  judged at ~150 px thumbnail. Remaining nits: Helvetica-Bold title
  (font round v1.5) and small honest counts (30–40 puzzles vs
  bestsellers' 300–1000).
- **Font library:** 3006 families/variants (2749 work with ReportLab,
  243 Arabic) — but **0 confirmed for the public program** (licence
  gate; see font head-to-head below).
- **Launch plan (draft):** real free tier + Pro below BookBolt
  (suggested $9.99/mo — NOT decided); English first, Arabic later;
  paid subscriptions only AFTER the program is complete (27 Nov 2026
  decision, still standing).
- **Known structural limits:** free PythonAnywhere hosting (512 MB,
  CPU-seconds cap, monthly login to stay alive, no custom domain);
  no keyword research; no EPUB checking; 4 puzzle types only; books
  so far are 30–40 puzzles; English UI only.

---

## TIER 1 — Direct rivals (same customer, same job)

### 1. BookBolt (bookbolt.io) — the giant to beat

**What it is:** web app for low/no-content KDP: niche + keyword
research, cover/interior designer (Book Bolt Studio), puzzle
generators, KDP Spy browser extension, bulk Lister, AI credits.
100,000+ users claimed (vendor). 5M-title research database (vendor).

**Pricing (third-party trackers, Aug–Dec 2026 — vendor page sits
behind Cloudflare and returned 403 to automated fetches):**
Newbie $9.99/mo annual ($11.99 monthly); Pro $19.99/mo annual
($23.99 monthly); Premium $29.99/mo annual ($35.99 monthly).
3-day free trial, **no free plan, no refunds after the trial**.
KDP Spy extension sold separately as a one-time $79 buy (vendor).
Pro is where the puzzle generator lives — Newbie has NO puzzles.

**Strengths**
- Most complete low-content toolkit at its price (revenuegeeks 3.9/5:
  "the most complete low-content KDP toolkit we reviewed at this
  price"); research + design + listing in one login.
- Puzzle generator is genuinely differentiating (genrepulse: "No
  direct competitor matches this at the same price point").
- Print preview in Studio caught layout errors before KDP upload
  (beforeyoubuys, 90-day hands-on test).
- Hundreds of interior templates; consistent quality across
  categories; 60-page word search book built in under 2 hours
  (beforeyoubuys).

**Weaknesses — the ones that matter (with sources)**
- **Trust is broken: Trustpilot 2.8/5 from 81 reviews (Nov 2026,
  textbuilder) / 3.0/5 from 79 reviews (Oct 2026, inkchamps) — 49%
  one-star, 42% five-star, almost nobody in the middle.** The dominant
  complaint is NOT features — it is billing: charged on day 3 of the
  trial, charged after cancelling, yearly renewals forgotten, refunds
  refused, support emails unanswered. Reddit r/KDPLowContent thread
  sums it up the same way. BookBolt's own terms promise a pro-rated
  refund only if BookBolt closes your account without cause.
- **Puzzle correctness is questioned by users.** Trustpilot, Jun 2024:
  a user had medium Sudokus checked by a friend with a mathematics
  degree — "the (medium level) sudokus were unsolvable… a pair of
  numbers would remain that were both possible to fill in. There was
  no final solution." Same for Minefinders: too few clues. The user
  canned the book AND the subscription. BookBolt replied that its
  Sudokus have valid unique solutions — but the complaint is on the
  public record, and it is exactly the failure our uniqueness-count
  (to 2) is built to prevent.
- **Difficulty levels are inconsistent.** Independent benchmark
  (dev.to, Wisdom Effect, 31 Oct 2026 — note: Wisdom Effect competes
  with BookBolt, but the method is public and the PDFs downloadable):
  225 puzzles rated in Sudoku Coach. One BookBolt book had exactly 28
  givens in every puzzle yet SE scores ranged 1.2–7.2; consecutive
  puzzles #11 SE 7.4 vs #12 SE 4.0. Our exact-givens levels (40/32/28)
  have the same structural risk — difficulty must be measured by
  solver rating, not givens alone.
- **Studio instability:** freezing, projects that will not open, slow
  PDF exports at busy times, updates bringing new bugs; "answer keys
  that need lining up by hand" (inkchamps, Trustpilot long-term users).
- **Research is weak** (kdpie 2026: "great design suite, weak research
  tool"); no keyword data export; KDP Spy works on **Amazon.com only**
  (2.3/5 in the Chrome Web Store, 97 ratings) — UK/DE publishers get
  no research value from it.
- **Tier split is narrow:** the $10/mo jump from Newbie to Pro buys
  essentially one thing — the puzzle creator.

**Verdict vs us:** the market leader by users, but with a trust
wound and a puzzle-correctness question. We beat it on: guaranteed
unique solutions, difficulty honesty, a real free tier, no
trial-to-charge trap, and verified files. We lose on: breadth
(research DB, templates, AI images, listing tool) and scale of
proof (100k users vs our zero public users).

### 2. KDPage (kdpage.com) — the closest rival to our vision

**What it is:** all-in-one KDP studio (vendor claim): 15+
"deterministic" puzzle compilers (Sudoku, Word Search, Crosswords,
Shape-Masked Mazes in hearts/stars/circles, Kakuro, Cryptograms,
Math Puzzles, Story Puzzles, Tracing, word scrambles), Full-Wrap
Cover Studio (live spine + barcode guard), BookBuilder, 45+ free
tools (Niche Spy, Category Finder, spine calculator, royalty
estimator, ISBN generator, trademark checker, Amazon Ads ROI
calculator), 300 DPI vector PDF + SVG output.

**Pricing (conflicting sources — flag it):** kdpage.com's own pages
list $9.99 / $19.99 / $39 / $79 per mo (annual savings); DT Labs
(competitor, read 19 Nov 2026) reports a free tier + Starter Creator
$9.99/mo or $99/yr, with word search/sudoku/crosswords capped at 20
per book on Starter. SourceForge lists Starter $11.99/mo, Pro
$21/mo, Agency $39/mo. Free tier: 5-page watermark-free PDF exports;
full drafts carry a light sample watermark; 30–45+ tools free without
login (numbers differ by page).

**Strengths**
- The only rival that already combines deterministic puzzle engines +
  spine/barcode math + free tools — i.e. it already occupies the
  position our launch plan aims at.
- Widest puzzle breadth in the web tier (15+ types incl. Kakuro and
  shape-masked mazes, which we do not have).
- Free tools without login is the same funnel we plan — and they
  already run it.
- Trustpilot 4.2/5 — but from only **8 reviews** (Aug 2026), all
  short and 5-star; thin evidence, possibly solicited. SourceForge:
  0.0/5 (no reviews). Founded 2026 (SourceForge) — a young product.

**Weaknesses**
- No independent review depth: everything substantive comes from
  kdpage.com itself or a competitor (DT Labs). No Reddit/YouTube
  walkthrough footprint found; no evidence of puzzle-correctness
  verification beyond the word "deterministic".
- Starter caps puzzles at 20 per book — a 100-puzzle book needs a
  higher plan (DT Labs).
- No sign of a critic/design-quality process for covers: their cover
  studio is a math tool (spine/barcode), not a design tool. No font
  story, no thumbnail judgement, no "solved moment".
- Pricing pages disagree across sources ($9.99 vs $11.99 starter) —
  sloppy commercial presentation.

**Verdict vs us:** the rival to watch most closely. It beats us on
puzzle breadth, free-tool count and cover-studio math. We beat it on:
critic-gated cover DESIGN (not just correct size), whole-file KDP
verification, font library, and (planned) Arabic. The race is: who
ships breadth + beauty + trust first.

### 3. Univers Studio (univers.studio) — the free-tier threat

**What it is (vendor's own comparison pages — the ONLY source
found):** web platform, 100+ tools: AI Coloring Page Generator,
Color by Number, 8 puzzle generators (mazes, crosswords, word
searches, sudoku, bingo, word scrambles, cryptograms, dot-to-dot),
AI Image Generator, KDP Cover Builder, interior formatter, Book
Description Generator, Keyword Research.

**Pricing (vendor):** free tier permanent, no credit card → Creator
$9.99/mo → Pro $24.99/mo → Studio $49.99/mo (keyword research only
on Studio). "Free forever, 100+ tools, no credit card" is their
headline against BookBolt's 3-day trial.

**Strengths**
- The most aggressive free tier in the market — if true, it already
  does what our launch plan proposes, with 100+ tools.
- Broadest cheap breadth: 8 puzzle types + coloring + AI images in
  one place, web-based, nothing to install.

**Weaknesses**
- **No independent evidence found at all.** No Trustpilot page for
  univers.studio, no Reddit threads, no independent reviews — every
  fact above comes from univers.studio's own comparison pages (last
  updated ~278 days ago). Traction, output quality, puzzle
  correctness and support are all unknown. Treat every claim as
  vendor marketing until verified.
- No mention anywhere of solution-uniqueness verification, difficulty
  measurement, or KDP pre-flight checking of finished files.
- Keyword research costs $49.99/mo — the most expensive research
  tier among web rivals.

**Verdict vs us:** the biggest strategic threat to our free-tier
plan AND the least verified. If their free tier is real and good,
"free tools" alone will not win us subscribers — we must win on
verified correctness + cover design + trust. If it is thin, it is a
paper tiger. Either way, we must not copy the claim; we must beat
the experience.

### 4. Puzzle Maker Pro (BookPublisherTools) — the depth specialist

**What it is:** Windows desktop suite, sold module-by-module.
60+ puzzle modules (Sudoku variants, crosswords, word search,
mazes, cryptograms, Masyu, Hitori, codewords, slitherlink, bingo,
connect-the-dots, 3D mazes…), Puzzle Book Studio (assemble + review
books), Time Saver, batch generation, commercial/reseller rights
for finished products (Everything plan). 15–20 new modules a year
(vendor).

**Pricing (vendor + trackers, Nov 2026):** single modules $47–$97
one-time (Sudoku 9×9 $27/$47, Killer Sudoku $47–$147, Word Search
$97/$197); Everything Monthly $97/mo; Everything Unlimited $970/yr
(12 months for the price of 10). Free demo available (watermarked).
**Terms: "For Puzzle Maker Pro, puzzle content, and PLR products,
there are no refunds."**

**Strengths**
- Deepest puzzle catalogue anywhere (60+); granular per-puzzle
  configuration (grid sizes, difficulty, fonts, layout); batch
  generation for large books; offline use; one-time purchase per
  module; established community.
- Commercial/reseller rights are stated clearly per product page.

**Weaknesses**
- Windows only (Mac needs Parallels/VirtualBox); dated UI (multiple
  comparisons); modular pricing is complex and a full toolkit costs
  $150–$300+; no free tier; no publishing tools (no keyword research,
  no cover designer beyond the book studio, no listing); no refunds.
- No evidence of solution-uniqueness guarantees or KDP pre-flight
  verification in its marketing — its pitch is breadth and control,
  not correctness proof.

**Verdict vs us:** unbeatable on breadth today and the right tool
for a Windows power-user. We beat it on: web access (any device),
verified correctness, designed covers, free tier, and price of entry
($0 vs $47+ per module). We cannot out-breadth it in one release —
we close the gap type by type, starting with the types buyers
actually search for (cryptogram, kakuro, scramble, bingo).

### 5. PuzzlePage (puzzlepage.app) — the cleanest free model

**What it is:** web, 25+ generators free forever at KDP trim sizes
with answer keys and a FULL commercial licence included free. Free
PDFs carry a small "Made with PuzzlePage.app" footer credit. Book
Builder (complete interiors up to 120 puzzles, packed answer keys)
+ full-wrap Cover Studio (beta) + AI credits (beta).

**Pricing (vendor):** Free $0; Plus $6.99/mo ($69/yr, teachers/
families); Publisher $14.99/mo ($149/yr, most popular — 40 builds/
day, 150 AI credits/mo); Pro $29.99/mo ($299/yr). No free trial —
instead you build free and download the first 10 pages + full-wrap
cover with no branding. Stripe checkout, cancel anytime.

**Strengths**
- The most honest free model in the market: commercial rights free,
  no trial trap, try the real pages before paying.
- 18 puzzle types in one manuscript (mixed-type books in one click);
  auto-formatted packed answer keys (BookBolt's weak spot, per
  PuzzlePage's own comparison).
- Priced explicitly below BookBolt Pro ($14.99 vs $23.99 — "you save
  37%").

**Weaknesses**
- Free tier carries a footer credit on every page — a visible
  compromise we can beat by offering a clean free tier.
- Cover Studio and AI credits are openly beta ("please tell us what
  breaks").
- Smaller public footprint than BookBolt; no independent reviews
  found; no KDP pre-flight verification claim beyond "print-ready".

**Verdict vs us:** the model to learn from (free + honest + cheap)
and the easiest to beat on polish: our free tier should have NO
footer credit, our covers are critic-gated (theirs are beta), and
our verification is explicit.

### 6. KDPForge (kdpforge.com) — the volume play (with a name warning)

**What it is (vendor site):** "410 puzzle generators", unlimited AI
generation, unlimited PDF downloads, commercial licence, KDP-ready
PDFs. Claims 25,000+ books created, 4.9/5 from 20 reviews (both
vendor-page claims — treat as marketing). Comparison table vs
BooksGenie.ai, BookGenie.io, PuzzleWiz (BookBolt), KDPTools.pro,
ColorCraft.AI.

**Pricing (vendor):** $19.99/mo ($199.99/yr) or $399 lifetime.
**WARNING — name confusion:** a separate review (zahidreview.com)
describes a "KDP Forge" by Groovydigi as a procedural interior
generator with 14 types, $17 one-time (regular $47), NO refunds,
self-checking puzzles (Sudoku unique-solution verified, word search
re-scanned), and NO cover design in the core offer. These may be
different products sharing a name, or the same brand at different
times — unverified. Do not quote either price as "the" KDPForge
price without checking the live site.

**Strengths (kdpforge.com):** biggest claimed generator count; flat
unlimited pricing; lifetime option.
**Weaknesses:** 410 types is a quantity claim, not a quality claim —
no evidence of uniqueness verification or difficulty measurement;
reviews are vendor-hosted; the name confusion itself is a trust
smell.

**Verdict vs us:** quantity is not our game. Our answer: fewer
types, each PROVEN correct — and say so on the tin.

---

## TIER 2 — Real but narrower rivals

### 7. Publisher Rocket (Kindlepreneur) — research only, done well
$199 one-time (shown as reduced from $299), 30-day money-back,
desktop Windows/Mac/Chromebook. Keyword Search (monthly searches +
competition score), Category Search (19,000+ categories, sales
needed for top 10), Competition Analyzer, Amazon Ads keywords,
Rocket Report (Sep 2026). 8 Amazon stores. **Reverse ASIN lookups
capped at 50/month — a limit the sales page does not mention.**
Data lags ~1 month. Search interest down 24% (1,900 searches/mo,
BookBird). Homepage warns the one-time price may become an annual
subscription. **No cover/interior design, no rank tracking, no
listing upload, writes no text.** Verdict: the best pure-research
tool and the price anchor for one-time payments — but it is NOT a
book builder. We do not need to beat it at research; we need a
research helper good enough that a puzzle-book author does not need
to ALSO buy Rocket. Our honest version: the 4-check routine tool
(BSR/price judgement, 1–3★ review gaps, 120 px cover test, 7 backend
keywords + break-even ACOS) built from the user's own data — no fake
live-Amazon feed.

### 8. My Puzzle Book Generator (mypuzzlebookgenerator.com)
Desktop app (Windows 10/11, Mac Apple Silicon). **Free to use
without time limit — every puzzle type, whole editor, no card.**
Licence **€189/year** turns on exporting print-ready PDFs (2
computers). Stripe. Refund only within 24h and only if no book
exported. AI credits for themed word lists/clues (optional).
Offline use; export keeps working 14 days offline. Strengths:
genuinely free to build; offline; honest model. Weaknesses:
desktop-only; €189/yr is expensive for the export switch; no cover
studio seen; no web version. Lesson: "free to build, pay to
export" is a proven model — but €189/yr is a price we undercut
easily.

### 9. LogikLand (logikland.com)
Web, Sudoku/Word Search/Crosswords/Mazes + mixed books, multi-
language word lists (French/Spanish/German), editable PPTX exports.
Free personal plan (50 pages/mo); PRO €5.99/mo, EXPERT €6.99/mo
(promo). Strengths: cheapest paid tier in the market, PPTX editing,
European languages. Weaknesses: only 4 puzzle families, no
cryptograms/kakuro/shape-masked mazes, no keyword/niche research,
basic cover/mockup tool only. Verdict: a price-floor proof (good
tools can cost €6/mo) and a language lesson — multi-language
puzzles are a real differentiator we do not have yet.

### 10. Puzzle Creator Pro (puzzlecreatorpro.com, ex-PuzzlrPress)
$1 for 3 days → auto-converts to Starter $9/mo (250 pages/mo,
standard pool); Creator $19/mo unlimited; Pro $39/mo (priority
pool, exclusive types, Book Builder). Sells "solves the duplicate
content problem". Weaknesses: $1-trial auto-convert is the same trap
pattern as BookBolt; page caps on Starter; small footprint, no
independent reviews found. Lesson: duplicate-content fear is real
for KDP authors (Amazon rejects duplicate content) — our randomised
generation is a selling point we should state explicitly.

### 11. PuzzleBindery (puzzlebindery.com)
Browser-based, 9 puzzle types, 13 KDP trim sizes, generation + PDF
export entirely in the browser (no accounts, no uploads, no cloud).
Build the whole book free, preview every page, export a watermarked
proof free (no account, no time limit). Pro **$49 once** ($79 after
launch) removes the watermark + commercial licence; 30-day refund.
Strengths: the cleanest try-before-you-buy in the market; one-time
price. Weaknesses: only 9 types; watermark on free proof; small/new
(launch pricing). Lesson: "build free, pay once when you publish"
is a strong alternative to subscriptions — keep it as a pricing
option for later (e.g. a lifetime tier).

### 12. DT Labs (dtlabs.app)
Membership $19/mo or $159/yr; up to 200 puzzles per book; word
search, sudoku, crossword, cryptogram, maze, kakuro, nonogram,
dot-to-dot, mathdoku, bimaru, bingo; free account to make/preview,
watermarked complete books without membership. No AI. A solid
mid-tier reference for breadth-per-dollar.

### 13. vøiddo (utils.voiddo.com)
Pay-per-book credits ($15/3 books, $39/10, $99/30, never expire,
nothing renews). Finished book + full-wrap cover + a "signed check
of both files". Money back if KDP rejects the files within 30 days.
Small player, but the ONLY rival besides us that markets file
verification as a feature — validation that verification sells.

### 14. Self Publishing Titans ($14–$44/mo)
Research-focused (Amazon data), some puzzle tools, no free tier.
Adjacent, not direct: use both, per Univers Studio's own comparison.

## TIER 3 — Funnel noise (low-end, WarriorPlus-style launches)

**PuzzleBooks AI** ($17 one-time + OTOs to $197, Clicks Botz),
**Puzz Labs AI** ($16.95 + 13 OTOs totalling $1,000+, "proves every
puzzle solvable with code" — note: that claim is OUR existing
strength, marketed by a $17 funnel product), **Kids Activity Book
Engine** ($17 one-time, kids 4–10, 45 books/mo cap, OTOs to $597),
**PuzzleForge** ($17, word search/sudoku/maze only, 3.5/5),
**Math Puzzle Forge** ($17–$27 + OTOs), **KDP Forge (Groovydigi
variant)** ($17 one-time, no refunds — see §6 warning). These are
cheap one-shot tools with deep upsell funnels and no support story.
They set the price floor for "a puzzle tool" at $17 one-time — which
is why our free tier must be obviously better than a $17 tool, not
just cheaper than a $20/mo subscription. **InkChamps** (AI book
builder, credit packs, no trial trap) and **TextBuilder** (writes
workbook text) are adjacent, not direct rivals.

## Cautionary example — KDP Cover Creator (kdpcovercreator.app)
SaaS Flags Risk Score 100/100 (Severe), 9 documented complaints
(Reddit/Trustpilot/BBB/G2): homepage promises "print-ready PDF"
export, but exported files lack embedded fonts or fall below KDP's
300 DPI minimum and fail KDP preflight; support tickets unanswered
for weeks. This is the market's proof that a cover tool WITHOUT
verification is a trap — and exactly why our check-first gate is a
selling point, not a feature.

---

## Feature comparison table — KDP Studio v1.4 vs the main rivals

Legend: ✅ = has it (verified) · ◐ = partial / beta / vendor claim
only · ❌ = does not have it · ? = could not verify. Prices as of
5 Dec 2026 from the sources in each section; re-check at launch.

| Capability | KDP Studio v1.4 | BookBolt Pro | KDPage | Univers Studio | Puzzle Maker Pro | PuzzlePage |
|---|---|---|---|---|---|---|
| Puzzle types | 4 | ~5 | 15+ ◐ | 8 ◐ | 60+ | 25+ |
| Sudoku uniqueness PROVEN (counted) | ✅ counted to 2 | ❌ user-reported unsolvable | ? "deterministic" only | ? | ? | ? |
| Difficulty measured by solver, not givens | ❌ (givens only — same risk as BookBolt) | ❌ (SE 1.2–7.2 in one level) | ? | ? | ? | ? |
| KDP verification before upload (interior + cover, 0 FAIL gate) | ✅ | ◐ print preview only | ◐ spine/barcode math only | ? | ❌ | ◐ "print-ready" claim |
| Designed cover (critic-gated, thumbnail-judged) | ✅ v1.4 | ◐ template designer | ◐ math studio, no design gate | ◐ cover builder | ❌ (studio assembles) | ◐ beta |
| Full-wrap cover, spine + barcode math | ✅ | ✅ | ✅ | ✅ | ◐ | ✅ beta |
| Keyword / niche research | ❌ | ✅ 5M titles | ✅ Niche Spy | ✅ ($49.99/mo) | ❌ | ❌ |
| Free tier (real, no card) | planned (not live) | ❌ 3-day trial only | ✅ 30+ tools, watermarked drafts | ✅ 100+ tools ◐ | ❌ demo only | ✅ (footer credit) |
| Price (cheapest real use) | $0 planned | $19.99/mo (puzzles) | $9.99/mo | $0 → $9.99/mo | $47/module | $0 → $14.99/mo |
| Refund / no-trap billing | planned: no auto-convert | ❌ no refunds; 49% 1★ | ? | ? | ❌ no refunds | ✅ 30-day (Pro) |
| Platform | Web (any device) | Web | Web | Web | Windows only | Web |
| Languages | English (Arabic planned) | English | English | English | English | English |
| Trust signal (Trustpilot) | — (no users yet) | 2.8/5, 81 reviews | 4.2/5, 8 reviews | none found | — (established) | none found |

**Reading the table:** we lead on exactly two rows — proven puzzle
correctness and KDP verification — and trail on breadth, research
and free-tier reality. The plan below closes the trailing rows in
the order that wins subscribers, without giving up the two rows we
lead.

---

## Gaps we MUST close + strengths we must beat (ranked by impact)

1. **Puzzle breadth (HIGHEST).** 4 types vs 8–60+. Every rival's
   headline is a bigger number. Buyers compare catalogues first.
   Close with Cryptogram, Kakuro, Word Scramble, Bingo first (all
   text/grid-based, same PDF pipeline), then Nonogram, Dot-to-Dot,
   Math puzzles, Sudoku variants (Killer, 6×6 kids).
2. **Book size / count (HIGHEST).** Our books are 30–40 puzzles;
   bestsellers sell 300–1000. The Book Builder must scale to
   100–300+ puzzles (batch generation, performance, honest count
   badge) and the "Big Number" cover direction (Direction B) must
   exist for big books.
3. **Keyword / niche research (HIGH).** We have none; BookBolt,
   Publisher Rocket, KDPage and Univers all have it. Build the
   honest version: the 4-check routine tool (BSR + price judgement
   from user-pasted data, 1–3★ review gaps, 120 px cover test,
   7 backend keywords + break-even ACOS). Do NOT fake a live Amazon
   feed — Amazon blocks our browser and there is no public API for
   this; a fake feed would be the BookBolt trap in reverse.
4. **Trust package (HIGH, cheap to build).** BookBolt's 2.8/5 is our
   opening: transparent pricing, no card for the free tier, NO
   auto-converting trial, a stated refund policy (30-day money-back
   on Pro), answered support, and a public "verified puzzles" proof
   (show the uniqueness proof per book). Trust is the cheapest
   differentiator we have and the one rivals have already forfeited.
5. **Cover typography (MEDIUM, v1.5).** The last v1.4 nit. See the
   font head-to-head below.
6. **Arabic interface (MEDIUM, unique).** NO rival offers Arabic.
   It is our only uncontested differentiator and Salah's home
   community (@KDP_Elarab) is the launch audience. UI translation
   first; Arabic puzzle types (word search/crossword with Arabic
   word banks) later — that is a large job, not a translation file.
7. **EPUB / eBook checking (MEDIUM).** On the 27 Nov list; no rival
   in this set does it well for KDP. A real gap in the market.
8. **Cover directions B + C (MEDIUM).** "Big Number" minimalism and
   "Title-as-Puzzle" as theme options — more choice, same engine.
9. **Accounts, payments, hosting that scales (LARGE, launch-gated).**
   Stripe, free-tier limits, Pro billing, move off free
   PythonAnywhere. Only AFTER the program is complete (27 Nov
   decision).
10. **AI extras (LOW — do only if correctness stays code-proven).**
    Themed word lists/clues (like My Puzzle Book Generator's AI
    credits) are nice; AI images are a cost centre and a quality
    risk. Never let AI guess a puzzle solution — "proves solvable
    with code" is already our strength; a $17 funnel product
    markets exactly that.

## Strengths we must PROTECT while building (do not trade away)

- Unique-solution proof on every Sudoku (counted to 2) — the
  BookBolt unsolvable-Sudoku story is our proof point. Never ship a
  puzzle type without a solver check.
- 0 FAIL gate before any download is offered — never silently deliver.
- Critic gate before anything reaches Salah or the public.
- Research-first rule (trend tour before design) + honest numbers
  (real counts on badges, real licence status on fonts).

---

## Prioritised build plan

Effort: S = days · M = 1–2 weeks of focused work · L = several
weeks and/or external setup (payments, hosting).

### v1.5 — Ship the font + the trust page (S)
- **Font head-to-head, then wire the winner** (see below).
- Trust page on the site: "Every puzzle proven solvable. Every file
  checked against KDP's rules before you download. No card for free.
  No trial that turns into a charge." + the BookBolt contrast, stated
  factually with sources. (S)
- *Why it wins:* closes the last design nit and opens the trust gap
  in the same release.

### v1.6 — Breadth + size (M, the big one)
- New puzzle types, in this order: Cryptogram, Kakuro, Word
  Scramble, Bingo (all reuse the text/grid PDF pipeline + Answer Key
  pattern). Each with a solver/validity check before it ships.
- Book Builder scale: 100–300+ puzzles per book (batch generation,
  keep build time sane, honest count badge), plus Direction B
  ("Big Number") cover for big-count books.
- Difficulty measured by solver rating, not givens alone (fixes the
  BookBolt SE 1.2–7.2 problem in our own levels; show the rating
  band per level).
- *Why it wins:* closes gap #1 and #2 — the two rows buyers compare
  first.

### v1.7 — Research helper + EPUB (M)
- **Niche check tool (the 4-check routine):** paste a keyword +
  competitor BSR/prices → judgement by average BSR and price (not
  result count); 1–3★ review-gap notes; 120 px cover test; 7 backend
  keywords with no repetition + break-even ACOS per book. Works from
  the user's own data — no Amazon scraping, no fake feed.
- **EPUB checking:** validate an eBook file against KDP's eBook
  rules (structure, images, metadata) the way the print tools
  validate interiors.
- *Why it wins:* closes gap #3 and #7 with tools no rival bundles
  at our price.

### v1.8 — Arabic interface + cover directions B & C (M)
- Full Arabic UI (RTL) for the whole program; keep English as the
  default for the global market.
- Cover themes: Direction B ("Big Number") and Direction C
  ("Title-as-Puzzle") as pickers in /build-book.
- Arabic puzzle types scoped separately (large): Arabic word banks
  for Word Search/Crossword — only after the UI lands.
- *Why it wins:* gap #6 — the one differentiator no rival can copy
  quickly, aimed at the audience Salah already owns.

### v1.9 — Accounts, payments, launch readiness (L, gated)
- Stripe payments, accounts, free-tier limits (generous, no footer
  credit, no card), Pro at $9.99/mo (to be confirmed by Salah),
  30-day money-back, support channel, privacy/terms pages.
- Move hosting off free PythonAnywhere (paid tier or equivalent)
  so the app does not sleep or die on the monthly-login rule.
- Deploy v1.5–v1.8 live; waitlist/email capture; demo videos.
- *Gate:* only after the program is complete (27 Nov decision).
  *Why it wins:* converts the free tier into subscribers without
  repeating BookBolt's billing story.

### Later (after launch, by demand)
- Sudoku variants (Killer, 6×6 kids), Nonogram, Dot-to-Dot, Math
  puzzles, shape-masked mazes (KDPage's signature — match it only
  if users ask).
- Themed word lists/clues (AI-assisted, code-verified).
- One-time / lifetime pricing option (PuzzleBindery model: $49 once)
  as an alternative to subscription — test which converts better.
- Hardcover cover support (KDP hardcover exists; our cover tool is
  paperback-only today).

---

## Font head-to-head — which title font ships by default

**The two camps**
- **Library best 3 (tested on real covers, v1.5):** 1. Expo Black
  SSi Black — heaviest, cleanest, closest to a real bestseller
  cover, perfect at thumbnail. 2. Bastro — most distinctive voice
  (premium heavy serif), very wide. 3. Classic Vintage Solid —
  condensed vintage poster, titles stay huge. All three pass the
  critic bar visually.
- **OFL candidates (researched, NOT yet cover-tested):** Archivo
  Black (heavy grotesque, one weight, built for headlines), Anton
  (tall tight headlines), Alfa Slab One (slab-serif posters),
  Bebas Neue (clean all-caps). Licence **SIL OFL 1.1**: free for
  commercial use incl. print and products, no attribution required,
  cannot sell the font file itself. Confirmed by multiple sources
  5 Dec 2026. Mechanism proven: ReportLab TTFont registers and
  embeds a TTF.

**The licence facts (non-negotiable)**
- Library top 3: **NONE cleared.** In-font notices say "All Rights
  Reserved" (Expo Black © Southern Software 1992; Bastro © HansCo
  2021; Classic Vintage Solid © 7NTypes). No licence file exists for
  any of them. The library's only real licence file (Maginors)
  explicitly FORBIDS program embedding. Salah's verbal confirmation
  ("the fonts are mine / commercial") is recorded but is NOT licence
  evidence for shipping inside a public program.
- OFL candidates: licence-clear by design — the licence text ships
  with the font and permits embedding + redistribution.

**Recommendation**
- **Default title font: Archivo Black** — licence-safe, heavy
  grotesque, the closest OFL analogue to Expo Black. BUT first run
  the v1.5 visual test: Archivo Black + Anton + Alfa Slab One on
  the same two covers (mixed + sudoku) against Expo Black, judged
  at full size and ~150 px thumbnail. If Archivo Black tests within
  one rank of Expo Black, ship it as the default and keep
  Helvetica-Bold as the fallback.
- **Library fonts stay LOCKED as options** (Expo Black, Bastro,
  Classic Vintage Solid) — visible in the picker only as "pending
  licence proof", and they unlock only if Salah produces a purchase
  receipt / store name / licence file that actually permits
  embedding + redistribution. Never ship an "All Rights Reserved"
  font as the default in a public program on a verbal assurance.
- Salah's 5 Dec 2026 instruction stands: "don't be restricted to
  my fonts — if you have better fonts, use them." That is exactly
  what this recommendation does: the better font here is the one
  that is both beautiful AND shippable.

---

## What we could NOT verify (honest list)

- **PuzzleBook Studio (puzzlebooksgenerator.com) pricing and trial
  terms:** the site returned HTTP 200 but no extractable text to
  our reader (5 Dec 2026), and no independent review or pricing
  page was found by search. Known only from Salah's promo: 25+
  generators, interior builder, 300-DPI cover studio, full
  commercial rights, trial code FREEBOOKS. Do NOT quote a price or
  trial length for it until checked live in a real browser.
- **Univers Studio:** every feature/price fact comes from its own
  comparison pages; no Trustpilot, Reddit or independent review
  found. Free-tier quality, puzzle correctness and traction are
  unknown.
- **KDPage:** substantive facts come from kdpage.com or a
  competitor (DT Labs); Trustpilot is 8 short 5-star reviews; its
  pricing differs across sources ($9.99 vs $11.99 starter).
  Puzzle-correctness verification is claimed ("deterministic") but
  not independently evidenced.
- **KDPForge name:** two different descriptions exist under the
  name "KDP Forge" ($19.99/mo, 410 generators at kdpforge.com vs
  $17 one-time, 14 types, Groovydigi). Possibly different products;
  treat as unverified until the live site is checked.
- **BookBolt live pricing:** the vendor page sits behind Cloudflare
  and returned 403 to automated fetches (Aug 2026); prices above
  are corroborated across independent trackers, not read live.
- **PuzzlePage / PuzzleBindery / LogikLand / My Puzzle Book
  Generator:** facts from vendor pages; no independent review
  depth found. Their free-tier claims are vendor claims.
- **Output quality of rivals' books/covers:** judged from vendor
  screenshots and user-posted samples in reviews, not from
  hands-on use (no trials were taken, per the no-signup rule).
  No rival's interior was run through our own verification tools.

## Sources (public pages used; all accessed 5 Dec 2026)

- BookBolt: revenuegeeks.com/software/book-bolt ·
  amzfinder.com/blog/book-bolt-review/ ·
  inkchamps.com/alternative-to/book-bolt/ ·
  textbuilder.ai/book-bolt-review/ ·
  trustpilot.com/review/bookbolt.io?page=4 ·
  dev.to/wisdom_effect/sudoku-difficulty-benchmark-book-bolt-vs-wisdom-effect-1lla ·
  bookbolt.io/sudoku-generator/ · genrepulse.com/bookbolt-review ·
  beforeyoubuys.com/book-bolt-review/
- KDPage: kdpage.com/blog/best-kdp-puzzle-book-software-2026-kdpage-vs-logikland-book-bolt ·
  kdpage.com/blog/book-bolt-alternative-free-book-bolt-vs-canva-vs-kdpage ·
  nz.trustpilot.com/review/kdpage.com ·
  sourceforge.net/software/product/KDPage/ · dtlabs.app/vs/kdpage ·
  nz.trustpilot.com/review/kdpbuilder.com ·
  saasflags.com/products/kdp-cover-creator
- Univers Studio: univers.studio/compare/univers-studio-vs-puzzle-maker-pro/ ·
  univers.studio/compare/univers-studio-vs-bookbolt/ ·
  univers.studio/compare/univers-studio-vs-canva/ ·
  univers.studio/compare/univers-studio-vs-self-publishing-titans/ ·
  univers.studio/blog/best-puzzle-maker-kdp/
- Puzzle Maker Pro: kdp123.com/t/puzzle-maker-pro/ ·
  utils.voiddo.com/kdp/compare/puzzle-maker-pro/ ·
  bookpublishertools.com/product/puzzle-maker-pro-everything-bundle/
- PuzzlePage: puzzlepage.app/kdp/pricing ·
  puzzlepage.app/blog/free-puzzle-generator-for-kdp
- KDPForge: kdpforge.com/ · zahidreview.com/kdp-forge-review-2026/
- Publisher Rocket: blog.finxter.com/is-publisher-rocket-worth-it/ ·
  amzfinder.com/blog/publisher-rocket-review/ ·
  book-business-kdp-amazon.com/en/blog/publisher-rocket-review/ ·
  moozthemes.com/publisher-rocket-review/
- My Puzzle Book Generator: mypuzzlebookgenerator.com/faq ·
  mypuzzlebookgenerator.com/affiliates ·
  mypuzzlebookgenerator.com/download ·
  mypuzzlebookgenerator.com/help/how-to-buy-a-licence-for-my-puzzle-book-generator
- Others: puzzlecreatorpro.com/ · puzzlebindery.com/ ·
  rankmarket.org/puzz-labs-ai/ ·
  skool.com/max-business-school/puzzlebooks-ai-review-is-it-worth-the-investment ·
  glennreview.com/kids-activity-book-engine-review/ ·
  criticeye.com/puzzleforge-review/
- Our docs: docs/cover-trend-brief.md · docs/critic-v13.md ·
  docs/font-test-v15.md · DEVELOPMENT_PLAN_DRAFT.md

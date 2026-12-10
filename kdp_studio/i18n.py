"""KDP Studio — interface translations (v1.8, Arabic UI).

The UI is English by default (the global market) with a full Arabic
interface switched by ?lang=ar (stored in the session). The table is
keyed by the English source string itself, so t() falls back to the
English text for any string without an Arabic entry — a missing
translation can never show a raw key, only English.

Scope (honest): this covers the UI chrome — homepage, all 18 tool
pages (titles, form labels, help, buttons), the trust page, the
niche-report page chrome and the verdict/download labels. The
ENGINE's own check messages (verify.py / niche.py / epub.py) and the
puzzle content itself (English words, quotes) stay English in v1.8;
translating the engine messages is a separate round. Arabic puzzle
types are also a separate, larger scope — not this round.
"""
import re

LANGUAGES = {"en": "English", "ar": "\u0627\u0644\u0639\u0631\u0628\u064a\u0629"}

# Keys that hold HTML (bold tags) — rendered with |safe in templates.
WHY_BULLET_KEYS = [
    "<b>Insufficient bleed:</b> colour must continue past the trim "
    "line into the 0.125\u2033 bleed zone \u2014 we audit every page "
    "pixel by pixel.",
    "<b>Wrong spine:</b> premium colour uses 0.002347\u2033/page, "
    "standard colour and black ink 0.002252\u2033 \u2014 a wrong "
    "spine makes the cover the wrong size.",
    "<b>Margins &amp; gutter:</b> content too close to the edge, or "
    "colour in the gutter where no bleed is allowed.",
    "<b>Low DPI &amp; small fonts:</b> images under 300 DPI, text "
    "under 7 pt.",
    "<b>Metadata:</b> title+subtitle over 200 characters, too many "
    "keywords, or a description over 4,000 characters.",
]

USPTO_ITEM_KEYS = [
    "Search the exact title phrase on the USPTO trademark database "
    "(TESS) \u2014 the program cannot run this search itself.",
    "Search close variants too (singular/plural, word order, synonyms).",
    "Check Class 16 (printed books) and Class 9 (downloadable books).",
    "A live mark in the same class for the same kind of book means "
    "pick another title \u2014 do not upload and hope.",
    "Record the search date: a clear result today is not a promise "
    "for tomorrow.",
]

# English source string -> {"ar": Arabic}. Every key here has an
# Arabic entry; anything not in the table falls back to English.
STRINGS = {
    # ---- base.html ----
    "Review, fix and price your KDP book \u2014 before Amazon does.":
        {"ar": "\u0631\u0627\u062c\u0639 \u0643\u062a\u0627\u0628\u0643 "
               "\u0648\u0623\u0635\u0644\u062d\u0647 \u0648\u0633\u0639\u0651\u0631\u0647 "
               "\u2014 \u0642\u0628\u0644 \u0623\u0646 \u062a\u0641\u0639\u0644 "
               "\u0623\u0645\u0627\u0632\u0648\u0646."},
    "A PASS means the file matches KDP's written rules. Amazon's own "
    "review is always the final word. Your files are deleted after "
    "one hour.":
        {"ar": "\u0646\u062a\u064a\u062c\u0629 PASS \u062a\u0639\u0646\u064a "
               "\u0623\u0646 \u0627\u0644\u0645\u0644\u0641 \u064a\u0637\u0627\u0628\u0642 "
               "\u0642\u0648\u0627\u0639\u062f KDP \u0627\u0644\u0645\u0643\u062a\u0648\u0628\u0629. "
               "\u0648\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646 "
               "\u0646\u0641\u0633\u0647\u0627 \u0647\u064a \u0627\u0644\u0643\u0644\u0645\u0629 "
               "\u0627\u0644\u0623\u062e\u064a\u0631\u0629 \u062f\u0627\u0626\u0645\u0627\u064b. "
               "\u0645\u0644\u0641\u0627\u062a\u0643 \u062a\u064f\u062d\u0630\u0641 "
               "\u0628\u0639\u062f \u0633\u0627\u0639\u0629 \u0648\u0627\u062d\u062f\u0629."},
    "Our promise":
        {"ar": "\u0648\u0639\u062f\u0646\u0627 \u0644\u0643"},
    ": no card, no auto-converting trial, every puzzle solver-verified.":
        {"ar": ": \u0628\u0644\u0627 \u0628\u0637\u0627\u0642\u0629\u060c "
               "\u0648\u0628\u0644\u0627 \u062a\u062c\u0631\u0628\u0629 "
               "\u062a\u062a\u062d\u0648\u0644 \u0625\u0644\u0649 \u0627\u0634\u062a\u0631\u0627\u0643 "
               "\u0645\u0646 \u062a\u0644\u0642\u0627\u0621 \u0646\u0641\u0633\u0647\u0627\u060c "
               "\u0648\u0643\u0644 \u0644\u063a\u0632 \u0645\u064f\u062a\u062d\u0642\u0642 "
               "\u0645\u0646 \u062d\u0644\u0647."},
    "free plan":
        {"ar": "\u0627\u0644\u062e\u0637\u0629 \u0627\u0644\u0645\u062c\u0627\u0646\u064a\u0629"},
    # ---- index.html ----
    "Design a book Amazon will accept.":
        {"ar": "\u0635\u0645\u0651\u0645 \u0643\u062a\u0627\u0628\u0627\u064b "
               "\u062a\u0642\u0628\u0644\u0647 \u0623\u0645\u0627\u0632\u0648\u0646."},
    "Upload your interior or cover PDF and KDP Studio checks it "
    "against Amazon KDP's rules \u2014 page size, fonts, image DPI, "
    "margins, gutter, bleed \u2014 the same checks that catch most "
    "rejections. No account, no payment.":
        {"ar": "\u0627\u0631\u0641\u0639 \u0645\u0644\u0641 \u0627\u0644\u062f\u0627\u062e\u0644\u064a "
               "\u0623\u0648 \u0627\u0644\u063a\u0644\u0627\u0641 PDF "
               "\u0648\u0633\u064a\u062a\u062d\u0642\u0642 KDP Studio "
               "\u0645\u0646 \u0645\u0637\u0627\u0628\u0642\u062a\u0647 "
               "\u0644\u0642\u0648\u0627\u0639\u062f \u0623\u0645\u0627\u0632\u0648\u0646 KDP "
               "\u2014 \u0645\u0642\u0627\u0633 \u0627\u0644\u0635\u0641\u062d\u0629 "
               "\u0648\u0627\u0644\u062e\u0637\u0648\u0637 \u0648\u062f\u0642\u0629 "
               "\u0627\u0644\u0635\u0648\u0631 \u0648\u0627\u0644\u0647\u0648\u0627\u0645\u0634 "
               "\u0648\u0627\u0644\u0640 gutter \u0648\u0627\u0644\u0640 bleed "
               "\u2014 \u0646\u0641\u0633 \u0627\u0644\u0641\u062d\u0648\u0635\u0627\u062a "
               "\u0627\u0644\u062a\u064a \u062a\u0643\u0634\u0641 \u0645\u0639\u0638\u0645 "
               "\u0623\u0633\u0628\u0627\u0628 \u0627\u0644\u0631\u0641\u0636. "
               "\u0628\u0644\u0627 \u062d\u0633\u0627\u0628 \u0648\u0628\u0644\u0627 \u062f\u0641\u0639."},
    "Why authors get rejected \u2014 and what we check":
        {"ar": "\u0644\u0645\u0627\u0630\u0627 \u062a\u064f\u0631\u0641\u0636 "
               "\u0643\u062a\u0628 \u0627\u0644\u0645\u0624\u0644\u0641\u064a\u0646 "
               "\u2014 \u0648\u0645\u0627 \u0627\u0644\u0630\u064a \u0646\u0641\u062d\u0635\u0647"},
    "<b>Insufficient bleed:</b> colour must continue past the trim "
    "line into the 0.125\u2033 bleed zone \u2014 we audit every page "
    "pixel by pixel.":
        {"ar": "<b>\u0646\u0642\u0635 \u0627\u0644\u0640 bleed:</b> "
               "\u064a\u062c\u0628 \u0623\u0646 \u064a\u0633\u062a\u0645\u0631 "
               "\u0627\u0644\u0644\u0648\u0646 \u0628\u0639\u062f \u062e\u0637 "
               "\u0627\u0644\u0642\u0635 \u0625\u0644\u0649 \u0645\u0646\u0637\u0642\u0629 "
               "\u0627\u0644\u0640 bleed 0.125 \u0628\u0648\u0635\u0629 "
               "\u2014 \u0648\u0646\u062d\u0646 \u0646\u062f\u0642\u0642 "
               "\u0643\u0644 \u0635\u0641\u062d\u0629 \u0628\u0643\u0633\u0644\u0627\u064b "
               "\u0628\u0643\u0633\u0644."},
    "<b>Margins &amp; gutter:</b> content too close to the edge, or "
    "colour in the gutter where no bleed is allowed.":
        {"ar": "<b>\u0627\u0644\u0647\u0648\u0627\u0645\u0634 \u0648\u0627\u0644\u0640 "
               "gutter:</b> \u0645\u062d\u062a\u0648\u0649 \u0642\u0631\u064a\u0628 "
               "\u062c\u062f\u0627\u064b \u0645\u0646 \u0627\u0644\u062d\u0627\u0641\u0629\u060c "
               "\u0623\u0648 \u0644\u0648\u0646 \u0641\u064a \u0627\u0644\u0640 gutter "
               "\u062d\u064a\u062b \u0644\u0627 \u064a\u064f\u0633\u0645\u062d "
               "\u0628\u0627\u0644\u0640 bleed."},
    "<b>Low DPI &amp; small fonts:</b> images under 300 DPI, text "
    "under 7 pt.":
        {"ar": "<b>\u062f\u0642\u0629 \u0645\u0646\u062e\u0641\u0636\u0629 "
               "\u0648\u062e\u0637\u0648\u0637 \u0635\u063a\u064a\u0631\u0629:</b> "
               "\u0635\u0648\u0631 \u0623\u0642\u0644 \u0645\u0646 300 DPI\u060c "
               "\u0648\u0646\u0635 \u0623\u0642\u0644 \u0645\u0646 7 \u0646\u0642\u0627\u0637."},
    "<b>Metadata:</b> title+subtitle over 200 characters, too many "
    "keywords, or a description over 4,000 characters.":
        {"ar": "<b>\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a "
               "\u0627\u0644\u0648\u0635\u0641\u064a\u0629:</b> \u0639\u0646\u0648\u0627\u0646 "
               "\u0648\u0648\u0635\u0641 \u0641\u0631\u0639\u064a \u0623\u0643\u062b\u0631 "
               "\u0645\u0646 200 \u062d\u0631\u0641\u060c \u0623\u0648 \u0643\u0644\u0645\u0627\u062a "
               "\u0645\u0641\u062a\u0627\u062d\u064a\u0629 \u0623\u0643\u062b\u0631 \u0645\u0646 "
               "\u0627\u0644\u0644\u0627\u0632\u0645\u060c \u0623\u0648 \u0648\u0635\u0641 "
               "\u0623\u0643\u062b\u0631 \u0645\u0646 4000 \u062d\u0631\u0641."},
    "Open \u2192":
        {"ar": "\u0627\u0641\u062a\u062d \u2190"},
    # ---- form.html / report.html chrome ----
    "\u2190 All tools":
        {"ar": "\u0643\u0644 \u0627\u0644\u0623\u062f\u0648\u0627\u062a \u2192"},
    "Run":
        {"ar": "\u062a\u0634\u063a\u064a\u0644"},
    "File:":
        {"ar": "\u0627\u0644\u0645\u0644\u0641:"},
    "READY (pending Amazon review)":
        {"ar": "\u062c\u0627\u0647\u0632 (\u0628\u0627\u0646\u062a\u0638\u0627\u0631 "
               "\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646)"},
    "READY (pending Amazon/Apple review)":
        {"ar": "\u062c\u0627\u0647\u0632 (\u0628\u0627\u0646\u062a\u0638\u0627\u0631 "
               "\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646/\u0623\u0628\u0644)"},
    "READY":
        {"ar": "\u062c\u0627\u0647\u0632"},
    "NOT READY":
        {"ar": "\u063a\u064a\u0631 \u062c\u0627\u0647\u0632"},
    "NEEDS WORK":
        {"ar": "\u064a\u062d\u062a\u0627\u062c \u0639\u0645\u0644\u0627\u064b"},
    "CALCULATED":
        {"ar": "\u062a\u0645 \u0627\u0644\u062d\u0633\u0627\u0628"},
    "FAIL":
        {"ar": "\u0641\u0634\u0644"},
    "WARN":
        {"ar": "\u062a\u0646\u0628\u064a\u0647"},
    "A PASS means the file matches KDP's written rules. Amazon's own "
    "review is the final word \u2014 always check the KDP Previewer "
    "before you submit.":
        {"ar": "\u0646\u062a\u064a\u062c\u0629 PASS \u062a\u0639\u0646\u064a "
               "\u0623\u0646 \u0627\u0644\u0645\u0644\u0641 \u064a\u0637\u0627\u0628\u0642 "
               "\u0642\u0648\u0627\u0639\u062f KDP \u0627\u0644\u0645\u0643\u062a\u0648\u0628\u0629. "
               "\u0648\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646 "
               "\u0646\u0641\u0633\u0647\u0627 \u0647\u064a \u0627\u0644\u0643\u0644\u0645\u0629 "
               "\u0627\u0644\u0623\u062e\u064a\u0631\u0629 \u2014 \u062a\u062d\u0642\u0642 "
               "\u062f\u0627\u0626\u0645\u0627\u064b \u0645\u0646 KDP Previewer "
               "\u0642\u0628\u0644 \u0627\u0644\u0625\u0631\u0633\u0627\u0644."},
    "fix(es) needed":
        {"ar": "\u0625\u0635\u0644\u0627\u062d(\u0627\u062a) \u0645\u0637\u0644\u0648\u0628(\u0629)"},
    # ---- download labels (app.py) ----
    "Download fixed PDF":
        {"ar": "\u062a\u0646\u0632\u064a\u0644 \u0645\u0644\u0641 PDF "
               "\u0627\u0644\u0645\u064f\u0635\u0644\u062d"},
    "Download cover template PDF":
        {"ar": "\u062a\u0646\u0632\u064a\u0644 \u0642\u0627\u0644\u0628 "
               "\u0627\u0644\u063a\u0644\u0627\u0641 PDF"},
    "Download puzzle PDF":
        {"ar": "\u062a\u0646\u0632\u064a\u0644 \u0645\u0644\u0641 "
               "\u0627\u0644\u0623\u0644\u063a\u0627\u0632 PDF"},
    "Download interior PDF ({total} pages)":
        {"ar": "\u062a\u0646\u0632\u064a\u0644 \u0645\u0644\u0641 "
               "\u0627\u0644\u062f\u0627\u062e\u0644\u064a PDF "
               "({total} \u0635\u0641\u062d\u0629)"},
    "Download cover PDF":
        {"ar": "\u062a\u0646\u0632\u064a\u0644 \u0645\u0644\u0641 "
               "\u0627\u0644\u063a\u0644\u0627\u0641 PDF"},
    # ---- page titles ----
    "KDP Studio \u2014 Review, fix and price your KDP book":
        {"ar": "KDP Studio \u2014 \u0631\u0627\u062c\u0639 \u0643\u062a\u0627\u0628\u0643 "
               "\u0648\u0623\u0635\u0644\u062d\u0647 \u0648\u0633\u0639\u0651\u0631\u0647"},
    "Review interior PDF":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0644\u0641 \u0627\u0644\u062f\u0627\u062e\u0644\u064a"},
    "Interior review":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u062f\u0627\u062e\u0644\u064a"},
    "Cover review":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 \u0627\u0644\u063a\u0644\u0627\u0641"},
    "Cover calculator":
        {"ar": "\u062d\u0627\u0633\u0628\u0629 \u0627\u0644\u063a\u0644\u0627\u0641"},
    "Cover dimensions":
        {"ar": "\u0623\u0628\u0639\u0627\u062f \u0627\u0644\u063a\u0644\u0627\u0641"},
    "Printing cost & royalty":
        {"ar": "\u062a\u0643\u0644\u0641\u0629 \u0627\u0644\u0637\u0628\u0627\u0639\u0629 \u0648\u0627\u0644\u0631\u0628\u062d"},
    "Metadata checker":
        {"ar": "\u0641\u0627\u062d\u0635 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a "
               "\u0627\u0644\u0648\u0635\u0641\u064a\u0629"},
    "Metadata check":
        {"ar": "\u0641\u062d\u0635 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a "
               "\u0627\u0644\u0648\u0635\u0641\u064a\u0629"},
    "Fix bleed (v5 method)":
        {"ar": "\u0625\u0635\u0644\u0627\u062d \u0627\u0644\u0640 bleed "
               "(\u0637\u0631\u064a\u0642\u0629 v5)"},
    "Bleed fix complete":
        {"ar": "\u0627\u0643\u062a\u0645\u0644 \u0625\u0635\u0644\u0627\u062d "
               "\u0627\u0644\u0640 bleed"},
    "Cover template PDF":
        {"ar": "\u0642\u0627\u0644\u0628 \u063a\u0644\u0627\u0641 PDF"},
    "Cover template ready":
        {"ar": "\u0642\u0627\u0644\u0628 \u0627\u0644\u063a\u0644\u0627\u0641 \u062c\u0627\u0647\u0632"},
    "Sudoku generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0633\u0648\u062f\u0648\u0643\u0648"},
    "Crossword generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0643\u0644\u0645\u0627\u062a \u0645\u062a\u0642\u0627\u0637\u0639\u0629"},
    "Word search generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a"},
    "Maze generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0645\u062a\u0627\u0647\u0627\u062a"},
    "Cryptogram generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0643\u0631\u064a\u0628\u062a\u0648\u062c\u0631\u0627\u0645"},
    "Kakuro generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0643\u0627\u0643\u0648\u0631\u0648"},
    "Word scramble generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u062e\u0644\u0637 \u0643\u0644\u0645\u0627\u062a"},
    "Bingo generator":
        {"ar": "\u0645\u0648\u0644\u0651\u062f \u0628\u0646\u062c\u0648"},
    "Build a complete book":
        {"ar": "\u0628\u0646\u0627\u0621 \u0643\u062a\u0627\u0628 \u0643\u0627\u0645\u0644"},
    "Your book is ready":
        {"ar": "\u0643\u062a\u0627\u0628\u0643 \u062c\u0627\u0647\u0632"},
    "Book build \u2014 checks failed":
        {"ar": "\u0628\u0646\u0627\u0621 \u0627\u0644\u0643\u062a\u0627\u0628 "
               "\u2014 \u0627\u0644\u0641\u062d\u0648\u0635\u0627\u062a \u0641\u0634\u0644\u062a"},
    "Niche check (pre-publish)":
        {"ar": "\u0641\u062d\u0635 \u0627\u0644\u0646\u064a\u062a\u0634 "
               "(\u0642\u0628\u0644 \u0627\u0644\u0646\u0634\u0631)"},
    "Niche check":
        {"ar": "\u0641\u062d\u0635 \u0627\u0644\u0646\u064a\u062a\u0634"},
    "Check EPUB eBook":
        {"ar": "\u0641\u062d\u0635 \u0643\u062a\u0627\u0628 EPUB"},
    "EPUB review":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 EPUB"},
    "Our promise \u2014 KDP Studio":
        {"ar": "\u0648\u0639\u062f\u0646\u0627 \u0644\u0643 \u2014 KDP Studio"},
    # ---- tool names + descriptions (home page) ----
    "Pick your puzzles and get a whole KDP book: interior PDF + "
    "designed cover PDF, both checked against KDP rules.":
        {"ar": "\u0627\u062e\u062a\u0631 \u0623\u0644\u063a\u0627\u0632\u0643 "
               "\u0648\u0627\u062d\u0635\u0644 \u0639\u0644\u0649 \u0643\u062a\u0627\u0628 KDP "
               "\u0643\u0627\u0645\u0644: \u0645\u0644\u0641 \u062f\u0627\u062e\u0644\u064a PDF "
               "+ \u0645\u0644\u0641 \u063a\u0644\u0627\u0641 \u0645\u0635\u0645\u0645 PDF\u060c "
               "\u0648\u0643\u0644\u0627\u0647\u0645\u0627 \u0645\u0641\u062d\u0648\u0635 "
               "\u0645\u0642\u0627\u0628\u0644 \u0642\u0648\u0627\u0639\u062f KDP."},
    "Full KDP review: page size, fonts, image DPI, margins, gutter, "
    "and a pixel-level bleed audit.":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 KDP \u0643\u0627\u0645\u0644\u0629: "
               "\u0645\u0642\u0627\u0633 \u0627\u0644\u0635\u0641\u062d\u0629 "
               "\u0648\u0627\u0644\u062e\u0637\u0648\u0637 \u0648\u062f\u0642\u0629 "
               "\u0627\u0644\u0635\u0648\u0631 \u0648\u0627\u0644\u0647\u0648\u0627\u0645\u0634 "
               "\u0648\u0627\u0644\u0640 gutter\u060c \u0648\u062a\u062f\u0642\u064a\u0642 "
               "\u0628\u0643\u0633\u0644 \u0644\u0644\u0640 bleed."},
    "Review cover PDF":
        {"ar": "مراجعة ملف الغلاف"},
    "Exact cover size, spine width, spine-text rules, barcode box, "
    "and the 0.25\" safe zone.":
        {"ar": "\u0627\u0644\u0645\u0642\u0627\u0633 \u0627\u0644\u062f\u0642\u064a\u0642 "
               "\u0644\u0644\u063a\u0644\u0627\u0641 \u0648\u0639\u0631\u0636 \u0627\u0644\u0643\u0639\u0628 "
               "\u0648\u0642\u0648\u0627\u0639\u062f \u0646\u0635 \u0627\u0644\u0643\u0639\u0628 "
               "\u0648\u0635\u0646\u062f\u0648\u0642 \u0627\u0644\u0628\u0627\u0631\u0643\u0648\u062f "
               "\u0648\u0627\u0644\u0645\u0646\u0637\u0642\u0629 \u0627\u0644\u0622\u0645\u0646\u0629 "
               "0.25 \u0628\u0648\u0635\u0629."},
    "Exact cover dimensions (spine included) for any trim, page "
    "count, ink and paper.":
        {"ar": "\u0623\u0628\u0639\u0627\u062f \u0627\u0644\u063a\u0644\u0627\u0641 "
               "\u0627\u0644\u062f\u0642\u064a\u0642\u0629 (\u0628\u0645\u0627 \u0641\u064a\u0647\u0627 "
               "\u0627\u0644\u0643\u0639\u0628) \u0644\u0623\u064a \u0645\u0642\u0635\u0648\u0635 "
               "\u0648\u0639\u062f\u062f \u0635\u0641\u062d\u0627\u062a \u0648\u062d\u0628\u0631 \u0648\u0648\u0631\u0642."},
    "US printing cost and royalty per copy for any price, page count "
    "and ink.":
        {"ar": "\u062a\u0643\u0644\u0641\u0629 \u0627\u0644\u0637\u0628\u0627\u0639\u0629 "
               "\u0627\u0644\u0623\u0645\u0631\u064a\u0643\u064a\u0629 \u0648\u0627\u0644\u0631\u0628\u062d "
               "\u0644\u0643\u0644 \u0646\u0633\u062e\u0629 \u0644\u0623\u064a \u0633\u0639\u0631 "
               "\u0648\u0639\u062f\u062f \u0635\u0641\u062d\u0627\u062a \u0648\u062d\u0628\u0631."},
    "Title/subtitle length, description, 7 keywords and 3 categories "
    "against KDP limits.":
        {"ar": "\u0637\u0648\u0644 \u0627\u0644\u0639\u0646\u0648\u0627\u0646 "
               "\u0648\u0627\u0644\u0648\u0635\u0641 \u0627\u0644\u0641\u0631\u0639\u064a "
               "\u0648\u0627\u0644\u0648\u0635\u0641 \u0648 7 \u0643\u0644\u0645\u0627\u062a "
               "\u0645\u0641\u062a\u0627\u062d\u064a\u0629 \u0648 3 \u0641\u0626\u0627\u062a "
               "\u0645\u0642\u0627\u0628\u0644 \u062d\u062f\u0648\u062f KDP."},
    "Rebuild an image-only PDF as a bleed PDF \u2014 the proven fix "
    "for KDP 'insufficient bleed' rejections.":
        {"ar": "\u0623\u0639\u062f \u0628\u0646\u0627\u0621 \u0645\u0644\u0641 PDF "
               "\u0627\u0644\u0645\u0639\u062a\u0645\u062f \u0639\u0644\u0649 "
               "\u0627\u0644\u0635\u0648\u0631 \u0641\u0642\u0637 \u0643\u0645\u0644\u0641 "
               "bleed \u2014 \u0627\u0644\u0625\u0635\u0644\u0627\u062d "
               "\u0627\u0644\u0645\u062c\u0631\u0651\u0628 \u0644\u0631\u0641\u0636 KDP "
               "\u0628\u0633\u0628\u0628 «\u0646\u0642\u0635 \u0627\u0644\u0640 bleed»."},
    "A print-ready blank cover skeleton (front / spine / back, "
    "barcode box) to design on.":
        {"ar": "\u0647\u064a\u0643\u0644 \u063a\u0644\u0627\u0641 \u0641\u0627\u0631\u063a "
               "\u062c\u0627\u0647\u0632 \u0644\u0644\u0637\u0628\u0627\u0639\u0629 "
               "(\u0623\u0645\u0627\u0645\u064a / \u0643\u0639\u0628 / \u062e\u0644\u0641\u064a\u060c "
               "\u0635\u0646\u062f\u0648\u0642 \u0628\u0627\u0631\u0643\u0648\u062f) "
               "\u0644\u062a\u0635\u0645\u0645 \u0639\u0644\u064a\u0647."},
    "Real Sudoku puzzles with a unique solution \u2014 Easy, Medium "
    "or Hard \u2014 as a KDP-ready 8.5x11 PDF with an answer key.":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0633\u0648\u062f\u0648\u0643\u0648 "
               "\u062d\u0642\u064a\u0642\u064a\u0629 \u0628\u062d\u0644 \u0648\u062d\u064a\u062f "
               "\u2014 \u0633\u0647\u0644 \u0623\u0648 \u0645\u062a\u0648\u0633\u0637 "
               "\u0623\u0648 \u0635\u0639\u0628 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP \u0645\u0642\u0627\u0633 8.5x11 "
               "\u0645\u0639 \u0645\u0641\u062a\u0627\u062d \u0625\u062c\u0627\u0628\u0627\u062a."},
    "Real crosswords from a built-in word bank \u2014 numbered grid, "
    "Across/Down clues and a full solution \u2014 as a KDP-ready PDF.":
        {"ar": "\u0643\u0644\u0645\u0627\u062a \u0645\u062a\u0642\u0627\u0637\u0639\u0629 "
               "\u062d\u0642\u064a\u0642\u064a\u0629 \u0645\u0646 \u0628\u0646\u0643 "
               "\u0643\u0644\u0645\u0627\u062a \u0645\u062f\u0645\u062c \u2014 \u0634\u0628\u0643\u0629 "
               "\u0645\u0631\u0642\u0645\u0629 \u0648\u0623\u062f\u0644\u0629 "
               "\u0623\u0641\u0642\u064a/\u0639\u0645\u0648\u062f\u064a \u0648\u062d\u0644 "
               "\u0643\u0627\u0645\u0644 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP."},
    "Real word searches in 8 directions with a solution grid \u2014 "
    "as a KDP-ready 8.5x11 PDF with an answer key.":
        {"ar": "\u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a "
               "\u062d\u0642\u064a\u0642\u064a \u0641\u064a 8 \u0627\u062a\u062c\u0627\u0647\u0627\u062a "
               "\u0645\u0639 \u0634\u0628\u0643\u0629 \u062d\u0644 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP \u0645\u0642\u0627\u0633 8.5x11 "
               "\u0645\u0639 \u0645\u0641\u062a\u0627\u062d \u0625\u062c\u0627\u0628\u0627\u062a."},
    "Real perfect mazes with exactly one path from START to FINISH "
    "\u2014 as a KDP-ready 8.5x11 PDF with solutions.":
        {"ar": "\u0645\u062a\u0627\u0647\u0627\u062a \u062d\u0642\u064a\u0642\u064a\u0629 "
               "\u0645\u062b\u0627\u0644\u064a\u0629 \u0628\u0645\u0633\u0627\u0631 \u0648\u0627\u062d\u062f "
               "\u0641\u0642\u0637 \u0645\u0646 \u0627\u0644\u0628\u062f\u0627\u064a\u0629 "
               "\u0625\u0644\u0649 \u0627\u0644\u0646\u0647\u0627\u064a\u0629 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP \u0645\u0642\u0627\u0633 8.5x11 "
               "\u0645\u0639 \u0627\u0644\u062d\u0644\u0648\u0644."},
    "Real letter-code puzzles hiding a famous quote \u2014 decode the "
    "quote, key in the answer key \u2014 as a KDP-ready 8.5x11 PDF.":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0634\u0641\u0631\u0629 \u062d\u0631\u0648\u0641 "
               "\u062d\u0642\u064a\u0642\u064a\u0629 \u062a\u062e\u0641\u064a \u0627\u0642\u062a\u0628\u0627\u0633\u0627\u064b "
               "\u0645\u0634\u0647\u0648\u0631\u0627\u064b \u2014 \u0641\u0643\u0651 "
               "\u0627\u0644\u0634\u0641\u0631\u0629\u060c \u0648\u0627\u0644\u0645\u0641\u062a\u0627\u062d "
               "\u0641\u064a \u0645\u0641\u062a\u0627\u062d \u0627\u0644\u0625\u062c\u0627\u0628\u0627\u062a "
               "\u2014 \u0643\u0645\u0644\u0641 PDF \u062c\u0627\u0647\u0632 \u0644\u0640 KDP "
               "\u0645\u0642\u0627\u0633 8.5x11."},
    "Real number crosswords with clue sums \u2014 every grid has "
    "exactly one solution, proven by counting \u2014 as a KDP-ready "
    "8.5x11 PDF.":
        {"ar": "\u0643\u0644\u0645\u0627\u062a \u0645\u062a\u0642\u0627\u0637\u0639\u0629 "
               "\u0631\u0642\u0645\u064a\u0629 \u062d\u0642\u064a\u0642\u064a\u0629 \u0628\u0645\u062c\u0627\u0645\u064a\u0639 "
               "\u0623\u062f\u0644\u0629 \u2014 \u0643\u0644 \u0634\u0628\u0643\u0629 \u0644\u0647\u0627 "
               "\u062d\u0644 \u0648\u0627\u062d\u062f \u0628\u0627\u0644\u0636\u0628\u0637\u060c "
               "\u0645\u062b\u0628\u062a \u0628\u0627\u0644\u0639\u062f\u0651 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP \u0645\u0642\u0627\u0633 8.5x11."},
    "Real anagram puzzles from a word bank \u2014 unscramble each "
    "word, answers in the key \u2014 as a KDP-ready 8.5x11 PDF.":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u062c\u0646\u0627\u0633 "
               "\u062d\u0642\u064a\u0642\u064a\u0629 \u0645\u0646 \u0628\u0646\u0643 \u0643\u0644\u0645\u0627\u062a "
               "\u2014 \u0623\u0639\u062f \u062a\u0631\u062a\u064a\u0628 \u0643\u0644 \u0643\u0644\u0645\u0629\u060c "
               "\u0648\u0627\u0644\u0625\u062c\u0627\u0628\u0627\u062a \u0641\u064a \u0627\u0644\u0645\u0641\u062a\u0627\u062d "
               "\u2014 \u0643\u0645\u0644\u0641 PDF \u062c\u0627\u0647\u0632 \u0644\u0640 KDP "
               "\u0645\u0642\u0627\u0633 8.5x11."},
    "Real 5x5 bingo cards with a free centre \u2014 unique cards, one "
    "shared call list \u2014 as a KDP-ready 8.5x11 PDF.":
        {"ar": "\u0628\u0637\u0627\u0642\u0627\u062a \u0628\u0646\u062c\u0648 "
               "\u062d\u0642\u064a\u0642\u064a\u0629 5\u00d75 \u0628\u0645\u0631\u0643\u0632 "
               "\u0645\u062c\u0627\u0646\u064a \u2014 \u0628\u0637\u0627\u0642\u0627\u062a \u0641\u0631\u064a\u062f\u0629 "
               "\u0648\u0642\u0627\u0626\u0645\u0629 \u0646\u062f\u0627\u0621 \u0648\u0627\u062d\u062f\u0629 "
               "\u0645\u0634\u062a\u0631\u0643\u0629 \u2014 \u0643\u0645\u0644\u0641 PDF "
               "\u062c\u0627\u0647\u0632 \u0644\u0640 KDP \u0645\u0642\u0627\u0633 8.5x11."},
    "The honest 4-check routine before you build: niche by average "
    "BSR and prices, gaps from 1-3 star reviews, cover test at 120 "
    "px, keywords + break-even ACOS. You paste what you saw on "
    "Amazon \u2014 the program never pretends to fetch live Amazon "
    "data.":
        {"ar": "\u0627\u0644\u0631\u0648\u062a\u064a\u0646 \u0627\u0644\u0635\u0627\u062f\u0642 "
               "\u0645\u0646 4 \u0641\u062d\u0648\u0635\u0627\u062a \u0642\u0628\u0644 \u0623\u0646 "
               "\u062a\u0628\u0646\u064a: \u0627\u0644\u0646\u064a\u062a\u0634 \u0628\u0645\u062a\u0648\u0633\u0637 "
               "BSR \u0648\u0627\u0644\u0623\u0633\u0639\u0627\u0631\u060c \u0648\u0627\u0644\u0641\u062c\u0648\u0627\u062a "
               "\u0645\u0646 \u0645\u0631\u0627\u062c\u0639\u0627\u062a 1\u20133 \u0646\u062c\u0648\u0645\u060c "
               "\u0648\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u063a\u0644\u0627\u0641 \u0628\u0639\u0631\u0636 "
               "120 \u0628\u0643\u0633\u0644\u060c \u0648\u0627\u0644\u0643\u0644\u0645\u0627\u062a "
               "\u0627\u0644\u0645\u0641\u062a\u0627\u062d\u064a\u0629 + break-even ACOS. "
               "\u0623\u0646\u062a \u062a\u0644\u0635\u0642 \u0645\u0627 \u0631\u0623\u064a\u062a\u0647 "
               "\u0639\u0644\u0649 \u0623\u0645\u0627\u0632\u0648\u0646 \u2014 \u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c "
               "\u0644\u0627 \u064a\u062f\u0651\u0639\u064a \u0623\u0628\u062f\u0627\u064b \u0623\u0646\u0647 "
               "\u064a\u062c\u0644\u0628 \u0628\u064a\u0627\u0646\u0627\u062a \u0623\u0645\u0627\u0632\u0648\u0646 \u0627\u0644\u062d\u064a\u0629."},
    "Review an EPUB eBook file: ZIP structure, package + metadata, "
    "manifest, spine order, well-formed content, images, table of "
    "contents \u2014 PASS/FAIL per check with plain fixes.":
        {"ar": "\u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u0644\u0641 \u0643\u062a\u0627\u0628 EPUB: "
               "\u0628\u0646\u064a\u0629 ZIP\u060c \u0648\u0627\u0644\u062d\u0632\u0645\u0629 "
               "\u0648\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0648\u0635\u0641\u064a\u0629\u060c "
               "\u0648\u0627\u0644\u0642\u0627\u0626\u0645\u0629\u060c \u0648\u062a\u0631\u062a\u064a\u0628 "
               "\u0627\u0644\u0639\u0645\u0648\u062f \u0627\u0644\u0641\u0642\u0631\u064a\u060c "
               "\u0648\u0633\u0644\u0627\u0645\u0629 \u0627\u0644\u0645\u062d\u062a\u0648\u0649\u060c "
               "\u0648\u0627\u0644\u0635\u0648\u0631\u060c \u0648\u062c\u062f\u0648\u0644 "
               "\u0627\u0644\u0645\u062d\u062a\u0648\u064a\u0627\u062a \u2014 PASS/FAIL "
               "\u0644\u0643\u0644 \u0641\u062d\u0635 \u0645\u0639 \u0625\u0635\u0644\u0627\u062d\u0627\u062a \u0648\u0627\u0636\u062d\u0629."},
    # ---- form field labels / help / options ----
    "Trim size":
        {"ar": "\u0645\u0642\u0627\u0633 \u0627\u0644\u0642\u0635"},
    "Page count":
        {"ar": "\u0639\u062f\u062f \u0627\u0644\u0635\u0641\u062d\u0627\u062a"},
    "Leave blank to use the PDF's actual page count.":
        {"ar": "\u0627\u062a\u0631\u0643\u0647 \u0641\u0627\u0631\u063a\u0627\u064b "
               "\u0644\u0627\u0633\u062a\u062e\u062f\u0627\u0645 \u0639\u062f\u062f "
               "\u0635\u0641\u062d\u0627\u062a \u0627\u0644\u0640 PDF \u0627\u0644\u0641\u0639\u0644\u064a."},
    "Interior ink":
        {"ar": "\u062d\u0628\u0631 \u0627\u0644\u062f\u0627\u062e\u0644\u064a"},
    "Black ink":
        {"ar": "\u062d\u0628\u0631 \u0623\u0633\u0648\u062f"},
    "Standard color":
        {"ar": "\u0623\u0644\u0648\u0627\u0646 \u0642\u064a\u0627\u0633\u064a\u0629"},
    "Paper":
        {"ar": "\u0627\u0644\u0648\u0631\u0642"},
    "White paper":
        {"ar": "\u0648\u0631\u0642 \u0623\u0628\u064a\u0636"},
    "Cream paper":
        {"ar": "\u0648\u0631\u0642 \u0643\u0631\u064a\u0645\u064a"},
    "This is a bleed interior":
        {"ar": "\u0647\u0630\u0627 \u062f\u0627\u062e\u0644\u064a \u0628\u0640 bleed"},
    "Tick if the PDF already has 0.125\" bleed (page size trim + "
    "0.125\" x trim + 0.25\").":
        {"ar": "\u0636\u0639 \u0639\u0644\u0627\u0645\u0629 \u0625\u0646 \u0643\u0627\u0646 "
               "\u0627\u0644\u0640 PDF \u064a\u062d\u062a\u0648\u064a \u0641\u0639\u0644\u0627\u064b "
               "\u0639\u0644\u0649 bleed 0.125 \u0628\u0648\u0635\u0629 "
               "(\u062d\u062c\u0645 \u0627\u0644\u0635\u0641\u062d\u0629 = \u0627\u0644\u0645\u0642\u0635\u0648\u0635 "
               "+ 0.125 \u0628\u0648\u0635\u0629 \u00d7 \u0627\u0644\u0645\u0642\u0635\u0648\u0635 "
               "+ 0.25 \u0628\u0648\u0635\u0629)."},
    "Interior PDF":
        {"ar": "\u0645\u0644\u0641 \u0627\u0644\u062f\u0627\u062e\u0644\u064a PDF"},
    "Cover PDF (1 page)":
        {"ar": "\u0645\u0644\u0641 \u0627\u0644\u063a\u0644\u0627\u0641 PDF (\u0635\u0641\u062d\u0629 \u0648\u0627\u062d\u062f\u0629)"},
    "List price (USD)":
        {"ar": "\u0633\u0639\u0631 \u0627\u0644\u0642\u0627\u0626\u0645\u0629 "
               "(\u062f\u0648\u0644\u0627\u0631 \u0623\u0645\u0631\u064a\u0643\u064a)"},
    "Title":
        {"ar": "\u0627\u0644\u0639\u0646\u0648\u0627\u0646"},
    "Subtitle":
        {"ar": "\u0627\u0644\u0648\u0635\u0641 \u0627\u0644\u0641\u0631\u0639\u064a"},
    "Description":
        {"ar": "\u0627\u0644\u0648\u0635\u0641"},
    "Max 4,000 characters including HTML.":
        {"ar": "\u062d\u062f \u0623\u0642\u0635\u0649 4000 \u062d\u0631\u0641 "
               "\u0628\u0645\u0627 \u0641\u064a\u0647\u0627 HTML."},
    "Book PDF (trim-sized, image-only pages)":
        {"ar": "\u0645\u0644\u0641 \u0627\u0644\u0643\u062a\u0627\u0628 PDF "
               "(\u0628\u0645\u0642\u0635\u0648\u0635 \u0627\u0644\u0642\u0635\u060c "
               "\u0635\u0641\u062d\u0627\u062a \u0635\u0648\u0631 \u0641\u0642\u0637)"},
    "Upload the PDF KDP rejected for 'insufficient bleed'. Large "
    "files take a few minutes.":
        {"ar": "\u0627\u0631\u0641\u0639 \u0645\u0644\u0641 PDF \u0627\u0644\u0630\u064a "
               "\u0631\u0641\u0636\u062a\u0647 KDP \u0628\u0633\u0628\u0628 "
               "«\u0646\u0642\u0635 \u0627\u0644\u0640 bleed». \u0627\u0644\u0645\u0644\u0641\u0627\u062a "
               "\u0627\u0644\u0643\u0628\u064a\u0631\u0629 \u062a\u0633\u062a\u063a\u0631\u0642 "
               "\u0628\u0636\u0639 \u062f\u0642\u0627\u0626\u0642."},
    "Book title (for the spine)":
        {"ar": "\u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0643\u062a\u0627\u0628 (\u0644\u0644\u0643\u0639\u0628)"},
    "Author (for the spine)":
        {"ar": "\u0627\u0644\u0645\u0624\u0644\u0641 (\u0644\u0644\u0643\u0639\u0628)"},
    "Back-cover text":
        {"ar": "\u0646\u0635 \u0627\u0644\u063a\u0644\u0627\u0641 \u0627\u0644\u062e\u0644\u0641\u064a"},
    "Difficulty":
        {"ar": "\u0627\u0644\u0635\u0639\u0648\u0628\u0629"},
    "Easy":
        {"ar": "\u0633\u0647\u0644"},
    "Medium":
        {"ar": "\u0645\u062a\u0648\u0633\u0637"},
    "Hard":
        {"ar": "\u0635\u0639\u0628"},
    "Easy ~40 givens, Medium ~32, Hard ~28. Every puzzle has "
    "exactly one solution.":
        {"ar": "\u0633\u0647\u0644 ~40 \u062e\u0644\u064a\u0629 \u0645\u0639\u0637\u0627\u0629\u060c "
               "\u0645\u062a\u0648\u0633\u0637 ~32\u060c \u0635\u0639\u0628 ~28. "
               "\u0643\u0644 \u0644\u063a\u0632 \u0644\u0647 \u062d\u0644 \u0648\u0627\u062d\u062f "
               "\u0628\u0627\u0644\u0636\u0628\u0637."},
    "Number of puzzles":
        {"ar": "\u0639\u062f\u062f \u0627\u0644\u0623\u0644\u063a\u0627\u0632"},
    "1-50. A KDP paperback needs 24+ pages total (puzzles + answer "
    "key).":
        {"ar": "1-50. \u0643\u062a\u0627\u0628 KDP \u0627\u0644\u0648\u0631\u0642\u064a "
               "\u064a\u062d\u062a\u0627\u062c 24+ \u0635\u0641\u062d\u0629 \u0625\u062c\u0645\u0627\u0644\u0627\u064b "
               "(\u0623\u0644\u063a\u0627\u0632 + \u0645\u0641\u062a\u0627\u062d \u0625\u062c\u0627\u0628\u0627\u062a)."},
    "Large print (bigger grid and numbers)":
        {"ar": "\u062e\u0637 \u0643\u0628\u064a\u0631 (\u0634\u0628\u0643\u0629 "
               "\u0648\u0623\u0631\u0642\u0627\u0645 \u0623\u0643\u0628\u0631)"},
    "Theme":
        {"ar": "\u0627\u0644\u0645\u0648\u0636\u0648\u0639"},
    "General Knowledge":
        {"ar": "\u0645\u0639\u0644\u0648\u0645\u0627\u062a \u0639\u0627\u0645\u0629"},
    "Animals":
        {"ar": "\u062d\u064a\u0648\u0627\u0646\u0627\u062a"},
    "Food":
        {"ar": "\u0637\u0639\u0627\u0645"},
    "Everyday Life":
        {"ar": "\u062d\u064a\u0627\u0629 \u064a\u0648\u0645\u064a\u0629"},
    "Grid size":
        {"ar": "\u062d\u062c\u0645 \u0627\u0644\u0634\u0628\u0643\u0629"},
    "1-30. A KDP paperback needs 24+ pages total (puzzles + answer "
    "key).":
        {"ar": "1-30. \u0643\u062a\u0627\u0628 KDP \u0627\u0644\u0648\u0631\u0642\u064a "
               "\u064a\u062d\u062a\u0627\u062c 24+ \u0635\u0641\u062d\u0629 \u0625\u062c\u0645\u0627\u0644\u0627\u064b "
               "(\u0623\u0644\u063a\u0627\u0632 + \u0645\u0641\u062a\u0627\u062d \u0625\u062c\u0627\u0628\u0627\u062a)."},
    "Large print (bigger letters)":
        {"ar": "\u062e\u0637 \u0643\u0628\u064a\u0631 (\u062d\u0631\u0648\u0641 \u0623\u0643\u0628\u0631)"},
    "Easy 10x10 cells, Medium 15x15, Hard 20x20. Every maze has "
    "exactly one path.":
        {"ar": "\u0633\u0647\u0644 10\u00d710 \u062e\u0644\u0627\u064a\u0627\u060c "
               "\u0645\u062a\u0648\u0633\u0637 15\u00d715\u060c \u0635\u0639\u0628 20\u00d720. "
               "\u0643\u0644 \u0645\u062a\u0627\u0647\u0629 \u0644\u0647\u0627 \u0645\u0633\u0627\u0631 "
               "\u0648\u0627\u062d\u062f \u0628\u0627\u0644\u0636\u0628\u0637."},
    "Easy ~60 letters, Medium ~90, Hard ~130. Every quote decodes "
    "to exactly one text.":
        {"ar": "\u0633\u0647\u0644 ~60 \u062d\u0631\u0641\u0627\u064b\u060c "
               "\u0645\u062a\u0648\u0633\u0637 ~90\u060c \u0635\u0639\u0628 ~130. "
               "\u0643\u0644 \u0627\u0642\u062a\u0628\u0627\u0633 \u064a\u0641\u0643 "
               "\u0625\u0644\u0649 \u0646\u0635 \u0648\u0627\u062d\u062f \u0628\u0627\u0644\u0636\u0628\u0637."},
    "Easy small grid, Medium standard, Hard larger. Every grid has "
    "exactly one solution.":
        {"ar": "\u0633\u0647\u0644 \u0634\u0628\u0643\u0629 \u0635\u063a\u064a\u0631\u0629\u060c "
               "\u0645\u062a\u0648\u0633\u0637 \u0642\u064a\u0627\u0633\u064a\u0629\u060c "
               "\u0635\u0639\u0628 \u0623\u0643\u0628\u0631. \u0643\u0644 \u0634\u0628\u0643\u0629 "
               "\u0644\u0647\u0627 \u062d\u0644 \u0648\u0627\u062d\u062f \u0628\u0627\u0644\u0636\u0628\u0637."},
    "Easy short words (3-5 letters), Medium (6-8), Hard (9-12).":
        {"ar": "\u0633\u0647\u0644 \u0643\u0644\u0645\u0627\u062a \u0642\u0635\u064a\u0631\u0629 "
               "(3-5 \u062d\u0631\u0648\u0641)\u060c \u0645\u062a\u0648\u0633\u0637 (6-8)\u060c "
               "\u0635\u0639\u0628 (9-12)."},
    "Number of cards":
        {"ar": "\u0639\u062f\u062f \u0627\u0644\u0628\u0637\u0627\u0642\u0627\u062a"},
    "1-30 unique cards. All cards share one call list, printed once "
    "in the answer key.":
        {"ar": "1-30 \u0628\u0637\u0627\u0642\u0629 \u0641\u0631\u064a\u062f\u0629. "
               "\u0643\u0644 \u0627\u0644\u0628\u0637\u0627\u0642\u0627\u062a \u062a\u0634\u062a\u0631\u0643 "
               "\u0641\u064a \u0642\u0627\u0626\u0645\u0629 \u0646\u062f\u0627\u0621 \u0648\u0627\u062d\u062f\u0629\u060c "
               "\u062a\u064f\u0637\u0628\u0639 \u0645\u0631\u0629 \u0648\u0627\u062d\u062f\u0629 "
               "\u0641\u064a \u0645\u0641\u062a\u0627\u062d \u0627\u0644\u0625\u062c\u0627\u0628\u0627\u062a."},
    # ---- build-book fields ----
    "Book title":
        {"ar": "\u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0643\u062a\u0627\u0628"},
    "Author":
        {"ar": "\u0627\u0644\u0645\u0624\u0644\u0641"},
    "KDP paperbacks need at least 24 pages \u2014 the builder "
    "refuses a smaller mix and tells you how many more puzzles to "
    "add.":
        {"ar": "\u0643\u062a\u0628 KDP \u0627\u0644\u0648\u0631\u0642\u064a\u0629 "
               "\u062a\u062d\u062a\u0627\u062c 24 \u0635\u0641\u062d\u0629 \u0639\u0644\u0649 "
               "\u0627\u0644\u0623\u0642\u0644 \u2014 \u0648\u0627\u0644\u0628\u0627\u0646\u064a "
               "\u064a\u0631\u0641\u0636 \u062e\u0644\u0637\u0629 \u0623\u0635\u063a\u0631 "
               "\u0648\u064a\u062e\u0628\u0631\u0643 \u0643\u0645 \u0644\u063a\u0632\u0627\u064b "
               "\u0625\u0636\u0627\u0641\u064a\u0627\u064b \u062a\u062d\u062a\u0627\u062c."},
    "Sudoku puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0633\u0648\u062f\u0648\u0643\u0648 (0-100)"},
    "Sudoku difficulty":
        {"ar": "\u0635\u0639\u0648\u0628\u0629 \u0627\u0644\u0633\u0648\u062f\u0648\u0643\u0648"},
    "Crossword puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0643\u0644\u0645\u0627\u062a "
               "\u0645\u062a\u0642\u0627\u0637\u0639\u0629 (0-100)"},
    "Theme (crosswords + word search)":
        {"ar": "\u0627\u0644\u0645\u0648\u0636\u0648\u0639 (\u0643\u0644\u0645\u0627\u062a "
               "\u0645\u062a\u0642\u0627\u0637\u0639\u0629 + \u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a)"},
    "Cover theme":
        {"ar": "\u0644\u0648\u0646 \u0627\u0644\u063a\u0644\u0627\u0641"},
    "Auto (by book content)":
        {"ar": "\u062a\u0644\u0642\u0627\u0626\u064a (\u062d\u0633\u0628 \u0645\u062d\u062a\u0648\u0649 "
               "\u0627\u0644\u0643\u062a\u0627\u0628)"},
    "Sudoku \u2014 blue":
        {"ar": "\u0633\u0648\u062f\u0648\u0643\u0648 \u2014 \u0623\u0632\u0631\u0642"},
    "Crosswords \u2014 purple":
        {"ar": "\u0643\u0644\u0645\u0627\u062a \u0645\u062a\u0642\u0627\u0637\u0639\u0629 "
               "\u2014 \u0628\u0646\u0641\u0633\u062c\u064a"},
    "Word Search \u2014 green":
        {"ar": "\u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a \u2014 \u0623\u062e\u0636\u0631"},
    "Mazes \u2014 orange":
        {"ar": "\u0645\u062a\u0627\u0647\u0627\u062a \u2014 \u0628\u0631\u062a\u0642\u0627\u0644\u064a"},
    "Mixed \u2014 teal":
        {"ar": "\u0645\u062a\u0646\u0648\u0639 \u2014 \u062a\u0631\u0643\u0648\u0627\u0632\u064a"},
    "The cover color follows your book's main puzzle type.":
        {"ar": "\u0644\u0648\u0646 \u0627\u0644\u063a\u0644\u0627\u0641 \u064a\u062a\u0628\u0639 "
               "\u0627\u0644\u0646\u0648\u0639 \u0627\u0644\u0631\u0626\u064a\u0633\u064a "
               "\u0644\u0623\u0644\u063a\u0627\u0632 \u0643\u062a\u0627\u0628\u0643."},
    "Cover style":
        {"ar": "\u0623\u0633\u0644\u0648\u0628 \u0627\u0644\u063a\u0644\u0627\u0641"},
    "Genre Pop \u2014 theme color + puzzle panel + count badge":
        {"ar": "Genre Pop \u2014 \u0644\u0648\u0646 \u0627\u0644\u0646\u0648\u0639 + "
               "\u0644\u0648\u062d\u0629 \u0644\u063a\u0632 + \u0634\u0627\u0631\u0629 \u0627\u0644\u0639\u062f\u062f"},
    "Big Number \u2014 cream field, the count as the hero number":
        {"ar": "Big Number \u2014 \u062e\u0644\u0641\u064a\u0629 \u0643\u0631\u064a\u0645\u064a\u0629 "
               "\u0648\u0627\u0644\u0639\u062f\u062f \u0647\u0648 \u0627\u0644\u0628\u0637\u0644"},
    "Title-as-Puzzle \u2014 the title words hidden in a word search "
    "grid (best for Word Search books)":
        {"ar": "Title-as-Puzzle \u2014 \u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0639\u0646\u0648\u0627\u0646 "
               "\u0645\u062e\u0641\u064a\u0629 \u0641\u064a \u0634\u0628\u0643\u0629 \u0628\u062d\u062b "
               "\u0639\u0646 \u0643\u0644\u0645\u0627\u062a (\u0627\u0644\u0623\u0646\u0633\u0628 "
               "\u0644\u0643\u062a\u0628 \u0627\u0644\u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a)"},
    "Big Number suits big books (100+ puzzles): the count becomes "
    "the biggest thing on the cover.":
        {"ar": "Big Number \u064a\u0646\u0627\u0633\u0628 \u0627\u0644\u0643\u062a\u0628 "
               "\u0627\u0644\u0643\u0628\u064a\u0631\u0629 (100+ \u0644\u063a\u0632): "
               "\u0641\u0627\u0644\u0639\u062f\u062f \u064a\u0635\u0628\u062d \u0623\u0643\u0628\u0631 "
               "\u0634\u064a\u0621 \u0639\u0644\u0649 \u0627\u0644\u063a\u0644\u0627\u0641."},
    "Word search puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a (0-100)"},
    "Maze puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0645\u062a\u0627\u0647\u0627\u062a (0-100)"},
    "Maze difficulty":
        {"ar": "\u0635\u0639\u0648\u0628\u0629 \u0627\u0644\u0645\u062a\u0627\u0647\u0627\u062a"},
    "Cryptogram puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0643\u0631\u064a\u0628\u062a\u0648\u062c\u0631\u0627\u0645 (0-100)"},
    "Letter-code puzzles hiding a famous quote.":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0634\u0641\u0631\u0629 \u062d\u0631\u0648\u0641 "
               "\u062a\u062e\u0641\u064a \u0627\u0642\u062a\u0628\u0627\u0633\u0627\u064b \u0645\u0634\u0647\u0648\u0631\u0627\u064b."},
    "Cryptogram difficulty":
        {"ar": "\u0635\u0639\u0648\u0628\u0629 \u0627\u0644\u0643\u0631\u064a\u0628\u062a\u0648\u062c\u0631\u0627\u0645"},
    "Kakuro puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u0643\u0627\u0643\u0648\u0631\u0648 (0-100)"},
    "Number crosswords with clue sums \u2014 one solution each.":
        {"ar": "\u0643\u0644\u0645\u0627\u062a \u0645\u062a\u0642\u0627\u0637\u0639\u0629 \u0631\u0642\u0645\u064a\u0629 "
               "\u0628\u0645\u062c\u0627\u0645\u064a\u0639 \u0623\u062f\u0644\u0629 \u2014 "
               "\u062d\u0644 \u0648\u0627\u062d\u062f \u0644\u0643\u0644 \u0634\u0628\u0643\u0629."},
    "Kakuro difficulty":
        {"ar": "\u0635\u0639\u0648\u0628\u0629 \u0627\u0644\u0643\u0627\u0643\u0648\u0631\u0648"},
    "Word scramble puzzles (0-100)":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u062e\u0644\u0637 \u0643\u0644\u0645\u0627\u062a (0-100)"},
    "Anagram puzzles from the theme word bank.":
        {"ar": "\u0623\u0644\u063a\u0627\u0632 \u062c\u0646\u0627\u0633 \u0645\u0646 "
               "\u0628\u0646\u0643 \u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0645\u0648\u0636\u0648\u0639."},
    "Word scramble difficulty":
        {"ar": "\u0635\u0639\u0648\u0628\u0629 \u062e\u0644\u0637 \u0627\u0644\u0643\u0644\u0645\u0627\u062a"},
    "Bingo cards (0-100)":
        {"ar": "\u0628\u0637\u0627\u0642\u0627\u062a \u0628\u0646\u062c\u0648 (0-100)"},
    "5x5 cards with a free centre \u2014 unique cards, one shared "
    "call list.":
        {"ar": "\u0628\u0637\u0627\u0642\u0627\u062a 5\u00d75 \u0628\u0645\u0631\u0643\u0632 "
               "\u0645\u062c\u0627\u0646\u064a \u2014 \u0628\u0637\u0627\u0642\u0627\u062a \u0641\u0631\u064a\u062f\u0629\u060c "
               "\u0648\u0642\u0627\u0626\u0645\u0629 \u0646\u062f\u0627\u0621 \u0648\u0627\u062d\u062f\u0629 \u0645\u0634\u062a\u0631\u0643\u0629."},
    "Large print (bigger grids and letters)":
        {"ar": "\u062e\u0637 \u0643\u0628\u064a\u0631 (\u0634\u0628\u0643\u0627\u062a "
               "\u0648\u062d\u0631\u0648\u0641 \u0623\u0643\u0628\u0631)"},
    "Back-cover text":
        {"ar": "\u0646\u0635 \u0627\u0644\u063a\u0644\u0627\u0641 \u0627\u0644\u062e\u0644\u0641\u064a"},
    # ---- niche-check fields ----
    "Competitor BSRs \u2014 from the author (paste 5-10, comma "
    "separated)":
        {"ar": "BSR \u0627\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646 "
               "\u2014 \u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641 "
               "(\u0627\u0644\u0635\u0642 5-10 \u0623\u0631\u0642\u0627\u0645\u060c "
               "\u0645\u0641\u0635\u0648\u0644\u0629 \u0628\u0641\u0627\u0635\u0644\u0629)"},
    "Copy the Best Sellers Rank numbers from the top books in this "
    "niche on Amazon. The program judges by the AVERAGE BSR and "
    "prices \u2014 never by how many results a search returns.":
        {"ar": "\u0627\u0646\u0633\u062e \u0623\u0631\u0642\u0627\u0645 Best Sellers Rank "
               "\u0645\u0646 \u0623\u0641\u0636\u0644 \u0627\u0644\u0643\u062a\u0628 "
               "\u0641\u064a \u0647\u0630\u0627 \u0627\u0644\u0646\u064a\u062a\u0634 "
               "\u0639\u0644\u0649 \u0623\u0645\u0627\u0632\u0648\u0646. \u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c "
               "\u064a\u062d\u0643\u0645 \u0628\u0645\u062a\u0648\u0633\u0637 BSR "
               "\u0648\u0627\u0644\u0623\u0633\u0639\u0627\u0631 \u2014 \u0648\u0644\u0627 "
               "\u064a\u062d\u0643\u0645 \u0623\u0628\u062f\u0627\u064b \u0628\u0639\u062f\u062f "
               "\u0646\u062a\u0627\u0626\u062c \u0627\u0644\u0628\u062d\u062b."},
    "Competitor prices in USD \u2014 from the author (comma separated)":
        {"ar": "\u0623\u0633\u0639\u0627\u0631 \u0627\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646 "
               "\u0628\u0627\u0644\u062f\u0648\u0644\u0627\u0631 \u2014 \u0645\u0646 "
               "\u0627\u0644\u0645\u0624\u0644\u0641 (\u0645\u0641\u0635\u0648\u0644\u0629 \u0628\u0641\u0627\u0635\u0644\u0629)"},
    "1-3 star complaints \u2014 from the author (one per line)":
        {"ar": "\u0634\u0643\u0627\u0648\u0649 1\u20133 \u0646\u062c\u0648\u0645 "
               "\u2014 \u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641 "
               "(\u0643\u0644 \u0634\u0643\u0648\u0649 \u0641\u064a \u0633\u0637\u0631)"},
    "Paste the complaints from competitors' 1-3 star reviews. The "
    "program groups them into gaps to build into your book.":
        {"ar": "\u0627\u0644\u0635\u0642 \u0627\u0644\u0634\u0643\u0627\u0648\u0649 "
               "\u0645\u0646 \u0645\u0631\u0627\u062c\u0639\u0627\u062a 1\u20133 \u0646\u062c\u0648\u0645 "
               "\u0644\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646. \u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c "
               "\u064a\u062c\u0645\u0639\u0647\u0627 \u0641\u064a \u0641\u062c\u0648\u0627\u062a "
               "\u062a\u0628\u0646\u064a\u0647\u0627 \u0641\u064a \u0643\u062a\u0627\u0628\u0643."},
    "Your cover (image or PDF) \u2014 optional":
        {"ar": "\u063a\u0644\u0627\u0641\u0643 (\u0635\u0648\u0631\u0629 \u0623\u0648 PDF) "
               "\u2014 \u0627\u062e\u062a\u064a\u0627\u0631\u064a"},
    "The program renders it at 120 px wide so you can judge it like "
    "a shopper. Run once to see the thumbnail, tick what you see "
    "below, run again. Or pick a generated cover instead.":
        {"ar": "\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c \u064a\u0639\u0631\u0636\u0647 "
               "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644 \u062d\u062a\u0649 "
               "\u062a\u062d\u0643\u0645 \u0639\u0644\u064a\u0647 \u0643\u0645\u062a\u0633\u0648\u0642. "
               "\u0634\u063a\u0651\u0644 \u0645\u0631\u0629 \u0644\u062a\u0631\u0649 "
               "\u0627\u0644\u0645\u0635\u063a\u0651\u0631\u0629\u060c \u0648\u0636\u0639 \u0639\u0644\u0627\u0645\u0629 "
               "\u0639\u0644\u0649 \u0645\u0627 \u062a\u0631\u0627\u0647 \u0623\u062f\u0646\u0627\u0647\u060c "
               "\u0648\u0634\u063a\u0651\u0644 \u0645\u0631\u0629 \u0623\u062e\u0631\u0649. "
               "\u0623\u0648 \u0627\u062e\u062a\u0631 \u063a\u0644\u0627\u0641\u0627\u064b \u0645\u0648\u0644\u0651\u062f\u0627\u064b "
               "\u0628\u062f\u0644\u0627\u064b \u0645\u0646 \u0630\u0644\u0643."},
    "Or test a generated cover":
        {"ar": "\u0623\u0648 \u0627\u062e\u062a\u0628\u0631 \u063a\u0644\u0627\u0641\u0627\u064b \u0645\u0648\u0644\u0651\u062f\u0627\u064b"},
    "\u2014 none \u2014":
        {"ar": "\u2014 \u0644\u0627 \u0634\u064a\u0621 \u2014"},
    "At 120 px wide, the title is readable":
        {"ar": "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644\u060c "
               "\u0627\u0644\u0639\u0646\u0648\u0627\u0646 \u0645\u0642\u0631\u0648\u0621"},
    "At 120 px wide, the colours stand out from competitors":
        {"ar": "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644\u060c "
               "\u0627\u0644\u0623\u0644\u0648\u0627\u0646 \u062a\u0628\u0631\u0632 "
               "\u0639\u0646 \u0627\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646"},
    "At 120 px wide, the puzzle is visible":
        {"ar": "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644\u060c "
               "\u0627\u0644\u0644\u063a\u0632 \u0638\u0627\u0647\u0631"},
    "Royalty per copy in USD \u2014 from the author":
        {"ar": "\u0627\u0644\u0631\u0628\u062d \u0644\u0643\u0644 \u0646\u0633\u062e\u0629 "
               "\u0628\u0627\u0644\u062f\u0648\u0644\u0627\u0631 \u2014 \u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641"},
    "From the KDP royalty calculator. Break-even ACOS = (royalty / "
    "price) x 100.":
        {"ar": "\u0645\u0646 \u062d\u0627\u0633\u0628\u0629 \u0631\u0628\u062d KDP. "
               "Break-even ACOS = (\u0627\u0644\u0631\u0628\u062d / \u0627\u0644\u0633\u0639\u0631) "
               "\u00d7 100."},
    "Your list price in USD":
        {"ar": "\u0633\u0639\u0631 \u0642\u0627\u0626\u0645\u062a\u0643 "
               "\u0628\u0627\u0644\u062f\u0648\u0644\u0627\u0631"},
    "EPUB file":
        {"ar": "\u0645\u0644\u0641 EPUB"},
    "Upload the .epub eBook file. The program checks its structure, "
    "metadata, spine, images and table of contents \u2014 PASS/FAIL "
    "per check.":
        {"ar": "\u0627\u0631\u0641\u0639 \u0645\u0644\u0641 \u0627\u0644\u0643\u062a\u0627\u0628 "
               "\u0627\u0644\u0625\u0644\u0643\u062a\u0631\u0648\u0646\u064a .epub. "
               "\u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c \u064a\u0641\u062d\u0635 "
               "\u0628\u0646\u064a\u062a\u0647 \u0648\u0628\u064a\u0627\u0646\u0627\u062a\u0647 "
               "\u0627\u0644\u0648\u0635\u0641\u064a\u0629 \u0648\u0639\u0645\u0648\u062f\u0647 "
               "\u0627\u0644\u0641\u0642\u0631\u064a \u0648\u0635\u0648\u0631\u0647 "
               "\u0648\u062c\u062f\u0648\u0644 \u0645\u062d\u062a\u0648\u064a\u0627\u062a\u0647 "
               "\u2014 PASS/FAIL \u0644\u0643\u0644 \u0641\u062d\u0635."},

    # ---- dynamic labels (built with f-strings in app.py) ----
    **{f"Keyword {i}": {"ar": f"\u0627\u0644\u0643\u0644\u0645\u0629 "
                               f"\u0627\u0644\u0645\u0641\u062a\u0627\u062d\u064a\u0629 {i}"}
       for i in range(1, 8)},
    **{f"Category {i}": {"ar": f"\u0627\u0644\u0641\u0626\u0629 {i}"}
       for i in range(1, 4)},
    **{f"Backend keyword {i}": {"ar": f"\u0627\u0644\u0643\u0644\u0645\u0629 "
                                       f"\u0627\u0644\u0645\u0641\u062a\u0627\u062d\u064a\u0629 "
                                       f"\u0627\u0644\u062e\u0644\u0641\u064a\u0629 {i}"}
       for i in range(1, 8)},
    # ---- trust.html ----
    "Our promise to you.":
        {"ar": "\u0648\u0639\u062f\u0646\u0627 \u0644\u0643."},
    "KDP Studio is built for authors who have been burned by tools "
    "that charge first and explain later. Here is exactly how we "
    "treat you \u2014 in plain words, no fine print.":
        {"ar": "\u0628\u064f\u0646\u064a KDP Studio \u0644\u0645\u0624\u0644\u0641\u064a\u0646 "
               "\u0627\u062d\u062a\u0631\u0642\u0648\u0627 \u0645\u0646 \u0623\u062f\u0648\u0627\u062a "
               "\u062a\u064f\u062d\u0635\u0651\u0644 \u0627\u0644\u0645\u0627\u0644 \u0623\u0648\u0644\u0627\u064b "
               "\u0648\u062a\u0634\u0631\u062d \u0644\u0627\u062d\u0642\u0627\u064b. "
               "\u0648\u0625\u0644\u064a\u0643 \u0628\u0627\u0644\u0636\u0628\u0637 \u0643\u064a\u0641 "
               "\u0646\u0639\u0627\u0645\u0644\u0643 \u2014 \u0628\u0643\u0644\u0645\u0627\u062a "
               "\u0648\u0627\u0636\u062d\u0629\u060c \u0628\u0644\u0627 \u062d\u0631\u0648\u0641 "
               "\u0635\u063a\u064a\u0631\u0629."},
    "Free tier \u2014 no card, no traps":
        {"ar": "\u0627\u0644\u0628\u0627\u0642\u0629 \u0627\u0644\u0645\u062c\u0627\u0646\u064a\u0629 "
               "\u2014 \u0628\u0644\u0627 \u0628\u0637\u0627\u0642\u0629 \u0648\u0628\u0644\u0627 \u0641\u062e\u0627\u062e"},
    "No card required.":
        {"ar": "\u0644\u0627 \u062d\u0627\u062c\u0629 \u0644\u0628\u0637\u0627\u0642\u0629."},
    "The free tools never ask for a card number. There is nothing "
    "to be charged for.":
        {"ar": "\u0627\u0644\u0623\u062f\u0648\u0627\u062a \u0627\u0644\u0645\u062c\u0627\u0646\u064a\u0629 "
               "\u0644\u0627 \u062a\u0637\u0644\u0628 \u0631\u0642\u0645 \u0628\u0637\u0627\u0642\u0629 "
               "\u0623\u0628\u062f\u0627\u064b. \u0648\u0644\u0627 \u064a\u0648\u062c\u062f "
               "\u0645\u0627 \u064a\u064f\u062d\u0635\u0651\u0644 \u0645\u0642\u0627\u0628\u0644\u0647."},
    "No trial that turns into a subscription.":
        {"ar": "\u0644\u0627 \u062a\u062c\u0631\u0628\u0629 \u062a\u062a\u062d\u0648\u0644 "
               "\u0625\u0644\u0649 \u0627\u0634\u062a\u0631\u0627\u0643."},
    "There is no free trial that silently converts into a paid plan. "
    "If a paid plan ever exists, you will choose it \u2014 it will "
    "never start by itself.":
        {"ar": "\u0644\u0627 \u062a\u0648\u062c\u062f \u062a\u062c\u0631\u0628\u0629 "
               "\u0645\u062c\u0627\u0646\u064a\u0629 \u062a\u062a\u062d\u0648\u0644 \u0628\u0635\u0645\u062a "
               "\u0625\u0644\u0649 \u062e\u0637\u0629 \u0645\u062f\u0641\u0648\u0639\u0629. "
               "\u0648\u0625\u0646 \u0648\u064f\u062c\u062f\u062a \u062e\u0637\u0629 \u0645\u062f\u0641\u0648\u0639\u0629 "
               "\u064a\u0648\u0645\u0627\u064b\u060c \u0641\u0623\u0646\u062a \u0645\u0646 "
               "\u0633\u064a\u062e\u062a\u0627\u0631\u0647\u0627 \u2014 \u0648\u0644\u0646 "
               "\u062a\u0628\u062f\u0623 \u0645\u0646 \u062a\u0644\u0642\u0627\u0621 \u0646\u0641\u0633\u0647\u0627 "
               "\u0623\u0628\u062f\u0627\u064b."},
    "Every puzzle is solver-verified.":
        {"ar": "\u0643\u0644 \u0644\u063a\u0632 \u0645\u064f\u062a\u062d\u0642\u0642 "
               "\u0645\u0646 \u062d\u0644\u0647."},
    "Every Sudoku we generate has exactly one solution, checked by "
    "counting solutions. Every maze has exactly one path from START "
    "to FINISH. Every word search word is verified placed. If a "
    "puzzle cannot be verified, it is not delivered.":
        {"ar": "\u0643\u0644 \u0633\u0648\u062f\u0648\u0643\u0648 \u0646\u0648\u0644\u0651\u062f\u0647 "
               "\u0644\u0647 \u062d\u0644 \u0648\u0627\u062d\u062f \u0628\u0627\u0644\u0636\u0628\u0637\u060c "
               "\u0646\u062a\u062d\u0642\u0642 \u0645\u0646\u0647 \u0628\u0639\u062f\u0651 "
               "\u0627\u0644\u062d\u0644\u0648\u0644. \u0648\u0643\u0644 \u0645\u062a\u0627\u0647\u0629 "
               "\u0644\u0647\u0627 \u0645\u0633\u0627\u0631 \u0648\u0627\u062d\u062f \u0641\u0642\u0637 "
               "\u0645\u0646 \u0627\u0644\u0628\u062f\u0627\u064a\u0629 \u0625\u0644\u0649 "
               "\u0627\u0644\u0646\u0647\u0627\u064a\u0629. \u0648\u0643\u0644 \u0643\u0644\u0645\u0629 "
               "\u0641\u064a \u0627\u0644\u0628\u062d\u062b \u0639\u0646 \u0643\u0644\u0645\u0627\u062a "
               "\u0645\u064f\u062a\u062d\u0642\u0642 \u0645\u0646 \u0648\u0636\u0639\u0647\u0627. "
               "\u0648\u0625\u0646 \u062a\u0639\u0630\u0651\u0631 \u0627\u0644\u062a\u062d\u0642\u0642 "
               "\u0645\u0646 \u0644\u063a\u0632\u060c \u0641\u0644\u0627 \u0646\u0633\u0644\u0651\u0645\u0647."},
    "No branding on your books.":
        {"ar": "\u0644\u0627 \u0639\u0644\u0627\u0645\u0629 \u0639\u0644\u0649 \u0643\u062a\u0628\u0643."},
    "Books you build with the free tier carry no KDP Studio footer, "
    "watermark or credit line. Your book is yours.":
        {"ar": "\u0627\u0644\u0643\u062a\u0628 \u0627\u0644\u062a\u064a \u062a\u0628\u0646\u064a\u0647\u0627 "
               "\u0628\u0627\u0644\u0628\u0627\u0642\u0629 \u0627\u0644\u0645\u062c\u0627\u0646\u064a\u0629 "
               "\u0644\u0627 \u062a\u062d\u0645\u0644 \u062a\u0630\u064a\u064a\u0644 KDP Studio "
               "\u0648\u0644\u0627 \u0639\u0644\u0627\u0645\u0629 \u0645\u0627\u0626\u064a\u0629 "
               "\u0648\u0644\u0627 \u0633\u0637\u0631 \u0625\u0633\u0646\u0627\u062f. "
               "\u0643\u062a\u0627\u0628\u0643 \u0644\u0643."},
    "Your files are deleted after one hour.":
        {"ar": "\u0645\u0644\u0641\u0627\u062a\u0643 \u062a\u064f\u062d\u0630\u0641 "
               "\u0628\u0639\u062f \u0633\u0627\u0639\u0629."},
    "Uploads are removed automatically; we do not keep your books.":
        {"ar": "\u062a\u064f\u062d\u0630\u0641 \u0627\u0644\u0645\u0644\u0641\u0627\u062a "
               "\u0627\u0644\u0645\u0631\u0641\u0648\u0639\u0629 \u062a\u0644\u0642\u0627\u0626\u064a\u0627\u064b\u061b "
               "\u0648\u0644\u0627 \u0646\u062d\u062a\u0641\u0638 \u0628\u0643\u062a\u0628\u0643."},
    "Pro \u2014 our launch commitment (not live yet)":
        {"ar": "\u0627\u0644\u0646\u0633\u062e\u0629 \u0627\u0644\u0627\u062d\u062a\u0631\u0627\u0641\u064a\u0629 "
               "\u2014 \u0627\u0644\u062a\u0632\u0627\u0645\u0646\u0627 \u0639\u0646\u062f "
               "\u0627\u0644\u0625\u0637\u0644\u0627\u0642 (\u0644\u064a\u0633\u062a \u0645\u062a\u0627\u062d\u0629 \u0628\u0639\u062f)"},
    "Paid plans do not exist yet. When they open, this is our "
    "commitment, stated now so it cannot change quietly later:":
        {"ar": "\u0627\u0644\u062e\u0637\u0637 \u0627\u0644\u0645\u062f\u0641\u0648\u0639\u0629 "
               "\u063a\u064a\u0631 \u0645\u0648\u062c\u0648\u062f\u0629 \u0628\u0639\u062f. "
               "\u0648\u0639\u0646\u062f\u0645\u0627 \u062a\u0641\u062a\u062d\u060c \u0647\u0630\u0627 "
               "\u0647\u0648 \u0627\u0644\u062a\u0632\u0627\u0645\u0646\u0627\u060c \u0645\u0643\u062a\u0648\u0628 "
               "\u0627\u0644\u0622\u0646 \u062d\u062a\u0649 \u0644\u0627 \u064a\u062a\u063a\u064a\u0631 "
               "\u0628\u0635\u0645\u062a \u0644\u0627\u062d\u0642\u0627\u064b:"},
    "30-day money-back.":
        {"ar": "\u0627\u0633\u062a\u0631\u062f\u0627\u062f \u062e\u0644\u0627\u0644 30 \u064a\u0648\u0645\u0627\u064b."},
    "If Pro does not do what it promises in its first 30 days, you "
    "get your money back. No questions designed to wear you down, "
    "no \"account credit instead\".":
        {"ar": "\u0625\u0646 \u0644\u0645 \u062a\u0641\u0639\u0644 "
               "\u0627\u0644\u0646\u0633\u062e\u0629 \u0627\u0644\u0627\u062d\u062a\u0631\u0627\u0641\u064a\u0629 "
               "\u0645\u0627 \u0648\u0639\u062f\u062a \u0628\u0647 \u0641\u064a \u0623\u0648\u0644 "
               "30 \u064a\u0648\u0645\u0627\u064b\u060c \u062a\u0633\u062a\u0631\u062f "
               "\u0645\u0627\u0644\u0643. \u0628\u0644\u0627 \u0623\u0633\u0626\u0644\u0629 "
               "\u0645\u0635\u0645\u0645\u0629 \u0644\u0625\u0631\u0647\u0627\u0642\u0643\u060c "
               "\u0648\u0628\u0644\u0627 \u0631\u0635\u064a\u062f \u062d\u0633\u0627\u0628 \u0628\u062f\u0644\u0627\u064b "
               "\u0645\u0646 \u0630\u0644\u0643."},
    "Cancel in two clicks.":
        {"ar": "\u0625\u0644\u063a\u0627\u0621 \u0628\u0646\u0642\u0631\u062a\u064a\u0646."},
    "No emails to support, no chat with a retention agent. You stop "
    "paying the moment you cancel.":
        {"ar": "\u0628\u0644\u0627 \u0631\u0633\u0627\u0626\u0644 \u0625\u0644\u0649 "
               "\u0627\u0644\u062f\u0639\u0645\u060c \u0648\u0628\u0644\u0627 \u0645\u062d\u0627\u062f\u062b\u0629 "
               "\u0645\u0639 \u0645\u0648\u0638\u0641 \u0625\u0642\u0646\u0627\u0639. "
               "\u062a\u062a\u0648\u0642\u0641 \u0639\u0646 \u0627\u0644\u062f\u0641\u0639 "
               "\u0644\u062d\u0638\u0629 \u0625\u0644\u063a\u0627\u0626\u0643."},
    "The price you sign up at is the price you keep.":
        {"ar": "\u0627\u0644\u0633\u0639\u0631 \u0627\u0644\u0630\u064a "
               "\u062a\u0633\u062c\u0644 \u0628\u0647 \u0647\u0648 \u0627\u0644\u0633\u0639\u0631 "
               "\u0627\u0644\u0630\u064a \u062a\u062d\u062a\u0641\u0638 \u0628\u0647."},
    "No silent price rises on renewals.":
        {"ar": "\u0628\u0644\u0627 \u0632\u064a\u0627\u062f\u0627\u062a \u0633\u0639\u0631\u064a\u0629 "
               "\u0635\u0627\u0645\u062a\u0629 \u0639\u0646\u062f \u0627\u0644\u062a\u062c\u062f\u064a\u062f."},
    "Until payments open, everything above about Pro is a promise "
    "for the future \u2014 not a mechanism that exists today. The "
    "free tier promises above are live now.":
        {"ar": "\u062d\u062a\u0649 \u062a\u0641\u062a\u062d \u0627\u0644\u0645\u062f\u0641\u0648\u0639\u0627\u062a\u060c "
               "\u0643\u0644 \u0645\u0627 \u0633\u0628\u0642 \u0639\u0646 \u0627\u0644\u0646\u0633\u062e\u0629 "
               "\u0627\u0644\u0627\u062d\u062a\u0631\u0627\u0641\u064a\u0629 \u0648\u0639\u062f "
               "\u0644\u0644\u0645\u0633\u062a\u0642\u0628\u0644 \u2014 \u0648\u0644\u064a\u0633 "
               "\u0622\u0644\u064a\u0629 \u0645\u0648\u062c\u0648\u062f\u0629 \u0627\u0644\u064a\u0648\u0645. "
               "\u0623\u0645\u0627 \u0648\u0639\u0648\u062f \u0627\u0644\u0628\u0627\u0642\u0629 "
               "\u0627\u0644\u0645\u062c\u0627\u0646\u064a\u0629 \u0623\u0639\u0644\u0627\u0647 "
               "\u0641\u0647\u064a \u0633\u0627\u0631\u064a\u0629 \u0627\u0644\u0622\u0646."},
    "What a PASS means \u2014 and what it does not":
        {"ar": "\u0645\u0627 \u0627\u0644\u0630\u064a \u062a\u0639\u0646\u064a\u0647 "
               "\u0646\u062a\u064a\u062c\u0629 PASS \u2014 \u0648\u0645\u0627 "
               "\u0627\u0644\u0630\u064a \u0644\u0627 \u062a\u0639\u0646\u064a\u0647"},
    "A PASS here means your file matches Amazon KDP's written rules "
    "as we understand them. Amazon's own review is always the final "
    "word: they can still ask for changes, and no tool can promise "
    "otherwise. We will never tell you a book is \"guaranteed to "
    "publish\".":
        {"ar": "\u0646\u062a\u064a\u062c\u0629 PASS \u0647\u0646\u0627 \u062a\u0639\u0646\u064a "
               "\u0623\u0646 \u0645\u0644\u0641\u0643 \u064a\u0637\u0627\u0628\u0642 "
               "\u0642\u0648\u0627\u0639\u062f \u0623\u0645\u0627\u0632\u0648\u0646 KDP "
               "\u0627\u0644\u0645\u0643\u062a\u0648\u0628\u0629 \u0643\u0645\u0627 \u0646\u0641\u0647\u0645\u0647\u0627. "
               "\u0648\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646 "
               "\u0646\u0641\u0633\u0647\u0627 \u0647\u064a \u0627\u0644\u0643\u0644\u0645\u0629 "
               "\u0627\u0644\u0623\u062e\u064a\u0631\u0629: \u0641\u0642\u062f \u062a\u0637\u0644\u0628 "
               "\u062a\u0639\u062f\u064a\u0644\u0627\u062a\u060c \u0648\u0644\u0627 \u0623\u062f\u0627\u0629 "
               "\u062a\u0633\u062a\u0637\u064a\u0639 \u0623\u0646 \u062a\u0639\u062f "
               "\u0628\u063a\u064a\u0631 \u0630\u0644\u0643. \u0648\u0644\u0646 \u0646\u0642\u0648\u0644 "
               "\u0644\u0643 \u0623\u0628\u062f\u0627\u064b \u0625\u0646 \u0643\u062a\u0627\u0628\u0627\u064b "
               "\u0645\u0636\u0645\u0648\u0646 \u0627\u0644\u0646\u0634\u0631."},
    # ---- niche_report.html chrome ----
    "Honest labels:":
        {"ar": "\u062a\u0633\u0645\u064a\u0627\u062a \u0635\u0627\u062f\u0642\u0629:"},
    "every number below marked \"from the author\" is something "
    "<i>you</i> pasted from Amazon \u2014 the program cannot fetch "
    "live Amazon data. Every value marked \"computed\" is calculated "
    "from your inputs. Nothing here is live Amazon data.":
        {"ar": "\u0643\u0644 \u0631\u0642\u0645 \u0623\u062f\u0646\u0627\u0647 "
               "\u0645\u0648\u0633\u0648\u0645 \u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641 "
               "\u0647\u0648 \u0634\u064a\u0621 <i>\u0644\u0635\u0642\u062a\u0647 \u0623\u0646\u062a</i> "
               "\u0645\u0646 \u0623\u0645\u0627\u0632\u0648\u0646 \u2014 \u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c "
               "\u0644\u0627 \u064a\u0633\u062a\u0637\u064a\u0639 \u062c\u0644\u0628 "
               "\u0628\u064a\u0627\u0646\u0627\u062a \u0623\u0645\u0627\u0632\u0648\u0646 \u0627\u0644\u062d\u064a\u0629. "
               "\u0648\u0643\u0644 \u0642\u064a\u0645\u0629 \u0645\u0648\u0633\u0648\u0645\u0629 "
               "\u0645\u062d\u0633\u0648\u0628\u0629 \u0645\u062d\u0633\u0648\u0628\u0629 \u0645\u0646 "
               "\u0645\u062f\u062e\u0644\u0627\u062a\u0643. \u0648\u0644\u0627 \u0634\u064a\u0621 "
               "\u0647\u0646\u0627 \u0628\u064a\u0627\u0646\u0627\u062a \u0623\u0645\u0627\u0632\u0648\u0646 \u062d\u064a\u0629."},
    "Fix this before you build":
        {"ar": "\u0623\u0635\u0644\u062d \u0647\u0630\u0627 \u0642\u0628\u0644 \u0623\u0646 \u062a\u0628\u0646\u064a"},
    "1. Niche + trademark (from the author)":
        {"ar": "1. \u0627\u0644\u0646\u064a\u062a\u0634 + \u0627\u0644\u0639\u0644\u0627\u0645\u0629 "
               "\u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629 (\u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641)"},
    "competitor BSR(s) pasted":
        {"ar": "BSR \u0644\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646 \u062a\u0645 \u0644\u0635\u0642\u0647\u0627"},
    "price(s) pasted":
        {"ar": "\u0633\u0639\u0631\u0627\u064b \u062a\u0645 \u0644\u0635\u0642\u0647"},
    "from the author":
        {"ar": "\u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641"},
    "Average BSR":
        {"ar": "\u0645\u062a\u0648\u0633\u0637 BSR"},
    "Average price":
        {"ar": "\u0645\u062a\u0648\u0633\u0637 \u0627\u0644\u0633\u0639\u0631"},
    "Trademark \u2014 check it yourself (the program cannot query "
    "USPTO)":
        {"ar": "\u0627\u0644\u0639\u0644\u0627\u0645\u0629 \u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629 "
               "\u2014 \u062a\u062d\u0642\u0642 \u0628\u0646\u0641\u0633\u0643 "
               "(\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c \u0644\u0627 \u064a\u0633\u062a\u0637\u064a\u0639 "
               "\u0627\u0644\u0627\u0633\u062a\u0639\u0644\u0627\u0645 \u0645\u0646 USPTO)"},
    "Search the exact title phrase on the USPTO trademark database "
    "(TESS) \u2014 the program cannot run this search itself.":
        {"ar": "\u0627\u0628\u062d\u062b \u0639\u0646 \u0639\u0628\u0627\u0631\u0629 "
               "\u0627\u0644\u0639\u0646\u0648\u0627\u0646 \u0628\u0627\u0644\u0636\u0628\u0637 \u0641\u064a "
               "\u0642\u0627\u0639\u062f\u0629 \u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0639\u0644\u0627\u0645\u0627\u062a "
               "\u0627\u0644\u062a\u062c\u0627\u0631\u064a\u0629 \u0644\u0640 USPTO (TESS) "
               "\u2014 \u0648\u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c \u0644\u0627 \u064a\u0633\u062a\u0637\u064a\u0639 "
               "\u062a\u0646\u0641\u064a\u0630 \u0647\u0630\u0627 \u0627\u0644\u0628\u062d\u062b \u0628\u0646\u0641\u0633\u0647."},
    "Search close variants too (singular/plural, word order, synonyms).":
        {"ar": "\u0627\u0628\u062d\u062b \u0639\u0646 \u0627\u0644\u0645\u062a\u063a\u064a\u0631\u0627\u062a "
               "\u0627\u0644\u0642\u0631\u064a\u0628\u0629 \u0623\u064a\u0636\u0627\u064b "
               "(\u0645\u0641\u0631\u062f/\u062c\u0645\u0639\u060c \u062a\u0631\u062a\u064a\u0628 "
               "\u0627\u0644\u0643\u0644\u0645\u0627\u062a\u060c \u0645\u0631\u0627\u062f\u0641\u0627\u062a)."},
    "Check Class 16 (printed books) and Class 9 (downloadable books).":
        {"ar": "\u062a\u062d\u0642\u0642 \u0645\u0646 \u0627\u0644\u0641\u0626\u0629 16 "
               "(\u0643\u062a\u0628 \u0645\u0637\u0628\u0648\u0639\u0629) \u0648\u0627\u0644\u0641\u0626\u0629 9 "
               "(\u0643\u062a\u0628 \u0642\u0627\u0628\u0644\u0629 \u0644\u0644\u062a\u0646\u0632\u064a\u0644)."},
    "A live mark in the same class for the same kind of book means "
    "pick another title \u2014 do not upload and hope.":
        {"ar": "\u0648\u062c\u0648\u062f \u0639\u0644\u0627\u0645\u0629 \u062d\u064a\u0629 "
               "\u0641\u064a \u0646\u0641\u0633 \u0627\u0644\u0641\u0626\u0629 \u0644\u0646\u0641\u0633 "
               "\u0646\u0648\u0639 \u0627\u0644\u0643\u062a\u0627\u0628 \u064a\u0639\u0646\u064a "
               "\u0627\u062e\u062a\u0631 \u0639\u0646\u0648\u0627\u0646\u0627\u064b \u0622\u062e\u0631 "
               "\u2014 \u0648\u0644\u0627 \u062a\u0631\u0641\u0639 \u0648\u062a\u062a\u0645\u0646\u0649."},
    "Record the search date: a clear result today is not a promise "
    "for tomorrow.":
        {"ar": "\u0633\u062c\u0651\u0644 \u062a\u0627\u0631\u064a\u062e \u0627\u0644\u0628\u062d\u062b: "
               "\u0641\u0646\u062a\u064a\u062c\u0629 \u0646\u0638\u064a\u0641\u0629 \u0627\u0644\u064a\u0648\u0645 "
               "\u0644\u064a\u0633\u062a \u0648\u0639\u062f\u0627\u064b \u0644\u0644\u063a\u062f."},
    "2. Gaps from 1\u20133 star reviews (from the author)":
        {"ar": "2. \u0627\u0644\u0641\u062c\u0648\u0627\u062a \u0645\u0646 "
               "\u0645\u0631\u0627\u062c\u0639\u0627\u062a 1\u20133 \u0646\u062c\u0648\u0645 "
               "(\u0645\u0646 \u0627\u0644\u0645\u0624\u0644\u0641)"},
    "No complaints pasted \u2014 paste competitors' 1-3 star "
    "complaints to find what your book must do better.":
        {"ar": "\u0644\u0645 \u062a\u064f\u0644\u0635\u0642 \u0634\u0643\u0627\u0648\u0649 "
               "\u2014 \u0627\u0644\u0635\u0642 \u0634\u0643\u0627\u0648\u0649 1\u20133 "
               "\u0646\u062c\u0648\u0645 \u0644\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646 "
               "\u0644\u062a\u0639\u0631\u0641 \u0645\u0627 \u0627\u0644\u0630\u064a \u064a\u062c\u0628 "
               "\u0623\u0646 \u064a\u0641\u0639\u0644\u0647 \u0643\u062a\u0627\u0628\u0643 \u0623\u0641\u0636\u0644."},
    "3. Cover thumbnail test (120 px wide)":
        {"ar": "3. \u0627\u062e\u062a\u0628\u0627\u0631 \u0645\u0635\u063a\u0651\u0631\u0629 "
               "\u0627\u0644\u063a\u0644\u0627\u0641 (\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644)"},
    "Cover tested:":
        {"ar": "\u0627\u0644\u063a\u0644\u0627\u0641 \u0627\u0644\u0645\u064f\u062e\u062a\u0628\u064e\u0631:"},
    "Left: full size. Right: 120 px wide \u2014 how shoppers first "
    "see it.":
        {"ar": "\u064a\u0633\u0627\u0631\u0627\u064b: \u0627\u0644\u062d\u062c\u0645 "
               "\u0627\u0644\u0643\u0627\u0645\u0644. \u064a\u0645\u064a\u0646\u0627\u064b: "
               "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644 \u2014 \u0643\u0645\u0627 "
               "\u064a\u0631\u0627\u0647 \u0627\u0644\u0645\u062a\u0633\u0648\u0642\u0648\u0646 \u0623\u0648\u0644\u0627\u064b."},
    "Full size":
        {"ar": "\u0627\u0644\u062d\u062c\u0645 \u0627\u0644\u0643\u0627\u0645\u0644"},
    "120 px wide":
        {"ar": "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644"},
    "Title readable at 120 px":
        {"ar": "\u0627\u0644\u0639\u0646\u0648\u0627\u0646 \u0645\u0642\u0631\u0648\u0621 "
               "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644"},
    "Colours stand out from competitors":
        {"ar": "\u0627\u0644\u0623\u0644\u0648\u0627\u0646 \u062a\u0628\u0631\u0632 "
               "\u0639\u0646 \u0627\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646"},
    "Puzzle visible at 120 px":
        {"ar": "\u0627\u0644\u0644\u063a\u0632 \u0638\u0627\u0647\u0631 \u0628\u0639\u0631\u0636 "
               "120 \u0628\u0643\u0633\u0644"},
    "Tick what you see on the form, then run again \u2014 the verdict "
    "only counts a check you ticked yourself.":
        {"ar": "\u0636\u0639 \u0639\u0644\u0627\u0645\u0629 \u0639\u0644\u0649 \u0645\u0627 "
               "\u062a\u0631\u0627\u0647 \u0641\u064a \u0627\u0644\u0646\u0645\u0648\u0630\u062c\u060c "
               "\u062b\u0645 \u0634\u063a\u0651\u0644 \u0645\u0631\u0629 \u0623\u062e\u0631\u0649 "
               "\u2014 \u0641\u0627\u0644\u062d\u0643\u0645 \u0644\u0627 \u064a\u062d\u062a\u0633\u0628 "
               "\u0625\u0644\u0627 \u0641\u062d\u0635\u0627\u064b \u0648\u0636\u0639\u062a "
               "\u0639\u0644\u0627\u0645\u062a\u0647 \u0628\u0646\u0641\u0633\u0643."},
    "No cover uploaded \u2014 upload your cover (or pick a generated "
    "one) to test it at 120 px wide.":
        {"ar": "\u0644\u0645 \u064a\u064f\u0631\u0641\u0639 \u063a\u0644\u0627\u0641 "
               "\u2014 \u0627\u0631\u0641\u0639 \u063a\u0644\u0627\u0641\u0643 "
               "(\u0623\u0648 \u0627\u062e\u062a\u0631 \u063a\u0644\u0627\u0641\u0627\u064b "
               "\u0645\u0648\u0644\u0651\u062f\u0627\u064b) \u0644\u0627\u062e\u062a\u0628\u0627\u0631\u0647 "
               "\u0628\u0639\u0631\u0636 120 \u0628\u0643\u0633\u0644."},
    "4. Backend keywords + break-even ACOS":
        {"ar": "4. \u0627\u0644\u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0645\u0641\u062a\u0627\u062d\u064a\u0629 "
               "\u0627\u0644\u062e\u0644\u0641\u064a\u0629 + break-even ACOS"},
    "Keywords pass: 7 filled, none over 50 characters, no word "
    "repeats another keyword, no word repeats the title.":
        {"ar": "\u0627\u0644\u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0645\u0641\u062a\u0627\u062d\u064a\u0629 "
               "\u0633\u0644\u064a\u0645\u0629: 7 \u0645\u0645\u0644\u0648\u0621\u0629\u060c "
               "\u0648\u0644\u0627 \u0648\u0627\u062d\u062f\u0629 \u0623\u0643\u062b\u0631 \u0645\u0646 "
               "50 \u062d\u0631\u0641\u0627\u064b\u060c \u0648\u0644\u0627 \u0643\u0644\u0645\u0629 "
               "\u062a\u062a\u0643\u0631\u0631 \u0641\u064a \u0643\u0644\u0645\u0629 \u0623\u062e\u0631\u0649\u060c "
               "\u0648\u0644\u0627 \u0643\u0644\u0645\u0629 \u062a\u062a\u0643\u0631\u0631 \u0645\u0646 \u0627\u0644\u0639\u0646\u0648\u0627\u0646."},
    "Your break-even ACOS:":
        {"ar": "\u0646\u0642\u0637\u0629 \u0627\u0644\u062a\u0639\u0627\u062f\u0644 ACOS "
               "\u0627\u0644\u062e\u0627\u0635\u0629 \u0628\u0643:"},
    "Above this ACOS an ad loses money; below it, it earns.":
        {"ar": "\u0641\u0648\u0642 \u0647\u0630\u0647 \u0627\u0644\u0646\u0633\u0628\u0629 "
               "\u064a\u062e\u0633\u0631 \u0627\u0644\u0625\u0639\u0644\u0627\u0646 \u0645\u0627\u0644\u0627\u064b\u061b "
               "\u0648\u062a\u062d\u062a\u0647\u0627 \u064a\u0643\u0633\u0628."},
    "Break-even ACOS: fill in your royalty per copy and list price "
    "to compute it.":
        {"ar": "\u0646\u0642\u0637\u0629 \u0627\u0644\u062a\u0639\u0627\u062f\u0644 ACOS: "
               "\u0623\u062f\u062e\u0644 \u0631\u0628\u062d\u0643 \u0644\u0643\u0644 \u0646\u0633\u062e\u0629 "
               "\u0648\u0633\u0639\u0631 \u0642\u0627\u0626\u0645\u062a\u0643 \u0644\u062d\u0633\u0627\u0628\u0647\u0627."},
    "Examples from our own books (examples, not live data)":
        {"ar": "\u0623\u0645\u062b\u0644\u0629 \u0645\u0646 \u0643\u062a\u0628\u0646\u0627 "
               "(\u0623\u0645\u062b\u0644\u0629\u060c \u0648\u0644\u064a\u0633\u062a \u0628\u064a\u0627\u0646\u0627\u062a \u062d\u064a\u0629)"},
    "A PASS here means the inputs you pasted pass the program's "
    "checks. Amazon's own review is always the final word.":
        {"ar": "\u0646\u062a\u064a\u062c\u0629 PASS \u0647\u0646\u0627 \u062a\u0639\u0646\u064a "
               "\u0623\u0646 \u0627\u0644\u0645\u062f\u062e\u0644\u0627\u062a \u0627\u0644\u062a\u064a "
               "\u0644\u0635\u0642\u062a\u0647\u0627 \u062a\u062c\u062a\u0627\u0632 "
               "\u0641\u062d\u0648\u0635\u0627\u062a \u0627\u0644\u0628\u0631\u0646\u0627\u0645\u062c. "
               "\u0648\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u0645\u0627\u0632\u0648\u0646 "
               "\u0646\u0641\u0633\u0647\u0627 \u0647\u064a \u0627\u0644\u0643\u0644\u0645\u0629 "
               "\u0627\u0644\u0623\u062e\u064a\u0631\u0629 \u062f\u0627\u0626\u0645\u0627\u064b."},
    # ---- report badges ----
    "INPUT":
        {"ar": "\u0645\u062f\u062e\u0644"},
    "COMPUTED":
        {"ar": "\u0645\u062d\u0633\u0648\u0628"},
    "FIX":
        {"ar": "\u0625\u0635\u0644\u0627\u062d"},
    "NOTE":
        {"ar": "\u0645\u0644\u0627\u062d\u0638\u0629"},
    "SAID":
        {"ar": "\u0642\u0627\u0644\u0648\u0627"},
    "BUILD":
        {"ar": "\u0627\u0628\u0646\u0650"},
    "CHECK":
        {"ar": "\u062a\u062d\u0642\u0642"},
    "YES":
        {"ar": "\u0646\u0639\u0645"},
    "NO":
        {"ar": "\u0644\u0627"},
    "EXAMPLE":
        {"ar": "\u0645\u062b\u0627\u0644"},
    "best":
        {"ar": "\u0627\u0644\u0623\u0641\u0636\u0644"},
    "worst":
        {"ar": "\u0627\u0644\u0623\u0633\u0648\u0623"},
    "PASS":
        {"ar": "\u0646\u0627\u062c\u062d"},
    # ---- v1.8.3 maintenance fixes ----
    'Premium color':
        {"ar": "\u0644\u0648\u0646 \u0641\u0627\u062e\u0631"},
    'Groundwood paper':
        {"ar": "\u0648\u0631\u0642 \u062c\u0631\u0627\u0648\u0646\u062f \u0648\u0648\u062f"},
    "Enter the book's page count — the spine width depends on it. Leave blank and 110 is assumed (the report will say so).":
        {"ar": "\u0623\u062f\u062e\u0644 \u0639\u062f\u062f \u0635\u0641\u062d\u0627\u062a \u0627\u0644\u0643\u062a\u0627\u0628 \u2014 \u0639\u0631\u0636 \u0627\u0644\u0643\u0639\u0628 \u064a\u0639\u062a\u0645\u062f \u0639\u0644\u064a\u0647. \u0627\u062a\u0631\u0643\u0647 \u0641\u0627\u0631\u063a\u064b\u0627 \u0648\u0633\u064a\u064f\u0641\u062a\u0631\u0636 110 \u0635\u0641\u062d\u0627\u062a (\u0648\u0633\u064a\u0630\u0643\u0631 \u0627\u0644\u062a\u0642\u0631\u064a\u0631 \u0630\u0644\u0643)."},
    'The spine width depends on the exact page count.':
        {"ar": "\u0639\u0631\u0636 \u0627\u0644\u0643\u0639\u0628 \u064a\u0639\u062a\u0645\u062f \u0639\u0644\u0649 \u0639\u062f\u062f \u0627\u0644\u0635\u0641\u062d\u0627\u062a \u0627\u0644\u062f\u0642\u064a\u0642."},
    'How the book will be printed. The cover spine is sized from this choice. Standard color needs at least 72 pages.':
        {"ar": "\u0643\u064a\u0641 \u0633\u064a\u064f\u0637\u0628\u0639 \u0627\u0644\u0643\u062a\u0627\u0628. \u064a\u064f\u062d\u0633\u0628 \u0639\u0631\u0636 \u0643\u0639\u0628 \u0627\u0644\u063a\u0644\u0627\u0641 \u0645\u0646 \u0647\u0630\u0627 \u0627\u0644\u0627\u062e\u062a\u064a\u0627\u0631. \u0627\u0644\u0644\u0648\u0646 \u0627\u0644\u0639\u0627\u062f\u064a \u064a\u062d\u062a\u0627\u062c 72 \u0635\u0641\u062d\u0629 \u0639\u0644\u0649 \u0627\u0644\u0623\u0642\u0644."},
    'Colour interiors print on white paper only.':
        {"ar": "\u0627\u0644\u062f\u0627\u062e\u0644\u064a \u0627\u0644\u0645\u0644\u0648\u0646 \u064a\u064f\u0637\u0628\u0639 \u0639\u0644\u0649 \u0648\u0631\u0642 \u0623\u0628\u064a\u0636 \u0641\u0642\u0637."},
    '<b>Wrong spine:</b> premium colour uses 0.002347″/page, standard colour and black ink 0.002252″ — a wrong spine makes the cover the wrong size.':
        {"ar": "<b>\u0643\u0639\u0628 \u062e\u0627\u0637\u0626:</b> \u0627\u0644\u0644\u0648\u0646 \u0627\u0644\u0641\u0627\u062e\u0631 \u064a\u0633\u062a\u062e\u062f\u0645 0.002347 \u0628\u0648\u0635\u0629/\u0635\u0641\u062d\u0629\u060c \u0648\u0627\u0644\u0644\u0648\u0646 \u0627\u0644\u0639\u0627\u062f\u064a \u0648\u0627\u0644\u062d\u0628\u0631 \u0627\u0644\u0623\u0633\u0648\u062f 0.002252 \u0628\u0648\u0635\u0629 \u2014 \u0627\u0644\u0643\u0639\u0628 \u0627\u0644\u062e\u0627\u0637\u0626 \u064a\u062c\u0639\u0644 \u0645\u0642\u0627\u0633 \u0627\u0644\u063a\u0644\u0627\u0641 \u062e\u0627\u0637\u0626\u064b\u0627."},
    # ---- royalty refusal messages (rules.pricing_problem) ----
    # The engine hands the page a (template, params) detail, so the whole
    # refusal, reason included, can be rendered in the UI language.
    "KDP cannot print this book, so there is no royalty to "
    "estimate: {reason}":
        {"ar": "\u0644\u0627 \u064a\u0633\u062a\u0637\u064a\u0639 KDP \u0637\u0628\u0627\u0639\u0629 \u0647\u0630\u0627 \u0627\u0644\u0643\u062a\u0627\u0628\u060c \u0644\u0630\u0627 \u0644\u0627 \u062a\u0648\u062c\u062f \u0623\u0631\u0628\u0627\u062d \u064a\u0645\u0643\u0646 \u062d\u0633\u0627\u0628\u0647\u0627: {reason}"},
    "KDP does not offer colour interiors on {paper} \u2014 "
    "colour books print on white paper. Choose white paper "
    "or black ink.":
        {"ar": "\u0644\u0627 \u064a\u0648\u0641\u0651\u0631 KDP \u0637\u0628\u0627\u0639\u0629 \u062f\u0627\u062e\u0644\u064a\u0629 \u0645\u0644\u0648\u0651\u0646\u0629 \u0639\u0644\u0649 {paper} \u2014 \u0627\u0644\u0643\u062a\u0628 \u0627\u0644\u0645\u0644\u0648\u0651\u0646\u0629 \u062a\u064f\u0637\u0628\u0639 \u0639\u0644\u0649 \u0648\u0631\u0642 \u0623\u0628\u064a\u0636 \u0641\u0642\u0637. \u0627\u062e\u062a\u0631 \u0648\u0631\u0642\u0627\u064b \u0623\u0628\u064a\u0636 \u0623\u0648 \u062d\u0628\u0631\u0627\u064b \u0623\u0633\u0648\u062f."},
    "KDP does not offer {ink} on {paper} at {trim} in.":
        {"ar": "\u0644\u0627 \u064a\u0648\u0641\u0651\u0631 KDP {ink} \u0639\u0644\u0649 {paper} \u0628\u0645\u0642\u0627\u0633 {trim} \u0628\u0648\u0635\u0629."},
    "{pages} pages is below KDP's minimum for {ink} on "
    "{paper} at {trim} in: {lo}-{hi} pages.":
        {"ar": "{pages} \u0635\u0641\u062d\u0629 \u0623\u0642\u0644 \u0645\u0646 \u0627\u0644\u062d\u062f \u0627\u0644\u0623\u062f\u0646\u0649 \u0627\u0644\u0630\u064a \u064a\u0642\u0628\u0644\u0647 KDP: {ink} \u0639\u0644\u0649 {paper}\u060c \u0645\u0642\u0627\u0633 {trim} \u0628\u0648\u0635\u0629\u060c {lo}-{hi} \u0635\u0641\u062d\u0629."},
    "{pages} pages is above KDP's maximum for {ink} on "
    "{paper} at {trim} in: {lo}-{hi} pages.":
        {"ar": "{pages} \u0635\u0641\u062d\u0629 \u062a\u062a\u062c\u0627\u0648\u0632 \u0627\u0644\u062d\u062f \u0627\u0644\u0623\u0642\u0635\u0649 \u0627\u0644\u0630\u064a \u064a\u0642\u0628\u0644\u0647 KDP: {ink} \u0639\u0644\u0649 {paper}\u060c \u0645\u0642\u0627\u0633 {trim} \u0628\u0648\u0635\u0629\u060c {lo}-{hi} \u0635\u0641\u062d\u0629."},
    "Enter a list price above $0.00.":
        {"ar": "\u0623\u062f\u062e\u0644 \u0633\u0639\u0631 \u0639\u0631\u0636 \u0623\u0639\u0644\u0649 \u0645\u0646 0.00 \u062f\u0648\u0644\u0627\u0631."},
    "${price} is above KDP's maximum list price of ${max} "
    "for Amazon.com.":
        {"ar": "{price} \u062f\u0648\u0644\u0627\u0631 \u0623\u0639\u0644\u0649 \u0645\u0646 \u0627\u0644\u062d\u062f \u0627\u0644\u0623\u0642\u0635\u0649 \u0644\u0633\u0639\u0631 \u0627\u0644\u0639\u0631\u0636 \u0644\u062f\u0649 KDP \u0639\u0644\u0649 Amazon.com \u0648\u0647\u0648 {max} \u062f\u0648\u0644\u0627\u0631."},
    "${price} is below the lowest price KDP allows for this "
    "book. Printing it costs ${cost} a copy, so at ${price} "
    "you would lose ${loss} on every sale. KDP sets a "
    "minimum list price that covers the printing cost: "
    "${floor} or more ({rate_pct}% of ${floor} is "
    "${floor_royalty}, less ${cost} to print, leaves "
    "${at_floor}).":
        {"ar": "{price} \u062f\u0648\u0644\u0627\u0631 \u0623\u0642\u0644 \u0645\u0646 \u0623\u062f\u0646\u0649 \u0633\u0639\u0631 \u064a\u0633\u0645\u062d \u0628\u0647 KDP \u0644\u0647\u0630\u0627 \u0627\u0644\u0643\u062a\u0627\u0628. \u062a\u0643\u0644\u0641\u0629 \u0637\u0628\u0627\u0639\u0629 \u0627\u0644\u0646\u0633\u062e\u0629 {cost} \u062f\u0648\u0644\u0627\u0631\u060c \u0644\u0630\u0627 \u0633\u062a\u062e\u0633\u0631 {loss} \u062f\u0648\u0644\u0627\u0631 \u0641\u064a \u0643\u0644 \u0646\u0633\u062e\u0629 \u0628\u0633\u0639\u0631 {price} \u062f\u0648\u0644\u0627\u0631. \u064a\u0636\u0639 KDP \u062d\u062f\u0627\u064b \u0623\u062f\u0646\u0649 \u0644\u0633\u0639\u0631 \u0627\u0644\u0639\u0631\u0636 \u064a\u063a\u0637\u064a \u062a\u0643\u0644\u0641\u0629 \u0627\u0644\u0637\u0628\u0627\u0639\u0629: {floor} \u062f\u0648\u0644\u0627\u0631 \u0623\u0648 \u0623\u0643\u062b\u0631 ({rate_pct}% \u0645\u0646 {floor} \u062f\u0648\u0644\u0627\u0631 \u062a\u0633\u0627\u0648\u064a {floor_royalty} \u062f\u0648\u0644\u0627\u0631\u060c \u0646\u0627\u0642\u0635 {cost} \u062f\u0648\u0644\u0627\u0631 \u0644\u0644\u0637\u0628\u0627\u0639\u0629\u060c \u064a\u062a\u0628\u0642\u0649 {at_floor} \u062f\u0648\u0644\u0627\u0631)."},
    "Asked: ${price} list price, {pages} pages, {ink} on "
    "{paper}, {trim} in":
        {"ar": "\u0627\u0644\u0645\u0637\u0644\u0648\u0628: \u0633\u0639\u0631 \u0639\u0631\u0636 {price} \u062f\u0648\u0644\u0627\u0631\u060c {pages} \u0635\u0641\u062d\u0629\u060c {ink} \u0639\u0644\u0649 {paper}\u060c \u0645\u0642\u0627\u0633 {trim} \u0628\u0648\u0635\u0629"},
    "CANNOT PRICE":
        {"ar": "\u0644\u0627 \u064a\u0645\u0643\u0646 \u0627\u0644\u062a\u0633\u0639\u064a\u0631"},
    "black ink":
        {"ar": "\u062d\u0628\u0631 \u0623\u0633\u0648\u062f"},
    "standard colour":
        {"ar": "\u0623\u0644\u0648\u0627\u0646 \u0642\u064a\u0627\u0633\u064a\u0629"},
    "premium colour":
        {"ar": "\u0623\u0644\u0648\u0627\u0646 \u0641\u0627\u062e\u0631\u0629"},
    "white paper":
        {"ar": "\u0648\u0631\u0642 \u0623\u0628\u064a\u0636"},
    "cream paper":
        {"ar": "\u0648\u0631\u0642 \u0643\u0631\u064a\u0645\u064a"},
    "groundwood paper":
        {"ar": "\u0648\u0631\u0642 \u062c\u0631\u0627\u0648\u0646\u062f \u0648\u0648\u062f"},
}


def t(text, lang="en"):
    """Translate an English source string. Unknown language or a
    string with no Arabic entry falls back to the English text —
    never a raw key."""
    if lang not in LANGUAGES:
        lang = "en"
    if lang == "en" or text is None:
        return text
    entry = STRINGS.get(text)
    if entry is None:
        return text
    return entry.get(lang, text)


def tf(text, lang="en", **kwargs):
    """t() + str.format() for strings with {placeholders}."""
    return t(text, lang).format(**kwargs)


def t_detail(detail, lang="en"):
    """Render a message the engine returns as (template, params).

    The template is the English source string, so it is a key in the
    table above; params fill its placeholders. A param that is itself a
    (template, params) pair is rendered the same way first, and a text
    param that is itself a table key (an ink or paper name) is
    translated too. None in, None out, so a caller can test for "no
    problem" directly.
    """
    if detail is None:
        return None
    template, params = detail
    filled = {}
    for k, v in params.items():
        if isinstance(v, tuple):
            filled[k] = t_detail(v, lang)
        elif isinstance(v, str):
            filled[k] = t(v, lang)
        else:
            filled[k] = v
    return tf(template, lang, **filled)


def translated_list(keys, lang="en"):
    """Translate a list of source strings (why-bullets, USPTO items)."""
    return [t(k, lang) for k in keys]


def coverage():
    """(total keys, keys with an Arabic entry) — the UI table must
    stay at 100% Arabic coverage."""
    total = len(STRINGS)
    done = sum(1 for v in STRINGS.values() if v.get("ar"))
    return total, done

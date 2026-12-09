"""KDP Studio — a book-design program for Amazon KDP.

Modules:
  rules           KDP standards (trim, margins, gutter, bleed, spine,
                  cover math, metadata limits, pricing) — the program's
                  fed knowledge base.
  verify          Review engine: interior/cover/metadata checks + the
                  bleed & gutter pixel audit.
  fix             Bleed + margin fixer (v5 method, proven Nov 2026).
  cover           Cover dimension calculator + print-ready cover skeleton.
  content_verify  Puzzle checkers (mazes, word search, codes, logic
                  grids, matching, fair-play cases).
  puzzles       REAL puzzle generators (Sudoku, Crossword, Word Search,
                  Maze) + KDP-ready PDF builders (8.5x11, No Bleed).
  book_builder  Build a whole book: interior (title, copyright,
                  contents, how-to-play, puzzles, answer key) + a real
                  designed cover sized from the true page count.
  niche         The honest 4-check niche routine (BSR, complaints,
                  120 px cover test, 7 keywords + break-even ACOS).
  epub          EPUB structure checker (zip, manifest, spine, TOC).
  i18n          Arabic interface (v1.8): full UI translation table
                  (English source keys, Arabic values) + session
                  language switcher. Engine messages and puzzle
                  content stay English.

Visual references live in ~/workspace/kdp-studio/references/ with a
CATALOG.md describing each one (style, palette, layout, lesson).
"""
__version__ = "1.8.3"

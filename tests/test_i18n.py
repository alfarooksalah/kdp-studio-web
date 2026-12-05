"""Tests for the KDP Studio v1.8 Arabic interface (kdp_studio/i18n.py).

Run:  python3 tests/test_i18n.py

The UI is English by default with a full Arabic interface switched by
?lang=ar (stored in the session). The table is keyed by the English
source string, so a missing translation falls back to English — never
a raw key. Engine check messages (verify / niche / epub) and puzzle
content stay English in v1.8 by design; these tests cover the UI
chrome only, and say so where they stop.
"""
import ast
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kdp_studio import i18n

import app as appmod

HERE = os.path.dirname(os.path.abspath(__file__))


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" — {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


GET_ROUTES = [
    "/", "/check-interior", "/check-cover", "/cover-calc", "/royalty",
    "/metadata", "/fix-bleed", "/cover-template", "/puzzle-sudoku",
    "/puzzle-crossword", "/puzzle-wordsearch", "/puzzle-maze",
    "/puzzle-cryptogram", "/puzzle-kakuro", "/puzzle-scramble",
    "/puzzle-bingo", "/niche-check", "/check-epub", "/trust",
    "/build-book",
]


def test_table_coverage():
    """Every key in the UI table has a real Arabic entry."""
    print("translation table coverage:")
    total, done = i18n.coverage()
    check("every table key has an Arabic entry", total == done,
          f"{done}/{total}")
    empty = [k for k, v in i18n.STRINGS.items() if not v.get("ar")]
    check("no empty Arabic entry", not empty, str(empty[:3]))
    check("why-bullets list is fully translated",
          all(i18n.t(b, "ar") != b for b in i18n.WHY_BULLET_KEYS))
    check("USPTO checklist is fully translated",
          all(i18n.t(b, "ar") != b for b in i18n.USPTO_ITEM_KEYS))
    print(f"  table: {total} keys, {done} with Arabic")


def test_homepage_tools_translate():
    """Every homepage tool name + description has an Arabic entry.

    Regression test: v1.8 shipped with 'Review cover PDF' missing
    from the table (its card title stayed English on the Arabic
    homepage) while the table-coverage test still passed, because
    the string lived in app.py, not in the table.
    """
    print("homepage tool names + descriptions:")
    src = open(os.path.join(os.path.dirname(HERE), "app.py")).read()
    tree = ast.parse(src)
    tools = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "index":
            for stmt in node.body:
                if isinstance(stmt, ast.Assign):
                    for tgt in stmt.targets:
                        if isinstance(tgt, ast.Name) and tgt.id == "tools":
                            tools = ast.literal_eval(stmt.value)
    check("tools list found in app.py index()", tools is not None)
    check("18 tools on the homepage", len(tools) == 18, f"got {len(tools)}")
    missing = [(slug, s) for slug, name, desc in tools
               for s in (name, desc) if i18n.t(s, "ar") == s]
    check("every tool name + description translates to Arabic",
          not missing, str(missing[:3]))


def test_fallback():
    """A string with no entry, or an unknown language, falls back to
    the English text — never a raw key, never an exception."""
    print("fallback behaviour:")
    check("unknown string returns itself in Arabic",
          i18n.t("No such string anywhere", "ar")
          == "No such string anywhere")
    check("unknown language returns English",
          i18n.t("Run", "xx") == "Run")
    check("None returns None", i18n.t(None, "ar") is None)
    check("format helper fills placeholders",
          i18n.tf("Download interior PDF ({total} pages)", "ar",
                  total=284)
          == "\u062a\u0646\u0632\u064a\u0644 \u0645\u0644\u0641 "
             "\u0627\u0644\u062f\u0627\u062e\u0644\u064a PDF (284 \u0635\u0641\u062d\u0629)")


def test_pages_both_languages():
    """Every GET route renders 200 in English (default) and Arabic,
    with the right lang/dir attributes and no unrendered Jinja."""
    print("all pages render in English and Arabic:")
    client = appmod.app.test_client()
    for route in GET_ROUTES:
        # Explicit ?lang on every request: the session persists the
        # language, so a bare GET after an Arabic one stays Arabic
        # (that persistence is tested separately below).
        r = client.get(route + "?lang=en")
        check(f"GET {route} (English) 200", r.status_code == 200,
              f"got {r.status_code}")
        h = r.get_data(as_text=True)
        check(f"GET {route} (English) lang=en dir=ltr",
              'lang="en"' in h and 'dir="ltr"' in h)
        check(f"GET {route} (English) no unrendered Jinja",
              "{{" not in h and "{%" not in h)
        r = client.get(route + "?lang=ar")
        check(f"GET {route} (Arabic) 200", r.status_code == 200,
              f"got {r.status_code}")
        h = r.get_data(as_text=True)
        check(f"GET {route} (Arabic) lang=ar dir=rtl",
              'lang="ar"' in h and 'dir="rtl"' in h)
        check(f"GET {route} (Arabic) no unrendered Jinja",
              "{{" not in h and "{%" not in h)
    # Spot checks: the Arabic home page really is Arabic, and the
    # English home page really is English.
    r = client.get("/?lang=ar")
    h = r.get_data(as_text=True)
    check("Arabic home has the Arabic headline",
          "\u0635\u0645\u0651\u0645 \u0643\u062a\u0627\u0628\u0627\u064b "
          "\u062a\u0642\u0628\u0644\u0647 \u0623\u0645\u0627\u0632\u0648\u0646." in h)
    check("Arabic home has no English headline",
          "Design a book Amazon will accept." not in h)
    check("Arabic home lists the tools in Arabic",
          "\u0628\u0646\u0627\u0621 \u0643\u062a\u0627\u0628 \u0643\u0627\u0645\u0644" in h)
    r = client.get("/?lang=en")
    h = r.get_data(as_text=True)
    check("English home has the English headline",
          "Design a book Amazon will accept." in h)


def test_language_switch_persists():
    """?lang=ar sticks in the session; ?lang=en switches back; an
    unknown ?lang value is ignored, never an error."""
    print("language switcher + session persistence:")
    client = appmod.app.test_client()
    r = client.get("/?lang=ar")
    check("switch to Arabic renders Arabic",
          "\u0635\u0645\u0651\u0645 \u0643\u062a\u0627\u0628\u0627\u064b" in
          r.get_data(as_text=True))
    r = client.get("/")
    check("Arabic persists on the next request (session)",
          "\u0635\u0645\u0651\u0645 \u0643\u062a\u0627\u0628\u0627\u064b" in
          r.get_data(as_text=True))
    r = client.get("/?lang=en")
    check("switch back to English renders English",
          "Design a book Amazon will accept." in
          r.get_data(as_text=True))
    r = client.get("/?lang=xx")
    check("unknown language is ignored, page still 200",
          r.status_code == 200)
    check("unknown language leaves English in place",
          "Design a book Amazon will accept." in
          r.get_data(as_text=True))
    r = client.get("/")
    check("language switcher link is on the page",
          "?lang=ar" in r.get_data(as_text=True))


def test_form_labels_arabic():
    """Tool pages in Arabic: form labels, help and option labels are
    translated — including the new Title-as-Puzzle cover option."""
    print("form labels in Arabic:")
    client = appmod.app.test_client()
    r = client.get("/build-book?lang=ar")
    h = r.get_data(as_text=True)
    check("build-book title is Arabic",
          "\u0628\u0646\u0627\u0621 \u0643\u062a\u0627\u0628 \u0643\u0627\u0645\u0644" in h)
    check("build-book 'Book title' label is Arabic",
          "\u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0643\u062a\u0627\u0628" in h)
    check("build-book has no English 'Book title' label",
          "Book title" not in h)
    check("build-book 'Cover style' label is Arabic",
          "\u0623\u0633\u0644\u0648\u0628 \u0627\u0644\u063a\u0644\u0627\u0641" in h)
    check("Title-as-Puzzle option is translated",
          "\u0643\u0644\u0645\u0627\u062a \u0627\u0644\u0639\u0646\u0648\u0627\u0646 "
          "\u0645\u062e\u0641\u064a\u0629" in h)
    check("build-book 'Run' button is Arabic",
          "\u062a\u0634\u063a\u064a\u0644" in h)
    r = client.get("/niche-check?lang=ar")
    h = r.get_data(as_text=True)
    check("niche-check title is Arabic",
          "\u0641\u062d\u0635 \u0627\u0644\u0646\u064a\u062a\u0634" in h)
    check("niche-check BSR label is Arabic",
          "BSR \u0627\u0644\u0645\u0646\u0627\u0641\u0633\u064a\u0646" in h)
    r = client.get("/puzzle-sudoku?lang=ar")
    h = r.get_data(as_text=True)
    check("sudoku page title is Arabic",
          "\u0645\u0648\u0644\u0651\u062f \u0633\u0648\u062f\u0648\u0643\u0648" in h)
    check("sudoku difficulty label is Arabic",
          "\u0627\u0644\u0635\u0639\u0648\u0628\u0629" in h)


def test_trust_arabic():
    """The trust page is fully translated in Arabic."""
    print("trust page in Arabic:")
    client = appmod.app.test_client()
    r = client.get("/trust?lang=ar")
    h = r.get_data(as_text=True)
    check("trust headline is Arabic",
          "\u0648\u0639\u062f\u0646\u0627 \u0644\u0643." in h)
    check("trust 'No card required' is Arabic",
          "\u0644\u0627 \u062d\u0627\u062c\u0629 \u0644\u0628\u0637\u0627\u0642\u0629." in h)
    check("trust has no English headline",
          "Our promise to you." not in h)
    r = client.get("/trust?lang=en")
    h = r.get_data(as_text=True)
    check("trust headline is English by default",
          "Our promise to you." in h)


def test_results_arabic():
    """Result pages in Arabic: the verdict and the page chrome are
    translated (the engine's own check messages stay English — see
    the module docstring)."""
    print("result pages in Arabic:")
    client = appmod.app.test_client()
    # Cover calculator: POST -> report page, verdict CALCULATED.
    r = client.post("/cover-calc?lang=ar",
                    data={"trim": "8.5x11", "pages": "110",
                          "ink": "black", "paper": "white"})
    h = r.get_data(as_text=True)
    check("cover-calc POST 200", r.status_code == 200,
          f"got {r.status_code}")
    check("verdict CALCULATED is Arabic",
          "\u062a\u0645 \u0627\u0644\u062d\u0633\u0627\u0628" in h)
    check("report 'All tools' link is Arabic",
          "\u0643\u0644 \u0627\u0644\u0623\u062f\u0648\u0627\u062a" in h)
    # Niche check: POST minimal data -> report page in Arabic.
    r = client.post("/niche-check?lang=ar",
                    data={"title": "Sudoku Puzzles",
                          "bsrs": "12000, 25000, 80000",
                          "prices": "12.99, 14.99, 9.99",
                          "royalty": "5.00", "price": "14.99",
                          "keyword1": "sudoku adults",
                          "keyword2": "large print puzzles",
                          "keyword3": "brain games",
                          "keyword4": "easy sudoku",
                          "keyword5": "sudoku book",
                          "keyword6": "puzzle book adults",
                          "keyword7": "sudoku large print"})
    h = r.get_data(as_text=True)
    check("niche-check POST 200", r.status_code == 200,
          f"got {r.status_code}")
    check("niche verdict is Arabic (READY / NOT READY / NEEDS WORK)",
          "\u062c\u0627\u0647\u0632" in h or "\u063a\u064a\u0631 \u062c\u0627\u0647\u0632" in h
          or "\u064a\u062d\u062a\u0627\u062c \u0639\u0645\u0644\u0627\u064b" in h)
    check("niche verdict is not the English string",
          "NEEDS WORK" not in h and "READY" not in h)
    check("niche section heading is Arabic",
          "1. \u0627\u0644\u0646\u064a\u062a\u0634" in h)
    check("niche USPTO checklist is Arabic",
          "\u0627\u0628\u062d\u062b \u0639\u0646 \u0639\u0628\u0627\u0631\u0629 "
          "\u0627\u0644\u0639\u0646\u0648\u0627\u0646" in h)


def main():
    test_table_coverage()
    test_homepage_tools_translate()
    test_fallback()
    test_pages_both_languages()
    test_language_switch_persists()
    test_form_labels_arabic()
    test_trust_arabic()
    test_results_arabic()
    print("ALL I18N TESTS PASSED")


if __name__ == "__main__":
    main()

"""The royalty tool must not price a book KDP would not print or sell.

KDP computes a paperback royalty as (rate x list price) - printing cost, and
it sets a minimum list price "to ensure the royalties you earn are always
enough to cover the cost to print your book", with a maximum of 250 USD on
Amazon.com. Page counts outside the trim size's minimum and maximum are not
printed at all. Printing a negative royalty for such a book is a number the
user can never collect.

The refusal is raised in the pricing layer, so the web page, the command line
and any later caller inherit it. The page shows CANNOT PRICE, the reason in
the UI language, what was asked for as a plain info line, and no PASS badge.

Run:  python3 tests/test_royalty_refuses.py
"""
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module
from kdp_studio import cli, i18n, rules


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}"
          + (f" \u2014 {detail}" if detail else ""))
    if not cond:
        raise AssertionError(f"{name}: {detail}")


def refusal(fn, *args, **kwargs):
    """The ValueError message, or None when the call was allowed."""
    try:
        fn(*args, **kwargs)
    except ValueError as exc:
        return str(exc)
    return None


def client():
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def royalty_page(data, lang="en"):
    page = client().post(f"/royalty?lang={lang}", data=data)
    return page.get_data(as_text=True)


# ---- the pricing layer refuses -------------------------------------------
def test_price_below_the_printing_cost_is_refused():
    """$4.99 colour 8.5x11 110pp costs $5.42 to print, so the royalty is
    -$2.93. KDP will not let the book be listed at that price."""
    print("a price below the printing cost:")
    msg = refusal(rules.print_royalty_usd, 4.99, 110, "color", 8.5, 11)
    check("refused", msg is not None, "no error raised")
    loss = -round(0.50 * 4.99 - 5.42, 2)
    check("names the printing cost and the floor",
          "$5.42" in msg and "$9.99" in msg, msg)
    check(f"names the loss per sale (${loss:.2f})", f"${loss:.2f}" in msg, msg)


def test_minimum_list_price_follows_kdp_rate_bands():
    """50% applies at or below $9.98 and 60% at or above $9.99, so the
    floor is the lowest price where the royalty covers printing."""
    print("minimum list price:")
    check("110pp black 8.5x11 = $5.68 (50% band)",
          rules.minimum_list_price(110, "black", 8.5, 11) == 5.68)
    check("110pp colour 8.5x11 = $9.99 (60% band)",
          rules.minimum_list_price(110, "color", 8.5, 11) == 9.99)
    check("100pp premium 8.5x11 = $15.00",
          rules.minimum_list_price(100, "premium", 8.5, 11) == 15.00)
    for pages, ink in ((110, "black"), (110, "color"), (100, "premium")):
        floor = rules.minimum_list_price(pages, ink, 8.5, 11)
        cost, _ = rules.printing_cost_usd(pages, ink, 8.5, 11)
        check(f"at the floor the royalty is not negative ({pages}pp {ink})",
              round(rules.royalty_rate_for(floor) * floor - cost, 2) >= 0)
        below = round(floor - 0.01, 2)
        check(f"one cent below the floor loses money ({pages}pp {ink})",
              rules.royalty_rate_for(below) * below - cost < 0)


def test_book_kdp_cannot_print_is_refused():
    """600 pages is past KDP's 590 maximum for 8.5x11 black ink, and
    standard colour is not offered at 8.27x11.69 at all."""
    print("a book KDP cannot print:")
    msg = refusal(rules.print_royalty_usd, 14.99, 600, "black", 8.5, 11)
    check("page count past the maximum refused", msg is not None)
    check("says KDP cannot print it", "cannot print" in msg, msg)
    check("names the 590-page maximum", "590" in msg, msg)
    msg = refusal(rules.print_royalty_usd, 14.99, 110, "color", 8.27, 11.69)
    check("standard colour on A4 refused", msg is not None)
    check("says KDP cannot print it", "cannot print" in msg, msg)


def test_price_above_the_kdp_maximum_is_refused():
    print("a price above KDP's maximum:")
    msg = refusal(rules.print_royalty_usd, 251.00, 110, "black", 8.5, 11)
    check("refused", msg is not None)
    check("names the 250 USD maximum", "250" in msg, msg)


def test_a_priceable_book_still_prices():
    print("a book that can be sold:")
    roy, cost, _note = rules.print_royalty_usd(9.99, 110, "black", 8.5, 11)
    check("royalty $3.15 and printing $2.84", (roy, cost) == (3.15, 2.84),
          f"got {roy}, {cost}")


def test_pricing_still_works_without_a_trim_height():
    """Older callers pass only the trim width. The printability check needs
    both dimensions, so it is skipped there instead of crashing."""
    print("callers that pass only the trim width:")
    roy, cost, _note = rules.print_royalty_usd(9.99, 110)
    check("still prices", (roy, cost) == (3.15, 2.84), f"got {roy}, {cost}")


# ---- the page refuses instead of printing a number -----------------------
def test_royalty_page_refuses_a_negative_royalty():
    print("the page, a negative royalty:")
    body = royalty_page({"price": "4.99", "pages": "110", "ink": "color",
                         "paper": "white", "trim": "8.5x11"})
    check("no royalty number", "Royalty per copy" not in body)
    check("says CANNOT PRICE", "CANNOT PRICE" in body)
    check("names the floor and the printing cost",
          "$9.99" in body and "$5.42" in body)


def test_royalty_page_refuses_an_unprintable_page_count():
    print("the page, an unprintable page count:")
    body = royalty_page({"price": "14.99", "pages": "600", "ink": "black",
                         "paper": "white", "trim": "8.5x11"})
    check("no royalty number", "Royalty per copy" not in body)
    check("says KDP cannot print it and names 590",
          "cannot print" in body and "590" in body)


def test_royalty_page_still_prices_a_valid_book():
    print("the page, a valid book:")
    body = royalty_page({"price": "9.99", "pages": "110", "ink": "black",
                         "paper": "white", "trim": "8.5x11"})
    check("shows the royalty and the printing cost",
          "$3.15" in body and "$2.84" in body)
    check("no CANNOT PRICE", "CANNOT PRICE" not in body)


def test_asked_line_is_plain_information():
    """The "Asked" line is what the reader typed, not a check that passed,
    so it wears no green PASS badge."""
    print("the Asked line on a refusal page:")
    body = royalty_page({"price": "4.99", "pages": "110", "ink": "color",
                         "paper": "white", "trim": "8.5x11"})
    check("shows what was asked",
          "Asked: $4.99 list price, 110 pages" in body)
    check("no PASS badge on the page",
          '<span class="badge">PASS</span>' not in body)
    check("rendered as the plain info line", 'class="asked"' in body)
    check("the refusal itself is still a FAIL row",
          'class="fail"' in body)


# ---- the refusal reads in the UI language --------------------------------
def test_refusal_page_is_arabic():
    print("the page in Arabic:")
    body = royalty_page({"price": "4.99", "pages": "110", "ink": "color",
                         "paper": "white", "trim": "8.5x11"}, lang="ar")
    verdict_ar = ("\u0644\u0627 \u064a\u0645\u0643\u0646 "
                  "\u0627\u0644\u062a\u0633\u0639\u064a\u0631")
    check("verdict is Arabic", verdict_ar in body)
    floor_ar = ("\u0623\u0642\u0644 \u0645\u0646 \u0623\u062f\u0646\u0649 \u0633\u0639\u0631 "
                "\u064a\u0633\u0645\u062d \u0628\u0647 KDP")
    check("reason is Arabic", floor_ar in body)
    check("no English reason left",
          "is below the lowest price KDP allows" not in body)
    asked_ar = ("\u0627\u0644\u0645\u0637\u0644\u0648\u0628: \u0633\u0639\u0631 "
                "\u0639\u0631\u0636")
    check("Asked line is Arabic", asked_ar in body)
    body = royalty_page({"price": "14.99", "pages": "600", "ink": "black",
                         "paper": "white", "trim": "8.5x11"}, lang="ar")
    print_ar = ("\u0644\u0627 \u064a\u0633\u062a\u0637\u064a\u0639 KDP "
                "\u0637\u0628\u0627\u0639\u0629 \u0647\u0630\u0627 \u0627\u0644\u0643\u062a\u0627\u0628")
    check("unprintable refusal is Arabic", print_ar in body)


def test_every_refusal_template_is_translated():
    """Each refusal the engine can return is a key in the i18n table with
    an Arabic entry, so no refusal can fall back to English in the UI."""
    print("refusal templates in the i18n table:")
    details = [
        rules.pricing_problem_detail(4.99, 110, "color", 8.5, 11),
        rules.pricing_problem_detail(7.99, 110, "color", 8.5, 11),
        rules.pricing_problem_detail(14.99, 600, "black", 8.5, 11),
        rules.pricing_problem_detail(14.99, 110, "color", 8.27, 11.69),
        rules.pricing_problem_detail(14.99, 50, "color", 6, 9),
        rules.pricing_problem_detail(251.00, 110, "black", 8.5, 11),
        rules.pricing_problem_detail(0, 110, "black", 8.5, 11),
    ]
    for detail in details:
        check("the engine returns a detail", detail is not None)
        template = detail[0]
        check(f"template in the table: {template[:44]}",
              template in i18n.STRINGS)
        check("template has an Arabic entry",
              bool(i18n.STRINGS[template].get("ar")))
        check("Arabic rendering differs from English",
              i18n.t_detail(detail, "ar") != i18n.t_detail(detail))
    nested = rules.pricing_problem_detail(14.99, 600, "black", 8.5, 11)
    check("the reason inside the refusal is translated too",
          i18n.STRINGS[nested[1]["reason"][0]].get("ar"))


def test_reason_matches_the_page_count_check():
    """The translatable reason and the engine's own page-count message say
    the same thing, so the two wordings cannot drift apart."""
    print("reason agrees with page_count_problem:")
    for pages in (50, 110, 600):
        for ink, paper in (("black", "white"), ("color", "white"),
                           ("color", "cream")):
            en = rules.page_count_problem(pages, 8.5, 11, ink, paper)
            detail = rules.page_count_problem_detail(
                pages, 8.5, 11, ink, paper)
            rendered = i18n.t_detail(detail)
            check(f"same wording for {pages}pp {ink} {paper}",
                  en == rendered, f"{en!r} vs {rendered!r}")


# ---- the command line refuses the same way -------------------------------
def test_cli_refuses_instead_of_printing_a_negative_royalty():
    print("the command line:")
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = cli.main(["royalty", "--price", "4.99", "--pages", "110",
                       "--ink", "color"])
    text = out.getvalue()
    check("exit code 2", rc == 2, f"got {rc}")
    check("says it cannot price the book",
          "Cannot price this book" in text, text)
    check("prints no royalty", "Royalty:" not in text, text)


def main():
    test_price_below_the_printing_cost_is_refused()
    test_minimum_list_price_follows_kdp_rate_bands()
    test_book_kdp_cannot_print_is_refused()
    test_price_above_the_kdp_maximum_is_refused()
    test_a_priceable_book_still_prices()
    test_pricing_still_works_without_a_trim_height()
    test_royalty_page_refuses_a_negative_royalty()
    test_royalty_page_refuses_an_unprintable_page_count()
    test_royalty_page_still_prices_a_valid_book()
    test_asked_line_is_plain_information()
    test_refusal_page_is_arabic()
    test_every_refusal_template_is_translated()
    test_reason_matches_the_page_count_check()
    test_cli_refuses_instead_of_printing_a_negative_royalty()
    print("ALL ROYALTY REFUSAL TESTS PASSED")


if __name__ == "__main__":
    main()

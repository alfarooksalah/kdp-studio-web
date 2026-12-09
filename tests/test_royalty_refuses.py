"""The royalty tool must not price a book KDP would not print or sell.

KDP computes a paperback royalty as (rate x list price) - printing cost, and
it sets a minimum list price "to ensure the royalties you earn are always
enough to cover the cost to print your book", with a maximum of 250 USD on
Amazon.com. Page counts outside the trim size's minimum and maximum are not
printed at all. Printing a negative royalty for such a book is a number the
user can never collect.
"""
import pytest

import app as app_module
from kdp_studio import rules


@pytest.fixture()
def client():
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


# ---- the pricing layer refuses -------------------------------------------
def test_price_below_the_printing_cost_is_refused():
    """$4.99 colour 8.5x11 110pp costs $5.42 to print, so the royalty is
    -$2.93. KDP will not let the book be listed at that price."""
    with pytest.raises(ValueError) as exc:
        rules.print_royalty_usd(4.99, 110, "color", 8.5, 11)
    msg = str(exc.value)
    loss = -round(0.50 * 4.99 - 5.42, 2)
    assert "$5.42" in msg and "$9.99" in msg
    assert f"${loss:.2f}" in msg, msg


def test_minimum_list_price_follows_kdp_rate_bands():
    """50% applies at or below $9.98 and 60% at or above $9.99, so the
    floor is the lowest price where the royalty covers printing."""
    assert rules.minimum_list_price(110, "black", 8.5, 11) == 5.68   # $2.84 cost, 50% band
    assert rules.minimum_list_price(110, "color", 8.5, 11) == 9.99   # $5.42 cost, 60% band
    assert rules.minimum_list_price(100, "premium", 8.5, 11) == 15.00
    for pages, ink in ((110, "black"), (110, "color"), (100, "premium")):
        floor = rules.minimum_list_price(pages, ink, 8.5, 11)
        cost, _ = rules.printing_cost_usd(pages, ink, 8.5, 11)
        assert round(rules.royalty_rate_for(floor) * floor - cost, 2) >= 0
        below = round(floor - 0.01, 2)
        assert rules.royalty_rate_for(below) * below - cost < 0


def test_book_kdp_cannot_print_is_refused():
    """600 pages is past KDP's 590 maximum for 8.5x11 black ink, and
    standard colour is not offered at 8.27x11.69 at all."""
    with pytest.raises(ValueError) as exc:
        rules.print_royalty_usd(14.99, 600, "black", 8.5, 11)
    assert "cannot print" in str(exc.value) and "590" in str(exc.value)

    with pytest.raises(ValueError) as exc:
        rules.print_royalty_usd(14.99, 110, "color", 8.27, 11.69)
    assert "cannot print" in str(exc.value)


def test_price_above_the_kdp_maximum_is_refused():
    with pytest.raises(ValueError) as exc:
        rules.print_royalty_usd(251.00, 110, "black", 8.5, 11)
    assert "250" in str(exc.value)


def test_a_priceable_book_still_prices():
    roy, cost, _note = rules.print_royalty_usd(9.99, 110, "black", 8.5, 11)
    assert (roy, cost) == (3.15, 2.84)


# ---- the page refuses instead of printing a number -----------------------
def test_royalty_page_refuses_a_negative_royalty(client):
    body = client.post("/royalty?lang=en", data={
        "price": "4.99", "pages": "110", "ink": "color",
        "paper": "white", "trim": "8.5x11"}).get_data(as_text=True)
    assert "Royalty per copy" not in body, body[:400]
    assert "CANNOT PRICE" in body
    assert "$9.99" in body and "$5.42" in body


def test_royalty_page_refuses_an_unprintable_page_count(client):
    body = client.post("/royalty?lang=en", data={
        "price": "14.99", "pages": "600", "ink": "black",
        "paper": "white", "trim": "8.5x11"}).get_data(as_text=True)
    assert "Royalty per copy" not in body, body[:400]
    assert "cannot print" in body and "590" in body


def test_royalty_page_still_prices_a_valid_book(client):
    body = client.post("/royalty?lang=en", data={
        "price": "9.99", "pages": "110", "ink": "black",
        "paper": "white", "trim": "8.5x11"}).get_data(as_text=True)
    assert "$3.15" in body and "$2.84" in body
    assert "CANNOT PRICE" not in body


# ---- the command line refuses the same way -------------------------------
def test_cli_refuses_instead_of_printing_a_negative_royalty(capsys):
    from kdp_studio import cli
    rc = cli.main(["royalty", "--price", "4.99", "--pages", "110",
                   "--ink", "color"])
    out = capsys.readouterr().out
    assert rc == 2
    assert "Cannot price this book" in out and "Royalty:" not in out


def test_pricing_still_works_without_a_trim_height():
    """Older callers pass only the trim width. The printability check needs
    both dimensions, so it is skipped there instead of crashing."""
    roy, cost, _note = rules.print_royalty_usd(9.99, 110)
    assert (roy, cost) == (3.15, 2.84)

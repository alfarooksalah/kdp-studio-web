"""The numbers the tool reports. No PDFs, so these are the fastest tests."""
import pytest

from kdp_studio import rules


def test_black_large_trim_flat_band():
    cost, _note = rules.printing_cost_usd(110, ink="black", trim_w=8.5)
    assert cost == 2.84


def test_black_large_trim_above_the_flat_band():
    assert rules.printing_cost_usd(200, "black", 8.5)[0] == pytest.approx(4.40)


def test_black_regular_trim():
    assert rules.printing_cost_usd(200, "black", 6.0)[0] == pytest.approx(3.40)


def test_standard_colour_large_trim():
    assert rules.printing_cost_usd(100, "color", 8.5)[0] == pytest.approx(5.02)


def test_standard_colour_regular_trim():
    """6x9 is a regular trim: 1.00 + 0.0255/page, not the large-trim rate."""
    assert rules.printing_cost_usd(100, "color", 6.0)[0] == pytest.approx(3.55)


def test_standard_colour_regular_trim_royalty():
    royalty, cost, _note = rules.print_royalty_usd(14.99, 100, "color", 6.0)
    assert cost == pytest.approx(3.55)
    assert royalty == pytest.approx(5.44)


def test_standard_colour_trim_boundary():
    """6.14x9.21 is over the 6.12 inch line, so it pays the large-trim rate."""
    assert rules.printing_cost_usd(100, "color", 6.14)[0] == pytest.approx(5.02)
    assert rules.printing_cost_usd(100, "color", 6.0)[0] == pytest.approx(3.55)


def test_spine_black_white_paper():
    assert rules.spine_width_in(110, "black", "white") == pytest.approx(0.24772)


def test_spine_standard_colour():
    assert rules.spine_width_in(110, "color", "white", "standard") == pytest.approx(0.24772)


def test_spine_premium_colour():
    assert rules.spine_width_in(110, "color", "white", "premium") == pytest.approx(0.25817)


def test_colour_on_cream_is_refused_with_a_sentence():
    with pytest.raises(ValueError) as err:
        rules.spine_width_in(110, "color", "cream")
    assert "white paper only" in str(err.value)


def test_cover_dimensions_for_book_one():
    width, height, _spine = rules.cover_dimensions_pt(8.5, 11, 110, "black", "white")
    assert round(width, 2) == 1259.84
    assert round(height, 2) == 810.00


def test_bleed_page_size():
    assert rules.bleed_page_size_pt(8.5, 11) == (621.0, 810.0)


def test_title_and_subtitle_under_200_chars():
    results = rules.check_metadata("t" * 100, "s" * 99)
    assert not any(level == "FAIL" for level, _ in results)


def test_title_and_subtitle_at_200_chars_fails():
    results = rules.check_metadata("t" * 100, "s" * 100)
    assert any(level == "FAIL" for level, _ in results)


def test_description_with_a_url_fails():
    results = rules.check_metadata("title", "", "visit www.example.com")
    assert any(level == "FAIL" for level, _ in results)


def test_description_with_a_testimonial_fails():
    results = rules.check_metadata("title", "", '"My kids loved it!" - a happy parent')
    assert any(level == "FAIL" and "testimonial" in msg for level, msg in results)


def test_description_asking_for_reviews_fails():
    results = rules.check_metadata("title", "", "A lovely book. Please leave a review.")
    assert any(level == "FAIL" and "review" in msg for level, msg in results)


def test_description_with_an_emoji_fails():
    results = rules.check_metadata("title", "", "30 days of fun \U0001F31F for the family")
    assert any(level == "FAIL" and "emoji" in msg for level, msg in results)


def test_description_with_an_email_fails():
    results = rules.check_metadata("title", "", "Write to us at hello@example.com")
    assert any(level == "FAIL" for level, _ in results)


def test_description_with_a_price_fails():
    results = rules.check_metadata("title", "", "The whole series for only $9.99")
    assert any(level == "FAIL" and "price" in msg for level, msg in results)


def test_title_calling_itself_bestselling_fails():
    results = rules.check_metadata("The Bestselling Ramadan Book", "")
    assert any(level == "FAIL" for level, _ in results)


def test_plain_description_passes_the_content_rules():
    """A normal blurb must stay clean, including words that only look like
    triggers: freedom, freely chosen, activity."""
    plain = ("Thirty nights of stories, crafts and reflection for children. "
             "Each day opens with a short scene, a question to talk about, "
             "and a page to colour. Freedom to read them in any order.")
    results = rules.check_metadata("A Ramadan Book", "", plain)
    assert not any(level == "FAIL" for level, _ in results), results

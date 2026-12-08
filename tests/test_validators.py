"""Tests for validators.py (owner: Ella).

These examples show what the validators must do. Delete the pytestmark line once the
validators are implemented, then keep adding tests, especially for bad inputs.
"""

from datetime import date

import pytest

from bookstore.validators import (
    clean_text,
    validate_author,
    validate_condition,
    validate_date,
    validate_genre,
    validate_isbn,
    validate_price,
    validate_quantity,
    validate_shelf_code,
    validate_title,
)


@pytest.mark.skip(reason="implemented in #14")
def test_isbn_13_is_returned_without_hyphens():
    assert validate_isbn(" 978-84-376-0494-7 ") == "9788437604947"


@pytest.mark.skip(reason="implemented in #14")
def test_isbn_with_a_wrong_check_digit_is_rejected():
    with pytest.raises(ValueError):
        validate_isbn("978-84-376-0494-8")


@pytest.mark.skip(reason="implemented in #14")
def test_shelf_code_is_upper_cased():
    assert validate_shelf_code("fic-b04") == "FIC-B04"


@pytest.mark.parametrize("text", ["", "   ", "abc", "-3", "0"])
def test_bad_prices_are_rejected(text):
    with pytest.raises(ValueError):
        validate_price(text)


# Text


def test_genre_is_normalised():
    assert validate_genre("  Science   Fiction ") == "science fiction"


@pytest.mark.skip(reason="implemented in #14")
def test_condition_accepts_friendly_spellings():
    assert validate_condition("Like New") == "like_new"


def test_clean_text_strips_and_collapses_spaces():
    assert clean_text("  The   Name of\tthe  Wind ") == "The Name of the Wind"


@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def text_clean_text_rejects_empty_text(text):
    with pytest.raises(ValueError, match="empty"):
        clean_text(text)


def test_title_is_cleaned():
    assert validate_title("  Dune  ") == "Dune"


def test_title_of_120_characters_is_accepted():
    assert validate_title("a" * 120) == "a" * 120


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_title_is_rejected_with_a_helpful_message(text):
    with pytest.raises(ValueError, match=r"Title is empty: type 1 to 120 characters\."):
        validate_title(text)


def text_title_of_121_characters_is_rejected():
    with pytest.raises(ValueError, match="121 characters"):
        validate_title("a" * 121)


def test_author_is_title_cased():
    assert validate_author("frank  herbert") == "Frank Herbert"


def test_author_keeps_accents():
    assert validate_author("gabriel garcía márquez") == "Gabriel García Márquez"


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_author_is_rejected(text):
    with pytest.raises(ValueError, match="Author is empty"):
        validate_author(text)


@pytest.mark.parametrize("text", ["Frank Herbert 2", "R2D2"])
def test_author_with_digits_is_rejected(text):
    with pytest.raises(ValueError, match="digits"):
        validate_author(text)


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_genre_is_rejected(text):
    with pytest.raises(ValueError, match="Genre is empty"):
        validate_genre(text)


# Numbers


@pytest.mark.parametrize(
    ("text", "expected"),
    [("12.5", 12.5), (" 12.50 ", 12.5), ("12,50", 12.5), ("7", 7.0), ("9.999", 10.0)],
)
def test_good_prices_are_rounded_to_cents(text, expected):
    assert validate_price(text) == expected


@pytest.mark.parametrize("text", ["0.001", "-0.5", "nan", "inf", "1e3", "12.", "1,234.50", "€5"])
def test_more_bad_prices_are_rejected(text):
    with pytest.raises(ValueError):
        validate_price(text)


def test_price_message_says_what_to_type():
    with pytest.raises(ValueError, match="greater than 0, for example 12.50"):
        validate_price("abc")


@pytest.mark.parametrize(("text", "expected"), [("0", 0), (" 3 ", 3), ("120", 120)])
def test_good_quantities_are_accepted(text, expected):
    assert validate_quantity(text) == expected


@pytest.mark.parametrize("text", ["2.5", "-1", "abc", "", "   ", "+3", "1_000", "٣"])
def test_bad_quantities_are_rejected(text):
    with pytest.raises(ValueError):
        validate_quantity(text)


def test_quantity_below_the_minimum_is_rejected():
    with pytest.raises(ValueError, match="at least 1"):
        validate_quantity("0", minimum=1)


def test_quantity_at_the_minimum_is_accepted():
    assert validate_quantity("1", minimum=1) == 1


# Dates


def test_good_date_is_returned_as_a_date():
    assert validate_date(" 2026-11-02 ") == date(2026, 11, 2)


def test_leap_day_is_accepted_in_a_leap_year():
    assert validate_date("2028-02-29") == date(2028, 2, 29)


@pytest.mark.parametrize("text", ["2026-02-30", "2026-13-01", "2026-02-29", "2026-00-10"])
def test_dates_that_do_not_exist_are_rejected(text):
    with pytest.raises(ValueError, match="does not exist"):
        validate_date(text)


@pytest.mark.parametrize("text", ["", "02/11/2026", "2026-1-2", "20261102", "2026-11-02T10:00"])
def test_dates_in_the_wrong_format_are_rejected(text):
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        validate_date(text)

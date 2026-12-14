"""Tests for validators.py (owner: Ella).

Grouped by kind of input: text, numbers, dates, ISBN, shelf codes, condition and rarity,
with the bad inputs next to the good ones.
"""

from datetime import date

import pytest

from bookstore import validators
from bookstore.validators import (
    clean_text,
    isbn_check_digit,
    validate_author,
    validate_condition,
    validate_date,
    validate_genre,
    validate_isbn,
    validate_price,
    validate_quantity,
    validate_rarity,
    validate_shelf_code,
    validate_title,
)


def test_isbn_13_is_returned_without_hyphens():
    assert validate_isbn(" 978-84-376-0494-7 ") == "9788437604947"


def test_isbn_with_a_wrong_check_digit_is_rejected():
    with pytest.raises(ValueError):
        validate_isbn("978-84-376-0494-8")


def test_shelf_code_is_upper_cased():
    assert validate_shelf_code("fic-b04") == "FIC-B04"


@pytest.mark.parametrize("text", ["", "   ", "abc", "-3", "0"])
def test_bad_prices_are_rejected(text):
    with pytest.raises(ValueError):
        validate_price(text)


# Text


def test_genre_is_normalised():
    assert validate_genre("  Science   Fiction ") == "science fiction"


def test_condition_accepts_friendly_spellings():
    assert validate_condition("Like New") == "like_new"


def test_clean_text_strips_and_collapses_spaces():
    assert clean_text("  The   Name of\tthe  Wind ") == "The Name of the Wind"


@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def test_clean_text_rejects_empty_text(text):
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


def test_title_of_121_characters_is_rejected():
    with pytest.raises(ValueError, match="121 characters"):
        validate_title("a" * 121)


def test_author_is_title_cased():
    assert validate_author("frank  herbert") == "Frank Herbert"


@pytest.mark.parametrize("name", ["Cormac McCarthy", "Don DeLillo", "Ursula K. Le Guin"])
def test_author_typed_with_its_own_capitals_is_kept(name):
    assert validate_author(name) == name


def test_author_in_capitals_is_title_cased():
    assert validate_author("GABRIEL GARCÍA MÁRQUEZ") == "Gabriel García Márquez"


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


# ISBN


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("9788437604947", "9788437604947"),
        ("978 84 376 0494 7", "9788437604947"),
        ("0-306-40615-2", "0306406152"),
        ("0306406152", "0306406152"),
        ("0-8044-2957-X", "080442957X"),
        ("0-8044-2957-x", "080442957X"),
    ],
)
def test_good_isbns_are_returned_without_hyphens_or_spaces(text, expected):
    assert validate_isbn(text) == expected


@pytest.mark.parametrize("text", ["978-84-376-0494-8", "0-306-40615-3", "0-8044-2957-1"])
def test_wrong_check_digit_is_named_in_the_message(text):
    with pytest.raises(ValueError, match="wrong check digit"):
        validate_isbn(text)


@pytest.mark.parametrize("text", ["978-84-376", "97884376049471", "12345"])
def test_isbn_of_the_wrong_length_is_rejected(text):
    with pytest.raises(ValueError, match="it needs 10 or 13"):
        validate_isbn(text)


@pytest.mark.parametrize("text", ["978-84-376-049A-7", "X306406152", "978843760494X", "abcdefghij"])
def test_isbn_with_letters_is_rejected(text):
    with pytest.raises(ValueError, match="not allowed"):
        validate_isbn(text)


@pytest.mark.parametrize("text", ["", "   "])
def test_empty_isbn_is_rejected(text):
    with pytest.raises(ValueError, match="ISBN is empty"):
        validate_isbn(text)


def test_wrong_check_digit_message_gives_the_right_one():
    with pytest.raises(ValueError, match="the last character should be 7"):
        validate_isbn("978-84-376-0494-8")


@pytest.mark.parametrize(
    ("body", "expected"), [("978843760494", "7"), ("030640615", "2"), ("080442957", "X")]
)
def test_check_digit_is_computed(body, expected):
    assert isbn_check_digit(body) == expected


@pytest.mark.parametrize("body", ["12345", "97884376049A", ""])
def test_check_digit_needs_9_or_12_digits(body):
    with pytest.raises(ValueError):
        isbn_check_digit(body)


# Shelf codes


@pytest.mark.parametrize(("text", "expected"), [("FIC-B04", "FIC-B04"), (" sci-a02 ", "SCI-A02")])
def test_good_shelf_codes_are_accepted(text, expected):
    assert validate_shelf_code(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "FICB04", "FI-B04", "FICT-B04", "FIC-04", "FIC-B4", "FIC-B004", "FIC-BB4", "F1C-B04"],
)
def test_bad_shelf_codes_are_rejected(text):
    with pytest.raises(ValueError):
        validate_shelf_code(text)


def test_shelf_code_message_quotes_the_code():
    with pytest.raises(ValueError, match='Shelf code "FIC-B4" is not in the right format'):
        validate_shelf_code("fic-b4")


def test_shelf_code_message_shows_an_example():
    with pytest.raises(ValueError, match="for example FIC-B04"):
        validate_shelf_code("fiction")


# Condition and rarity


@pytest.mark.parametrize(
    ("text", "expected"),
    [("like-new", "like_new"), ("LIKE_NEW", "like_new"), (" GOOD ", "good"), ("Fair", "fair")],
)
def test_condition_spellings_become_the_stored_key(text, expected):
    assert validate_condition(text) == expected


@pytest.mark.parametrize("text", ["", "new", "mint", "likenew"])
def test_unknown_condition_is_rejected(text):
    with pytest.raises(ValueError):
        validate_condition(text)


def test_condition_message_lists_the_allowed_values():
    with pytest.raises(ValueError, match="like_new, good, fair, poor"):
        validate_condition("mint")


@pytest.mark.parametrize(("text", "expected"), [("1", 1), (" 5 ", 5)])
def test_good_rarities_are_accepted(text, expected):
    assert validate_rarity(text) == expected


@pytest.mark.parametrize("text", ["", "0", "6", "-1", "2.5", "rare"])
def test_bad_rarities_are_rejected(text):
    with pytest.raises(ValueError, match=r"Rarity|empty"):
        validate_rarity(text)


def test_rarity_message_lists_the_allowed_values():
    with pytest.raises(ValueError, match="1, 2, 3, 4, 5"):
        validate_rarity("9")


# --- Upper limits and dates in the future (found by the stress test) --------------------------


def test_a_price_above_the_maximum_is_rejected():
    assert validators.validate_price(str(validators.MAX_PRICE)) == validators.MAX_PRICE
    with pytest.raises(ValueError, match="is too high"):
        validators.validate_price("99999999999999999999999")


def test_a_quantity_above_the_maximum_is_rejected():
    assert validators.validate_quantity(str(validators.MAX_QUANTITY)) == validators.MAX_QUANTITY
    with pytest.raises(ValueError, match="at most 100000"):
        validators.validate_quantity("99999999999999999999")


def test_a_quantity_can_have_its_own_maximum():
    with pytest.raises(ValueError, match="3651 is too high: type a whole number of at most 3650"):
        validators.validate_quantity("3651", maximum=3650)


def test_a_date_after_the_latest_allowed_is_rejected():
    assert validators.validate_date("2026-12-01", latest=date(2026, 12, 1)) == date(2026, 12, 1)
    with pytest.raises(ValueError, match="Date 2026-12-02 is in the future: type 2026-12-01"):
        validators.validate_date("2026-12-02", latest=date(2026, 12, 1))

"""Tests for validators.py (owner: Ella).

These examples show what the validators must do. Delete the pytestmark line once the
validators are implemented, then keep adding tests, especially for bad inputs.
"""

import pytest

from bookstore.validators import (
    isbn_check_digit,
    validate_condition,
    validate_genre,
    validate_isbn,
    validate_price,
    validate_rarity,
    validate_shelf_code,
)

pytestmark = pytest.mark.skip(reason="validators.py is not implemented yet")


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


def test_genre_is_normalised():
    assert validate_genre("  Science   Fiction ") == "science fiction"


def test_condition_accepts_friendly_spellings():
    assert validate_condition("Like New") == "like_new"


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


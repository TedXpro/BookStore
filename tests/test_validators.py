"""Tests for validators.py (owner: Ella).

These examples show what the validators must do. Delete the pytestmark line once the
validators are implemented, then keep adding tests, especially for bad inputs.
"""

import pytest

from bookstore.validators import (
    validate_condition,
    validate_genre,
    validate_isbn,
    validate_price,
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

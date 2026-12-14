"""Input rules: every value the user types is checked and cleaned here first.

Owner: Ella. Each function takes the raw text from the command line and either returns
a clean value or raises ValueError with a message the user can act on, for example
"ISBN 978-84-376 has 8 characters without hyphens: it needs 10 or 13." Validators
never print.
"""

import re
from datetime import date

from bookstore.models import Book, CollectorBook, UsedBook

TITLE_MAX_LENGTH = 120
# Upper limits, so that a typo such as 99999999999999999999 is caught instead of saved.
MAX_PRICE = 1_000_000
MAX_QUANTITY = 100_000
PRICE_EXAMPLE = "12.50"
DATE_EXAMPLE = "2026-11-02"
SHELF_CODE_EXAMPLE = "FIC-B04"

PRICE_PATTERN = re.compile(r"-?[0-9]+(?:[.,][0-9]+)?")
WHOLE_NUMBER_PATTERN = re.compile(r"-?[0-9]+")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ISBN_PATTERN = re.compile(r"[0-9]{13}|[0-9]{9}[0-9X]")
SHELF_CODE_PATTERN = re.compile(r"[A-Z]{3}-[A-Z][0-9]{2}")

ISBN_10_LENGTH = 10
ISBN_13_LENGTH = 13
ISBN_10_MODULUS = 11
ISBN_13_MODULUS = 10
ISBN_13_WEIGHTS = (1, 3)
ISBN_10_CHECK_CHARACTERS = "0123456789X"


def clean_text(text: str, name: str = "Text", hint: str = "type at least one character") -> str:
    """Strip the text and collapse every run of inner spaces into one.

    Args:
        text: Raw text typed by the user.
        name: What the text is, for the error message.
        hint: What the user should type instead, for the error message.

    Raises:
        ValueError: If nothing is left.
    """
    clean = " ".join(text.split())
    if not clean:
        raise ValueError(f"{name} is empty: {hint}.")
    return clean


def validate_title(text: str) -> str:
    """Return a clean title of 1 to 120 characters.

    Args:
        text: Raw title.

    Raises:
        ValueError: If the title is empty or too long.
    """
    title = clean_text(text, name="Title", hint=f"type 1 to {TITLE_MAX_LENGTH} characters")
    if len(title) > TITLE_MAX_LENGTH:
        raise ValueError(f"Title has {len(title)} characters: type at most {TITLE_MAX_LENGTH}.")
    return title


def validate_author(text: str) -> str:
    """Return a clean author name, capitalised when it was typed all in one case.

    "frank  herbert" and "FRANK HERBERT" become "Frank Herbert", but a name typed with its
    own capitals, such as "Cormac McCarthy" or "Don DeLillo", is kept as typed: title()
    would turn it into "Cormac Mccarthy".

    Args:
        text: Raw author name.

    Raises:
        ValueError: If the name is empty or contains digits.
    """
    author = clean_text(text, name="Author")
    if any(character.isdigit() for character in author):
        raise ValueError(f'Author "{text}" contains digits: only letters allowed.')
    if author.islower() or author.isupper():
        return author.title()
    return author


def validate_genre(text: str) -> str:
    """Return the genre in lower case, for example " Science  Fiction " -> "science fiction".

    Args:
        text: Raw genre.

    Raises:
        ValueError: If the genre is empty.
    """
    return clean_text(text, name="Genre").lower()


def isbn_check_digit(body: str) -> str:
    """Return the check digit that completes an ISBN, for example "978843760494" -> "7".

    Also used by scripts/make_sample_data.py, so it takes the digits without the last one.

    Args:
        body: The first 9 digits of an ISBN-10 or the first 12 digits of an ISBN-13.

    Raises:
        ValueError: If body is not 9 or 12 digits.
    """
    if not body.isascii() or not body.isdigit():
        raise ValueError(f'ISBN body "{body}" must contain only digits.')
    if len(body) == ISBN_10_LENGTH - 1:
        total = sum(
            weight * int(digit)
            for weight, digit in zip(range(ISBN_10_LENGTH, 1, -1), body, strict=True)
        )
        return ISBN_10_CHECK_CHARACTERS[-total % ISBN_10_MODULUS]
    if len(body) == ISBN_13_LENGTH - 1:
        total = sum(
            ISBN_13_WEIGHTS[position % 2] * int(digit) for position, digit in enumerate(body)
        )
        return str(-total % ISBN_13_MODULUS)
    raise ValueError(f"ISBN body {body} has {len(body)} digits: it needs 9 or 12.")


def validate_isbn(text: str) -> str:
    """Check an ISBN-10 or ISBN-13 and return it without hyphens or spaces.

    A regular expression checks the format, then the check digit is computed.

    Args:
        text: Raw ISBN, for example "978-84-376-0494-7".

    Raises:
        ValueError: If the format or the check digit is wrong.
    """
    shown = clean_text(text, name="ISBN")
    isbn = shown.replace("-", "").replace(" ", "").upper()
    if len(isbn) not in (ISBN_10_LENGTH, ISBN_13_LENGTH):
        raise ValueError(
            f"ISBN {shown} has {len(isbn)} characters without hyphens: "
            f"it needs {ISBN_10_LENGTH} or {ISBN_13_LENGTH}."
        )
    if not ISBN_PATTERN.fullmatch(isbn):
        raise ValueError(
            f"ISBN {shown} has characters that are not allowed: use only digits, "
            "and X only as the last character of a 10-digit ISBN."
        )
    expected = isbn_check_digit(isbn[:-1])
    if isbn[-1] != expected:
        raise ValueError(
            f"ISBN {shown} has the wrong check digit: the last character should be "
            f"{expected}, so check it for a typo."
        )
    return isbn


def validate_shelf_code(text: str) -> str:
    """Check a shelf code such as "FIC-B04" and return it in upper case.

    The format is a 3-letter section, a hyphen, an aisle letter and a 2-digit shelf.

    Args:
        text: Raw shelf code.

    Raises:
        ValueError: If the code does not match the format.
    """
    code = clean_text(text, name="Shelf code").upper()
    if not SHELF_CODE_PATTERN.fullmatch(code):
        raise ValueError(
            f'Shelf code "{code}" is not in the right format: type 3 letters, a hyphen, '
            f"a letter and 2 digits, for example {SHELF_CODE_EXAMPLE}."
        )
    return code


def validate_price(text: str) -> float:
    """Return a price in euros, greater than 0 and at most MAX_PRICE, rounded to 2 decimals.

    Args:
        text: Raw price, for example "12.5".

    Raises:
        ValueError: If the text is not a number, is 0 or less, or is above MAX_PRICE.
    """
    expected = f"type an amount in euros greater than 0, for example {PRICE_EXAMPLE}"
    clean = clean_text(text, name="Price")
    if not PRICE_PATTERN.fullmatch(clean):
        raise ValueError(f'Price "{clean}" is not a number: {expected}.')
    price = round(float(clean.replace(",", ".")), Book.PRICE_DECIMALS)
    if price <= 0:
        raise ValueError(f"Price {clean} is not greater than 0: {expected}.")
    if price > MAX_PRICE:
        raise ValueError(f"Price {clean} is too high: type at most {MAX_PRICE} euros.")
    return price


def validate_quantity(text: str, *, minimum: int = 0, maximum: int = MAX_QUANTITY) -> int:
    """Return a whole number, such as a number of copies, from `minimum` to `maximum`.

    Args:
        text: Raw quantity.
        minimum: The smallest value allowed, for example 1 for a sale.
        maximum: The largest value allowed, for example 3650 days for a report.

    Raises:
        ValueError: If the text is not a whole number or is outside the limits.
    """
    clean = clean_text(text, name="Number")
    if not WHOLE_NUMBER_PATTERN.fullmatch(clean):
        raise ValueError(
            f'"{clean}" is not a whole number: type a whole number of at least {minimum}.'
        )
    quantity = int(clean)
    if quantity < minimum:
        raise ValueError(f"{clean} is too low: type a whole number of at least {minimum}.")
    if quantity > maximum:
        raise ValueError(f"{clean} is too high: type a whole number of at most {maximum}.")
    return quantity


def validate_date(text: str, *, latest: date | None = None) -> date:
    """Return the date written as YYYY-MM-DD.

    Args:
        text: Raw date, for example "2026-11-02".
        latest: The last date allowed, such as today for a sale; None allows any date.

    Raises:
        ValueError: If the format is wrong, the date does not exist or it is after latest.
    """
    expected = f"type it as YYYY-MM-DD, for example {DATE_EXAMPLE}"
    clean = clean_text(text, name="Date", hint=expected)
    if not DATE_PATTERN.fullmatch(clean):
        raise ValueError(f'Date "{clean}" is not in the right format: {expected}.')
    try:
        day = date.fromisoformat(clean)
    except ValueError:
        raise ValueError(f"Date {clean} does not exist: check the day and the month.") from None
    if latest is not None and day > latest:
        raise ValueError(f"Date {clean} is in the future: type {latest.isoformat()} or earlier.")
    return day


def validate_condition(text: str) -> str:
    """Return a used-book condition, accepting "Like New" or "like-new" as "like_new".

    The allowed values are the keys of UsedBook.CONDITION_MULTIPLIERS.

    Args:
        text: Raw condition.

    Raises:
        ValueError: If the condition is not one of the allowed values.
    """
    clean = clean_text(text, name="Condition")
    words = clean.lower().replace("-", " ").replace("_", " ").split()
    condition = "_".join(words)
    allowed = UsedBook.CONDITION_MULTIPLIERS
    if condition not in allowed:
        raise ValueError(f'Condition "{clean}" is not allowed: type one of {", ".join(allowed)}.')
    return condition


def validate_rarity(text: str) -> int:
    """Return a collector-book rarity, a whole number that is a key of RARITY_MULTIPLIERS.

    Args:
        text: Raw rarity, for example "4".

    Raises:
        ValueError: If the rarity is not one of the allowed values.
    """
    clean = clean_text(text, name="Rarity")
    allowed = CollectorBook.RARITY_MULTIPLIERS
    if not WHOLE_NUMBER_PATTERN.fullmatch(clean) or int(clean) not in allowed:
        choices = ", ".join(str(rarity) for rarity in allowed)
        raise ValueError(f"Rarity {clean} is not allowed: type one of {choices}.")
    return int(clean)

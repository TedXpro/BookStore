"""Input rules: every value the user types is checked and cleaned here first.

Owner: Ella. Each function takes the raw text from the command line and either returns
a clean value or raises ValueError with a message the user can act on, for example
"ISBN 978-84-376 has 8 digits; it needs 10 or 13". Validators never print.
"""

import re
from datetime import date

from bookstore.models import Book

TITLE_MAX_LENGTH = 120
PRICE_EXAMPLE = "12.50"
DATE_EXAMPLE = "2026-11-02"

PRICE_PATTERN = re.compile(r"-?[0-9]+(?:[.,][0-9]+)?")
WHOLE_NUMBER_PATTERN = re.compile(r"-?[0-9]+")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def clean_text(text: str, name: str = "Text", hint: str = "type at least one character") -> str:
    """Strip the text and collapse every run of inner spaces into one.

    Args:
        text: Raw text typed by the user.
        name: What the text is for the error message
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
        raise ValueError(f"Title has {len(title)} characters: Max is {TITLE_MAX_LENGTH}")
    return title


def validate_author(text: str) -> str:
    """Return a clean author name in title case, for example "frank  herbert" -> "Frank Herbert".

    Args:
        text: Raw author name.

    Raises:
        ValueError: If the name is empty or contains digits.
    """
    author = clean_text(text, name="Author")
    if any(character.isdigit() for character in author):
        raise ValueError(f'Author "{text}" contains digits: only letters allowed.')
    return author.title()


def validate_genre(text: str) -> str:
    """Return the genre in lower case, for example " Science  Fiction " -> "science fiction".

    Args:
        text: Raw genre.

    Raises:
        ValueError: If the genre is empty.
    """
    return clean_text(text, name="Genre").lower()


def validate_isbn(text: str) -> str:
    """Check an ISBN-10 or ISBN-13 and return it without hyphens or spaces.

    A regular expression checks the format, then the check digit is computed.

    Args:
        text: Raw ISBN, for example "978-84-376-0494-7".

    Raises:
        ValueError: If the format or the check digit is wrong.
    """
    raise NotImplementedError


def validate_shelf_code(text: str) -> str:
    """Check a shelf code such as "FIC-B04" and return it in upper case.

    The format is a 3-letter section, a hyphen, an aisle letter and a 2-digit shelf.

    Args:
        text: Raw shelf code.

    Raises:
        ValueError: If the code does not match the format.
    """
    raise NotImplementedError


def validate_price(text: str) -> float:
    """Return a price in euros, greater than 0, rounded to 2 decimals.

    Args:
        text: Raw price, for example "12.5".

    Raises:
        ValueError: If the text is not a number or is 0 or less.
    """
    expected = f"type an amount in euros greater than 0, for example {PRICE_EXAMPLE}"
    clean = clean_text(text, name="Price")
    if not PRICE_PATTERN.fullmatch(clean):
        raise ValueError(f'Price "{clean}" is not a number: {expected}.')
    price = round(float(clean.replace(",", ".")), Book.PRICE_DECIMALS)
    if price <= 0:
        raise ValueError(f"Price {clean} is not greater than 0: {expected}.")
    return price


def validate_quantity(text: str, *, minimum: int = 0) -> int:
    """Return a whole number of copies, at least `minimum`.

    Args:
        text: Raw quantity.
        minimum: The smallest value allowed, for example 1 for a sale.

    Raises:
        ValueError: If the text is not a whole number or is below the minimum.
    """
    clean = clean_text(text, name="Number")
    if not WHOLE_NUMBER_PATTERN.fullmatch(clean):
        raise ValueError(
            f'"{clean}" is not a whole number: type a whole number of at least {minimum}.'
        )
    quantity = int(clean)
    if quantity < minimum:
        raise ValueError(f"{clean} is too low: type a whole number of at least {minimum}.")
    return quantity


def validate_date(text: str) -> date:
    """Return the date written as YYYY-MM-DD.

    Args:
        text: Raw date, for example "2026-11-02".

    Raises:
        ValueError: If the format is wrong or the date does not exist.
    """
    expected = f"type it as YYYY-MM-DD, for example {DATE_EXAMPLE}"
    clean = clean_text(text, name="Date", hint=f"type it as YYYY-MM-DD, for example {DATE_EXAMPLE}")
    if not DATE_PATTERN.fullmatch(clean):
        raise ValueError(f'Date "{clean}" is not in the right format: {expected}.')
    try:
        return date.fromisoformat(clean)
    except ValueError:
        raise ValueError(f"Date {clean} does not exist: check and try again") from None


def validate_condition(text: str) -> str:
    """Return a used-book condition, accepting "Like New" or "like-new" as "like_new".

    The allowed values are the keys of UsedBook.CONDITION_MULTIPLIERS.

    Args:
        text: Raw condition.

    Raises:
        ValueError: If the condition is not one of the allowed values.
    """
    raise NotImplementedError


def validate_rarity(text: str) -> int:
    """Return a collector-book rarity, a whole number that is a key of RARITY_MULTIPLIERS.

    Args:
        text: Raw rarity, for example "4".

    Raises:
        ValueError: If the rarity is not one of the allowed values.
    """
    raise NotImplementedError

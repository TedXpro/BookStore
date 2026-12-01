"""Input rules: every value the user types is checked and cleaned here first.

Owner: Ella. Each function takes the raw text from the command line and either returns
a clean value or raises ValueError with a message the user can act on, for example
"ISBN 978-84-376 has 8 digits; it needs 10 or 13". Validators never print.
"""

from datetime import date


def clean_text(text: str) -> str:
    """Strip the text and collapse every run of inner spaces into one.

    Args:
        text: Raw text typed by the user.

    Raises:
        ValueError: If nothing is left.
    """
    raise NotImplementedError


def validate_title(text: str) -> str:
    """Return a clean title of 1 to 120 characters.

    Args:
        text: Raw title.

    Raises:
        ValueError: If the title is empty or too long.
    """
    raise NotImplementedError


def validate_author(text: str) -> str:
    """Return a clean author name in title case, for example "frank  herbert" -> "Frank Herbert".

    Args:
        text: Raw author name.

    Raises:
        ValueError: If the name is empty or contains digits.
    """
    raise NotImplementedError


def validate_genre(text: str) -> str:
    """Return the genre in lower case, for example " Science  Fiction " -> "science fiction".

    Args:
        text: Raw genre.

    Raises:
        ValueError: If the genre is empty.
    """
    raise NotImplementedError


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
    raise NotImplementedError


def validate_quantity(text: str, *, minimum: int = 0) -> int:
    """Return a whole number of copies, at least `minimum`.

    Args:
        text: Raw quantity.
        minimum: The smallest value allowed, for example 1 for a sale.

    Raises:
        ValueError: If the text is not a whole number or is below the minimum.
    """
    raise NotImplementedError


def validate_date(text: str) -> date:
    """Return the date written as YYYY-MM-DD.

    Args:
        text: Raw date, for example "2026-11-02".

    Raises:
        ValueError: If the format is wrong or the date does not exist.
    """
    raise NotImplementedError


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

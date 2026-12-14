"""The questions of the guided add: what the shell asks, and how each answer is checked.

Owner: Yohannes. Each Question knows the command-line option it fills, so the answers become
the words of a normal add command and go through exactly the same code as
`bookstore add ...`. Nothing here prints or reads input: shell.py does the asking.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

from bookstore.validators import (
    clean_text,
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

YES_WORDS = ("y", "yes")
NO_WORDS = ("n", "no")


@dataclass(frozen=True)
class Question:
    """One question of the guided add, and how its answer becomes command-line words.

    Attributes:
        option: The argument the answer fills: "title" or an option such as "--author".
        text: The question, as the shell asks it.
        check: Checks and cleans the answer; raises ValueError with a message when it is wrong.
        default: The answer when the user just presses Enter: None if an answer is needed,
            "" if the question can be skipped.
        flag: True for an option that takes no value, such as --signed.
    """

    option: str
    text: str
    check: Callable[[str], object]
    default: str | None = None
    flag: bool = False

    def prompt(self) -> str:
        """Return the question as shown, with its default in brackets."""
        if self.default:
            return f"{self.text} [{self.default}]: "
        if self.default == "":
            return f"{self.text} (Enter to skip): "
        return f"{self.text}: "

    def words(self, answer: str) -> list[str]:
        """Return the command-line words for an answer, or [] when it was skipped.

        Args:
            answer: The checked answer, as text.
        """
        if answer == "" or (self.flag and answer != "yes"):
            return []
        if self.flag:
            return [self.option]
        if self.option.startswith("--"):
            return [self.option, answer]
        return [answer]


def add_questions(kind: str, today: date) -> list[Question]:
    """Return the questions of the guided add for one kind of book, in the order they come.

    The questions are built on every call, so they always use the validators as they are now.

    Args:
        kind: "new", "used" or "collector".
        today: The default arrival date.
    """
    common = [
        Question("title", "Title", validate_title),
        Question("--author", "Author", validate_author),
        Question("--genre", 'Genre, for example "fiction"', validate_genre),
        Question("--shelf", "Shelf code, for example FIC-B04", validate_shelf_code),
        Question("--cost", "What the shop paid per copy, in euros", validate_price),
        Question("--price", "Base price per copy, in euros", validate_price),
        Question("--qty", "Copies in stock", validate_quantity, "1"),
        Question(
            "--acquired",
            "Arrival date, YYYY-MM-DD",
            lambda text: validate_date(text, latest=today),
            str(today),
        ),
    ]
    optional_isbn = Question("--isbn", "ISBN", validate_isbn, "")
    extra = {
        "new": [
            Question("--isbn", "ISBN", validate_isbn),
            Question("--publisher", "Publisher", clean_text),
            Question("--reorder-at", "Reorder when stock falls to", validate_quantity, "2"),
        ],
        "used": [
            optional_isbn,
            Question("--condition", "Condition: like_new, good, fair or poor", validate_condition),
        ],
        "collector": [
            optional_isbn,
            Question("--rarity", "Rarity, from 1 (uncommon) to 5 (unique)", validate_rarity),
            Question("--signed", "Signed? y or n", yes_or_no, "no", flag=True),
        ],
    }
    return common + extra[kind]


def choice(options: list[str]) -> Callable[[str], str]:
    """Return a check that accepts one of the options, ignoring case.

    Args:
        options: The accepted answers, such as ["new", "used", "collector"].
    """

    def check(text: str) -> str:
        answer = text.strip().lower()
        if answer not in options:
            raise ValueError(f"Choose one of: {', '.join(options)}.")
        return answer

    return check


def yes_or_no(text: str) -> bool:
    """Return True for y or yes and False for n or no, ignoring case.

    Args:
        text: The answer typed.

    Raises:
        ValueError: For any other answer.
    """
    answer = text.strip().lower()
    if answer in YES_WORDS:
        return True
    if answer in NO_WORDS:
        return False
    raise ValueError("Answer y or n.")


def as_text(value: object) -> str:
    """Return a checked answer as command-line text: dates as YYYY-MM-DD, booleans as yes/no.

    Args:
        value: What a check returned, such as a float, a date or a cleaned string.
    """
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)

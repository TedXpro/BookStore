"""Cleaning: raw text in, records in the format of docs/record-format.md out.

Owner: Yohannes. Two commands use it. `add` passes the text of its options to
record_from_text(). `import` passes every row of a CSV file to clean_rows(), which first
tidies what spreadsheets get wrong (column names, € signs, DD/MM/YYYY dates), then checks
the row with the same validators as `add`, and counts what it read, fixed, rejected and
removed as a duplicate, for the cleaning report. It never prints and never opens files:
storage.py reads the CSV and main.py saves the books.
"""

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from bookstore import validators

KINDS = ("new", "used", "collector")
# Each value is named as the add command's option, and saved as this field of the record.
FIELDS = {
    "kind": "kind",
    "title": "title",
    "author": "author",
    "genre": "genre",
    "isbn": "isbn",
    "shelf": "shelf_code",
    "cost": "cost_price",
    "price": "base_price",
    "qty": "quantity",
    "acquired": "acquired_on",
    "publisher": "publisher",
    "reorder_at": "reorder_at",
    "condition": "condition",
    "rarity": "rarity",
    "signed": "signed",
}
DEFAULTS = {"qty": "1", "reorder_at": "2"}
REQUIRED_COLUMNS = ("kind", "title", "author", "genre", "shelf", "cost", "price")
# Other names that spreadsheets give the columns, once column_name() has tidied them.
COLUMN_ALIASES = {
    "type": "kind",
    "book": "title",
    "writer": "author",
    "category": "genre",
    "isbn_10": "isbn",
    "isbn_13": "isbn",
    "shelf_code": "shelf",
    "location": "shelf",
    "cost_price": "cost",
    "base_price": "price",
    "retail_price": "price",
    "quantity": "qty",
    "stock": "qty",
    "copies": "qty",
    "acquired_on": "acquired",
    "date": "acquired",
    "reorder": "reorder_at",
}
KIND_ALIASES = {
    "second_hand": "used",
    "secondhand": "used",
    "rare": "collector",
    "collectible": "collector",
}
YES_WORDS = {"yes", "y", "true", "1", "x", "signed", "si", "sí"}

NOT_A_LETTER_OR_DIGIT = re.compile(r"[^a-z0-9]+")
CURRENCY = re.compile(r"€|eur(?:os?)?", re.IGNORECASE)
DAY_FIRST_DATE = re.compile(r"([0-9]{1,2})[/.-]([0-9]{1,2})[/.-]([0-9]{4})")
PLAIN_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")


@dataclass
class CleaningReport:
    """What clean_rows() did with each row of a CSV file.

    Every row read is either added, rejected or removed as a duplicate. Line numbers are
    those of the file, so the owner can find the row in the spreadsheet: line 1 holds the
    column names, so the first book is on line 2.
    """

    rows_read: int = 0
    records: list[dict[str, object]] = field(default_factory=list)
    fixed_rows: int = 0
    fixes: Counter[str] = field(default_factory=Counter)
    rejected: list[tuple[int, str]] = field(default_factory=list)
    duplicates: list[tuple[int, str]] = field(default_factory=list)
    ignored_columns: list[str] = field(default_factory=list)


def validate_kind(text: str) -> str:
    """Return the kind of book, accepting "NEW", "Second-hand" (used) or "Rare" (collector).

    Args:
        text: Raw kind.

    Raises:
        ValueError: If the text is not a kind of book.
    """
    choices = ", ".join(KINDS)
    kind = _tidy_name(validators.clean_text(text, name="Kind", hint=f"type one of {choices}"))
    kind = KIND_ALIASES.get(kind, kind)
    if kind not in KINDS:
        raise ValueError(f'Kind "{text.strip()}" is not allowed: type one of {choices}.')
    return kind


def record_from_text(text: dict[str, str | None], today: date) -> dict[str, object]:
    """Check the raw text of one book and return its record, ready for Book.from_dict().

    The add command and the import both use it, so a book typed on the command line and a
    row of a CSV file go through exactly the same validators. A missing optional value
    gets its default: 1 copy, a reorder level of 2, today as the arrival date, no ISBN. A
    value given as "" is checked like any other, so `--qty ""` is an error, not 1 copy.
    The record's id stays None until Inventory.add() gives it one.

    Args:
        text: The raw text of each field, named as the add command's options ("shelf",
            "cost"...); optional fields may be missing or None.
        today: The arrival date when none is given, and the latest one allowed.

    Raises:
        ValueError: If any value is invalid; the message comes from validators.py.
    """
    given = {name: value for name, value in text.items() if value is not None}
    raw = {name: given.get(name, DEFAULTS.get(name, "")) for name in FIELDS}
    kind = validate_kind(raw["kind"])
    acquired_on = (
        validators.validate_date(raw["acquired"], latest=today) if "acquired" in given else today
    )
    record: dict[str, object] = {
        "id": None,
        "kind": kind,
        "title": validators.validate_title(raw["title"]),
        "author": validators.validate_author(raw["author"]),
        "genre": validators.validate_genre(raw["genre"]),
        "isbn": validators.validate_isbn(raw["isbn"]) if "isbn" in given or kind == "new" else None,
        "shelf_code": validators.validate_shelf_code(raw["shelf"]),
        "cost_price": validators.validate_price(raw["cost"]),
        "base_price": validators.validate_price(raw["price"]),
        "quantity": validators.validate_quantity(raw["qty"]),
        "acquired_on": acquired_on.isoformat(),
        "sales": [],
    }
    if kind == "new":
        record["publisher"] = validators.clean_text(raw["publisher"], name="Publisher")
        record["reorder_at"] = validators.validate_quantity(raw["reorder_at"])
    elif kind == "used":
        record["condition"] = validators.validate_condition(raw["condition"])
    else:
        record["rarity"] = validators.validate_rarity(raw["rarity"])
        record["signed"] = raw["signed"].strip().lower() in YES_WORDS
    return record


def _tidy_name(text: str) -> str:
    """Return a name in lower case with "_" between its words: "Cost (€)" becomes "cost".

    Args:
        text: A column name or a kind, as typed in the spreadsheet.
    """
    return NOT_A_LETTER_OR_DIGIT.sub("_", text.lower()).strip("_")


def column_name(text: str) -> str:
    """Return the add command's option name for a column: "Shelf Code" becomes "shelf".

    Args:
        text: A column name from the first line of a CSV file.
    """
    name = _tidy_name(text)
    return COLUMN_ALIASES.get(name, name)


def check_columns(columns: list[str]) -> list[str]:
    """Check that the file has every column the tool needs, and return those it ignores.

    Args:
        columns: The column names on the first line of the CSV file.

    Raises:
        ValueError: If a required column is missing.
    """
    names = {column_name(column) for column in columns}
    missing = [name for name in REQUIRED_COLUMNS if name not in names]
    if missing:
        raise ValueError(
            f"The CSV has no {', '.join(missing)} column: its first line must name at "
            f"least the columns {', '.join(REQUIRED_COLUMNS)}."
        )
    return [column for column in columns if column_name(column) not in FIELDS]


def rename_columns(row: dict[str, str]) -> dict[str, str]:
    """Return the cells of one row under the add command's option names, as typed.

    Columns the tool does not know, such as "Notes", are left out.

    Args:
        row: One row of a CSV file, as storage.read_csv() returns it.
    """
    cells = {}
    for column, value in row.items():
        name = column_name(column)
        if name in FIELDS:
            cells[name] = value
    return cells


def tidy_cells(cells: dict[str, str]) -> dict[str, str]:
    """Undo what spreadsheets do to values, before the validators check them.

    Every cell is stripped, and empty cells are left out so that they get their default.
    Prices lose their € sign or "EUR", and dates written day first ("6/9/2026",
    "06.09.2026") become YYYY-MM-DD. Everything else is left to validators.py.

    Args:
        cells: The cells of one row, from rename_columns().
    """
    tidy = {name: value.strip() for name, value in cells.items() if value.strip()}
    for name in ("cost", "price"):
        if name in tidy:
            tidy[name] = CURRENCY.sub("", tidy[name]).strip()
    if match := DAY_FIRST_DATE.fullmatch(tidy.get("acquired", "")):
        day, month, year = match.groups()
        tidy["acquired"] = f"{year}-{month:0>2}-{day:0>2}"
    return tidy


def fixed_fields(cells: dict[str, str], record: dict[str, object]) -> list[str]:
    """Return the record fields saved differently from what their cell said.

    "frank herbert" saved as "Frank Herbert" is a fix, and so is "€18,90" saved as 18.9, but
    "18.90" saved as 18.9 is not. Empty cells that got a default are not fixes either.

    Args:
        cells: The cells of one row, as typed (from rename_columns()).
        record: The record made from that row.
    """
    return [
        FIELDS[name]
        for name, raw in cells.items()
        if raw.strip() and FIELDS[name] in record and _changed(raw, record[FIELDS[name]])
    ]


def _changed(raw: str, value: object) -> bool:
    """Return True when the saved value is not what the cell said.

    Args:
        raw: The cell as typed.
        value: The value saved in the record.
    """
    if isinstance(value, bool):  # a yes/no cell is read, not fixed
        return False
    if isinstance(value, float):
        return not (PLAIN_NUMBER.fullmatch(raw) and float(raw) == value)
    return raw != str(value)


def duplicate_key(record: dict[str, object]) -> tuple[object, ...]:
    """Return what makes two records the same stock line, ignoring upper and lower case.

    That is the kind, the title, the author and the ISBN, plus the condition of a used book
    and whether a collector book is signed (docs/record-format.md).

    Args:
        record: A record in the format of docs/record-format.md.
    """
    return (
        record["kind"],
        str(record["title"]).casefold(),
        str(record["author"]).casefold(),
        record["isbn"],
        record.get("condition"),
        record.get("signed"),
    )


def clean_rows(
    rows: list[dict[str, str]],
    existing: list[dict[str, object]],
    today: date,
) -> CleaningReport:
    """Clean every row of a CSV file and return the records to add, with the cleaning report.

    A row is rejected with the validator's message when a value is wrong, and removed as a
    duplicate when the shop or an earlier row already has the same stock line. Empty rows,
    which spreadsheets often leave at the end, are skipped.

    Args:
        rows: The rows of the file, as storage.read_csv() returns them.
        existing: The records already in the shop.
        today: The arrival date of rows that have none.

    Raises:
        ValueError: If a column the tool needs is missing.
    """
    if not rows:
        return CleaningReport()
    report = CleaningReport(ignored_columns=check_columns(list(rows[0])))
    seen = {duplicate_key(record): f"in the shop as #{record['id']}" for record in existing}
    for line, row in enumerate(rows, start=2):  # line 1 of the file holds the column names
        cells = rename_columns(row)
        if not any(value.strip() for value in cells.values()):
            continue
        report.rows_read += 1
        try:
            record = record_from_text(tidy_cells(cells), today)
        except ValueError as error:
            report.rejected.append((line, str(error)))
            continue
        key = duplicate_key(record)
        if key in seen:
            report.duplicates.append((line, f"{record['title']} is already {seen[key]}"))
            continue
        seen[key] = f"on line {line}"
        fixed = fixed_fields(cells, record)
        if fixed:
            report.fixed_rows += 1
            report.fixes.update(fixed)
        report.records.append(record)
    return report

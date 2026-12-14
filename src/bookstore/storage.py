"""Everything that touches files: the JSON data file, CSV exports and imports, backups and undo.

Owner: Jack. No other module in src/ opens a file. Paths are relative to the folder the
tool runs from (the project root), as in the course examples.
"""

import codecs
import csv
import io
import json
import shutil
from collections import Counter
from datetime import datetime
from pathlib import Path

from bookstore.models import Book

DATA_FILE = Path("data/records.json")
BACKUP_DIR = Path("data/backups")
EXPORT_DIR = Path("exports")
UNDO_FILE = Path("data/undo.json")
# Excel's "CSV UTF-8" starts with a byte order mark that "utf-8-sig" removes; older Excel
# versions save in Windows-1252 instead.
CSV_ENCODINGS = ("utf-8-sig", "cp1252")
CSV_DELIMITERS = ",;\t"
# Excel's "Unicode text" is UTF-16, and starts with one of these marks.
UTF_16_MARKS = (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
# A spreadsheet runs a text cell that starts with one of these as a formula.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")
DATA_ERRORS = (ValueError, KeyError, TypeError, RecursionError)


def load_books() -> list[Book]:
    """Load every book from DATA_FILE.

    A missing file means an empty shop and returns []. A corrupted file must never be
    overwritten, so it raises instead, and main.py stops before saving anything.

    Raises:
        ValueError: If the file is not valid JSON or a record is broken; the message
            names the file, says what is wrong and points to BACKUP_DIR and undo.
    """
    if not DATA_FILE.exists():
        return []
    try:
        return books_from_records(_read_json(DATA_FILE))
    except DATA_ERRORS as exc:
        raise ValueError(
            f"Corrupted data in {DATA_FILE} ({_reason(exc)}). Check {BACKUP_DIR} for backups, "
            "or use undo to go back to the books before the last change."
        ) from exc


def books_from_records(records: object) -> list[Book]:
    """Turn the records of a data file into books, and check that every id is used once.

    Two records with the same id would otherwise become one book, and the other would be
    lost at the next save.

    Args:
        records: The content of a data file: a list of records.

    Raises:
        ValueError: If it is not a list, a record is broken, or an id is not a whole
            number of 1 or more or is used twice.
    """
    if not isinstance(records, list):
        raise ValueError("it should be a list of books")
    books = []
    for number, record in enumerate(records, start=1):
        try:
            books.append(Book.from_dict(record))
        except DATA_ERRORS as exc:
            raise ValueError(f"book {number} in the list: {_reason(exc)}") from exc
    ids = [book.book_id for book in books]
    if any(isinstance(book_id, bool) or not isinstance(book_id, int) for book_id in ids):
        raise ValueError("every id must be a whole number")
    repeated = [book_id for book_id, number in Counter(ids).items() if number > 1]
    if repeated:
        raise ValueError(f"more than one book has the id {repeated[0]}")
    return books


def _reason(error: BaseException) -> str:
    """Return in a few words why records could not be read.

    Args:
        error: What reading them raised.
    """
    if isinstance(error, KeyError):
        return f"a book has no {error.args[0]!r} field"
    if isinstance(error, RecursionError):
        return "lists nested too deeply"
    return str(error).rstrip(".")


def save_books(books: list[Book], *, change: str) -> None:
    """Write every book to DATA_FILE as JSON, after keeping the books as they were for undo.

    Args:
        books: Every book in the shop, not only the ones that changed.
        change: What changed, for example "Added #37: Rayuela"; the undo command shows it.
    """
    before = _read_json(DATA_FILE) if DATA_FILE.exists() else []
    _write_json(UNDO_FILE, {"change": change, "records": before})
    _write_json(DATA_FILE, [book.to_dict() for book in books])


def undo() -> str:
    """Put the books back as they were before the last change, and return what it was.

    Only the last change can be undone, once: the undo copy is deleted after it is used.
    The copy is checked first, so a broken one can never replace the data file.

    Raises:
        FileNotFoundError: If there is nothing to undo.
        ValueError: If the undo copy is broken; the data file is then left as it is.
    """
    if not UNDO_FILE.exists():
        raise FileNotFoundError(
            "Nothing to undo: the last change was already undone, or nothing was changed yet."
        )
    try:
        saved = _read_json(UNDO_FILE)
        change, records = str(saved["change"]), saved["records"]
        books_from_records(records)
    except DATA_ERRORS as exc:
        raise ValueError(
            f"The undo copy {UNDO_FILE} is broken ({_reason(exc)}): nothing was undone."
        ) from exc
    _write_json(DATA_FILE, records)
    UNDO_FILE.unlink()
    return change


def _read_json(file: Path) -> object:
    """Return the content of a JSON file, also when an editor saved it with a byte order mark.

    Args:
        file: The file to read.

    Raises:
        ValueError: If the file is not valid JSON.
    """
    with file.open("r", encoding="utf-8-sig") as f:
        return json.load(f)


def _write_json(file: Path, content: object) -> None:
    """Write content to a JSON file, creating its folder if needed.

    The content goes to a temporary file first, which then replaces the file in one step:
    if the program is stopped halfway, the old file is still whole. json.dumps() builds the
    text in one go, about five times faster than json.dump() writing it piece by piece.

    Args:
        file: The file to write; it is replaced if it exists.
        content: Lists, dicts and plain values that json can write.
    """
    text = json.dumps(content, indent=2, ensure_ascii=False)
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_name(f"{file.name}.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(file)


def export_csv(rows: list[dict[str, object]], name: str) -> Path:
    """Write rows with csv.DictWriter to EXPORT_DIR/<name>_<YYYYmmdd_HHMMSS>.csv.

    Text that a spreadsheet would run as a formula, such as a title starting with "=",
    gets a ' in front, so opening the file in Excel can never run it.

    Args:
        rows: Flat dicts that all have the same keys, such as a report's rows.
        name: The start of the file name, for example "valuation".

    Returns:
        The path of the new file.

    Raises:
        ValueError: If there are no rows to export.
    """
    if not rows:
        raise ValueError("No rows to export")
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file = EXPORT_DIR / f"{name}_{timestamp}.csv"
    with file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows({key: _safe_cell(value) for key, value in row.items()} for row in rows)
    return file


def _safe_cell(value: object) -> object:
    """Return the value, with a ' in front if it is text that a spreadsheet would run.

    Args:
        value: One cell of an exported row.
    """
    if isinstance(value, str) and value.startswith(FORMULA_STARTS):
        return f"'{value}"
    return value


def read_csv(file: Path) -> list[dict[str, str]]:
    """Read every row of a CSV file with csv.DictReader, as column name -> cell text.

    It reads what spreadsheets save: UTF-8 with or without the mark Excel puts first,
    Windows-1252 from older Excel versions, UTF-16 from Excel's "Unicode text", and ";" or
    a tab between cells instead of ",", including Excel's "sep=;" first line. Missing cells
    are read as "", and cells beyond the last column are left out.

    Args:
        file: The CSV file, with the column names on its first line.

    Raises:
        FileNotFoundError: If there is no such file.
        ValueError: If the file is empty, is not text, or is not valid CSV.
    """
    if not file.is_file():
        raise FileNotFoundError(f"No CSV file at {file}")
    delimiter, text = _split_delimiter(_read_text(file))
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    try:
        if not reader.fieldnames:
            raise ValueError(f"{file} is empty: its first line must name the columns.")
        return [
            {column: value or "" for column, value in row.items() if column is not None}
            for row in reader
        ]
    except csv.Error as exc:
        raise ValueError(
            f"{file} is not valid CSV near line {reader.line_num} ({exc}): "
            "look for a quote that is never closed."
        ) from exc


def _split_delimiter(text: str) -> tuple[str, str]:
    """Return the character between the cells, and the text without Excel's "sep=" line.

    The delimiter is the one of CSV_DELIMITERS used most on the first line.

    Args:
        text: The whole file.
    """
    first_line, _, rest = text.partition("\n")
    first_line = first_line.strip()
    if first_line.lower().startswith("sep=") and len(first_line) == len("sep=") + 1:
        return first_line[-1], rest
    return max(CSV_DELIMITERS, key=first_line.count), text


def _read_text(file: Path) -> str:
    """Return the text of a file in the first encoding that can read it.

    Args:
        file: The file to read.

    Raises:
        ValueError: If no encoding can read it, for example because it is not a CSV file.
    """
    data = file.read_bytes()
    encodings = ("utf-16",) if data.startswith(UTF_16_MARKS) else CSV_ENCODINGS
    for encoding in encodings:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"{file} is not a text file: save it from the spreadsheet as CSV UTF-8.")


def backup() -> Path:
    """Copy DATA_FILE to BACKUP_DIR/records_<YYYYmmdd_HHMMSS>.json.

    Returns:
        The path of the new copy.

    Raises:
        FileNotFoundError: If there is no data file to back up yet.
    """
    if not DATA_FILE.exists():
        raise FileNotFoundError("No data file to back up")
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file = BACKUP_DIR / f"records_{timestamp}.json"
    shutil.copy2(DATA_FILE, file)
    return file

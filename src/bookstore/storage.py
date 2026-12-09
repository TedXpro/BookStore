"""Everything that touches files: the JSON data file, CSV exports and imports, backups and undo.

Owner: Jack. No other module in src/ opens a file. Paths are relative to the folder the
tool runs from (the project root), as in the course examples.
"""

import csv
import io
import json
import shutil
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


def load_books() -> list[Book]:
    """Load every book from DATA_FILE.

    A missing file means an empty shop and returns []. A corrupted file must never be
    overwritten, so it raises instead, and main.py stops before saving anything.

    Raises:
        ValueError: If the file is not valid JSON or a record is broken; the message
            names the file and points to BACKUP_DIR.
    """
    if not DATA_FILE.exists():
        return []
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            records = json.load(f)
        if not isinstance(records, list):
            raise ValueError("Expected a list of book records")
        return [Book.from_dict(record) for record in records]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"Corrupted data in {DATA_FILE}. Check {BACKUP_DIR} for backups.") from exc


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
        change, records = saved["change"], saved["records"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"The undo copy {UNDO_FILE} is broken: nothing was undone.") from exc
    _write_json(DATA_FILE, records)
    UNDO_FILE.unlink()
    return change


def _read_json(file: Path) -> object:
    """Return the content of a JSON file.

    Args:
        file: The file to read.

    Raises:
        ValueError: If the file is not valid JSON.
    """
    with file.open("r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(file: Path, content: object) -> None:
    """Write content to a JSON file, creating its folder if needed.

    Args:
        file: The file to write; it is replaced if it exists.
        content: Lists, dicts and plain values that json can write.
    """
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("w", encoding="utf-8") as f:
        json.dump(content, f, indent=2, ensure_ascii=False)


def export_csv(rows: list[dict[str, object]], name: str) -> Path:
    """Write rows with csv.DictWriter to EXPORT_DIR/<name>_<YYYYmmdd_HHMMSS>.csv.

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
        writer.writerows(rows)
    return file


def read_csv(file: Path) -> list[dict[str, str]]:
    """Read every row of a CSV file with csv.DictReader, as column name -> cell text.

    It reads what spreadsheets save: UTF-8 with or without the mark Excel puts first,
    Windows-1252 from older Excel versions, and ";" between cells, as Excel uses where the
    comma is the decimal mark. Missing cells are read as "", and cells beyond the last
    column are left out.

    Args:
        file: The CSV file, with the column names on its first line.

    Raises:
        FileNotFoundError: If there is no such file.
        ValueError: If the file is empty or is not text.
    """
    if not file.is_file():
        raise FileNotFoundError(f"No CSV file at {file}")
    text = _read_text(file)
    first_line = text.partition("\n")[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError(f"{file} is empty: its first line must name the columns.")
    return [
        {column: value or "" for column, value in row.items() if column is not None}
        for row in reader
    ]


def _read_text(file: Path) -> str:
    """Return the text of a file, trying each of CSV_ENCODINGS in turn.

    Args:
        file: The file to read.

    Raises:
        ValueError: If no encoding can read it, for example because it is not a CSV file.
    """
    for encoding in CSV_ENCODINGS:
        try:
            with file.open("r", encoding=encoding, newline="") as f:
                return f.read()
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

"""Everything that touches files: the JSON data file, CSV exports and backups.

Owner: Jack. No other module in src/ opens a file. Paths are relative to the folder the
tool runs from (the project root), as in the course examples.
"""

import csv
import json
import shutil
from datetime import datetime
from pathlib import Path

from bookstore.models import Book

DATA_FILE = Path("data/records.json")
BACKUP_DIR = Path("data/backups")
EXPORT_DIR = Path("exports")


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


def save_books(books: list[Book]) -> None:
    """Write every book to DATA_FILE as JSON, creating the folder if needed.

    Args:
        books: Every book in the shop, not only the ones that changed.
    """
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    records = [book.to_dict() for book in books]
    with DATA_FILE.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)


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

"""Display helpers: turn books and report rows into text for the terminal and rows for CSV.

Owner: Yohannes. Every function returns a value and none of them prints: main.py and
shell.py print what they return, so the layout can be tested without capturing the output.
Colours are plain ANSI codes, used only when the output is a terminal and NO_COLOR is not
set, so files, pipes and tests always get plain text.
"""

import ctypes
import functools
import os
import sys
from collections import Counter
from datetime import date
from typing import TextIO

from bookstore.cleaning import CleaningReport
from bookstore.models import Book

COLUMN_GAP = "  "
DECIMALS = 2
# Labels that are not just the field name with spaces and a capital letter.
LABELS = {"id": "ID", "isbn": "ISBN"}
# ANSI codes: the terminal shows the text between "\033[<code>m" and "\033[0m" in that style.
STYLES = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "cyan": "36"}
# Windows console API values used to switch ANSI codes on (see _windows_console_ready).
STD_OUTPUT_HANDLE = -11
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004


def error_message(error: Exception) -> str:
    """Return an error as the one line the user sees after "Error: ".

    The tool's own errors carry their message as their first argument, without the quotes
    that str() adds to a KeyError. Errors from the operating system, such as a read-only or
    locked file, carry an error number instead, so the line names the file and the problem.

    Args:
        error: A ValueError, KeyError or OSError raised while running a command.
    """
    if isinstance(error, OSError) and error.filename is not None:
        hint = ""
        if isinstance(error, PermissionError):
            hint = " Close any program that has it open, and check that it is not read-only."
        return f"Cannot use {error.filename}: {error.strerror}.{hint}"
    return str(error.args[0]) if error.args else type(error).__name__


def label(key: str) -> str:
    """Return the label shown for a field: "retail_value" becomes "Retail value".

    Args:
        key: A field name, such as a key of to_dict() or of a report row.
    """
    return LABELS.get(key, key.replace("_", " ").capitalize())


def format_value(value: object) -> str:
    """Return a value as text: floats with 2 decimals, None as "-", booleans as yes or no.

    Args:
        value: A field of a book or a value from a report row.
    """
    if value is None:
        return "-"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float):
        return f"{value:.{DECIMALS}f}"
    return str(value)


def is_number(value: object) -> bool:
    """Return True for ints and floats, which tables align to the right; booleans are not numbers.

    Args:
        value: A value from a report row.
    """
    return isinstance(value, int | float) and not isinstance(value, bool)


def count(number: int, word: str, plural: str | None = None) -> str:
    """Return a number with its word in the singular or the plural: "1 book", "36 books".

    Args:
        number: How many.
        word: The word in the singular.
        plural: The plural when it is not just the word with an "s", such as "copies".
    """
    return f"{number} {word}" if number == 1 else f"{number} {plural or word + 's'}"


def format_books(books: list[Book]) -> str:
    """Return one line per book followed by the total, or a message when there are none.

    Args:
        books: The books to show, already filtered and in order.
    """
    if not books:
        return "No books found."
    lines = [str(book) for book in books]
    lines.append(f"Total: {len(books)}")
    return "\n".join(lines)


def format_book_details(book: Book, today: date) -> str:
    """Return every field of one book, one per line, then its price, its sales and its alerts.

    Args:
        book: The book to show.
        today: The date its alerts are checked against.
    """
    details = {label(key): value for key, value in book.to_dict().items() if key != "sales"}
    details["Selling price"] = book.selling_price()
    details["Units sold"] = book.units_sold()
    details["Last sold"] = book.last_sold_on()
    details["Alerts"] = ", ".join(book.alerts(today)) or "none"
    width = max(len(name) for name in details)
    return "\n".join(
        f"{name.ljust(width)}  {format_value(value)}" for name, value in details.items()
    )


def format_status(books: list[Book], alert_rows: list[dict[str, object]]) -> str:
    """Return the shop in one line, for the welcome of the shell: books, copies and alerts.

    Args:
        books: Every book in the shop.
        alert_rows: The rows of reports.action_alerts(), one per alert.
    """
    if not books:
        return 'No books yet: type "add", or copy data/sample.json to data/records.json.'
    copies = sum(book.quantity for book in books)
    status = f"{count(len(books), 'book')}, {count(copies, 'copy', 'copies')} in stock."
    if not alert_rows:
        return f"{status} No alerts."
    alerts = Counter(str(row["alert"]) for row in alert_rows)
    details = ", ".join(f"{number} {alert}" for alert, number in alerts.items())
    return f'{status} {count(len(alert_rows), "alert")}: {details} (type "report alerts").'


def book_rows(books: list[Book]) -> list[dict[str, object]]:
    """Return the books as flat rows that all have the same columns, ready for a CSV file.

    Each row has the fields of to_dict() except the sales history, then the selling price
    and the copies sold so far, always as the last two columns. A field that a kind does not
    have, such as "condition" for a new book, is None in that row.

    Args:
        books: The books to export.
    """
    records = [
        {key: value for key, value in book.to_dict().items() if key != "sales"} for book in books
    ]
    # dict.fromkeys keeps every column once, in the order it first appears.
    columns = list(dict.fromkeys(key for record in records for key in record))
    return [
        {column: record.get(column) for column in columns}
        | {"selling_price": book.selling_price(), "units_sold": book.units_sold()}
        for record, book in zip(records, books, strict=True)
    ]


def format_table(rows: list[dict[str, object]]) -> str:
    """Return report rows as an aligned table: a header, a dashed line, then one line per row.

    Text columns are aligned to the left and number columns to the right, as in a
    spreadsheet. Column names come from the row keys: "retail_value" becomes "Retail value".

    Args:
        rows: Flat dicts that all have the same keys, such as the rows of a report.
    """
    if not rows:
        return "Nothing to report."
    keys = list(rows[0])
    headers = [label(key) for key in keys]
    cells = [[format_value(row[key]) for key in keys] for row in rows]
    right_aligned = [all(is_number(row[key]) for row in rows) for key in keys]
    widths = [
        max(len(header), *(len(line[column]) for line in cells))
        for column, header in enumerate(headers)
    ]
    lines = [_format_line(headers, widths, right_aligned)]
    lines.append("-" * (sum(widths) + len(COLUMN_GAP) * (len(widths) - 1)))
    lines.extend(_format_line(line, widths, right_aligned) for line in cells)
    return "\n".join(lines)


def format_cleaning_report(report: CleaningReport) -> str:
    """Return the cleaning report of an import: rows read, fixed, rejected and removed.

    Rejected rows and duplicates are listed with their line in the CSV file and the reason,
    so the owner can correct the spreadsheet and import it again.

    Args:
        report: What cleaning.clean_rows() did with each row of the file.
    """
    lines = [
        f"Read {count(report.rows_read, 'row')}: {len(report.records)} to add, "
        f"{len(report.rejected)} rejected, {count(len(report.duplicates), 'duplicate')} removed."
    ]
    if report.fixes:
        fixes = ", ".join(
            f"{label(name)} ({number})" for name, number in report.fixes.most_common()
        )
        lines.append(f"Fixed {report.fixed_rows} of the rows to add: {fixes}.")
    lines += _listed("Rejected", report.rejected)
    lines += _listed("Duplicates removed", report.duplicates)
    if report.ignored_columns:
        lines.append(f"Ignored columns: {', '.join(report.ignored_columns)}.")
    return "\n".join(lines)


def _listed(title: str, items: list[tuple[int, str]]) -> list[str]:
    """Return a title, then one indented line per item with its line in the file.

    Args:
        title: What the items are, such as "Rejected".
        items: (line in the file, reason) pairs; none gives no lines at all.
    """
    if not items:
        return []
    return [f"{title}:", *(f"  line {line}: {reason}" for line, reason in items)]


def _format_line(texts: list[str], widths: list[int], right_aligned: list[bool]) -> str:
    """Return one line of a table, each cell padded to the width of its column.

    Args:
        texts: The cells of the line, already turned into text.
        widths: The width of each column.
        right_aligned: For each column, True to align it to the right.
    """
    padded = [
        text.rjust(width) if right else text.ljust(width)
        for text, width, right in zip(texts, widths, right_aligned, strict=True)
    ]
    return COLUMN_GAP.join(padded).rstrip()


def paint(text: str, style: str, enabled: bool) -> str:
    """Return the text wrapped in the ANSI codes of a style, or unchanged when not enabled.

    Args:
        text: The text to colour.
        style: A key of STYLES, such as "red".
        enabled: False to return the text as it is.
    """
    if not enabled:
        return text
    return f"\033[{STYLES[style]}m{text}\033[0m"


def colour_enabled(stream: TextIO) -> bool:
    """Return True when text written to this stream should be coloured.

    Colours are off when the NO_COLOR environment variable is set (a common convention),
    when the stream is not a terminal (a file, a pipe, the tests), and on a Windows console
    that cannot show them.

    Args:
        stream: Where the text will be written, such as sys.stdout.
    """
    if "NO_COLOR" in os.environ:
        return False
    is_terminal = getattr(stream, "isatty", None)
    if is_terminal is None or not is_terminal():
        return False
    return _windows_console_ready()


def styled(text: str, style: str, stream: TextIO | None = None) -> str:
    """Return the text in a style when its stream shows colours, plain text otherwise.

    Args:
        text: The text to colour.
        style: A key of STYLES, such as "green".
        stream: Where the text will be printed; None means sys.stdout.
    """
    return paint(text, style, colour_enabled(stream or sys.stdout))


@functools.cache
def _windows_console_ready() -> bool:
    """Switch on ANSI codes in the Windows console, once, and return True if it worked.

    Windows Terminal shows ANSI colours already; the classic console needs this switch.
    Everywhere else ANSI codes always work.
    """
    if sys.platform != "win32":
        return True
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
    mode = ctypes.c_ulong()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return False
    return bool(kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING))

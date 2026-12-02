"""Display helpers: turn books and report rows into text for the terminal and rows for CSV.

Owner: Yohannes. Every function returns a value and none of them prints: main.py prints
what they return, so the layout can be tested without capturing the output.
"""

from datetime import date

from bookstore.models import Book

COLUMN_GAP = "  "
DECIMALS = 2
# Labels that are not just the field name with spaces and a capital letter.
LABELS = {"id": "ID", "isbn": "ISBN"}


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


def book_rows(books: list[Book]) -> list[dict[str, object]]:
    """Return the books as flat rows that all have the same columns, ready for a CSV file.

    Each row has the fields of to_dict() except the sales history, then the selling price
    and the copies sold so far. A field that a kind does not have, such as "condition" for
    a new book, is None in that row.

    Args:
        books: The books to export.
    """
    records = [
        {key: value for key, value in book.to_dict().items() if key != "sales"}
        | {"selling_price": book.selling_price(), "units_sold": book.units_sold()}
        for book in books
    ]
    # dict.fromkeys keeps every column once, in the order it first appears.
    columns = list(dict.fromkeys(key for record in records for key in record))
    return [{column: record.get(column) for column in columns} for record in records]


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

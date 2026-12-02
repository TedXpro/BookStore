"""The three reports. Each one takes the books and returns rows; none of them prints.

Owner: Vinsensius. A row is a flat dict such as {"kind": "used", "genre": "fiction",
"copies": 12}. Every row of a report has the same keys, so main.py can print any report
as a table and storage.export_csv() can write it with no extra code.
"""

from datetime import date, timedelta

from bookstore.models import Book

BESTSELLER = "bestseller"
DEAD_STOCK = "dead stock"


def valuation(books: list[Book]) -> list[dict[str, object]]:
    """Inventory valuation and profit margin, one row per kind and genre.

    Build a nested dict first (kind -> genre -> totals), then flatten it into rows.

    Columns: kind, genre, copies, cost_value, retail_value, margin_percent.

    Args:
        books: Every book in the shop.
    """
    raise NotImplementedError


def action_alerts(books: list[Book], today: date) -> list[dict[str, object]]:
    """Restock, clearance and high-value alerts, one row per alert.

    Calls book.alerts(today) on every book, so each kind decides its own alerts.

    Columns: id, title, kind, alert.

    Args:
        books: Every book in the shop.
        today: The date the alerts are checked against.

    Returns:
        The rows in the order of the books; an empty list when no book needs an action.
    """
    return [
        {"id": book.book_id, "title": book.title, "kind": book.kind, "alert": alert}
        for book in books
        for alert in book.alerts(today)
    ]


def _ranked_rows(group: str, books_and_units: list[tuple[Book, int]]) -> list[dict[str, object]]:
    """Number already-ordered books from 1 and turn each one into a ranking row.

    Args:
        group: BESTSELLER or DEAD_STOCK.
        books_and_units: Each book with the copies it sold in the period, best first.
    """
    return [
        {
            "group": group,
            "rank": rank,
            "id": book.book_id,
            "title": book.title,
            "units_sold": units,
        }
        for rank, (book, units) in enumerate(books_and_units, start=1)
    ]


def ranking(
    books: list[Book],
    today: date,
    *,
    days: int = 90,
    top: int = 5,
) -> list[dict[str, object]]:
    """Bestsellers vs. dead stock over the last `days` days.

    Bestsellers are the `top` books by copies sold in the period. Dead stock is every
    book with copies in stock that sold nothing in the period.

    Columns: group ("bestseller" or "dead stock"), rank, id, title, units_sold.

    Args:
        books: Every book in the shop.
        today: The last day of the period.
        days: The length of the period.
        top: How many bestsellers to list.

    Returns:
        The bestsellers (most copies sold first, ties by title), then the dead stock
        (most copies in stock first, ties by title), each group ranked from 1. A book that
        sold nothing is never a bestseller, so there can be fewer than `top`.

    Raises:
        ValueError: If days or top is less than 1.
    """
    if days < 1 or top < 1:
        raise ValueError(f"days and top must be at least 1, got days={days} and top={top}")
    first_day = today - timedelta(days=days - 1)
    units_in_period = [book.units_sold(first_day) for book in books]
    books_and_units = list(zip(books, units_in_period, strict=True))
    bestsellers = sorted(
        [(book, units) for book, units in books_and_units if units > 0],
        key=lambda pair: (-pair[1], pair[0].title),
    )[:top]
    dead_stock = sorted(
        [(book, units) for book, units in books_and_units if units == 0 and book.quantity > 0],
        key=lambda pair: (-pair[0].quantity, pair[0].title),
    )
    return _ranked_rows(BESTSELLER, bestsellers) + _ranked_rows(DEAD_STOCK, dead_stock)

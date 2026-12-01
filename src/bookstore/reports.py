"""The three reports. Each one takes the books and returns rows; none of them prints.

Owner: Vinsensius. A row is a flat dict such as {"kind": "used", "genre": "fiction",
"copies": 12}. Every row of a report has the same keys, so main.py can print any report
as a table and storage.export_csv() can write it with no extra code.
"""

from datetime import date

from bookstore.models import Book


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
    """
    raise NotImplementedError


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
    """
    raise NotImplementedError

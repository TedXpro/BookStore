"""The three reports. Each one takes the books and returns rows; none of them prints.

Owner: Vinsensius. A row is a flat dict such as {"kind": "used", "genre": "fiction",
"copies": 12}. Every row of a report has the same keys, so main.py can print any report
as a table and storage.export_csv() can write it with no extra code.
"""

from datetime import date

from bookstore.models import Book

MONEY_DECIMALS = 2


def _totals_by_kind_and_genre(books: list[Book]) -> dict[str, dict[str, dict[str, float]]]:
    """Add up the copies, cost value and retail value of the books, by kind then genre.

    Args:
        books: Every book in the shop.

    Returns:
        A nested dict such as {"used": {"fiction": {"copies": 3, "cost_value": 13.0,
        "retail_value": 36.0}}}.
    """
    totals: dict[str, dict[str, dict[str, float]]] = {}
    for book in books:
        genre_totals = totals.setdefault(book.kind, {}).setdefault(
            book.genre, {"copies": 0, "cost_value": 0.0, "retail_value": 0.0}
        )
        genre_totals["copies"] += book.quantity
        genre_totals["cost_value"] += book.quantity * book.cost_price
        genre_totals["retail_value"] += book.stock_value()
    return totals


def _valuation_row(kind: str, genre: str, totals: dict[str, float]) -> dict[str, object]:
    """Turn the totals of one kind and genre into a report row.

    A group with nothing in stock has no retail value, so its margin is 0.0 instead of
    the ValueError that Book.margin_percent() raises for a price of 0.

    Args:
        kind: The kind of book, for example "used".
        genre: The genre, for example "fiction".
        totals: The "copies", "cost_value" and "retail_value" of the group.
    """
    cost_value = round(totals["cost_value"], MONEY_DECIMALS)
    retail_value = round(totals["retail_value"], MONEY_DECIMALS)
    has_stock_value = retail_value > 0
    margin = Book.margin_percent(cost_value, retail_value) if has_stock_value else 0.0
    return {
        "kind": kind,
        "genre": genre,
        "copies": totals["copies"],
        "cost_value": cost_value,
        "retail_value": retail_value,
        "margin_percent": round(margin, MONEY_DECIMALS),
    }


def valuation(books: list[Book]) -> list[dict[str, object]]:
    """Inventory valuation and profit margin, one row per kind and genre.

    Build a nested dict first (kind -> genre -> totals), then flatten it into rows.

    Columns: kind, genre, copies, cost_value, retail_value, margin_percent.

    Args:
        books: Every book in the shop.

    Returns:
        The rows sorted by kind, then genre; an empty list when there are no books.
    """
    totals = _totals_by_kind_and_genre(books)
    rows = [
        _valuation_row(kind, genre, genre_totals)
        for kind, genres in totals.items()
        for genre, genre_totals in genres.items()
    ]
    return sorted(rows, key=lambda row: (row["kind"], row["genre"]))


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

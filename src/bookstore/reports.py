"""The three reports. Each one takes the books and returns rows; none of them prints.

Owner: Vinsensius. A row is a flat dict such as {"kind": "used", "genre": "fiction",
"copies": 12}. Every row of a report has the same keys, so main.py can print any report
as a table and storage.export_csv() can write it with no extra code.

Two summaries read those rows and are printed under the table: margin_statistics() for the
valuation and units_sold_chart() for the ranking. They are not rows, so exports stay the same.
"""

from datetime import date, timedelta
from statistics import mean, median

from bookstore.models import Book

BESTSELLER = "bestseller"
DEAD_STOCK = "dead stock"
MONEY_DECIMALS = 2
BAR = "█"
BAR_WIDTH = 30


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


def margin_statistics(valuation_rows: list[dict[str, object]]) -> dict[str, float] | None:
    """Median and mean profit margin of the kinds and genres that have copies in stock.

    A group with no copies is left out: its margin of 0.0 means "nothing in stock", not
    "no profit", and it would pull both numbers down.

    Args:
        valuation_rows: The rows returned by valuation().

    Returns:
        {"median": ..., "mean": ...} in percent, rounded to 2 decimals, or None when no
        group has copies in stock.
    """
    margins = [row["margin_percent"] for row in valuation_rows if row["copies"] > 0]
    if not margins:
        return None
    return {
        "median": round(median(margins), MONEY_DECIMALS),
        "mean": round(mean(margins), MONEY_DECIMALS),
    }


def units_sold_chart(ranking_rows: list[dict[str, object]], *, width: int = BAR_WIDTH) -> str:
    """Draw the bestsellers' copies sold as a text bar chart, one line per book.

    The best seller gets a bar of `width` blocks and the others are scaled to it; a book
    that sold anything always gets at least one block. Dead stock sold nothing, so it is
    not drawn.

    Args:
        ranking_rows: The rows returned by ranking().
        width: The length of the longest bar, in blocks.

    Returns:
        Lines such as "Dune     ██████████ 19", or "" when there are no bestsellers.

    Raises:
        ValueError: If width is less than 1.
    """
    if width < 1:
        raise ValueError(f"width must be at least 1, got {width}")
    bestsellers = [row for row in ranking_rows if row["group"] == BESTSELLER]
    if not bestsellers:
        return ""
    most_sold = max(row["units_sold"] for row in bestsellers)
    title_width = max(len(row["title"]) for row in bestsellers)
    return "\n".join(
        f"{row['title'].ljust(title_width)}  "
        f"{BAR * max(1, round(row['units_sold'] / most_sold * width))} {row['units_sold']}"
        for row in bestsellers
    )

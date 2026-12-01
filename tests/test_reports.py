"""Tests for reports.py (owner: Vinsensius).

These examples show what the reports must do. Remove each skip mark once the report and
the models it needs are implemented, then keep adding tests.
"""

from datetime import timedelta

import pytest

from bookstore.models import Book
from bookstore.reports import action_alerts, ranking, valuation

needs_models = pytest.mark.skip(reason="models.py is not implemented yet (issues #3 and #11)")
needs_report = pytest.mark.skip(reason="this report is not implemented yet")


def make_books(records):
    return [Book.from_dict(record) for record in records]


class FakeSellingBook:
    """Stands in for a real book until models.py exists: only what the alerts and ranking read."""

    def __init__(self, *, book_id, title, kind="new", quantity=1, alerts=(), sold_on=()):
        self.book_id = book_id
        self.title = title
        self.kind = kind
        self.quantity = quantity
        self._alerts = list(alerts)
        self._sold_on = list(sold_on)
        self.alerts_checked_on = None

    def alerts(self, today):
        self.alerts_checked_on = today
        return self._alerts

    def units_sold(self, since=None):
        return sum(1 for day in self._sold_on if since is None or day >= since)


def test_alerts_have_one_row_per_alert_of_every_book(today):
    books = [
        FakeSellingBook(book_id=1, title="Dune", alerts=["restock"]),
        FakeSellingBook(book_id=2, title="Emma", kind="used"),
        FakeSellingBook(book_id=3, title="Ficciones", kind="collector", alerts=["a", "b"]),
    ]
    assert action_alerts(books, today) == [
        {"id": 1, "title": "Dune", "kind": "new", "alert": "restock"},
        {"id": 3, "title": "Ficciones", "kind": "collector", "alert": "a"},
        {"id": 3, "title": "Ficciones", "kind": "collector", "alert": "b"},
    ]


def test_alerts_are_checked_against_the_given_day(today):
    book = FakeSellingBook(book_id=1, title="Dune")
    action_alerts([book], today)
    assert book.alerts_checked_on == today


def test_alerts_of_an_empty_shop_are_empty(today):
    assert action_alerts([], today) == []


def test_ranking_lists_bestsellers_by_copies_sold_then_title(today):
    books = [
        FakeSellingBook(book_id=1, title="Dune", sold_on=[today]),
        FakeSellingBook(book_id=2, title="Emma", sold_on=[today, today]),
        FakeSellingBook(book_id=3, title="Beloved", sold_on=[today]),
    ]
    rows = ranking(books, today)
    assert [(row["rank"], row["title"], row["units_sold"]) for row in rows] == [
        (1, "Emma", 2),
        (2, "Beloved", 1),
        (3, "Dune", 1),
    ]
    assert {row["group"] for row in rows} == {"bestseller"}


def test_ranking_keeps_only_the_top_bestsellers(today):
    books = [FakeSellingBook(book_id=i, title=f"Book {i}", sold_on=[today]) for i in range(1, 8)]
    bestsellers = [row for row in ranking(books, today, top=3) if row["group"] == "bestseller"]
    assert [row["rank"] for row in bestsellers] == [1, 2, 3]


def test_ranking_counts_only_sales_in_the_period(today):
    first_day = today - timedelta(days=29)
    books = [
        FakeSellingBook(book_id=1, title="On the first day", sold_on=[first_day]),
        FakeSellingBook(book_id=2, title="The day before", sold_on=[first_day - timedelta(days=1)]),
    ]
    rows = ranking(books, today, days=30)
    assert [(row["group"], row["title"]) for row in rows] == [
        ("bestseller", "On the first day"),
        ("dead stock", "The day before"),
    ]


def test_dead_stock_is_in_stock_and_unsold_most_copies_first(today):
    books = [
        FakeSellingBook(book_id=1, title="Dune", quantity=2),
        FakeSellingBook(book_id=2, title="Emma", quantity=5),
        FakeSellingBook(book_id=3, title="Sold out", quantity=0),
    ]
    rows = ranking(books, today)
    assert [(row["group"], row["rank"], row["title"], row["units_sold"]) for row in rows] == [
        ("dead stock", 1, "Emma", 0),
        ("dead stock", 2, "Dune", 0),
    ]


def test_ranking_of_an_empty_shop_is_empty(today):
    assert ranking([], today) == []


@pytest.mark.parametrize(("days", "top"), [(0, 5), (90, 0), (-1, 5), (90, -3)])
def test_ranking_rejects_a_period_or_top_below_one(today, days, top):
    with pytest.raises(ValueError, match="at least 1"):
        ranking([], today, days=days, top=top)


@needs_models
@needs_report
def test_valuation_has_one_row_per_kind_and_genre(records):
    rows = valuation(make_books(records))
    assert {(row["kind"], row["genre"]) for row in rows} == {
        ("new", "science fiction"),
        ("used", "fiction"),
        ("collector", "fiction"),
    }


@needs_models
def test_alerts_come_from_every_kind(records, today):
    rows = action_alerts(make_books(records), today)
    assert {row["alert"] for row in rows} == {"restock", "clearance", "high value"}


@needs_models
def test_book_unsold_in_the_period_is_dead_stock(records, today):
    rows = ranking(make_books(records), today, days=90)
    dead = [row["title"] for row in rows if row["group"] == "dead stock"]
    assert "Cien años de soledad" in dead

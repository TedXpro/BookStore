"""Tests for reports.py (owner: Vinsensius).

These examples show what the reports must do. Remove each skip mark once the report and
the models it needs are implemented, then keep adding tests.
"""

import pytest

from bookstore.models import Book
from bookstore.reports import action_alerts, ranking, valuation

needs_models = pytest.mark.skip(reason="models.py is not implemented yet (issues #3 and #4)")
needs_report = pytest.mark.skip(reason="this report is not implemented yet")


def make_books(records):
    return [Book.from_dict(record) for record in records]


class FakeBook:
    """Stands in for a real book until models.py exists: only what valuation() reads."""

    def __init__(self, *, kind, genre, quantity, cost_price, selling_price):
        self.kind = kind
        self.genre = genre
        self.quantity = quantity
        self.cost_price = cost_price
        self._selling_price = selling_price

    def stock_value(self):
        return self.quantity * self._selling_price


@pytest.fixture
def margin(monkeypatch):
    """Book.margin_percent() as its docstring describes it, until models.py implements it."""

    def margin_percent(cost, price):
        if price <= 0:
            raise ValueError("price must be more than 0")
        return (price - cost) / price * 100

    monkeypatch.setattr(Book, "margin_percent", staticmethod(margin_percent))


@pytest.fixture
def fake_books():
    return [
        FakeBook(kind="used", genre="fiction", quantity=2, cost_price=4.0, selling_price=12.0),
        FakeBook(
            kind="new", genre="science fiction", quantity=2, cost_price=10.4, selling_price=18.9
        ),
        FakeBook(kind="used", genre="fiction", quantity=1, cost_price=5.0, selling_price=12.0),
        FakeBook(
            kind="collector", genre="fiction", quantity=1, cost_price=600.0, selling_price=900.0
        ),
        FakeBook(kind="new", genre="fantasy", quantity=4, cost_price=8.0, selling_price=15.0),
    ]


@pytest.mark.usefixtures("margin")
def test_valuation_has_one_row_per_kind_and_genre_with_fake_books(fake_books):
    rows = valuation(fake_books)
    assert [(row["kind"], row["genre"]) for row in rows] == [
        ("collector", "fiction"),
        ("new", "fantasy"),
        ("new", "science fiction"),
        ("used", "fiction"),
    ]


@pytest.mark.usefixtures("margin")
def test_valuation_adds_up_the_books_of_a_kind_and_genre(fake_books):
    rows = valuation(fake_books)
    used_fiction = next(row for row in rows if row["kind"] == "used")
    assert used_fiction == {
        "kind": "used",
        "genre": "fiction",
        "copies": 3,
        "cost_value": 13.0,
        "retail_value": 36.0,
        "margin_percent": pytest.approx(63.89),
    }


@pytest.mark.usefixtures("margin")
def test_valuation_rounds_money_to_two_decimals(fake_books):
    rows = valuation(fake_books)
    new_science_fiction = next(row for row in rows if row["genre"] == "science fiction")
    assert new_science_fiction["cost_value"] == 20.8
    assert new_science_fiction["retail_value"] == 37.8
    assert new_science_fiction["margin_percent"] == 44.97


def test_valuation_of_an_empty_shop_is_empty():
    assert valuation([]) == []


@pytest.mark.usefixtures("margin")
def test_valuation_of_a_group_with_no_copies_has_zero_margin():
    sold_out = FakeBook(kind="new", genre="poetry", quantity=0, cost_price=5.0, selling_price=9.0)
    [row] = valuation([sold_out])
    assert row["copies"] == 0
    assert row["retail_value"] == 0.0
    assert row["margin_percent"] == 0.0


@needs_models
def test_valuation_has_one_row_per_kind_and_genre(records):
    rows = valuation(make_books(records))
    assert {(row["kind"], row["genre"]) for row in rows} == {
        ("new", "science fiction"),
        ("used", "fiction"),
        ("collector", "fiction"),
    }


@needs_models
@needs_report
def test_alerts_come_from_every_kind(records, today):
    rows = action_alerts(make_books(records), today)
    assert {row["alert"] for row in rows} == {"restock", "clearance", "high value"}


@needs_models
@needs_report
def test_book_unsold_in_the_period_is_dead_stock(records, today):
    rows = ranking(make_books(records), today, days=90)
    dead = [row["title"] for row in rows if row["group"] == "dead stock"]
    assert "Cien años de soledad" in dead

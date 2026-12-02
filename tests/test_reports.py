"""Tests for reports.py (owner: Vinsensius).

These examples show what the reports must do. Remove each skip mark once the report and
the models it needs are implemented, then keep adding tests.
"""

import pytest

from bookstore.models import Book
from bookstore.reports import action_alerts, ranking, valuation

needs_models = pytest.mark.skip(reason="alerts() and units_sold() are not implemented (#11)")
needs_report = pytest.mark.skip(reason="this report is not implemented yet")


def make_books(records):
    return [Book.from_dict(record) for record in records]


def book_like(record, **changes):
    """Build a real book from one of the shared records, with some fields changed."""
    return Book.from_dict({**record, **changes})


def test_valuation_has_one_row_per_kind_and_genre(records):
    rows = valuation(make_books(records))
    assert {(row["kind"], row["genre"]) for row in rows} == {
        ("new", "science fiction"),
        ("used", "fiction"),
        ("collector", "fiction"),
    }


def test_valuation_rows_are_sorted_by_kind_then_genre(records):
    fantasy = book_like(records[0], id=4, title="The Hobbit", genre="fantasy")
    rows = valuation([*make_books(records), fantasy])
    assert [(row["kind"], row["genre"]) for row in rows] == [
        ("collector", "fiction"),
        ("new", "fantasy"),
        ("new", "science fiction"),
        ("used", "fiction"),
    ]


def test_valuation_adds_up_the_books_of_a_kind_and_genre(records):
    # Two used books in good condition: 20.0 x 0.6 = 12.0 a copy.
    second_copy = book_like(records[1], id=4, quantity=2, cost_price=5.0)
    rows = valuation([Book.from_dict(records[1]), second_copy])
    assert rows == [
        {
            "kind": "used",
            "genre": "fiction",
            "copies": 3,
            "cost_value": 14.0,
            "retail_value": 36.0,
            "margin_percent": pytest.approx(61.11),
        }
    ]


def test_valuation_rounds_money_to_two_decimals(records):
    # Dune: 2 copies that cost 10.4 and sell at 18.9.
    [row] = valuation([Book.from_dict(records[0])])
    assert row["cost_value"] == 20.8
    assert row["retail_value"] == 37.8
    assert row["margin_percent"] == 44.97


def test_valuation_of_an_empty_shop_is_empty():
    assert valuation([]) == []


def test_valuation_of_a_group_with_no_copies_has_zero_margin(records):
    sold_out = book_like(records[0], quantity=0)
    [row] = valuation([sold_out])
    assert row["copies"] == 0
    assert row["retail_value"] == 0.0
    assert row["margin_percent"] == 0.0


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

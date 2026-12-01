"""Tests for reports.py (owner: Vinsensius).

These examples show what the reports must do. Delete the pytestmark line once the
reports and the models are implemented, then keep adding tests.
"""

import pytest

from bookstore.models import Book
from bookstore.reports import action_alerts, ranking, valuation

pytestmark = pytest.mark.skip(reason="reports.py is not implemented yet")


def make_books(records):
    return [Book.from_dict(record) for record in records]


def test_valuation_has_one_row_per_kind_and_genre(records):
    rows = valuation(make_books(records))
    assert {(row["kind"], row["genre"]) for row in rows} == {
        ("new", "science fiction"),
        ("used", "fiction"),
        ("collector", "fiction"),
    }


def test_alerts_come_from_every_kind(records, today):
    rows = action_alerts(make_books(records), today)
    assert {row["alert"] for row in rows} == {"restock", "clearance", "high value"}


def test_book_unsold_in_the_period_is_dead_stock(records, today):
    rows = ranking(make_books(records), today, days=90)
    dead = [row["title"] for row in rows if row["group"] == "dead stock"]
    assert "Cien años de soledad" in dead

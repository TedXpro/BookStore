"""Tests for models.py (owner: Alejandro).

These examples show what the models must do. Delete the pytestmark line once the
models are implemented, then keep adding tests.
"""

import pytest

from bookstore.models import Book, CollectorBook, NewBook, UsedBook

pytestmark = pytest.mark.skip(reason="models.py is not implemented yet")


def test_from_dict_builds_the_right_subclass(records):
    kinds = [type(Book.from_dict(record)) for record in records]
    assert kinds == [NewBook, UsedBook, CollectorBook]


def test_to_dict_gives_back_the_same_record(records):
    for record in records:
        assert Book.from_dict(record).to_dict() == record


def test_used_book_price_depends_on_its_condition(records):
    used = Book.from_dict(records[1])
    assert used.selling_price() == pytest.approx(20.0 * UsedBook.CONDITION_MULTIPLIERS["good"])


def test_every_kind_raises_its_own_alert(records, today):
    alerts = [Book.from_dict(record).alerts(today) for record in records]
    assert alerts == [["restock"], ["clearance"], ["high value"]]


def test_selling_more_copies_than_in_stock_is_rejected(records, today):
    with pytest.raises(ValueError):
        Book.from_dict(records[1]).record_sale(5, today)

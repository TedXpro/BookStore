"""Tests for models.py (owner: Alejandro).

The Book hierarchy (#3) is tested here. The price (#4) and the alerts and sales (#11)
tests stay skipped until those issues are merged: delete their skip marks then.
"""

from datetime import date

import pytest

from bookstore.models import Book, CollectorBook, NewBook, UsedBook

# --- Book hierarchy (#3) ---------------------------------------------------------------------


def test_from_dict_builds_the_right_subclass(records):
    kinds = [type(Book.from_dict(record)) for record in records]
    assert kinds == [NewBook, UsedBook, CollectorBook]


def test_to_dict_gives_back_the_same_record(records):
    for record in records:
        assert Book.from_dict(record).to_dict() == record


def test_to_dict_keeps_the_order_of_the_record_format(records):
    for record in records:
        assert list(Book.from_dict(record).to_dict()) == list(record)


def test_from_dict_turns_the_date_into_a_date(records):
    assert Book.from_dict(records[0]).acquired_on == date(2026, 10, 1)


def test_a_book_not_added_yet_has_no_id(records):
    assert Book.from_dict({**records[0], "id": None}).book_id is None


def test_every_book_gets_its_own_sales_list(records):
    first = Book.from_dict({**records[2], "sales": []})
    second = Book.from_dict({**records[2], "sales": []})
    first.sales.append({"date": "2026-12-01", "quantity": 1, "unit_price": 1.0, "unit_cost": 1.0})
    assert second.sales == []


def test_to_dict_returns_a_copy_of_the_sales(records):
    book = Book.from_dict(records[0])
    book.to_dict()["sales"].clear()
    assert len(book.sales) == 1


def test_unknown_kind_is_rejected(records):
    with pytest.raises(ValueError, match="Unknown kind"):
        Book.from_dict({**records[0], "kind": "ebook"})


def test_missing_field_is_rejected(records):
    record = dict(records[1])
    del record["condition"]
    with pytest.raises(KeyError):
        Book.from_dict(record)


def test_bad_date_is_rejected(records):
    with pytest.raises(ValueError):
        Book.from_dict({**records[0], "acquired_on": "01/10/2026"})


@pytest.mark.parametrize(
    ("index", "field", "value"),
    [
        (0, "cost_price", 0),
        (0, "base_price", -5.0),
        (0, "base_price", float("nan")),
        (0, "base_price", "18.9"),
        (0, "quantity", -1),
        (0, "quantity", 2.5),
        (0, "quantity", True),
        (0, "title", "   "),
        (0, "publisher", ""),
        (0, "reorder_at", -1),
        (1, "condition", "mint"),
        (2, "rarity", 6),
        (2, "rarity", True),
        (2, "signed", "yes"),
    ],
)
def test_impossible_values_are_rejected(records, index, field, value):
    with pytest.raises(ValueError, match=field):
        Book.from_dict({**records[index], field: value})


def test_repr_shows_the_class_id_and_title(records):
    assert repr(Book.from_dict(records[0])) == "NewBook(book_id=1, title='Dune')"


@pytest.mark.skip(reason="needs #4 merged: __str__ shows the selling price")
def test_str_is_one_line_with_id_title_kind_price_and_stock(records):
    assert str(Book.from_dict(records[0])) == "#1  Dune — Frank Herbert  [new]  €18.90  2 in stock"


# --- Pricing (#4) ----------------------------------------------------------------------------


@pytest.mark.skip(reason="needs #4 merged")
def test_used_book_price_depends_on_its_condition(records):
    used = Book.from_dict(records[1])
    assert used.selling_price() == pytest.approx(20.0 * UsedBook.CONDITION_MULTIPLIERS["good"])


# --- Alerts and sales (#11) ------------------------------------------------------------------


@pytest.mark.skip(reason="needs #11 merged")
def test_every_kind_raises_its_own_alert(records, today):
    alerts = [Book.from_dict(record).alerts(today) for record in records]
    assert alerts == [["restock"], ["clearance"], ["high value"]]


@pytest.mark.skip(reason="needs #11 merged")
def test_selling_more_copies_than_in_stock_is_rejected(records, today):
    with pytest.raises(ValueError):
        Book.from_dict(records[1]).record_sale(5, today)

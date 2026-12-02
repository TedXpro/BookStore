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


def test_str_is_one_line_with_id_title_kind_price_and_stock(records):
    assert str(Book.from_dict(records[0])) == "#1  Dune — Frank Herbert  [new]  €18.90  2 in stock"


# --- Pricing (#4) ----------------------------------------------------------------------------


def test_each_kind_prices_with_its_own_rule(records):
    # One call, three behaviours: new at base price, used by condition, collector by rarity.
    prices = [Book.from_dict(record).selling_price() for record in records]
    assert prices == [18.9, 12.0, 4050.0]  # 900 x 3.0 (rarity 4) x 1.5 (signed)


def test_used_book_price_depends_on_its_condition(records):
    used = Book.from_dict(records[1])
    assert used.selling_price() == pytest.approx(20.0 * UsedBook.CONDITION_MULTIPLIERS["good"])


@pytest.mark.parametrize(
    ("condition", "price"), [("like_new", 16.0), ("good", 12.0), ("fair", 8.0), ("poor", 5.0)]
)
def test_every_condition_has_its_price(records, condition, price):
    assert Book.from_dict({**records[1], "condition": condition}).selling_price() == price


def test_an_unsigned_collector_book_has_no_signed_premium(records):
    unsigned = Book.from_dict({**records[2], "signed": False})
    assert unsigned.selling_price() == 2700.0  # 900 x 3.0


def test_prices_are_rounded_to_cents(records):
    used = Book.from_dict({**records[1], "base_price": 19.99, "condition": "fair"})
    assert used.selling_price() == 8.0  # 19.99 x 0.4 = 7.996


def test_stock_value_is_quantity_times_selling_price(records):
    assert Book.from_dict(records[0]).stock_value() == 37.8  # 2 x 18.90


def test_stock_value_of_an_empty_shelf_is_zero(records):
    assert Book.from_dict({**records[0], "quantity": 0}).stock_value() == 0.0


def test_margin_is_the_share_of_the_price_that_is_profit():
    assert Book.margin_percent(10.4, 18.9) == pytest.approx(44.97, abs=0.01)
    assert Book.margin_percent(4.0, 12.0) == pytest.approx(66.67, abs=0.01)


def test_margin_is_negative_when_selling_below_cost():
    assert Book.margin_percent(15.0, 10.0) == pytest.approx(-50.0)


@pytest.mark.parametrize("price", [0, -1.0, float("nan")])
def test_margin_needs_a_positive_price(price):
    with pytest.raises(ValueError, match="price"):
        Book.margin_percent(4.0, price)


# --- Alerts and sales (#11) ------------------------------------------------------------------


@pytest.mark.skip(reason="needs #11 merged")
def test_every_kind_raises_its_own_alert(records, today):
    alerts = [Book.from_dict(record).alerts(today) for record in records]
    assert alerts == [["restock"], ["clearance"], ["high value"]]


@pytest.mark.skip(reason="needs #11 merged")
def test_selling_more_copies_than_in_stock_is_rejected(records, today):
    with pytest.raises(ValueError):
        Book.from_dict(records[1]).record_sale(5, today)

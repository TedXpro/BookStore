"""Tests for models.py (owner: Alejandro).

Grouped by issue: the Book hierarchy (#3), pricing (#4), and alerts and sales (#11).
Every alert has a boundary test, exactly at its threshold and one step before it.
"""

from datetime import date, timedelta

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


BASE_FIELDS = {
    "title": "Dune",
    "author": "Frank Herbert",
    "genre": "science fiction",
    "shelf_code": "SCI-A02",
    "cost_price": 10.4,
    "base_price": 18.9,
    "quantity": 2,
}


def test_the_constructor_needs_a_real_date():
    with pytest.raises(ValueError, match="acquired_on"):
        NewBook(**BASE_FIELDS, acquired_on="2026-10-01", publisher="Ace", reorder_at=3)


def test_the_base_book_leaves_price_and_alerts_to_its_subclasses(today):
    # Session IX: the placeholders raise, so a kind that forgets an override fails loudly.
    book = Book(**BASE_FIELDS, acquired_on=today)
    with pytest.raises(NotImplementedError):
        book.selling_price()
    with pytest.raises(NotImplementedError):
        book.alerts(today)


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


def test_every_kind_raises_its_own_alert(records, today):
    # One call, three behaviours: the same alerts(today) asks each kind its own question.
    alerts = [Book.from_dict(record).alerts(today) for record in records]
    assert alerts == [["restock"], ["clearance"], ["high value"]]


@pytest.mark.parametrize(("quantity", "alerts"), [(3, ["restock"]), (4, [])])
def test_restock_starts_exactly_at_reorder_at(records, today, quantity, alerts):
    new = Book.from_dict({**records[0], "quantity": quantity})  # reorder_at is 3
    assert new.alerts(today) == alerts


@pytest.mark.parametrize(("days_ago", "alerts"), [(90, ["clearance"]), (89, [])])
def test_clearance_starts_exactly_after_clearance_days_since_the_last_sale(
    records, today, days_ago, alerts
):
    last_sale = (today - timedelta(days=days_ago)).isoformat()
    sale = {"date": last_sale, "quantity": 1, "unit_price": 12.0, "unit_cost": 4.0}
    used = Book.from_dict({**records[1], "sales": [sale]})
    assert used.alerts(today) == alerts


@pytest.mark.parametrize(("days_ago", "alerts"), [(90, ["clearance"]), (89, [])])
def test_clearance_of_a_book_never_sold_counts_from_its_arrival(records, today, days_ago, alerts):
    arrived = (today - timedelta(days=days_ago)).isoformat()
    used = Book.from_dict({**records[1], "acquired_on": arrived, "sales": []})
    assert used.alerts(today) == alerts


@pytest.mark.parametrize(("base_price", "alerts"), [(250.0, ["high value"]), (249.99, [])])
def test_high_value_starts_exactly_at_the_threshold(records, today, base_price, alerts):
    # Rarity 3, not signed: the price is base_price x 2.0, so 500.00 or 499.98.
    record = {**records[2], "rarity": 3, "signed": False, "base_price": base_price}
    assert Book.from_dict(record).alerts(today) == alerts


def test_units_sold_counts_every_copy_or_only_since_a_day(records):
    dune = Book.from_dict(records[0])  # 3 copies sold on 2026-11-20
    assert dune.units_sold() == 3
    assert dune.units_sold(date(2026, 11, 20)) == 3  # the first day counts
    assert dune.units_sold(date(2026, 11, 21)) == 0


def test_last_sold_on_is_the_day_of_the_latest_sale(records):
    assert Book.from_dict(records[0]).last_sold_on() == date(2026, 11, 20)
    assert Book.from_dict(records[2]).last_sold_on() is None


def test_a_sale_takes_copies_out_and_is_added_to_the_history(records, today):
    used = Book.from_dict(records[1])
    assert used.record_sale(1, today) == 12.0
    assert used.quantity == 0
    assert used.sales[-1] == {
        "date": "2026-12-01",
        "quantity": 1,
        "unit_price": 12.0,
        "unit_cost": 4.0,
    }
    assert used.units_sold() == 2
    assert used.last_sold_on() == today


def test_each_sale_keeps_the_cost_of_its_day(records, today):
    dune = Book.from_dict(records[0])
    dune.record_sale(1, today)
    dune.cost_price = 11.0
    dune.record_sale(1, today)
    assert [sale["unit_cost"] for sale in dune.sales] == [10.4, 10.4, 11.0]


def test_a_sale_recorded_late_keeps_the_history_oldest_first(records):
    dune = Book.from_dict(records[0])
    dune.record_sale(1, date(2026, 11, 1))
    assert [sale["date"] for sale in dune.sales] == ["2026-11-01", "2026-11-20"]


def test_a_book_saves_and_loads_unchanged_after_a_sale(records, today):
    dune = Book.from_dict(records[0])
    dune.record_sale(2, today)
    assert Book.from_dict(dune.to_dict()).to_dict() == dune.to_dict()


def test_selling_more_copies_than_in_stock_is_rejected(records, today):
    with pytest.raises(ValueError):
        Book.from_dict(records[1]).record_sale(5, today)


@pytest.mark.parametrize(
    ("quantity", "sold_on"),
    [
        (0, date(2026, 12, 1)),
        (-1, date(2026, 12, 1)),
        (1.5, date(2026, 12, 1)),
        (True, date(2026, 12, 1)),
        (1, date(2026, 9, 30)),  # the day before Dune arrived
        (1, "2026-12-01"),
    ],
)
def test_impossible_sales_are_rejected_and_change_nothing(records, quantity, sold_on):
    dune = Book.from_dict(records[0])
    with pytest.raises(ValueError):
        dune.record_sale(quantity, sold_on)
    assert dune.quantity == 2
    assert len(dune.sales) == 1


# --- Sales and ISBNs read from a hand-edited data file (found by the stress test) --------------

GOOD_SALE = {"date": "2026-11-20", "quantity": 3, "unit_price": 18.9, "unit_cost": 10.4}


@pytest.mark.parametrize(
    "sale",
    [
        "3 copies",
        {},
        {"date": "2026-11-20", "quantity": 3, "unit_price": 18.9},
        GOOD_SALE | {"date": "soon"},
        GOOD_SALE | {"quantity": "3"},
        GOOD_SALE | {"quantity": 0},
        GOOD_SALE | {"unit_price": "free"},
        GOOD_SALE | {"unit_cost": -1},
    ],
)
def test_a_broken_sale_is_rejected_when_the_book_is_built(records, sale):
    with pytest.raises(ValueError):
        Book.from_dict(records[0] | {"sales": [sale]})


def test_an_isbn_that_is_not_text_is_rejected(records):
    with pytest.raises(ValueError, match="isbn must be text"):
        Book.from_dict(records[0] | {"isbn": 9780441172719})

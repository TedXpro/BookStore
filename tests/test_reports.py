"""Tests for reports.py (owner: Vinsensius).

Every test builds real books from the shared records in conftest.py, changing only the
fields a test is about.
"""

from datetime import date, timedelta

import pytest

from bookstore.models import Book
from bookstore.reports import (
    BAR,
    action_alerts,
    margin_statistics,
    ranking,
    units_sold_chart,
    valuation,
)


def make_books(records):
    return [Book.from_dict(record) for record in records]


def book_like(record, **changes):
    """Build a real book from one of the shared records, with some fields changed."""
    return Book.from_dict({**record, **changes})


def sale(day, quantity=1):
    """One entry of a book's sales history, in the format of docs/record-format.md."""
    return {"date": day.isoformat(), "quantity": quantity, "unit_price": 18.9, "unit_cost": 10.4}


# --- valuation --------------------------------------------------------------------------------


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


# --- action_alerts ----------------------------------------------------------------------------


def test_alerts_come_from_every_kind(records, today):
    rows = action_alerts(make_books(records), today)
    assert {row["alert"] for row in rows} == {"restock", "clearance", "high value"}


def test_alerts_have_one_row_per_alert_with_the_book(records, today):
    assert action_alerts(make_books(records), today) == [
        {"id": 1, "title": "Dune", "kind": "new", "alert": "restock"},
        {"id": 2, "title": "Cien años de soledad", "kind": "used", "alert": "clearance"},
        {"id": 3, "title": "Ficciones", "kind": "collector", "alert": "high value"},
    ]


def test_book_that_needs_nothing_has_no_alert_row(records, today):
    well_stocked = book_like(records[0], quantity=10)
    assert action_alerts([well_stocked], today) == []


def test_alerts_are_checked_against_the_given_day(records):
    # Cien años de soledad last sold on 2026-07-02: not stalled a week later.
    used = Book.from_dict(records[1])
    assert action_alerts([used], date(2026, 7, 9)) == []
    assert action_alerts([used], date(2026, 12, 1))[0]["alert"] == "clearance"


def test_alerts_of_an_empty_shop_are_empty(today):
    assert action_alerts([], today) == []


# --- ranking ----------------------------------------------------------------------------------


def test_book_unsold_in_the_period_is_dead_stock(records, today):
    rows = ranking(make_books(records), today, days=90)
    dead = [row["title"] for row in rows if row["group"] == "dead stock"]
    assert "Cien años de soledad" in dead


def test_ranking_lists_bestsellers_by_copies_sold_then_title(records, today):
    books = [
        book_like(records[0], id=1, title="Dune", sales=[sale(today)]),
        book_like(records[0], id=2, title="Emma", sales=[sale(today, quantity=2)]),
        book_like(records[0], id=3, title="Beloved", sales=[sale(today)]),
    ]
    rows = ranking(books, today)
    assert rows == [
        {"group": "bestseller", "rank": 1, "id": 2, "title": "Emma", "units_sold": 2},
        {"group": "bestseller", "rank": 2, "id": 3, "title": "Beloved", "units_sold": 1},
        {"group": "bestseller", "rank": 3, "id": 1, "title": "Dune", "units_sold": 1},
    ]


def test_ranking_keeps_only_the_top_bestsellers(records, today):
    books = [
        book_like(records[0], id=book_id, title=f"Book {book_id}", sales=[sale(today)])
        for book_id in range(1, 8)
    ]
    bestsellers = [row for row in ranking(books, today, top=3) if row["group"] == "bestseller"]
    assert [row["rank"] for row in bestsellers] == [1, 2, 3]


def test_ranking_counts_only_sales_in_the_period(records, today):
    first_day = today - timedelta(days=29)
    books = [
        book_like(records[0], id=1, title="On the first day", sales=[sale(first_day)]),
        book_like(
            records[0], id=2, title="The day before", sales=[sale(first_day - timedelta(days=1))]
        ),
    ]
    rows = ranking(books, today, days=30)
    assert [(row["group"], row["title"]) for row in rows] == [
        ("bestseller", "On the first day"),
        ("dead stock", "The day before"),
    ]


def test_dead_stock_is_in_stock_and_unsold_most_copies_first(records, today):
    books = [
        book_like(records[0], id=1, title="Dune", quantity=2, sales=[]),
        book_like(records[0], id=2, title="Emma", quantity=5, sales=[]),
        book_like(records[0], id=3, title="Sold out", quantity=0, sales=[]),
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


# --- margin_statistics ------------------------------------------------------------------------


def group(margin, copies=1):
    """A valuation row with only the fields margin_statistics() reads."""
    return {"copies": copies, "margin_percent": margin}


def test_margin_statistics_gives_the_median_and_the_mean():
    assert margin_statistics([group(10.0), group(20.0), group(60.0)]) == {
        "median": 20.0,
        "mean": 30.0,
    }


def test_margin_statistics_leaves_out_groups_with_no_copies():
    rows = [group(10.0), group(20.0), group(60.0), group(0.0, copies=0)]
    assert margin_statistics(rows) == {"median": 20.0, "mean": 30.0}


def test_margin_statistics_rounds_to_two_decimals():
    assert margin_statistics([group(10.0), group(10.0), group(10.01)])["mean"] == 10.0


def test_margin_statistics_of_the_valuation_report(records):
    # Margins of the shared records: Dune 44.97, Cien años 66.67, Ficciones 85.19.
    stats = margin_statistics(valuation(make_books(records)))
    assert stats == {"median": 66.67, "mean": pytest.approx(65.61)}


@pytest.mark.parametrize("rows", [[], [group(0.0, copies=0)]])
def test_margin_statistics_of_a_shop_with_nothing_in_stock_is_none(rows):
    assert margin_statistics(rows) is None


# --- units_sold_chart -------------------------------------------------------------------------


def ranked(title, units, group_name="bestseller"):
    """A ranking row with only the fields units_sold_chart() reads."""
    return {"group": group_name, "title": title, "units_sold": units}


def test_chart_draws_the_best_seller_at_full_width_and_scales_the_others():
    chart = units_sold_chart([ranked("Dune", 10), ranked("Emma", 5)], width=10)
    assert chart.splitlines() == [
        f"Dune  {BAR * 10} 10",
        f"Emma  {BAR * 5} 5",
    ]


def test_chart_aligns_the_bars_after_the_longest_title():
    chart = units_sold_chart([ranked("Dune", 4), ranked("The Hobbit", 2)], width=4)
    starts = [line.index(BAR) for line in chart.splitlines()]
    assert starts == [len("The Hobbit") + 2] * 2


def test_book_that_sold_little_still_gets_one_block():
    chart = units_sold_chart([ranked("Dune", 100), ranked("Emma", 1)], width=10)
    assert chart.splitlines()[1] == f"Emma  {BAR} 1"


def test_chart_leaves_out_dead_stock():
    rows = [ranked("Dune", 3), ranked("Emma", 0, group_name="dead stock")]
    assert "Emma" not in units_sold_chart(rows)


def test_chart_of_the_ranking_report(records, today):
    # Only Dune sold in the last 90 days: 3 copies on 2026-11-20.
    chart = units_sold_chart(ranking(make_books(records), today, days=90))
    assert chart == f"Dune  {BAR * 30} 3"


@pytest.mark.parametrize(
    "rows", [[], [ranked("Emma", 0, group_name="dead stock")]], ids=["empty", "only dead stock"]
)
def test_chart_with_no_bestsellers_is_empty(rows):
    assert units_sold_chart(rows) == ""


@pytest.mark.parametrize("width", [0, -5])
def test_chart_rejects_a_width_below_one(width):
    with pytest.raises(ValueError, match="at least 1"):
        units_sold_chart([ranked("Dune", 1)], width=width)

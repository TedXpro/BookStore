"""Tests for display.py (owner: Yohannes)."""

from datetime import date

import pytest

from bookstore import display
from bookstore.models import Book


class FakeBook:
    """Stands in for a Book until models.py is merged: it answers what display.py asks."""

    def __init__(self, record, price, units, alerts=(), last_sold=None):
        self.record = record
        self.price = price
        self.units = units
        self.alert_list = list(alerts)
        self.last_sold = last_sold

    def to_dict(self):
        return dict(self.record)

    def selling_price(self):
        return self.price

    def units_sold(self):
        return self.units

    def last_sold_on(self):
        return self.last_sold

    def alerts(self, today):
        return self.alert_list


ROWS = [
    {
        "kind": "new",
        "genre": "science fiction",
        "copies": 2,
        "retail_value": 37.8,
        "margin_percent": 44.97,
    },
    {
        "kind": "used",
        "genre": "fiction",
        "copies": 1,
        "retail_value": 12.0,
        "margin_percent": 66.67,
    },
]


def test_table_aligns_text_left_and_numbers_right():
    assert display.format_table(ROWS).splitlines() == [
        "Kind  Genre            Copies  Retail value  Margin percent",
        "-" * 59,
        "new   science fiction       2         37.80           44.97",
        "used  fiction               1         12.00           66.67",
    ]


def test_table_with_no_rows():
    assert display.format_table([]) == "Nothing to report."


def test_column_with_a_missing_value_is_text():
    rows = [{"id": 1, "title": "Dune"}, {"id": None, "title": "Ficciones"}]
    assert display.format_table(rows).splitlines()[3] == "-   Ficciones"


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (12.5, "12.50"),
        (3, "3"),
        (None, "-"),
        ("fiction", "fiction"),
        (True, "yes"),
        (False, "no"),
        (date(2026, 7, 2), "2026-07-02"),
    ],
)
def test_format_value(value, text):
    assert display.format_value(value) == text


@pytest.mark.parametrize(
    ("key", "text"),
    [("retail_value", "Retail value"), ("id", "ID"), ("isbn", "ISBN"), ("kind", "Kind")],
)
def test_label(key, text):
    assert display.label(key) == text


@pytest.mark.parametrize(
    ("value", "expected"), [(3, True), (2.5, True), (True, False), ("3", False)]
)
def test_is_number(value, expected):
    assert display.is_number(value) is expected


def test_format_books_with_no_books():
    assert display.format_books([]) == "No books found."


@pytest.mark.skip(reason="needs #4 merged: str(book) shows the selling price")
def test_format_books_shows_one_line_per_book_and_the_total(records):
    books = [Book.from_dict(record) for record in records]
    lines = display.format_books(books).splitlines()
    assert lines[:3] == [str(book) for book in books]
    assert lines[-1] == "Total: 3"


def test_book_rows_share_the_same_columns_and_leave_out_the_sales(records):
    books = [FakeBook(record, price=10.0, units=1) for record in records]
    rows = display.book_rows(books)
    assert len(rows) == 3
    assert all(list(row) == list(rows[0]) for row in rows)
    assert "sales" not in rows[0]
    assert rows[0]["condition"] is None  # a new book has no condition
    assert rows[2]["publisher"] is None  # nor does a collector book have a publisher
    assert (rows[1]["selling_price"], rows[1]["units_sold"]) == (10.0, 1)


def test_book_details_show_every_field_then_price_sales_and_alerts(records, today):
    book = FakeBook(
        records[1], price=12.0, units=1, alerts=["clearance"], last_sold=date(2026, 7, 2)
    )
    lines = display.format_book_details(book, today).splitlines()
    details = {line[:13].strip(): line[13:].strip() for line in lines}
    assert details["Title"] == "Cien años de soledad"
    assert details["ISBN"] == "9788437604947"
    assert details["Selling price"] == "12.00"
    assert details["Last sold"] == "2026-07-02"
    assert details["Alerts"] == "clearance"
    assert "Sales" not in details


def test_book_details_without_alerts_or_sales(records, today):
    lines = display.format_book_details(FakeBook(records[2], 4050.0, 0), today).splitlines()
    assert lines[-2:] == ["Last sold      -", "Alerts         none"]

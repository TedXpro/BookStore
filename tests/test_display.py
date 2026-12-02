"""Tests for display.py (owner: Yohannes)."""

import pytest

from bookstore import display
from bookstore.models import Book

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
    [(12.5, "12.50"), (3, "3"), (None, "-"), ("fiction", "fiction"), (True, "True")],
)
def test_format_value(value, text):
    assert display.format_value(value) == text


@pytest.mark.parametrize(
    ("value", "expected"), [(3, True), (2.5, True), (True, False), ("3", False)]
)
def test_is_number(value, expected):
    assert display.is_number(value) is expected


def test_format_books_with_no_books():
    assert display.format_books([]) == "No books found."


@pytest.mark.skip(reason="needs #3 merged")
def test_format_books_shows_one_line_per_book_and_the_total(records):
    books = [Book.from_dict(record) for record in records]
    lines = display.format_books(books).splitlines()
    assert lines[:3] == [str(book) for book in books]
    assert lines[-1] == "Total: 3"

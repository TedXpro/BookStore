"""Tests for display.py (owner: Yohannes)."""

from collections import Counter
from datetime import date

import pytest

from bookstore import display
from bookstore.cleaning import CleaningReport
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


def test_book_rows_end_with_the_selling_price_and_the_copies_sold(records):
    books = [FakeBook(record, price=10.0, units=1) for record in records]
    assert list(display.book_rows(books)[0])[-2:] == ["selling_price", "units_sold"]


# --- the welcome line of the shell ---------------------------------------------------------


@pytest.mark.parametrize(
    ("number", "word", "plural", "text"),
    [(1, "book", None, "1 book"), (36, "book", None, "36 books"), (0, "alert", None, "0 alerts"),
     (1, "copy", "copies", "1 copy"), (247, "copy", "copies", "247 copies")],
)  # fmt: skip
def test_count(number, word, plural, text):
    assert display.count(number, word, plural) == text


def test_status_of_an_empty_shop():
    assert display.format_status([], []).startswith("No books yet")


def test_status_counts_books_copies_and_each_kind_of_alert(records):
    books = [Book.from_dict(record) for record in records]
    alerts = [{"alert": "restock"}, {"alert": "clearance"}, {"alert": "restock"}]
    assert display.format_status(books, alerts) == (
        '3 books, 4 copies in stock. 3 alerts: 2 restock, 1 clearance (type "report alerts").'
    )


def test_status_without_alerts(records):
    one_copy = Book.from_dict(records[2])
    assert display.format_status([one_copy], []) == "1 book, 1 copy in stock. No alerts."


# --- colours ------------------------------------------------------------------------------------


class FakeStream:
    """A stream that says whether it is a terminal."""

    def __init__(self, is_terminal):
        self.is_terminal = is_terminal

    def isatty(self):
        return self.is_terminal


def test_paint_wraps_the_text_in_ansi_codes():
    assert display.paint("Error", "red", enabled=True) == "\033[31mError\033[0m"
    assert display.paint("Error", "red", enabled=False) == "Error"


def test_colours_on_a_terminal(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(display, "_windows_console_ready", lambda: True)
    assert display.colour_enabled(FakeStream(is_terminal=True)) is True
    assert display.styled("Done", "green", FakeStream(is_terminal=True)) == "\033[32mDone\033[0m"


def test_no_colours_in_a_file_or_a_pipe(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    assert display.colour_enabled(FakeStream(is_terminal=False)) is False
    assert display.styled("Done", "green", FakeStream(is_terminal=False)) == "Done"


def test_no_colours_when_no_color_is_set(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    assert display.colour_enabled(FakeStream(is_terminal=True)) is False


def test_no_colours_on_a_windows_console_that_cannot_show_them(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setattr(display, "_windows_console_ready", lambda: False)
    assert display.colour_enabled(FakeStream(is_terminal=True)) is False


# --- The cleaning report of an import -------------------------------------------------------


def test_cleaning_report_lists_every_row_it_did_not_add():
    report = CleaningReport(
        rows_read=5,
        records=[{"title": "Dune"}, {"title": "Emma"}],
        fixed_rows=1,
        fixes=Counter({"author": 1, "isbn": 1}),
        rejected=[(4, "Price is empty: type at least one character.")],
        duplicates=[(3, "Dune is already on line 2"), (6, "Emma is already in the shop as #2")],
        ignored_columns=["Notes"],
    )
    assert display.format_cleaning_report(report).splitlines() == [
        "Read 5 rows: 2 to add, 1 rejected, 2 duplicates removed.",
        "Fixed 1 of the rows to add: Author (1), ISBN (1).",
        "Rejected:",
        "  line 4: Price is empty: type at least one character.",
        "Duplicates removed:",
        "  line 3: Dune is already on line 2",
        "  line 6: Emma is already in the shop as #2",
        "Ignored columns: Notes.",
    ]


def test_cleaning_report_of_a_clean_file_is_one_line():
    report = CleaningReport(rows_read=1, records=[{"title": "Dune"}])
    expected = "Read 1 row: 1 to add, 0 rejected, 0 duplicates removed."
    assert display.format_cleaning_report(report) == expected


# --- Error messages ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (KeyError("No book with id 9"), "No book with id 9"),
        (ValueError("Price is empty."), "Price is empty."),
        (FileNotFoundError("No CSV file at shop.csv"), "No CSV file at shop.csv"),
        (FileExistsError(17, "File exists", "exports"), "Cannot use exports: File exists."),
        (
            PermissionError(13, "Permission denied", "data/records.json"),
            "Cannot use data/records.json: Permission denied. Close any program that has it "
            "open, and check that it is not read-only.",
        ),
    ],
)
def test_error_message_is_one_readable_line(error, message):
    assert display.error_message(error) == message

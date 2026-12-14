"""Tests for cleaning.py (owner: Yohannes): the text of one book, then the rows of a messy CSV."""

import pytest

from bookstore import cleaning

# The text of the add command for Dune, as conftest.py's first record was typed.
DUNE = {
    "kind": "new",
    "title": "Dune",
    "author": "frank herbert",
    "genre": " Science  Fiction ",
    "isbn": "978-0-441-17271-9",
    "shelf": "sci-a02",
    "cost": "10.40",
    "price": "18.90",
    "qty": "2",
    "acquired": "2026-10-01",
    "publisher": "Ace",
    "reorder_at": "3",
}
COLUMNS = ["Type", "Title", "Author", "Genre", "ISBN", "Shelf", "Cost", "Price", "Qty"]
EXTRA_COLUMNS = ["Acquired", "Publisher", "Condition", "Notes"]


def csv_row(**cells):
    """Return one row as storage.read_csv() gives it: every column, "" where nothing is typed."""
    return dict.fromkeys(COLUMNS + EXTRA_COLUMNS, "") | cells


# Dune again, as a messy spreadsheet has it.
MESSY_DUNE = csv_row(
    Type="New",
    Title="Dune",
    Author="frank herbert",
    Genre="Science Fiction",
    ISBN="978-0-441-17271-9",
    Shelf="sci-a02",
    Cost="10,40",
    Price="€18.90",
    Qty="2",
    Acquired="01/10/2026",
    Publisher="Ace",
)
CLEAN_EMMA = csv_row(
    Type="used",
    Title="Emma",
    Author="Jane Austen",
    Genre="fiction",
    Shelf="FIC-B02",
    Cost="3.0",
    Price="12",
    Qty="1",
    Acquired="2026-11-02",
    Condition="good",
)


# --- One book: record_from_text() -------------------------------------------------------------


def test_record_from_text_follows_the_record_format(records, today):
    assert cleaning.record_from_text(DUNE, today) == records[0] | {"id": None, "sales": []}


def test_missing_optional_text_gets_its_default(today):
    text = {"kind": "used", "title": "Emma", "author": "Jane Austen", "genre": "fiction"}
    text |= {"shelf": "FIC-B02", "cost": "3", "price": "12", "condition": "good", "qty": None}
    record = cleaning.record_from_text(text, today)
    assert (record["quantity"], record["acquired_on"], record["isbn"]) == (1, "2026-12-01", None)


@pytest.mark.parametrize(
    ("name", "message"),
    [("qty", "Number is empty"), ("acquired", "Date is empty"), ("isbn", "ISBN is empty")],
)
def test_an_option_given_as_empty_text_is_an_error_not_its_default(today, name, message):
    with pytest.raises(ValueError, match=message):
        cleaning.record_from_text(DUNE | {"kind": "used", "condition": "good", name: ""}, today)


def test_an_arrival_date_in_the_future_is_rejected(today):
    with pytest.raises(ValueError, match="Date 2026-12-02 is in the future"):
        cleaning.record_from_text(DUNE | {"acquired": "2026-12-02"}, today)


def test_a_new_book_needs_an_isbn(today):
    with pytest.raises(ValueError, match="ISBN is empty"):
        cleaning.record_from_text(DUNE | {"isbn": ""}, today)


@pytest.mark.parametrize(
    ("signed", "expected"), [("yes", True), ("Y", True), ("x", True), ("no", False), ("", False)]
)
def test_signed_is_read_from_yes_or_no(today, signed, expected):
    text = DUNE | {"kind": "collector", "rarity": "4", "signed": signed}
    assert cleaning.record_from_text(text, today)["signed"] is expected


@pytest.mark.parametrize(
    ("text", "kind"),
    [("NEW", "new"), ("Second-hand", "used"), ("second hand", "used"), ("Rare", "collector")],
)
def test_kinds_are_read_as_spreadsheets_write_them(text, kind):
    assert cleaning.validate_kind(text) == kind


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("comic", 'Kind "comic" is not allowed: type one of new, used, collector.'),
        ("  ", "Kind is empty: type one of new, used, collector."),
    ],
)
def test_unknown_kind_is_rejected(text, message):
    with pytest.raises(ValueError) as error:
        cleaning.validate_kind(text)
    assert str(error.value) == message


# --- Tidying a row --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("column", "name"),
    [
        ("Title", "title"),
        ("  AUTHOR ", "author"),
        ("Shelf Code", "shelf"),
        ("Cost (€)", "cost"),
        ("ISBN-13", "isbn"),
        ("Reorder at", "reorder_at"),
        ("Type", "kind"),
        ("Notes", "notes"),
    ],
)
def test_column_names_are_read_as_option_names(column, name):
    assert cleaning.column_name(column) == name


def test_unknown_columns_are_left_out():
    assert "notes" not in cleaning.rename_columns(csv_row(Notes="coffee stain"))


@pytest.mark.parametrize(
    ("cells", "tidy"),
    [
        ({"title": "  Dune "}, {"title": "Dune"}),
        ({"title": "Dune", "isbn": "  ", "qty": ""}, {"title": "Dune"}),  # empty: the default
        ({"cost": " €10,40 "}, {"cost": "10,40"}),
        ({"price": "18.90 EUR"}, {"price": "18.90"}),
        ({"acquired": "1/10/2026"}, {"acquired": "2026-10-01"}),
        ({"acquired": "06.09.2026"}, {"acquired": "2026-09-06"}),
        ({"acquired": "2026-10-01"}, {"acquired": "2026-10-01"}),
    ],
)
def test_tidy_cells_undoes_what_spreadsheets_do(cells, tidy):
    assert cleaning.tidy_cells(cells) == tidy


def test_fixed_fields_are_those_saved_differently(today):
    cells = cleaning.rename_columns(MESSY_DUNE)
    record = cleaning.record_from_text(cleaning.tidy_cells(cells), today)
    assert cleaning.fixed_fields(cells, record) == [
        "kind",
        "author",
        "genre",
        "isbn",
        "shelf_code",
        "cost_price",
        "base_price",
        "acquired_on",
    ]


def test_a_clean_row_has_nothing_fixed(today):
    cells = cleaning.rename_columns(CLEAN_EMMA)
    record = cleaning.record_from_text(cleaning.tidy_cells(cells), today)
    assert cleaning.fixed_fields(cells, record) == []


# --- Every row: clean_rows() ----------------------------------------------------------------


def test_clean_rows_counts_what_it_did_with_each_row(today):
    rows = [
        MESSY_DUNE,  # line 2: added, after fixes
        MESSY_DUNE,  # line 3: the same stock line again
        MESSY_DUNE | {"ISBN": "978-0-441-17271-0"},  # line 4: wrong check digit
        csv_row(),  # line 5: empty, as spreadsheets leave at the end
        CLEAN_EMMA,  # line 6: added as it is
    ]
    report = cleaning.clean_rows(rows, [], today)
    assert report.rows_read == 4
    assert [record["title"] for record in report.records] == ["Dune", "Emma"]
    assert report.fixed_rows == 1
    assert (
        report.fixes.total() == 8
    )  # the 8 fields of test_fixed_fields_are_those_saved_differently
    assert report.duplicates == [(3, "Dune is already on line 2")]
    reasons = [(line, reason.partition(":")[0]) for line, reason in report.rejected]
    assert reasons == [(4, "ISBN 978-0-441-17271-0 has the wrong check digit")]
    assert report.ignored_columns == ["Notes"]


def test_a_book_already_in_the_shop_is_a_duplicate(records, today):
    report = cleaning.clean_rows([MESSY_DUNE], records, today)
    assert report.records == []
    assert report.duplicates == [(2, "Dune is already in the shop as #1")]


def test_the_same_title_in_another_condition_is_not_a_duplicate(records, today):
    other_copy = csv_row(
        Type="used",
        Title="Cien años de soledad",
        Author="Gabriel García Márquez",
        Genre="fiction",
        ISBN="9788437604947",
        Shelf="FIC-B04",
        Cost="3",
        Price="20",
        Condition="fair",  # records[1] is in good condition
    )
    assert len(cleaning.clean_rows([other_copy], records, today).records) == 1


def test_a_missing_column_stops_the_import(today):
    rows = [{"Title": "Dune", "Author": "Frank Herbert", "Genre": "fiction", "Cost": "10"}]
    with pytest.raises(ValueError, match="The CSV has no kind, shelf, price column"):
        cleaning.clean_rows(rows, [], today)


def test_a_file_without_rows_gives_an_empty_report(today):
    report = cleaning.clean_rows([], [], today)
    assert (report.rows_read, report.records, report.rejected) == (0, [], [])

"""Tests for main.py (owner: Yohannes).

Tests that change data work on a temporary copy of the shop (tmp_path), and tests that only
check what main.py does stand in for the other layers with monkeypatch.
"""

import io
import json
import sys
from datetime import date
from pathlib import Path

import pytest

from bookstore import main as cli

COMMANDS = [
    "add", "list", "show", "update", "delete", "sell", "undo",
    "import", "report", "export", "backup",
]  # fmt: skip

ADD_DUNE = [
    "add", "new", "Dune",
    "--author", "frank herbert",
    "--genre", " Science  Fiction ",
    "--shelf", "sci-a02",
    "--cost", "10.40",
    "--price", "18.90",
    "--qty", "2",
    "--acquired", "2026-10-01",
    "--isbn", "978-0-441-17271-9",
    "--publisher", "Ace",
    "--reorder-at", "3",
]  # fmt: skip

ADD_USED = [
    "add", "used", "Cien años de soledad",
    "--author", "Gabriel García Márquez",
    "--genre", "fiction",
    "--shelf", "FIC-B04",
    "--cost", "4",
    "--price", "20",
    "--condition", "good",
]  # fmt: skip


def no_books():
    """Stand in for storage.load_books() on an empty shop."""
    return []


def write_records(folder, records):
    """Write records straight to data/records.json, as if earlier commands had added them."""
    data = folder / "data"
    data.mkdir()
    (data / "records.json").write_text(json.dumps(records), encoding="utf-8")


# --- The parser -------------------------------------------------------------------------


def test_help_lists_at_least_five_subcommands(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.build_parser().parse_args(["--help"])
    assert exit_info.value.code == 0
    help_text = capsys.readouterr().out
    assert len(COMMANDS) >= 5
    for command in COMMANDS:
        assert command in help_text


def test_add_used_book_keeps_its_own_fields():
    args = cli.build_parser().parse_args(ADD_USED)
    assert (args.command, args.kind, args.condition, args.qty) == ("add", "used", "good", "1")


def test_unknown_kind_is_rejected_without_a_crash(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["add", "comic", "Watchmen"])
    assert exit_info.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("argv", "suggestion"),
    [
        (["lst"], "'list'"),
        (["add", "usd", "Dune"], "'used'"),
        (["report", "valuaton"], "'valuation'"),
    ],
)
def test_typos_get_a_suggestion(capsys, argv, suggestion):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(argv)
    assert exit_info.value.code == 2
    assert f"maybe you meant {suggestion}" in capsys.readouterr().err


def test_book_id_must_be_a_number(capsys):
    with pytest.raises(SystemExit):
        cli.main(["show", "seven"])
    assert "invalid int value" in capsys.readouterr().err


# --- Routing and errors -------------------------------------------------------------------


@pytest.mark.parametrize(
    "argv",
    [ADD_USED, ["list"], ["show", "1"], ["update", "1"], ["delete", "1"], ["sell", "1"],
     ["report", "valuation"], ["export", "books"], ["backup"]],
)  # fmt: skip
def test_each_command_reaches_its_own_function(monkeypatch, argv):
    called = []
    monkeypatch.setattr(cli, f"cmd_{argv[0]}", lambda args: called.append(args.command))
    cli.run_command(cli.build_parser().parse_args(argv))
    assert called == [argv[0]]


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (KeyError("No book with id 7"), "Error: No book with id 7"),
        (ValueError("Price must be greater than 0."), "Error: Price must be greater than 0."),
        (FileNotFoundError("Nothing to back up yet."), "Error: Nothing to back up yet."),
        (
            PermissionError(13, "Permission denied", "data/records.json"),
            "Error: Cannot use data/records.json: Permission denied. Close any program that "
            "has it open, and check that it is not read-only.",
        ),
    ],
)
def test_expected_errors_become_one_line_messages(monkeypatch, error, message):
    def fail(args):
        raise error

    monkeypatch.setattr(cli, "cmd_list", fail)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["list"])
    assert exit_info.value.code == message


# --- add and list ---------------------------------------------------------------------------


def test_record_from_args_follows_the_record_format(records):
    record = cli.record_from_args(cli.build_parser().parse_args(ADD_DUNE))
    assert record == {**records[0], "id": None, "sales": []}


def test_list_on_an_empty_shop(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["list"])
    assert capsys.readouterr().out.strip() == "No books found."


def test_added_book_survives_a_restart(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(ADD_DUNE)
    assert capsys.readouterr().out.strip() == "Added #1: Dune"
    cli.main(["list"])  # a new command: it loads data/records.json again
    output = capsys.readouterr().out
    assert "Dune" in output
    assert "Total: 1" in output


@pytest.mark.parametrize(
    ("option", "bad_value"),
    [
        ("--price", "abc"),
        ("--price", "-5"),
        ("--qty", "2.5"),
        ("--isbn", "978-0-441-17271-8"),
        ("--shelf", "shelf 4"),
        ("--acquired", "2026-02-30"),
    ],
)
def test_bad_input_stops_with_one_error_and_saves_nothing(tmp_path, monkeypatch, option, bad_value):
    monkeypatch.chdir(tmp_path)
    argv = ADD_DUNE.copy()
    argv[argv.index(option) + 1] = bad_value
    with pytest.raises(SystemExit) as exit_info:
        cli.main(argv)
    assert str(exit_info.value.code).startswith("Error: ")
    assert not (tmp_path / "data" / "records.json").exists()


def test_list_filters_by_kind(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(ADD_DUNE)
    cli.main(ADD_USED)
    capsys.readouterr()
    cli.main(["list", "--kind", "used"])
    output = capsys.readouterr().out
    assert "Cien años de soledad" in output
    assert "Dune" not in output


# --- report ----------------------------------------------------------------------------------

VALUATION_ROWS = [
    {
        "kind": "used",
        "genre": "fiction",
        "copies": 1,
        "cost_value": 4.0,
        "retail_value": 12.0,
        "margin_percent": 66.67,
    },
]


def fake_layers(monkeypatch, report_name, rows):
    """Replace what cmd_report calls, so main.py's part runs before those modules exist."""
    calls = {}

    def fake_report(books, *args, **kwargs):
        calls["args"] = (books, *args)
        calls["kwargs"] = kwargs
        return rows

    monkeypatch.setattr(cli.validators, "validate_quantity", lambda text, **limits: int(text))
    monkeypatch.setattr(cli.storage, "load_books", no_books)
    monkeypatch.setattr(cli.reports, report_name, fake_report)
    return calls


def test_report_prints_its_title_and_a_table(monkeypatch, capsys):
    fake_layers(monkeypatch, "valuation", VALUATION_ROWS)
    cli.main(["report", "valuation"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "Inventory valuation and profit margin"
    assert lines[1].startswith("Kind")
    assert lines[3].startswith("used")
    assert lines[3].endswith("66.67")


def test_ranking_receives_the_validated_days_and_top(monkeypatch):
    calls = fake_layers(monkeypatch, "ranking", [])
    cli.main(["report", "ranking", "--days", "30", "--top", "3"])
    assert calls["kwargs"] == {"days": 30, "top": 3}


def test_report_with_no_rows_says_so(monkeypatch, capsys):
    fake_layers(monkeypatch, "action_alerts", [])
    cli.main(["report", "alerts"])
    assert capsys.readouterr().out.splitlines()[-1] == "Nothing to report."


@pytest.mark.parametrize("bad_value", ["0", "-3", "abc", "2.5"])
def test_bad_days_stop_with_one_error(bad_value):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["report", "ranking", "--days", bad_value])
    assert str(exit_info.value.code).startswith("Error: ")


def test_valuation_of_an_empty_shop(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["report", "valuation"])
    assert capsys.readouterr().out.splitlines()[-1] == "Nothing to report."


def test_valuation_ends_with_the_median_and_mean_margin(monkeypatch, capsys):
    fake_layers(monkeypatch, "valuation", VALUATION_ROWS)
    cli.main(["report", "valuation"])
    last_line = capsys.readouterr().out.splitlines()[-1]
    assert last_line == "Median margin 66.67% · mean margin 66.67%"


def test_ranking_ends_with_a_chart_of_the_copies_sold(monkeypatch, capsys):
    rows = [
        {"group": "bestseller", "rank": 1, "id": 1, "title": "Dune", "units_sold": 4},
        {"group": "bestseller", "rank": 2, "id": 2, "title": "Emma", "units_sold": 2},
        {"group": "dead stock", "rank": 1, "id": 3, "title": "Ficciones", "units_sold": 0},
    ]
    fake_layers(monkeypatch, "ranking", rows)
    cli.main(["report", "ranking"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[-3:] == ["Copies sold", f"Dune  {'█' * 30} 4", f"Emma  {'█' * 15} 2"]


def test_ranking_with_no_sales_draws_no_chart(monkeypatch, capsys):
    fake_layers(monkeypatch, "ranking", [])
    cli.main(["report", "ranking"])
    output = capsys.readouterr().out
    assert output.splitlines()[-1] == "Nothing to report."
    assert "Copies sold" not in output


# --- show, delete, export and backup --------------------------------------------------------


def test_backup_prints_where_the_copy_went(monkeypatch, capsys):
    monkeypatch.setattr(cli.storage, "backup", lambda: Path("data/backups/records_1.json"))
    cli.main(["backup"])
    output = capsys.readouterr().out.strip()
    assert output.startswith("Backup saved to ")
    assert output.endswith("records_1.json")


def test_export_books_writes_the_book_rows(monkeypatch, capsys):
    rows = [{"id": 1, "title": "Dune"}, {"id": 2, "title": "Cien años de soledad"}]
    exported = {}

    def fake_export_csv(rows, name):
        exported["rows"], exported["name"] = rows, name
        return Path("exports/books_1.csv")

    monkeypatch.setattr(cli.storage, "load_books", no_books)
    monkeypatch.setattr(cli.display, "book_rows", lambda books: rows)
    monkeypatch.setattr(cli.storage, "export_csv", fake_export_csv)
    cli.main(["export", "books"])
    assert exported == {"rows": rows, "name": "books"}
    assert capsys.readouterr().out.startswith("Exported 2 rows to ")


def test_export_ranking_uses_the_default_period(monkeypatch):
    calls = fake_layers(monkeypatch, "ranking", [{"rank": 1}])
    monkeypatch.setattr(cli.storage, "export_csv", lambda rows, name: Path(f"exports/{name}.csv"))
    cli.main(["export", "ranking"])
    assert calls["kwargs"] == {"days": cli.DEFAULT_DAYS, "top": cli.DEFAULT_TOP}


def test_show_prints_the_details_of_one_book(tmp_path, monkeypatch, capsys, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["show", "2"])
    output = capsys.readouterr().out
    assert "Cien años de soledad" in output
    assert "12.00" in output  # the price of a used book in good condition


@pytest.mark.parametrize("command", ["show", "delete"])
def test_unknown_id_stops_with_one_error(tmp_path, monkeypatch, records, command):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    with pytest.raises(SystemExit) as exit_info:
        cli.main([command, "99"])
    assert exit_info.value.code == "Error: No book with id 99"


def test_deleted_book_is_gone_after_a_restart(tmp_path, monkeypatch, capsys, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["delete", "2"])
    assert capsys.readouterr().out.strip() == "Deleted #2: Cien años de soledad"
    saved = json.loads((tmp_path / "data" / "records.json").read_text(encoding="utf-8"))
    assert [record["id"] for record in saved] == [1, 3]


def test_export_books_writes_a_csv_file(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["export", "books"])
    [csv_file] = (tmp_path / "exports").glob("books_*.csv")
    lines = csv_file.read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("id,kind,title")
    assert len(lines) == 4


def test_backup_copies_the_data_file(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["backup"])
    [copy] = (tmp_path / "data" / "backups").glob("records_*.json")
    original = tmp_path / "data" / "records.json"
    assert copy.read_text(encoding="utf-8") == original.read_text(encoding="utf-8")


def test_backup_without_a_data_file_stops_with_one_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["backup"])
    assert str(exit_info.value.code).startswith("Error: ")


# --- update and sell --------------------------------------------------------------------------


class FakeBook:
    """A book with only a title, for the messages main.py prints."""

    def __init__(self, title):
        self.title = title

    def __str__(self):
        return f"#2 {self.title}"


class FakeInventory:
    """Stands in for Inventory until inventory.py is merged, and remembers what it was asked."""

    def __init__(self):
        self.calls = []

    def update(self, book_id, changes):
        self.calls.append(("update", book_id, changes))
        return FakeBook("Cien años de soledad")

    def sell(self, book_id, quantity, sold_on):
        self.calls.append(("sell", book_id, quantity, sold_on))
        return 24.0

    def get(self, book_id):
        return FakeBook("Cien años de soledad")

    def books(self):
        return []


def fake_inventory(monkeypatch):
    """Replace Inventory, storage and the validators that update and sell call."""
    inventory = FakeInventory()
    monkeypatch.setattr(cli, "Inventory", lambda books: inventory)
    monkeypatch.setattr(cli.storage, "load_books", no_books)
    monkeypatch.setattr(
        cli.storage, "save_books", lambda books, change: inventory.calls.append("save")
    )
    monkeypatch.setattr(cli.validators, "validate_price", float)
    monkeypatch.setattr(cli.validators, "validate_quantity", lambda text, **limits: int(text))
    monkeypatch.setattr(
        cli.validators, "validate_date", lambda text, **limits: date.fromisoformat(text)
    )
    return inventory


def test_update_without_options_stops_with_one_error():
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["update", "2"])
    assert str(exit_info.value.code).startswith("Error: Nothing to update")


def test_update_changes_only_the_options_given(monkeypatch, capsys):
    inventory = fake_inventory(monkeypatch)
    cli.main(["update", "2", "--price", "22", "--qty", "3"])
    assert inventory.calls == [("update", 2, {"base_price": 22.0, "quantity": 3}), "save"]
    assert capsys.readouterr().out.splitlines()[0] == "Updated #2: Base price, Quantity"


def test_update_can_unsign_a_collector_book(monkeypatch):
    inventory = fake_inventory(monkeypatch)
    cli.main(["update", "3", "--no-signed"])
    assert inventory.calls[0] == ("update", 3, {"signed": False})


def test_sell_records_the_validated_sale(monkeypatch, capsys):
    inventory = fake_inventory(monkeypatch)
    cli.main(["sell", "2", "--qty", "2", "--date", "2026-12-01"])
    assert inventory.calls == [("sell", 2, 2, date(2026, 12, 1)), "save"]
    assert capsys.readouterr().out.strip() == "Sold 2 x #2 Cien años de soledad for €24.00"


def test_updated_price_is_saved(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["update", "2", "--price", "22"])
    saved = json.loads((tmp_path / "data" / "records.json").read_text(encoding="utf-8"))
    assert saved[1]["base_price"] == 22.0


def test_update_a_field_the_kind_does_not_have(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["update", "1", "--condition", "good"])  # book 1 is a new book
    assert str(exit_info.value.code).startswith("Error: ")


def test_selling_more_than_in_stock_saves_nothing(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    data_file = tmp_path / "data" / "records.json"
    before = data_file.read_text(encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["sell", "2", "--qty", "5"])  # only 1 copy in stock
    assert str(exit_info.value.code).startswith("Error: ")
    assert data_file.read_text(encoding="utf-8") == before


# --- what the interactive shell asks of main.py ------------------------------------------------


def test_shop_status_counts_books_copies_and_alerts(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    assert cli.shop_status().startswith("3 books, 4 copies in stock.")


def test_describe_book_for_the_delete_question(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    assert cli.describe_book(2) == "#2 Cien años de soledad"
    with pytest.raises(KeyError):
        cli.describe_book(99)


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        ([*ADD_DUNE[:-4], "--publisher", "  ", "--reorder-at", "3"], "Error: Publisher is empty"),
        (["list", "--search", "  "], "Error: Search text is empty"),
        (["update", "1", "--publisher", "  "], "Error: Publisher is empty"),
    ],
)
def test_an_empty_text_option_is_named_in_the_error(tmp_path, monkeypatch, records, argv, message):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(argv)
    assert str(exit_info.value.code).startswith(message)


# --- import and undo --------------------------------------------------------------------------

SHOP_CSV = """Type,Title,Author,Genre,ISBN,Shelf,Cost,Price,Qty,Publisher,Condition
new,Dune,frank herbert,Science Fiction,978-0-441-17271-9,SCI-A02,10.40,18.90,2,Ace,
used,Emma,jane austen,fiction,,FIC-B02,3,12,1,,good
used,Persuasion,Jane Austen,fiction,,FIC-B02,3,free,1,,good
"""
MESSY_SAMPLE = Path(__file__).parent.parent / "data" / "messy_shop.csv"
SAMPLE_DATA = Path(__file__).parent.parent / "data" / "sample.json"


def open_shop(folder, monkeypatch, records):
    """Work in folder, with the conftest records as the shop and shop.csv ready to import."""
    monkeypatch.chdir(folder)
    write_records(folder, records)
    (folder / "shop.csv").write_text(SHOP_CSV, encoding="utf-8")


def test_import_adds_the_clean_rows_and_prints_the_report(tmp_path, monkeypatch, capsys, records):
    open_shop(tmp_path, monkeypatch, records)
    cli.main(["import", "shop.csv"])
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == [
        "Cleaning report for shop.csv",
        "Read 3 rows: 1 to add, 1 rejected, 1 duplicate removed.",
    ]
    assert "  line 2: Dune is already in the shop as #1" in lines
    assert lines[-1] == "Imported 1 book from shop.csv: #4. Type undo to take them out again."
    cli.main(["show", "4"])
    assert "Jane Austen" in capsys.readouterr().out


def test_import_dry_run_saves_nothing(tmp_path, monkeypatch, capsys, records):
    open_shop(tmp_path, monkeypatch, records)
    before = (tmp_path / "data" / "records.json").read_text(encoding="utf-8")
    cli.main(["import", "shop.csv", "--dry-run"])
    assert capsys.readouterr().out.splitlines()[-1] == "Nothing saved: this was a --dry-run."
    assert (tmp_path / "data" / "records.json").read_text(encoding="utf-8") == before


def test_importing_the_same_file_twice_adds_nothing_the_second_time(
    tmp_path, monkeypatch, capsys, records
):
    open_shop(tmp_path, monkeypatch, records)
    cli.main(["import", "shop.csv"])
    cli.main(["import", "shop.csv"])
    output = capsys.readouterr().out
    assert "  line 3: Emma is already in the shop as #4" in output
    assert output.splitlines()[-1] == "Nothing to add."


def test_import_of_a_missing_file_stops_with_one_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["import", "missing.csv"])
    assert exit_info.value.code == "Error: No CSV file at missing.csv"


def test_the_messy_sample_imports_into_the_sample_shop(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, json.loads(SAMPLE_DATA.read_text(encoding="utf-8")))
    cli.main(["import", str(MESSY_SAMPLE)])
    lines = capsys.readouterr().out.splitlines()
    assert lines[1] == "Read 14 rows: 7 to add, 5 rejected, 2 duplicates removed."
    assert lines[-1].startswith("Imported 7 books from ")


def test_one_undo_takes_out_every_imported_book(tmp_path, monkeypatch, capsys, records):
    open_shop(tmp_path, monkeypatch, records)
    cli.main(["import", "shop.csv"])
    cli.main(["undo"])
    last_line = capsys.readouterr().out.splitlines()[-1]
    assert last_line == 'Undid "Imported 1 book from shop.csv": the shop has 3 books.'


def test_undo_brings_back_a_deleted_book(tmp_path, monkeypatch, capsys, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["delete", "2"])
    cli.main(["undo"])
    cli.main(["show", "2"])
    output = capsys.readouterr().out
    assert 'Undid "Deleted #2: Cien años de soledad": the shop has 3 books.' in output
    assert "Gabriel García Márquez" in output


def test_a_second_undo_stops_with_one_error(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["sell", "1"])
    cli.main(["undo"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["undo"])
    assert str(exit_info.value.code).startswith("Error: Nothing to undo")


# --- What the stress test found -------------------------------------------------------------


def test_streams_switch_to_utf8_where_windows_uses_its_old_code_page(monkeypatch):
    streams = {
        name: io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        for name in ("stdin", "stdout", "stderr")
    }
    for name, stream in streams.items():
        monkeypatch.setattr(sys, name, stream)
    cli.use_utf8()
    assert {stream.encoding for stream in streams.values()} == {"utf-8"}
    sys.stdout.write("█ Kafka on the Shore 海辺のカフカ")
    sys.stdout.flush()
    assert (
        streams["stdout"].buffer.getvalue().decode("utf-8") == "█ Kafka on the Shore 海辺のカフカ"
    )


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["report", "ranking", "--days", "4000"], "Error: 4000 is too high"),
        (["sell", "1", "--date", "2999-01-01"], "Error: Date 2999-01-01 is in the future"),
        (["sell", "1", "--date", ""], "Error: Date is empty"),
        ([*ADD_USED, "--qty", ""], "Error: Number is empty"),
        ([*ADD_USED, "--price", "5000000"], "Error: Price 5000000 is too high"),
        (["list", "--search", ""], "Error: Search text is empty"),
        (["list", "--genre", ""], "Error: Genre is empty"),
    ],
)  # fmt: skip
def test_values_found_by_the_stress_test_stop_with_one_error(
    tmp_path, monkeypatch, records, argv, message
):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(argv)
    assert str(exit_info.value.code).startswith(message)


def test_a_folder_where_the_data_file_should_be_stops_with_one_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "records.json").mkdir(parents=True)
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["list"])
    assert str(exit_info.value.code).startswith("Error: Cannot use data")


def test_a_file_where_the_exports_folder_should_be_stops_with_one_error(
    tmp_path, monkeypatch, records
):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    (tmp_path / "exports").write_text("not a folder", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["export", "books"])
    assert str(exit_info.value.code).startswith("Error: Cannot use exports")


def test_undo_repairs_a_data_file_broken_after_the_last_change(tmp_path, monkeypatch, records):
    monkeypatch.chdir(tmp_path)
    write_records(tmp_path, records)
    cli.main(["sell", "1"])
    (tmp_path / "data" / "records.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["list"])
    assert "use undo to go back" in str(exit_info.value.code)
    cli.main(["undo"])
    cli.main(["show", "1"])

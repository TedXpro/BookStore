"""Tests for main.py (owner: Yohannes).

Tests marked @needs(...) call modules that teammates are still writing: remove the mark
once the issues it names are merged.
"""

import pytest

from bookstore import main as cli

COMMANDS = ["add", "list", "show", "update", "delete", "sell", "report", "export", "backup"]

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


def needs(*issues):
    """Skip a test until the issues it depends on are merged."""
    return pytest.mark.skip(reason=f"needs {', '.join(issues)} merged")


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


@needs("#7", "#14")
def test_record_from_args_follows_the_record_format(records):
    record = cli.record_from_args(cli.build_parser().parse_args(ADD_DUNE))
    assert record == {**records[0], "id": None, "sales": []}


@needs("#5", "#6")
def test_list_on_an_empty_shop(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["list"])
    assert capsys.readouterr().out.strip() == "No books found."


@needs("#3", "#5", "#6", "#7", "#14")
def test_added_book_survives_a_restart(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(ADD_DUNE)
    assert capsys.readouterr().out.strip() == "Added #1: Dune"
    cli.main(["list"])  # a new command: it loads data/records.json again
    output = capsys.readouterr().out
    assert "Dune" in output
    assert "Total: 1" in output


@needs("#3", "#5", "#6", "#7", "#14")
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


@needs("#3", "#5", "#6", "#7", "#12", "#14")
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

    def no_books():
        return []

    monkeypatch.setattr(cli.validators, "validate_quantity", lambda text, minimum=0: int(text))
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


@needs("#7")
@pytest.mark.parametrize("bad_value", ["0", "-3", "abc", "2.5"])
def test_bad_days_stop_with_one_error(bad_value):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["report", "ranking", "--days", bad_value])
    assert str(exit_info.value.code).startswith("Error: ")


@needs("#3", "#5", "#7", "#16")
def test_valuation_of_an_empty_shop(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cli.main(["report", "valuation"])
    assert capsys.readouterr().out.splitlines()[-1] == "Nothing to report."

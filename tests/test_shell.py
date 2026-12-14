"""Tests for the interactive shell: shell.py, questions.py and completion.py (owner: Yohannes).

A test "types" into the shell with typing(), and a fake run function records every command
it receives, so these tests need no data file. The guided add swaps the validators it uses
for small checks, so the shell's own behaviour is tested on its own.
"""

from datetime import date

import pytest

from bookstore import completion, questions, shell
from bookstore import main as cli

ALL_COMMANDS = [
    "add", "list", "show", "update", "delete", "sell", "undo",
    "import", "report", "export", "backup",
]  # fmt: skip

# The answers to the guided add of a used book, in the order they are asked. The three empty
# ones take the default copies and arrival date, and skip the ISBN.
USED_ANSWERS = [
    "used", "Rayuela", "Julio Cortázar", "fiction", "FIC-B12", "6", "15", "", "", "", "fair",
]  # fmt: skip


def typing(*lines):
    """Return a read_line function that types these lines, then presses Ctrl-D.

    A line can be KeyboardInterrupt, to press Ctrl-C. Every prompt shown is kept in
    read_line.prompts.
    """
    remaining = list(lines)
    prompts = []

    def read_line(prompt):
        prompts.append(prompt)
        if not remaining:
            raise EOFError
        line = remaining.pop(0)
        if line is KeyboardInterrupt:
            raise KeyboardInterrupt
        return line

    read_line.prompts = prompts
    return read_line


class FakeRun:
    """Stands in for main.run_safely: records each command and can return an error."""

    def __init__(self, errors=None):
        self.commands = []
        self.args = []
        self.errors = errors or {}

    def __call__(self, args):
        self.commands.append(args.command)
        self.args.append(args)
        return self.errors.get(args.command)


def run_session(*lines, errors=None, status=None, describe=None):
    """Run a whole session with these lines; return the fake run, with the prompts shown."""
    run = FakeRun(errors)
    read_line = typing(*lines)
    shell.start(cli.build_parser(), run, read_line, status=status, describe=describe)
    run.prompts = read_line.prompts
    return run


@pytest.fixture
def checked(monkeypatch):
    """Swap the validators of the guided add for small checks that work like the real ones."""

    def price(text):
        try:
            value = float(text)
        except ValueError:
            raise ValueError(f"Price {text!r} is not a number, for example 12.50.") from None
        if value <= 0:
            raise ValueError("Price must be greater than 0.")
        return value

    text_checks = [
        "validate_title",
        "validate_author",
        "validate_genre",
        "validate_shelf_code",
        "validate_isbn",
        "validate_condition",
        "clean_text",
    ]
    for name in text_checks:
        monkeypatch.setattr(questions, name, str.strip)
    monkeypatch.setattr(questions, "validate_price", price)
    monkeypatch.setattr(questions, "validate_quantity", int)
    monkeypatch.setattr(questions, "validate_rarity", int)
    monkeypatch.setattr(questions, "validate_date", lambda text, **limits: date.fromisoformat(text))


# --- Step 1: the prompt -----------------------------------------------------------------------


def test_commands_use_the_same_syntax_as_the_command_line():
    run = run_session("list --kind used", "show 2", "report ranking --days 30")
    assert run.commands == ["list", "show", "report"]
    assert run.args[0].kind == "used"
    assert run.args[2].days == "30"


def test_quoted_titles_stay_one_word():
    run = run_session(
        'add used "Cien años de soledad" --author "Gabriel García Márquez" --genre fiction '
        "--shelf FIC-B04 --cost 4 --price 20 --condition good"
    )
    assert run.args[0].title == "Cien años de soledad"
    assert run.args[0].author == "Gabriel García Márquez"


@pytest.mark.parametrize("word", ["quit", "exit", "QUIT", "  exit  "])
def test_quit_or_exit_ends_the_session(word, capsys):
    run = run_session(word, "list")
    assert run.commands == []
    assert capsys.readouterr().out.strip().endswith("Goodbye!")


def test_ctrl_d_ends_the_session(capsys):
    run_session()
    assert capsys.readouterr().out.strip().endswith("Goodbye!")


def test_ctrl_c_cancels_the_line_and_keeps_going():
    run = run_session(KeyboardInterrupt, "list")
    assert run.commands == ["list"]


def test_empty_lines_do_nothing():
    run = run_session("", "   ", "list")
    assert run.commands == ["list"]


def test_an_error_is_printed_and_the_session_goes_on(capsys):
    run = run_session("show 99", "list", errors={"show": "Error: No book with id 99"})
    assert run.commands == ["show", "list"]
    assert "Error: No book with id 99" in capsys.readouterr().err


def test_a_typo_gets_a_suggestion_and_the_session_goes_on(capsys):
    run = run_session("lst", "list")
    assert run.commands == ["list"]
    assert "maybe you meant 'list'" in capsys.readouterr().err


def test_a_missing_option_does_not_end_the_session():
    run = run_session("add used Dune", "list")
    assert run.commands == ["list"]


def test_an_unclosed_quote_is_an_error_not_a_crash(capsys):
    run = run_session('add used "Dune', "list")
    assert run.commands == ["list"]
    assert "Error:" in capsys.readouterr().err


def test_help_lists_every_command(capsys):
    run = run_session("help")
    assert run.commands == []
    output = capsys.readouterr().out
    for command in ALL_COMMANDS:
        assert command in output


@pytest.mark.parametrize("line", ["help sell", "sell --help"])
def test_help_for_one_command_shows_its_options(line, capsys):
    run = run_session(line, "list")
    assert run.commands == ["list"]
    assert "--qty" in capsys.readouterr().out


def test_bookstore_with_no_command_opens_the_shell(monkeypatch):
    opened = []
    monkeypatch.setattr(
        cli.shell, "start", lambda parser, run, **hooks: opened.append((run, hooks))
    )
    cli.main([])
    assert opened == [(cli.run_safely, {"status": cli.shop_status, "describe": cli.describe_book})]


# --- Step 2: welcome, delete question, guided add ------------------------------------------


def test_welcome_shows_the_shop_status(capsys):
    run_session(status=lambda: "36 books, 247 copies in stock.")
    assert "36 books, 247 copies in stock." in capsys.readouterr().out


def test_a_broken_data_file_is_reported_and_the_session_goes_on(capsys):
    def broken():
        raise ValueError("data/records.json is corrupted")

    run = run_session("list", status=broken)
    assert run.commands == ["list"]
    assert "Error: data/records.json is corrupted" in capsys.readouterr().err


def test_a_locked_data_file_is_reported_and_the_session_goes_on(capsys):
    def locked():
        raise PermissionError(13, "Permission denied", "data/records.json")

    run = run_session("list", status=locked)
    assert run.commands == ["list"]
    assert "Error: Cannot use data/records.json: Permission denied." in capsys.readouterr().err


@pytest.mark.parametrize(
    ("line", "words"),
    [
        (r"import data\shop.csv --dry-run", ["import", r"data\shop.csv", "--dry-run"]),
        ('add new "Cien años de soledad"', ["add", "new", "Cien años de soledad"]),
        ("list --search C#", ["list", "--search", "C#"]),
    ],
)
def test_lines_are_split_like_a_terminal_but_keep_windows_paths(line, words):
    assert shell.split_words(line) == words


def test_a_windows_path_reaches_the_command_as_typed():
    run = run_session(r"import C:\Users\shop\books.csv")
    assert run.commands == ["import"]
    assert str(run.args[0].file) == r"C:\Users\shop\books.csv"


@pytest.mark.parametrize(
    ("answer", "deleted"), [("y", True), ("YES", True), ("n", False), ("", False)]
)
def test_delete_asks_first(answer, deleted, capsys):
    run = run_session("delete 36", answer, describe=lambda book_id: f"#{book_id} Dune")
    assert run.commands == (["delete"] if deleted else [])
    assert "Delete #36 Dune? [y/N]" in run.prompts[1]
    if not deleted:
        assert "Nothing deleted." in capsys.readouterr().out


def test_delete_of_an_unknown_id_asks_nothing_and_reports_the_error():
    def unknown(book_id):
        raise KeyError(f"No book with id {book_id}")

    run = run_session("delete 99", describe=unknown)
    assert run.commands == ["delete"]
    assert len(run.prompts) == 2  # "delete 99", then Ctrl-D: no question in between


def test_guided_add_asks_for_each_field_and_runs_a_normal_add(checked):
    run = run_session("add", *USED_ANSWERS)
    [args] = run.args
    assert (args.command, args.kind, args.title, args.author) == (
        "add",
        "used",
        "Rayuela",
        "Julio Cortázar",
    )
    assert (args.cost, args.price, args.qty, args.condition, args.isbn) == (
        "6.0",
        "15.0",
        "1",
        "fair",
        None,
    )
    assert args.acquired == date.today().isoformat()


def test_guided_add_asks_again_after_a_bad_answer(checked, capsys):
    answers = USED_ANSWERS.copy()
    answers.insert(5, "abc")  # a cost that is not a number, before the right one
    run = run_session("add", *answers)
    assert run.args[0].cost == "6.0"
    assert "'abc' is not a number" in capsys.readouterr().err
    assert sum(prompt.startswith("What the shop paid") for prompt in run.prompts) == 2


def test_guided_add_needs_an_answer_where_there_is_no_default(checked, capsys):
    answers = USED_ANSWERS.copy()
    answers.insert(1, "")  # Enter on the title
    run = run_session("add", *answers)
    assert run.args[0].title == "Rayuela"
    assert "This one is needed." in capsys.readouterr().err


def test_guided_add_asks_again_for_an_unknown_kind(checked, capsys):
    run = run_session("add", "comic", *USED_ANSWERS)
    assert run.args[0].kind == "used"
    assert "Choose one of: new, used, collector." in capsys.readouterr().err


def test_guided_add_of_a_new_book_asks_its_own_questions(checked):
    run = run_session(
        "add", "new", "Dune", "Frank Herbert", "science fiction", "SCI-A02", "10.4", "18.9",
        "2", "2026-10-01", "9780441172719", "Ace", "",
    )  # fmt: skip
    args = run.args[0]
    assert (args.isbn, args.publisher, args.reorder_at) == ("9780441172719", "Ace", "2")
    assert (args.qty, args.acquired) == ("2", "2026-10-01")


def test_guided_add_of_a_signed_collector_book(checked):
    run = run_session(
        "add", "collector", "Ficciones", "Jorge Luis Borges", "fiction", "RAR-C01", "600",
        "900", "", "", "", "4", "y",
    )  # fmt: skip
    args = run.args[0]
    assert (args.kind, args.rarity, args.signed, args.isbn) == ("collector", "4", True, None)


def test_ctrl_c_cancels_the_guided_add(checked, capsys):
    run = run_session("add", "used", "Rayuela", KeyboardInterrupt, "list")
    assert run.commands == ["list"]
    assert "Add cancelled: nothing was saved." in capsys.readouterr().out


def test_ctrl_d_cancels_the_guided_add_and_ends_the_session(checked):
    run = run_session("add", "used")
    assert run.commands == []


# --- questions.py ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("default", "prompt"),
    [(None, "Title: "), ("1", "Title [1]: "), ("", "Title (Enter to skip): ")],
)
def test_a_question_shows_its_default(default, prompt):
    assert questions.Question("title", "Title", str, default).prompt() == prompt


@pytest.mark.parametrize(
    ("question", "answer", "words"),
    [
        (questions.Question("title", "Title", str), "Dune", ["Dune"]),
        (
            questions.Question("--author", "Author", str),
            "Frank Herbert",
            ["--author", "Frank Herbert"],
        ),
        (questions.Question("--isbn", "ISBN", str, ""), "", []),
        (questions.Question("--signed", "Signed?", str, "no", flag=True), "yes", ["--signed"]),
        (questions.Question("--signed", "Signed?", str, "no", flag=True), "no", []),
    ],
)
def test_an_answer_becomes_command_line_words(question, answer, words):
    assert question.words(answer) == words


@pytest.mark.parametrize(
    ("text", "answer"), [("y", True), (" YES ", True), ("n", False), ("No", False)]
)
def test_yes_or_no(text, answer):
    assert questions.yes_or_no(text) is answer


def test_yes_or_no_rejects_anything_else():
    with pytest.raises(ValueError, match="Answer y or n"):
        questions.yes_or_no("maybe")


@pytest.mark.parametrize(
    ("value", "text"),
    [(True, "yes"), (False, "no"), (date(2026, 12, 3), "2026-12-03"), (12.5, "12.5")],
)
def test_as_text(value, text):
    assert questions.as_text(value) == text


# --- Step 3: Tab completion (colours are tested in test_display.py) ----------------------------


@pytest.fixture
def commands():
    return completion.command_words(cli.build_parser())


def test_command_words_come_from_the_parser(commands):
    assert list(commands) == ALL_COMMANDS
    assert commands["add"] == ["new", "used", "collector"]
    assert commands["report"] == ["valuation", "alerts", "ranking"]
    assert commands["export"] == ["books", "valuation", "alerts", "ranking"]
    assert commands["list"] == []


@pytest.mark.parametrize(
    ("line", "words"),
    [
        ("s", ["show", "sell"]),
        ("re", ["report"]),
        ("e", ["export", "exit"]),
        ("add ", ["new", "used", "collector"]),
        ("add u", ["used"]),
        ("help ex", ["export"]),
        ("show 2 ", []),
        ("zzz", []),
    ],
)
def test_completions(commands, line, words):
    assert completion.completions(line, commands) == words


def test_completion_of_an_empty_line_offers_every_command(commands):
    assert completion.completions("", commands) == [*ALL_COMMANDS, "help", "quit", "exit"]

"""Tests for shell.py (owner: Yohannes): step 1, the interactive prompt.

They are the specification of step 1: write shell.py until they all pass. A test "types"
into the shell with typing(), and a fake run function records every command it receives,
so these tests need no data file and no teammate's module.
"""

import pytest

from bookstore import main as cli
from bookstore import shell


def typing(*lines):
    """Return a read_line function that types these lines, then presses Ctrl-D.

    A line can also be an exception class, such as KeyboardInterrupt, to press Ctrl-C.
    """
    remaining = list(lines)

    def read_line(prompt):
        assert prompt == shell.PROMPT
        if not remaining:
            raise EOFError
        line = remaining.pop(0)
        if isinstance(line, type) and issubclass(line, BaseException):
            raise line
        return line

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


def run_session(*lines, errors=None):
    """Run a whole shell session with these lines, and return the fake run function."""
    run = FakeRun(errors)
    shell.start(cli.build_parser(), run, typing(*lines))
    return run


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
    for command in ["add", "list", "show", "update", "delete", "sell", "report", "export"]:
        assert command in output


@pytest.mark.parametrize("line", ["help sell", "sell --help"])
def test_help_for_one_command_shows_its_options(line, capsys):
    run = run_session(line, "list")
    assert run.commands == ["list"]
    assert "--qty" in capsys.readouterr().out


def test_bookstore_with_no_command_opens_the_shell(monkeypatch):
    opened = []
    monkeypatch.setattr(cli.shell, "start", lambda parser, run: opened.append(run))
    cli.main([])
    assert opened == [cli.run_safely]

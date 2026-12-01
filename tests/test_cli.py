"""Tests for the command-line parser in main.py (owner: Yohannes)."""

import pytest

from bookstore.main import COMMANDS, build_parser


def test_there_are_at_least_five_subcommands():
    assert len(COMMANDS) >= 5


def test_help_lists_every_subcommand(capsys):
    with pytest.raises(SystemExit) as exit_info:
        build_parser().parse_args(["--help"])
    assert exit_info.value.code == 0
    help_text = capsys.readouterr().out
    for command in COMMANDS:
        assert command in help_text


@pytest.mark.parametrize(
    "argv",
    ["list", "show 1", "delete 1", "sell 1", "report valuation", "export books", "backup"],
)
def test_every_command_parses_and_has_a_handler(argv):
    args = build_parser().parse_args(argv.split())
    assert args.command in COMMANDS


def test_add_used_book_keeps_its_own_fields():
    args = build_parser().parse_args(
        [
            "add", "used", "Cien años de soledad",
            "--author", "Gabriel García Márquez",
            "--genre", "fiction",
            "--shelf", "FIC-B04",
            "--cost", "4",
            "--price", "20",
            "--condition", "good",
        ]
    )  # fmt: skip
    assert (args.command, args.kind, args.condition, args.qty) == ("add", "used", "good", "1")


def test_unknown_kind_is_rejected_without_a_crash(capsys):
    with pytest.raises(SystemExit) as exit_info:
        build_parser().parse_args(["add", "comic", "Watchmen"])
    assert exit_info.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_book_id_must_be_a_number(capsys):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["show", "seven"])
    assert "invalid int value" in capsys.readouterr().err

"""Interactive shell: a `bookstore>` prompt that runs the same commands as the command line.

Owner: Yohannes. `uv run bookstore` with no command calls start(). Every line typed is split
the way a terminal splits it (shlex), parsed by the same argparse parser and run by the same
function as a single command, so the shell adds no second way of doing anything. With
main.py, this is the only module that reads input and prints.

main.py passes its parser and its run function in, so this module never imports main.py and
the dependencies stay one-way (Session XIII).
"""

import argparse
from collections.abc import Callable

PROMPT = "bookstore> "
QUIT_WORDS = ("quit", "exit")


def start(
    parser: argparse.ArgumentParser,
    run: Callable[[argparse.Namespace], str | None],
    read_line: Callable[[str], str] = input,
) -> None:
    """Show the prompt and run each line typed, until the user quits.

    What to write:
    - Before the loop: if sys.stdout has reconfigure(), switch it to line buffering
      (sys.stdout.reconfigure(line_buffering=True)) so Git Bash shows text at once. Then print
      one line on how to use the shell: type a command, "help" or "quit".
    - The loop: read a line with read_line(PROMPT), give it to run_line(), and stop when
      run_line() returns False.
    - Ctrl-D makes read_line() raise EOFError: end the session. Ctrl-C raises
      KeyboardInterrupt: print an empty line and show the prompt again, like a terminal.
    - At the end, print "Goodbye!".

    Args:
        parser: The parser of main.py, with every subcommand.
        run: Runs one parsed command and returns its error message, or None
            (main.run_safely).
        read_line: Shows a prompt and returns the line typed: input(), or a fake in tests.
    """
    raise NotImplementedError


def run_line(
    parser: argparse.ArgumentParser,
    run: Callable[[argparse.Namespace], str | None],
    line: str,
) -> bool:
    """Run one typed line, and return False when the user wants to quit.

    What to write:
    - An empty line (or only spaces) does nothing.
    - "quit" or "exit" (any case) ends the session.
    - "help" or "help <command>" goes to show_help().
    - Anything else: split it with shlex.split(), which raises ValueError for an unclosed
      quote (print it as "Error: ..."); parse the words with parser.parse_args(), which
      prints its own message and raises SystemExit on a mistake or on --help (catch it and
      carry on); then run(args), and print the error message it returns, if any.
    - Errors go to sys.stderr, like the single commands.

    Args:
        parser: The parser of main.py.
        run: Runs one parsed command and returns its error message, or None.
        line: The line exactly as typed.
    """
    raise NotImplementedError


def show_help(parser: argparse.ArgumentParser, words: list[str]) -> None:
    """Print every command, or the options of one command.

    What to write:
    - No words: print the parser's help (parser.format_help()), then remind the user of
      "help <command>" and "quit".
    - One command, such as ["add"]: let argparse print that command's help by parsing
      [command, "--help"], and catch the SystemExit it raises afterwards.

    Args:
        parser: The parser of main.py.
        words: The words after "help": [] for every command, or ["add"] for one.
    """
    raise NotImplementedError

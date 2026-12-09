"""Interactive shell: a `bookstore>` prompt that runs the same commands as the command line.

Owner: Yohannes. `uv run bookstore` with no command opens it. Every line typed is split the
way a terminal splits it (shlex), parsed by the same argparse parser and run by the same
function as a single command, so the shell adds no second way of doing anything. On top of
that it adds what only makes sense while a person is typing: a welcome line with the shop's
status, a question before deleting, a guided "add" that asks for each field (questions.py),
colours (display.py), and Tab completion where Python has readline (completion.py).

main.py passes in its parser and its functions, so this module never imports main.py and
the dependencies stay one-way (Session XIII). With main.py, it is the only module that
reads input and prints.
"""

import argparse
import shlex
import sys
from collections.abc import Callable
from datetime import date

from bookstore import display
from bookstore.completion import QUIT_WORDS, command_words, set_up_completion
from bookstore.questions import YES_WORDS, Question, add_questions, as_text, choice

PROMPT = "bookstore> "
# What the functions main.py passes in may raise when there is a problem with the data.
DATA_ERRORS = (ValueError, KeyError, FileNotFoundError)


class Shell:
    """One interactive session: reads lines and runs them as bookstore commands.

    Args:
        parser: The parser of main.py, with every subcommand.
        run: Runs one parsed command and returns its error message, or None.
        read_line: Shows a prompt and returns the line typed: input(), or a fake in tests.
        status: Returns the shop's status for the welcome line; None shows no status.
        describe: Returns "#<id> <title>" for a book id, to ask before deleting it; None
            deletes without asking.
    """

    def __init__(
        self,
        parser: argparse.ArgumentParser,
        run: Callable[[argparse.Namespace], str | None],
        read_line: Callable[[str], str] = input,
        *,
        status: Callable[[], str] | None = None,
        describe: Callable[[int], str] | None = None,
    ) -> None:
        self.parser = parser
        self.run = run
        self.read_line = read_line
        self.status = status
        self.describe = describe
        self.commands = command_words(parser)

    def loop(self) -> None:
        """Welcome the user, then run each line typed until "quit", "exit" or Ctrl-D."""
        if self.read_line is input:  # a person is typing, not a test
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(line_buffering=True)  # Git Bash then shows text at once
            set_up_completion(self.commands)
        self.welcome()
        while True:
            try:
                keep_going = self.run_line(self.read_line(display.styled(PROMPT, "bold")))
            except EOFError:  # Ctrl-D, or Ctrl-Z then Enter on Windows
                print()
                break
            except KeyboardInterrupt:  # Ctrl-C cancels the line, as in a terminal
                print()
                continue
            if not keep_going:
                break
        print(display.styled("Goodbye!", "dim"))

    def welcome(self) -> None:
        """Print the name of the tool, the shop's status and how to use the shell."""
        print(f"{display.styled('Bookstore', 'bold')}: interactive mode")
        if self.status is not None:
            try:
                print(self.status())
            except DATA_ERRORS as error:
                show_error(f"Error: {message(error)}")
        print('Type a command as you would after "bookstore", for example: list --kind used')
        print('"add" on its own asks for each field, "help" lists the commands, "quit" leaves.')

    def run_line(self, line: str) -> bool:
        """Run one typed line, and return False when the user wants to leave.

        Args:
            line: The line exactly as typed.
        """
        text = line.strip()
        if not text:
            return True
        if text.lower() in QUIT_WORDS:
            return False
        try:
            words = split_words(text)
        except ValueError as error:  # an unclosed quote
            show_error(f"Error: {error}.")
            return True
        if words[0] == "help":
            self.show_help(words[1:])
        elif words == ["add"]:
            self.guided_add()
        else:
            self.run_words(words)
        return True

    def run_words(self, words: list[str]) -> None:
        """Parse the words as a command and run it, asking first when it deletes a book.

        Args:
            words: The command and its arguments, as after "bookstore".
        """
        try:
            args = self.parser.parse_args(words)
        except SystemExit:  # argparse has printed the mistake, or the help that was asked for
            return
        if args.command == "delete" and not self.confirm_delete(args.book_id):
            print(display.styled("Nothing deleted.", "dim"))
            return
        error = self.run(args)
        if error:
            show_error(error)

    def show_help(self, words: list[str]) -> None:
        """Print every command, or the options of one command.

        Args:
            words: The words after "help": [] for every command, or ["add"] for one.
        """
        if words:
            self.run_words([words[0], "--help"])
            return
        print(self.parser.format_help())
        print('In this shell, type a command without "bookstore" in front of it.')
        print('"add" on its own asks for each field, and "help <command>" shows its options.')
        print('"undo" takes back the last change. Ctrl-C cancels a line; "quit" leaves.')

    def confirm_delete(self, book_id: int) -> bool:
        """Ask before deleting a book, and return True to go ahead.

        When the book cannot be described, for example because the id is unknown, nothing
        is asked: the delete command itself then reports the problem.

        Args:
            book_id: The book the user wants to delete.
        """
        if self.describe is None:
            return True
        try:
            book = self.describe(book_id)
        except DATA_ERRORS:
            return True
        question = f"Delete {book}? [y/N] "
        return self.read_line(display.styled(question, "yellow")).strip().lower() in YES_WORDS

    def guided_add(self) -> None:
        """Ask for every field of a new book, checking each answer, then add the book.

        The answers become the words of a normal add command, so the book goes through
        exactly the same checks and code as `bookstore add ...`. Ctrl-C or Ctrl-D cancels.
        """
        kinds = self.commands.get("add", [])
        try:
            kind = self.ask(Question("kind", f"Kind of book ({', '.join(kinds)})", choice(kinds)))
            words = ["add", kind]
            for question in add_questions(kind, date.today()):
                words += question.words(self.ask(question))
        except KeyboardInterrupt, EOFError:
            print()
            print(display.styled("Add cancelled: nothing was saved.", "dim"))
            return
        self.run_words(words)

    def ask(self, question: Question) -> str:
        """Ask a question until the answer passes its check, and return the answer as text.

        Args:
            question: What to ask, and how to check the answer.
        """
        while True:
            answer = self.read_line(question.prompt()).strip()
            if not answer:
                if question.default is not None:
                    return question.default
                show_error("  This one is needed.")
                continue
            try:
                return as_text(question.check(answer))
            except ValueError as error:
                show_error(f"  {error} Try again.")


def start(
    parser: argparse.ArgumentParser,
    run: Callable[[argparse.Namespace], str | None],
    read_line: Callable[[str], str] = input,
    *,
    status: Callable[[], str] | None = None,
    describe: Callable[[int], str] | None = None,
) -> None:
    """Open an interactive session and run it until the user leaves.

    Args:
        parser: The parser of main.py, with every subcommand.
        run: Runs one parsed command and returns its error message, or None.
        read_line: Shows a prompt and returns the line typed: input(), or a fake in tests.
        status: Returns the shop's status for the welcome line.
        describe: Returns "#<id> <title>" for a book id, to ask before deleting it.
    """
    Shell(parser, run, read_line, status=status, describe=describe).loop()


def split_words(line: str) -> list[str]:
    r"""Split a line into words the way a terminal does, but keep every backslash as typed.

    shlex.split() reads a backslash as an escape character, which would turn the Windows
    path data\shop.csv into datashop.csv, so the lexer here has none. Quotes still group
    words: add new "Cien años de soledad" gives 3 words.

    Args:
        line: The line as typed.

    Raises:
        ValueError: If a quote is not closed.
    """
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True  # split only on spaces, as shlex.split() does
    lexer.commenters = ""  # "#" starts no comment: titles may contain it
    lexer.escape = ""
    return list(lexer)


def message(error: Exception) -> str:
    """Return the text of an exception, without the quotes that KeyError adds.

    Args:
        error: The exception to describe.
    """
    return str(error.args[0]) if error.args else type(error).__name__


def show_error(text: str) -> None:
    """Print an error to stderr, in red when the terminal shows colours.

    Args:
        text: The message.
    """
    print(display.styled(text, "red", sys.stderr), file=sys.stderr)

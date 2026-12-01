"""Command-line interface: parse the command, call the right layer, print the result.

Owner: Yohannes. This is the only module that prints, and it never computes anything
itself: input checks live in validators.py, pricing and alert rules in models.py, stock
operations in inventory.py, files in storage.py and numbers in reports.py.
"""

import argparse
import sys
from collections.abc import Callable

KINDS = ("new", "used", "collector")
REPORTS = ("valuation", "alerts", "ranking")
EXPORTS = ("books", *REPORTS)


def build_parser() -> argparse.ArgumentParser:
    """Declare every subcommand, its arguments and its help text."""
    parser = argparse.ArgumentParser(
        prog="bookstore",
        description="Inventory, sales and edition-based pricing for independent bookstores.",
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    _declare_add(commands.add_parser("add", help="add a book: new, used or collector"))
    _declare_list(commands.add_parser("list", help="list books, optionally filtered"))
    _declare_book_id(commands.add_parser("show", help="show every detail of one book"))
    _declare_update(commands.add_parser("update", help="change the fields of a book"))
    _declare_book_id(commands.add_parser("delete", help="delete a book"))
    _declare_sell(commands.add_parser("sell", help="record a sale and take copies out of stock"))
    _declare_report(commands.add_parser("report", help="run one of the three reports"))
    _declare_export(commands.add_parser("export", help="export the books or a report to CSV"))
    commands.add_parser("backup", help="copy the data file to data/backups/ with a timestamp")
    return parser


def _declare_book_fields(parser: argparse.ArgumentParser) -> None:
    """Add the fields every kind of book has; values stay text until validators.py checks them."""
    parser.add_argument("title", help="book title")
    parser.add_argument("--author", required=True, help="author name")
    parser.add_argument("--genre", required=True, help='genre, for example "fiction"')
    parser.add_argument("--shelf", required=True, help="shelf code, for example FIC-B04")
    parser.add_argument("--cost", required=True, help="what the shop paid per copy, in euros")
    parser.add_argument("--price", required=True, help="base price per copy, in euros")
    parser.add_argument("--qty", default="1", help="copies in stock (default: 1)")
    parser.add_argument("--acquired", help="arrival date as YYYY-MM-DD (default: today)")


def _declare_add(parser: argparse.ArgumentParser) -> None:
    """Add one sub-command per kind of book, each with its own extra fields."""
    kinds = parser.add_subparsers(dest="kind", required=True, metavar="KIND")

    new = kinds.add_parser("new", help="a new copy from a publisher")
    _declare_book_fields(new)
    new.add_argument("--isbn", required=True, help="ISBN-10 or ISBN-13")
    new.add_argument("--publisher", required=True, help="who the shop reorders from")
    new.add_argument("--reorder-at", default="2", help="reorder at this stock (default: 2)")

    used = kinds.add_parser("used", help="a second-hand copy, priced by its condition")
    _declare_book_fields(used)
    used.add_argument("--isbn", help="ISBN-10 or ISBN-13, if the book has one")
    used.add_argument("--condition", required=True, help="like_new, good, fair or poor")

    collector = kinds.add_parser("collector", help="a rare or signed edition")
    _declare_book_fields(collector)
    collector.add_argument("--isbn", help="ISBN-10 or ISBN-13, if the book has one")
    collector.add_argument("--rarity", required=True, help="from 1 (uncommon) to 5 (unique)")
    collector.add_argument("--signed", action="store_true", help="the copy is signed")


def _declare_list(parser: argparse.ArgumentParser) -> None:
    """Add the optional filters of the list command."""
    parser.add_argument("--kind", choices=KINDS, help="only this kind of book")
    parser.add_argument("--genre", help="only this genre")
    parser.add_argument("--search", help="text to find in the title or the author")


def _declare_book_id(parser: argparse.ArgumentParser) -> None:
    """Add the id of the book a command acts on."""
    parser.add_argument("book_id", type=int, help="the book's id, as shown by list")


def _declare_update(parser: argparse.ArgumentParser) -> None:
    """Add every field as an optional flag: only the flags given are changed."""
    _declare_book_id(parser)
    parser.add_argument("--title", help="new title")
    parser.add_argument("--author", help="new author name")
    parser.add_argument("--genre", help="new genre")
    parser.add_argument("--shelf", help="new shelf code")
    parser.add_argument("--cost", help="new cost per copy, in euros")
    parser.add_argument("--price", help="new base price per copy, in euros")
    parser.add_argument("--qty", help="new number of copies in stock")
    parser.add_argument("--isbn", help="new ISBN")
    parser.add_argument("--publisher", help="new publisher (new books)")
    parser.add_argument("--reorder-at", help="new reorder threshold (new books)")
    parser.add_argument("--condition", help="new condition (used books)")
    parser.add_argument("--rarity", help="new rarity (collector books)")
    parser.add_argument(
        "--signed",
        action=argparse.BooleanOptionalAction,
        help="mark a collector book as signed, or --no-signed",
    )


def _declare_sell(parser: argparse.ArgumentParser) -> None:
    """Add the book, the quantity and the date of a sale."""
    _declare_book_id(parser)
    parser.add_argument("--qty", default="1", help="copies sold (default: 1)")
    parser.add_argument("--date", help="sale date as YYYY-MM-DD (default: today)")


def _declare_report(parser: argparse.ArgumentParser) -> None:
    """Add the report name and the options of the ranking."""
    parser.add_argument("name", choices=REPORTS, help="which report to run")
    parser.add_argument("--days", default="90", help="ranking period in days (default: 90)")
    parser.add_argument("--top", default="5", help="bestsellers to show (default: 5)")


def _declare_export(parser: argparse.ArgumentParser) -> None:
    """Add what to export."""
    parser.add_argument("what", choices=EXPORTS, help="the book list or one of the reports")


def cmd_add(args: argparse.Namespace) -> None:
    """Add a book.

    Validate every field with validators.py, build a record dict in the format of
    docs/record-format.md, turn it into the right subclass with Book.from_dict(), add it
    with Inventory.add(), save, and print "Added #<id>: <title>".
    """
    raise NotImplementedError


def cmd_list(args: argparse.Namespace) -> None:
    """List books: filter with Inventory.search() and print str(book) for each one."""
    raise NotImplementedError


def cmd_show(args: argparse.Namespace) -> None:
    """Print every field of one book, its selling price and its alerts."""
    raise NotImplementedError


def cmd_update(args: argparse.Namespace) -> None:
    """Validate only the flags that were given, apply them with Inventory.update() and save."""
    raise NotImplementedError


def cmd_delete(args: argparse.Namespace) -> None:
    """Remove the book with Inventory.remove(), save, and print what was deleted."""
    raise NotImplementedError


def cmd_sell(args: argparse.Namespace) -> None:
    """Validate the quantity and the date, call Inventory.sell(), save and print the total."""
    raise NotImplementedError


def cmd_report(args: argparse.Namespace) -> None:
    """Run the chosen function of reports.py and print its rows as a table."""
    raise NotImplementedError


def cmd_export(args: argparse.Namespace) -> None:
    """Build the rows (to_dict() of every book, or a report), export them and print the path."""
    raise NotImplementedError


def cmd_backup(args: argparse.Namespace) -> None:
    """Call storage.backup() and print where the copy was saved."""
    raise NotImplementedError


COMMANDS: dict[str, Callable[[argparse.Namespace], None]] = {
    "add": cmd_add,
    "list": cmd_list,
    "show": cmd_show,
    "update": cmd_update,
    "delete": cmd_delete,
    "sell": cmd_sell,
    "report": cmd_report,
    "export": cmd_export,
    "backup": cmd_backup,
}


def _message(error: Exception) -> str:
    """Return the text of an exception, without the quotes that KeyError adds."""
    return str(error.args[0]) if error.args else type(error).__name__


def main(argv: list[str] | None = None) -> None:
    """Run one command, turning every expected error into a one-line message.

    Args:
        argv: The arguments to parse; None means the real command line.
    """
    args = build_parser().parse_args(argv)
    try:
        COMMANDS[args.command](args)
    except NotImplementedError:
        # Remove this branch once every command is implemented.
        sys.exit(f"bookstore {args.command}: not implemented yet.")
    except (ValueError, KeyError, FileNotFoundError) as error:
        sys.exit(f"Error: {_message(error)}")


if __name__ == "__main__":
    main()

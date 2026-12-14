"""Command-line interface: parse the command, call the right layer, print the result.

Owner: Yohannes. With shell.py, this is the only module that prints, and it never
computes anything itself: input checks live in validators.py and cleaning.py, pricing and
alert rules in models.py, stock operations in inventory.py, files in storage.py, numbers in
reports.py and the layout of what it prints in display.py. Run with no command, it opens
the interactive shell of shell.py instead.
"""

import argparse
import io
import sys
from datetime import date
from pathlib import Path

from bookstore import cleaning, display, reports, shell, storage, validators
from bookstore.inventory import Inventory
from bookstore.models import Book

REPORTS = ("valuation", "alerts", "ranking")
EXPORTS = ("books", *REPORTS)
DEFAULT_DAYS = 90
DEFAULT_TOP = 5
MAX_DAYS = 3650  # ten years of sales are enough for a ranking


def build_parser() -> argparse.ArgumentParser:
    """Declare every subcommand, its arguments and its help text."""
    parser = argparse.ArgumentParser(
        prog="bookstore",
        description="Inventory, sales and edition-based pricing for independent bookstores.",
        suggest_on_error=True,
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    _declare_add(
        commands.add_parser("add", help="add a book: new, used or collector", suggest_on_error=True)
    )
    _declare_list(
        commands.add_parser("list", help="list books, optionally filtered", suggest_on_error=True)
    )
    _declare_book_id(commands.add_parser("show", help="show every detail of one book"))
    _declare_update(commands.add_parser("update", help="change the fields of a book"))
    _declare_book_id(commands.add_parser("delete", help="delete a book"))
    _declare_sell(commands.add_parser("sell", help="record a sale and take copies out of stock"))
    commands.add_parser("undo", help="undo the last change: add, update, delete, sell or import")
    _declare_import(commands.add_parser("import", help="add the books of a CSV file, cleaned"))
    _declare_report(
        commands.add_parser("report", help="run one of the three reports", suggest_on_error=True)
    )
    _declare_export(
        commands.add_parser(
            "export", help="export the books or a report to CSV", suggest_on_error=True
        )
    )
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
    parser.add_argument("--kind", choices=cleaning.KINDS, help="only this kind of book")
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


def _declare_import(parser: argparse.ArgumentParser) -> None:
    """Add the file to import and the option to only check it."""
    parser.add_argument("file", type=Path, help="CSV file whose first line names the columns")
    parser.add_argument(
        "--dry-run", action="store_true", help="print the cleaning report but save nothing"
    )


def _declare_report(parser: argparse.ArgumentParser) -> None:
    """Add the report name and the options of the ranking."""
    parser.add_argument("name", choices=REPORTS, help="which report to run")
    parser.add_argument(
        "--days",
        default=str(DEFAULT_DAYS),
        help=f"ranking period in days (default: {DEFAULT_DAYS})",
    )
    parser.add_argument(
        "--top", default=str(DEFAULT_TOP), help=f"bestsellers to show (default: {DEFAULT_TOP})"
    )


def _declare_export(parser: argparse.ArgumentParser) -> None:
    """Add what to export."""
    parser.add_argument("what", choices=EXPORTS, help="the book list or one of the reports")


def record_from_args(args: argparse.Namespace) -> dict[str, object]:
    """Validate the arguments of the add command and return a new record.

    The record follows docs/record-format.md, so Book.from_dict() can turn it into the
    right subclass. cleaning.record_from_text() does the checks, so a book typed here and a
    row of an imported CSV file go through the same validators.

    Args:
        args: The parsed arguments of `add new`, `add used` or `add collector`.

    Raises:
        ValueError: If any value is invalid; the message comes from validators.py.
    """
    text = {name: getattr(args, name, None) for name in cleaning.FIELDS}
    text["signed"] = "yes" if getattr(args, "signed", False) else "no"
    return cleaning.record_from_text(text, date.today())


def cmd_add(args: argparse.Namespace) -> None:
    """Add a book: validate every field, give it an id, save, and confirm."""
    record = record_from_args(args)
    inventory = Inventory(storage.load_books())
    book_id = inventory.add(Book.from_dict(record))
    done = f"Added #{book_id}: {record['title']}"
    storage.save_books(inventory.books(), change=done)
    print(display.styled(done, "green"))


def cmd_list(args: argparse.Namespace) -> None:
    """List every book, or only those matching --kind, --genre and --search when given."""
    genre = validators.validate_genre(args.genre) if args.genre is not None else None
    text = None
    if args.search is not None:
        text = validators.clean_text(args.search, name="Search text")
    inventory = Inventory(storage.load_books())
    if args.kind is None and genre is None and text is None:
        books = inventory.books()
    else:
        books = inventory.search(kind=args.kind, genre=genre, text=text)
    print(display.format_books(books))


def run_report(
    name: str,
    books: list[Book],
    *,
    days: int = DEFAULT_DAYS,
    top: int = DEFAULT_TOP,
) -> tuple[str, list[dict[str, object]]]:
    """Run one report and return its title and its rows, for the report and export commands.

    Args:
        name: "valuation", "alerts" or "ranking".
        books: Every book in the shop.
        days: The period of the ranking, in days.
        top: How many bestsellers the ranking lists.
    """
    today = date.today()
    if name == "valuation":
        return "Inventory valuation and profit margin", reports.valuation(books)
    if name == "alerts":
        title = f"Restock, clearance and high-value alerts on {today.isoformat()}"
        return title, reports.action_alerts(books, today)
    title = f"Bestsellers vs. dead stock over the last {days} days"
    return title, reports.ranking(books, today, days=days, top=top)


def cmd_show(args: argparse.Namespace) -> None:
    """Print every field of one book, its selling price, its sales and its alerts."""
    book = Inventory(storage.load_books()).get(args.book_id)
    print(display.format_book_details(book, date.today()))


def changes_from_args(args: argparse.Namespace) -> dict[str, object]:
    """Validate only the options given to the update command and return the changes.

    Each option is looked up in a dict that gives the field it changes and the validator
    that checks it: --price becomes the "base_price" field, checked by validate_price().

    Args:
        args: The parsed arguments of the update command.

    Returns:
        The new value of each field to change, for example {"base_price": 22.0}.

    Raises:
        ValueError: If a value is invalid, or if no option was given.
    """
    fields = {
        "title": ("title", validators.validate_title),
        "author": ("author", validators.validate_author),
        "genre": ("genre", validators.validate_genre),
        "shelf": ("shelf_code", validators.validate_shelf_code),
        "cost": ("cost_price", validators.validate_price),
        "price": ("base_price", validators.validate_price),
        "qty": ("quantity", validators.validate_quantity),
        "isbn": ("isbn", validators.validate_isbn),
        "publisher": ("publisher", lambda text: validators.clean_text(text, name="Publisher")),
        "reorder_at": ("reorder_at", validators.validate_quantity),
        "condition": ("condition", validators.validate_condition),
        "rarity": ("rarity", validators.validate_rarity),
    }
    changes = {
        field: validate(getattr(args, option))
        for option, (field, validate) in fields.items()
        if getattr(args, option) is not None
    }
    if args.signed is not None:
        changes["signed"] = args.signed
    if not changes:
        raise ValueError("Nothing to update: give at least one option, for example --price 12.50.")
    return changes


def cmd_update(args: argparse.Namespace) -> None:
    """Change only the fields given as options, save, and print the book as it is now."""
    changes = changes_from_args(args)
    inventory = Inventory(storage.load_books())
    book = inventory.update(args.book_id, changes)
    fields = ", ".join(display.label(field) for field in changes)
    done = f"Updated #{args.book_id}: {fields}"
    storage.save_books(inventory.books(), change=done)
    print(display.styled(done, "green"))
    print(book)


def cmd_delete(args: argparse.Namespace) -> None:
    """Delete a book, save, and print what was deleted."""
    inventory = Inventory(storage.load_books())
    book = inventory.remove(args.book_id)
    done = f"Deleted #{args.book_id}: {book.title}"
    storage.save_books(inventory.books(), change=done)
    print(display.styled(done, "green"))


def cmd_sell(args: argparse.Namespace) -> None:
    """Record a sale, take the copies out of stock, save, and print the total."""
    quantity = validators.validate_quantity(args.qty, minimum=1)
    today = date.today()
    sold_on = validators.validate_date(args.date, latest=today) if args.date is not None else today
    inventory = Inventory(storage.load_books())
    total = inventory.sell(args.book_id, quantity, sold_on)
    done = f"Sold {quantity} x #{args.book_id} {inventory.get(args.book_id).title}"
    storage.save_books(inventory.books(), change=done)
    print(display.styled(f"{done} for €{total:.2f}", "green"))


def cmd_undo(args: argparse.Namespace) -> None:
    """Put the books back as they were before the last change, and say what was undone."""
    change = storage.undo()
    books = display.count(len(storage.load_books()), "book")
    print(display.styled(f'Undid "{change}": the shop has {books}.', "green"))


def cmd_import(args: argparse.Namespace) -> None:
    """Clean every row of a CSV file, print the cleaning report, then add the good rows.

    Nothing is saved with --dry-run, so the owner can fix the spreadsheet first. The import
    is saved as one change, so a single undo takes every imported book out again.
    """
    rows = storage.read_csv(args.file)
    inventory = Inventory(storage.load_books())
    existing = [book.to_dict() for book in inventory.books()]
    report = cleaning.clean_rows(rows, existing, date.today())
    print(display.styled(f"Cleaning report for {args.file}", "bold"))
    print(display.format_cleaning_report(report))
    if args.dry_run:
        print(display.styled("Nothing saved: this was a --dry-run.", "dim"))
        return
    if not report.records:
        print(display.styled("Nothing to add.", "dim"))
        return
    ids = [inventory.add(Book.from_dict(record)) for record in report.records]
    done = f"Imported {display.count(len(ids), 'book')} from {args.file}"
    storage.save_books(inventory.books(), change=done)
    numbers = f"#{ids[0]}" if len(ids) == 1 else f"#{ids[0]} to #{ids[-1]}"
    print(display.styled(f"{done}: {numbers}. Type undo to take them out again.", "green"))


def cmd_report(args: argparse.Namespace) -> None:
    """Run the chosen report on every book and print its title, then its rows as a table."""
    days = validators.validate_quantity(args.days, minimum=1, maximum=MAX_DAYS)
    top = validators.validate_quantity(args.top, minimum=1)
    title, rows = run_report(args.name, storage.load_books(), days=days, top=top)
    print(display.styled(title, "bold"))
    print(display.format_table(rows))
    if args.name == "valuation" and (margins := reports.margin_statistics(rows)):
        print(f"\nMedian margin {margins['median']:.2f}% · mean margin {margins['mean']:.2f}%")
    if args.name == "ranking" and (chart := reports.units_sold_chart(rows)):
        print(f"\n{display.styled('Copies sold', 'bold')}\n{chart}")


def cmd_export(args: argparse.Namespace) -> None:
    """Export the book list or one report to a CSV file in exports/, and print its path."""
    books = storage.load_books()
    if args.what == "books":
        rows = display.book_rows(books)
    else:
        _title, rows = run_report(args.what, books)
    path = storage.export_csv(rows, args.what)
    print(display.styled(f"Exported {len(rows)} rows to {path}", "green"))


def cmd_backup(args: argparse.Namespace) -> None:
    """Copy the data file to data/backups/ with a timestamp, and print where it went."""
    print(display.styled(f"Backup saved to {storage.backup()}", "green"))


def run_command(args: argparse.Namespace) -> None:
    """Call the function that handles the parsed command.

    Args:
        args: The parsed command line; args.command is one of the subcommand names.

    Raises:
        ValueError: If no function handles the command.
    """
    if args.command == "add":
        cmd_add(args)
    elif args.command == "list":
        cmd_list(args)
    elif args.command == "show":
        cmd_show(args)
    elif args.command == "update":
        cmd_update(args)
    elif args.command == "delete":
        cmd_delete(args)
    elif args.command == "sell":
        cmd_sell(args)
    elif args.command == "undo":
        cmd_undo(args)
    elif args.command == "import":
        cmd_import(args)
    elif args.command == "report":
        cmd_report(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "backup":
        cmd_backup(args)
    else:
        raise ValueError(f"Unknown command: {args.command}")


def shop_status() -> str:
    """Return the shop in one line, for the welcome of the interactive shell."""
    books = storage.load_books()
    return display.format_status(books, reports.action_alerts(books, date.today()))


def describe_book(book_id: int) -> str:
    """Return "#<id> <title>", for the question the shell asks before deleting a book.

    Args:
        book_id: The book to describe.

    Raises:
        KeyError: If no book has this id.
    """
    book = Inventory(storage.load_books()).get(book_id)
    return f"#{book_id} {book.title}"


def run_safely(args: argparse.Namespace) -> str | None:
    """Run one parsed command and return the error message if it failed, or None.

    Every expected error becomes a one-line message, so neither the single command
    nor the interactive shell ever shows a traceback. OSError covers file problems, such as
    a data file that another program has locked.

    Args:
        args: The parsed command line.
    """
    try:
        run_command(args)
    except (ValueError, KeyError, OSError) as error:
        return f"Error: {display.error_message(error)}"
    return None


def use_utf8() -> None:
    """Read and write UTF-8, also where Windows would use its old code page.

    In Git Bash, and when the output goes to a file or a pipe, Windows uses Windows-1252:
    it has no █ for the charts and no letters such as カ, and it would read "años" typed in
    the shell as "aÃ±os". Python 3.15 makes UTF-8 the default (PEP 686); until then, this
    switches the three standard streams to it.
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper) and stream.encoding.lower() != "utf-8":
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> None:
    """Run one command, or open the interactive shell when no command is given.

    Args:
        argv: The arguments to parse; None means the real command line.
    """
    use_utf8()
    words = sys.argv[1:] if argv is None else argv
    parser = build_parser()
    if not words:
        shell.start(parser, run_safely, status=shop_status, describe=describe_book)
        return
    error = run_safely(parser.parse_args(words))
    if error:
        sys.exit(display.styled(error, "red", sys.stderr))


if __name__ == "__main__":
    main()

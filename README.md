# Bookstore

![CI](https://github.com/TedXpro/BookStore/actions/workflows/ci.yml/badge.svg)

> For independent bookstore owners who sell new, second-hand and rare books side by side, and who today track stock, prices and sales in messy spreadsheets, our command-line tool records inventory and sales and prices each copy by its edition, so that they can see in one command what to reorder, what to discount and where their profit comes from.

Python I group project · IE University · Group 1

## Team

| Member | GitHub | Role | Owns |
|---|---|---|---|
| Alejandro | [Koquda](https://github.com/Koquda) | Models lead | `models.py`, [record format](docs/record-format.md) |
| Ella | [ella-garcia](https://github.com/ella-garcia) | Quality and pitch lead | `validators.py`, bad-input testing, slides |
| Jack | [jacksangster03](https://github.com/jacksangster03) | Data lead | `storage.py`, `inventory.py` |
| Vinsensius | [VinsensiusF](https://github.com/VinsensiusF) | Reports lead | `reports.py`, sample data |
| Yohannes | [TedXpro](https://github.com/TedXpro) | Tech lead | `main.py`, CI, repository, integration |

## Getting started

You need [uv](https://docs.astral.sh/uv/); it installs Python 3.14 for you.

```bash
git clone https://github.com/TedXpro/BookStore
cd BookStore
uv sync
uv run bookstore --help
```

To start from the sample data (at least 30 synthetic books):

```bash
cp data/sample.json data/records.json       # macOS / Linux
copy data\sample.json data\records.json     # Windows
```

## Commands

| Command | Example | What it does |
|---|---|---|
| `add` | `uv run bookstore add used "Cien años de soledad" --author "Gabriel García Márquez" --genre fiction --shelf FIC-B04 --cost 4 --price 20 --condition good` | adds a new, used or collector book |
| `list` | `uv run bookstore list --kind used --genre fiction` | lists books, filtered by kind, genre or text |
| `show` | `uv run bookstore show 27` | shows every detail of one book, its price and its alerts |
| `update` | `uv run bookstore update 27 --price 18 --qty 3` | changes some fields of a book |
| `delete` | `uv run bookstore delete 36` | deletes a book |
| `sell` | `uv run bookstore sell 1 --qty 1` | records a sale and takes the copies out of stock |
| `undo` | `uv run bookstore undo` | undoes the last change: an add, update, delete, sale or import |
| `import` | `uv run bookstore import data/messy_shop.csv --dry-run` | adds the books of a CSV file, cleaned, and prints a cleaning report |
| `report` | `uv run bookstore report ranking --days 30` | runs `valuation` (ends with the median and mean margin), `alerts` or `ranking` (ends with a bar chart of copies sold) |
| `export` | `uv run bookstore export valuation` | saves the books or a report as CSV in `exports/` |
| `backup` | `uv run bookstore backup` | copies the data file to `data/backups/` with a timestamp |

Every option and variation of each command, the rules for each value, and everything the interactive shell adds are in the [command reference](docs/COMMANDS.md).

### Importing a spreadsheet

`import` reads a CSV file saved from Excel, LibreOffice or Google Sheets, with commas, semicolons or tabs between the cells; Excel's `sep=;` first line and its "Unicode text" format work too. Its first line names the columns: `kind`, `title`, `author`, `genre`, `shelf`, `cost` and `price` are needed, and `isbn`, `qty`, `acquired`, `publisher`, `reorder_at`, `condition`, `rarity` and `signed` are read when they are there. The names spreadsheets often use work too, such as `Type`, `Shelf Code`, `Quantity` or `Cost (€)`.

Each row goes through the same checks as `add`, after tidying what spreadsheets get wrong: extra spaces, `€` signs, decimal commas, dates written `DD/MM/YYYY`, and kinds such as `Second-hand` or `Rare`. A row that is still wrong is rejected with the reason, and a book already in the shop, or repeated in the file, is removed as a duplicate. Try it on `data/messy_shop.csv`, after copying the sample data:

```text
$ uv run bookstore import data/messy_shop.csv
Cleaning report for data/messy_shop.csv
Read 14 rows: 7 to add, 5 rejected, 2 duplicates removed.
Fixed 6 of the rows to add: Kind (4), Acquired on (3), Author (2), ISBN (2), Cost price (2), ...
Rejected:
  line 9: Publisher is empty: type at least one character.
  line 10: Price "gratis" is not a number: type an amount in euros greater than 0, for example 12.50.
  ...
Duplicates removed:
  line 7: Dune is already in the shop as #1
  line 8: Los detectives salvajes is already on line 2
Ignored columns: Notes.
Imported 7 books from data/messy_shop.csv: #37 to #43. Type undo to take them out again.
```

`--dry-run` prints the same report and saves nothing, so the spreadsheet can be fixed first.

### Undo

Before every change, the tool keeps the books as they were in `data/undo.json`. `undo` puts them back and says what it undid, for example `Undid "Deleted #36: The Hitchhiker's Guide to the Galaxy": the shop has 36 books.` A whole import is one change, so one `undo` takes every imported book out again. Only the last change can be undone, once.

### What it survives

We tried hard to break it: thousands of generated commands with every bad value in every option, broken data and CSV files, and a shop of 20,000 books. Each problem gives one `Error:` line, and the data file is never left broken:

- **Bad input:** wrong types, empty text, negative or absurd numbers (prices are capped at €1,000,000 and quantities at 100,000), dates that don't exist or are in the future, unknown ids.
- **The data file:** missing (an empty shop), not JSON, or edited by hand with a wrong value, a broken sale or two books with the same id. The error says what is wrong, and `undo` or a backup brings the books back.
- **Saving:** the books go to a temporary file first, which then replaces the data file in one step, so Ctrl-C or a crash in the middle of a save can't leave it half-written.
- **Files the tool can't use:** read-only, locked by another program, or a folder where a file should be.
- **CSV files:** a quote that is never closed is reported with its line, and an exported title such as `=HYPERLINK(...)` gets a `'` in front, so Excel never runs it as a formula.
- **Windows:** in Git Bash, and when the output goes to a file or a pipe, the tool still reads and writes UTF-8, so the charts, accents and any alphabet show and save correctly.

### Interactive mode

Run `uv run bookstore` with no command to open a `bookstore>` prompt. Type the same commands, without `bookstore` in front; the data is saved after every change, as with single commands.

```text
$ uv run bookstore
Bookstore: interactive mode
36 books, 142 copies in stock. 12 alerts: 5 restock, 4 clearance, 3 high value (type "report alerts").
Type a command as you would after "bookstore", for example: list --kind used
"add" on its own asks for each field, "help" lists the commands, "quit" leaves.
bookstore> show 27
bookstore> add
Kind of book (new, used, collector): used
Title: Rayuela
...
bookstore> delete 37
Delete #37 Rayuela? [y/N] n
Nothing deleted.
bookstore> quit
Goodbye!
```

- `help` lists the commands and `help <command>` shows one command's options.
- `add` on its own asks for each field, checks each answer at once and asks again after a bad one; Ctrl-C cancels it.
- `delete` asks for confirmation first, and `undo` brings back a book deleted by mistake.
- Typos get a suggestion (`lst` → "maybe you meant 'list'?") and no mistake ends the session.
- File paths work as typed, with `/` or `\`: `import data\messy_shop.csv` works on Windows too.
- Ctrl-C cancels the line being typed; `quit`, `exit` or Ctrl-D leaves.
- Colours show in terminals that support them; set `NO_COLOR=1` to turn them off. On macOS and Linux, Tab completes command names and ↑/↓ go through earlier lines; on Windows, PowerShell and Windows Terminal keep the ↑/↓ history.

## Project structure

```text
BookStore/
├── pyproject.toml            # project, the bookstore command, ruff and pytest settings
├── uv.lock
├── README.md
├── CONTRIBUTING.md           # how we work: workflow, code rules, reviews, AI use
├── .github/                  # CI, pull request and issue templates
├── docs/
│   ├── COMMANDS.md           # every command, option and shell key, with examples
│   ├── record-format.md      # the JSON shape of every kind of book
│   └── ROADMAP.md            # phases and who does what
├── data/
│   ├── records.json          # the shop's data (created by the tool, not committed)
│   ├── sample.json           # ≥ 30 synthetic books, ready to try
│   ├── messy_shop.csv        # a messy spreadsheet export, to try the import
│   ├── undo.json             # the books before the last change (not committed)
│   └── backups/              # timestamped copies (not committed)
├── exports/                  # CSV files produced by the tool (not committed)
├── scripts/
│   └── make_sample_data.py   # generates data/sample.json
├── src/bookstore/
│   ├── main.py               # argparse: parse → call → print
│   ├── models.py             # Book, NewBook, UsedBook, CollectorBook
│   ├── inventory.py          # Inventory: books by id, add/update/remove/sell/search
│   ├── validators.py         # input rules, regex, cleaning
│   ├── cleaning.py           # raw text to records: the add command and every CSV row
│   ├── storage.py            # JSON load/save, CSV export and import, backups, undo
│   ├── reports.py            # valuation, alerts, bestsellers vs. dead stock
│   ├── display.py            # book lists, report tables, the shell's status line, colours
│   ├── shell.py              # the interactive bookstore> prompt
│   ├── questions.py          # the questions of the guided add in the shell
│   └── completion.py         # Tab completion in the shell, where Python has readline
└── tests/                    # one test file per module, shared records in conftest.py
```

## Development

How we work is in [CONTRIBUTING.md](CONTRIBUTING.md). CI runs these checks on every pull request:

```bash
uv run ruff format --check
uv run ruff check
uv run pytest
```

## Requirements map

Where each minimum requirement of the brief lives.

| # | Requirement | Where | Owner |
|---|---|---|---|
| F1 | Create records, every input validated | `main.py` → `cmd_add()`, `record_from_args()`; `cleaning.py` → `record_from_text()`; `validators.py` | Yohannes, Ella |
| F2 | List and search, with filters | `inventory.py` → `Inventory.search()` | Jack |
| F3 | Update and delete | `inventory.py` → `Inventory.update()`, `Inventory.remove()` | Jack |
| F4 | At least two reports | `reports.py` → `valuation()`, `action_alerts()`, `ranking()` | Vinsensius |
| F5 | CSV export | `storage.py` → `export_csv()` | Jack |
| F6 | Timestamped backup | `storage.py` → `backup()` | Jack |
| F7 | Data survives a restart | `storage.py` → `load_books()`, `save_books()` | Jack |
| I | uv project, `src/` layout, `.gitignore`, README, commits from everyone, type hints and docstrings | `pyproject.toml`, Git history, ruff `ANN` and `D` rules | Yohannes |
| II | Never crashes on bad input, specific exceptions | `validators.py`; `main.py` → `run_safely()` turns `ValueError`, `KeyError` and `OSError` into one `Error:` line; `storage.py` → `load_books()` reports missing, corrupted and half-broken data files | Ella, Yohannes |
| III | A dict lookup, a set, a nested structure | `Inventory` (books by id), `Inventory.genres()`, `Book.sales`, `valuation()` | Jack, Vinsensius |
| IV | A comprehension, `sorted(key=lambda)`, `zip()` or `enumerate()` | `reports.py` → `ranking()`; `enumerate()` in `cleaning.clean_rows()` | Vinsensius, Yohannes |
| V | JSON loaded and saved after every change, missing or corrupted file, `csv.DictWriter` | `storage.py`; `csv.DictReader` in `storage.read_csv()` | Jack, Yohannes |
| VI | Regex validation, string normalisation | `validators.py` → `validate_isbn()`, `validate_shelf_code()`, `clean_text()`, `isbn_check_digit()` | Ella |
| VII | `argparse` with ≥ 5 subcommands and help, `pathlib`, backup command | `main.py` → `build_parser()` (11 subcommands, with `suggest_on_error`), `run_command()`, `cmd_backup()`; `storage.py` | Yohannes |
| VIII | ≥ 2 classes with `__init__`, methods, `__str__`/`__repr__`, `to_dict()`/`from_dict()` | `models.py` → `Book`, `NewBook`, `UsedBook`, `CollectorBook`: `__init__()` (with value checks), `Book.__str__()`, `Book.__repr__()`, `to_dict()`, `Book.from_dict()`; methods such as `Book.record_sale()`, `Book.units_sold()`, `Book.last_sold_on()` | Alejandro |
| IX | Base class and subclasses, `super()`, an override called polymorphically, `@classmethod`, `@staticmethod` | `models.py` → base `Book` with subclasses `NewBook`, `UsedBook`, `CollectorBook`; `super().__init__()` and `super().to_dict()` in each subclass; `selling_price()` and `alerts()` overridden in each subclass and called polymorphically by `Book.stock_value()`, `Book.__str__()` and `display.format_book_details()`; `@classmethod` `Book.from_dict()`; `@staticmethod` `Book.margin_percent()` | Alejandro |
| X | Separate modules, `main.py` only coordinates | `src/bookstore/`: `main.py` calls the other layers, `display.py` turns their results into text, `shell.py` runs the same commands interactively | Everyone |

### Extra credit

| Extra | Where | Owner |
|---|---|---|
| Messy CSV import with a cleaning report | `cleaning.py` → `clean_rows()` (rows read, fixed, rejected, duplicates removed), `tidy_cells()`, `column_name()`; `storage.py` → `read_csv()`; `display.py` → `format_cleaning_report()`; `main.py` → `cmd_import()`; try it with `data/messy_shop.csv` | Yohannes |
| Undo of the last change | `storage.py` → `save_books()` keeps the books as they were in `data/undo.json`, `undo()` puts them back; `main.py` → `cmd_undo()` | Yohannes |
| Interactive mode next to the subcommands | `shell.py` → `Shell` (prompt, help, delete question, guided add), `questions.py` → `add_questions()`, `completion.py` → `completions()`; started by `main.py` → `main()` with no command | Yohannes |
| Coloured output | `display.py` → `styled()`, `colour_enabled()` (off in files, pipes and with `NO_COLOR`) | Yohannes |
| Statistics | `reports.py` → `margin_statistics()`: median and mean margin under the valuation report | Vinsensius |
| ASCII charts | `reports.py` → `units_sold_chart()`: bars of copies sold under the ranking | Vinsensius |
| Tests | `tests/`, one file per module, run by CI on every pull request | Everyone |

## AI use

Every AI tool we used, and what for, as the brief requires.

| Tool | What we used it for |
|---|---|
| Claude Code | Generated the initial project skeleton: folder structure, function stubs and docstrings, CI, templates and these docs |
| Claude Code | Helped Yohannes write `main.py`, `display.py`, the interactive shell (`shell.py`, `questions.py`, `completion.py`), the CSV import (`cleaning.py`, `storage.read_csv()`), undo, the fixes from our stress test, and their tests (#28) |

# Bookstore

> For independent bookstore owners who sell new, second-hand and rare books side by side, and who today track stock, prices and sales in messy spreadsheets, our command-line tool records inventory and sales and prices each copy by its edition, so that they can see in one command what to reorder, what to discount and where their profit comes from.

Python I group project · IE University · Group 1

> **Status: skeleton.** The structure and the command-line interface are in place; each command answers "not implemented yet" until its modules are written. The plan is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Team

| Member | GitHub | Role | Owns |
|---|---|---|---|
| Alejandro | | Models lead | `models.py`, [record format](docs/record-format.md) |
| Ella | | Quality and pitch lead | `validators.py`, bad-input testing, slides |
| Jack | [jacksangster03](https://github.com/jacksangster03) | Data lead | `storage.py`, `inventory.py` |
| Vinsensius | VinsensiusF | Reports lead | `reports.py`, sample data |
| Yohannes | TedXpro | Tech lead | `main.py`, CI, repository, integration |

## Getting started

You need [uv](https://docs.astral.sh/uv/); it installs Python 3.14 for you.

```bash
git clone <repo-url>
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
| `show` | `uv run bookstore show 2` | shows every detail of one book, its price and its alerts |
| `update` | `uv run bookstore update 2 --price 22` | changes some fields of a book |
| `delete` | `uv run bookstore delete 2` | deletes a book |
| `sell` | `uv run bookstore sell 2 --qty 1` | records a sale and takes the copies out of stock |
| `report` | `uv run bookstore report ranking --days 30` | runs `valuation` (ends with the median and mean margin), `alerts` or `ranking` (ends with a bar chart of copies sold) |
| `export` | `uv run bookstore export valuation` | saves the books or a report as CSV in `exports/` |
| `backup` | `uv run bookstore backup` | copies the data file to `data/backups/` with a timestamp |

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
Delete #37 Rayuela? This cannot be undone. [y/N] n
Nothing deleted.
bookstore> quit
Goodbye!
```

- `help` lists the commands and `help <command>` shows one command's options.
- `add` on its own asks for each field, checks each answer at once and asks again after a bad one; Ctrl-C cancels it.
- `delete` asks for confirmation first.
- Typos get a suggestion (`lst` → "maybe you meant 'list'?") and no mistake ends the session.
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
│   ├── record-format.md      # the JSON shape of every kind of book
│   └── ROADMAP.md            # phases and who does what
├── data/
│   ├── records.json          # the shop's data (created by the tool, not committed)
│   ├── sample.json           # ≥ 30 synthetic books, ready to try
│   └── backups/              # timestamped copies (not committed)
├── exports/                  # CSV files produced by the tool (not committed)
├── scripts/
│   └── make_sample_data.py   # generates data/sample.json
├── src/bookstore/
│   ├── main.py               # argparse: parse → call → print
│   ├── models.py             # Book, NewBook, UsedBook, CollectorBook
│   ├── inventory.py          # Inventory: books by id, add/update/remove/sell/search
│   ├── validators.py         # input rules, regex, cleaning
│   ├── storage.py            # JSON load/save, CSV export, backups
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

Where each minimum requirement of the brief lives. **Owners: when your PR merges, replace the planned location with the real one.**

| # | Requirement | Where (planned) | Owner |
|---|---|---|---|
| F1 | Create records, every input validated | `main.py` → `cmd_add()`, `record_from_args()`; `validators.py` | Yohannes, Ella |
| F2 | List and search, with filters | `inventory.py` → `Inventory.search()` | Jack |
| F3 | Update and delete | `inventory.py` → `Inventory.update()`, `Inventory.remove()` | Jack |
| F4 | At least two reports | `reports.py` → `valuation()`, `action_alerts()`, `ranking()` | Vinsensius |
| F5 | CSV export | `storage.py` → `export_csv()` | Jack |
| F6 | Timestamped backup | `storage.py` → `backup()` | Jack |
| F7 | Data survives a restart | `storage.py` → `load_books()`, `save_books()` | Jack |
| I | uv project, `src/` layout, `.gitignore`, README, commits from everyone, type hints and docstrings | `pyproject.toml`, Git history, ruff `ANN` and `D` rules | Yohannes |
| II | Never crashes on bad input, specific exceptions | `validators.py`; `main.py` → `main()` turns `ValueError`, `KeyError` and `FileNotFoundError` into one `Error:` line | Ella, Yohannes |
| III | A dict lookup, a set, a nested structure | `Inventory` (books by id), `Inventory.genres()`, `Book.sales`, `valuation()` | Jack, Vinsensius |
| IV | A comprehension, `sorted(key=lambda)`, `zip()` or `enumerate()` | `reports.py` → `ranking()` | Vinsensius |
| V | JSON loaded and saved after every change, missing or corrupted file, `csv.DictWriter` | `storage.py` | Jack |
| VI | Regex validation, string normalisation | `validators.py` → `validate_isbn()`, `validate_shelf_code()`, `clean_text()`, `isbn_check_digit()` | Ella |
| VII | `argparse` with ≥ 5 subcommands and help, `pathlib`, backup command | `main.py` → `build_parser()` (9 subcommands, with `suggest_on_error`), `run_command()`, `cmd_backup()`; `storage.py` | Yohannes |
| VIII | ≥ 2 classes with `__init__`, methods, `__str__`/`__repr__`, `to_dict()`/`from_dict()` | `models.py` → `Book`, `NewBook`, `UsedBook`, `CollectorBook`: `__init__()` (with value checks), `Book.__str__()`, `Book.__repr__()`, `to_dict()`, `Book.from_dict()`; methods such as `Book.record_sale()`, `Book.units_sold()`, `Book.last_sold_on()` | Alejandro |
| IX | Base class and subclasses, `super()`, an override called polymorphically, `@classmethod`, `@staticmethod` | `models.py` → base `Book` with subclasses `NewBook`, `UsedBook`, `CollectorBook`; `super().__init__()` and `super().to_dict()` in each subclass; `selling_price()` and `alerts()` overridden in each subclass and called polymorphically by `Book.stock_value()`, `Book.__str__()` and `display.format_book_details()`; `@classmethod` `Book.from_dict()`; `@staticmethod` `Book.margin_percent()` | Alejandro |
| X | Separate modules, `main.py` only coordinates | `src/bookstore/`: `main.py` calls the other layers, `display.py` turns their results into text, `shell.py` runs the same commands interactively | Everyone |

### Extra credit

| Extra | Where | Owner |
|---|---|---|
| Interactive mode next to the subcommands | `shell.py` → `Shell` (prompt, help, delete question, guided add), `questions.py` → `add_questions()`, `completion.py` → `completions()`; started by `main.py` → `main()` with no command | Yohannes |
| Coloured output | `display.py` → `styled()`, `colour_enabled()` (off in files, pipes and with `NO_COLOR`) | Yohannes |
| Tests | `tests/`, one file per module, run by CI on every pull request | Everyone |

## AI use

Every AI tool we used, and what for, as the brief requires.

| Tool | What we used it for |
|---|---|
| Claude Code | Generated the initial project skeleton: folder structure, function stubs and docstrings, CI, templates and these docs |
| Claude Code | Helped Yohannes write `main.py`, `display.py`, the interactive shell (`shell.py`, `questions.py`, `completion.py`) and their tests (#28) |
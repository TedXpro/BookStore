# Command reference

Every command, every option and what each one does. The examples work on the sample data (see [Before you start](#before-you-start)), and the output shown is what they print on it.

There are two ways to run a command, and they do exactly the same thing:

- **One command at a time:** `uv run bookstore list --kind used`
- **In the interactive shell:** run `uv run bookstore` with nothing after it, then type the commands without `bookstore` in front: `list --kind used`. See [The interactive shell](#the-interactive-shell).

`uv run bookstore --help` lists the commands, and `uv run bookstore <command> --help` shows the options of one.

## Contents

- [Before you start](#before-you-start)
- [The values you type](#the-values-you-type)
- [How prices and alerts work](#how-prices-and-alerts-work)
- Commands: [add](#add) · [list](#list) · [show](#show) · [update](#update) · [delete](#delete) · [sell](#sell) · [undo](#undo) · [import](#import) · [report](#report) · [export](#export) · [backup](#backup)
- [The interactive shell](#the-interactive-shell)
- [Errors and exit codes](#errors-and-exit-codes)

## Before you start

Run every command from the `BookStore` folder. To start from the sample shop of 36 books (and forget the last change, so that `undo` starts fresh):

```bash
cp data/sample.json data/records.json; rm -f data/undo.json                                  # macOS, Linux, Git Bash
```

```powershell
Copy-Item data\sample.json data\records.json; Remove-Item data\undo.json -ErrorAction Ignore  # PowerShell
```

Where the tool keeps things:

| File or folder | What it holds |
|---|---|
| `data/records.json` | Every book and its sales. Saved after every change. A missing file means an empty shop. |
| `data/undo.json` | The books as they were before the last change, for `undo`. |
| `data/backups/` | The copies made by `backup`. |
| `exports/` | The CSV files made by `export`. |

None of these are committed to Git.

## The values you type

Every value goes through the same checks, whether it's typed in a command, answered in the shell's guided `add` or read from an imported CSV file. A value with spaces goes in quotes: `"Cien años de soledad"`.

| Value | Rule | Accepted, and saved as | Rejected |
|---|---|---|---|
| Title | 1 to 120 characters | `"  The   Road "` → `The Road` (extra spaces removed) | `""`, 121 characters |
| Author | letters, no digits | `"frank herbert"` → `Frank Herbert`; `"Cormac McCarthy"` stays as typed | `"R2D2"` |
| Genre | any text | `" Science  Fiction "` → `science fiction` (lower case) | `""` |
| Shelf code | 3 letters, a hyphen, a letter, 2 digits | `fic-b04` → `FIC-B04` | `shelf 4`, `FIC-4` |
| ISBN | 10 or 13 characters, hyphens and spaces allowed, valid check digit | `978-0-307-38789-9` → `9780307387899`; `0-14-118280-6` | `978-0-441-17271-0` (check digit should be 9), `12345` |
| Price (`--cost`, `--price`) | more than 0, at most €1,000,000, rounded to cents | `12.50`, `12,5` (decimal comma), `9` | `abc`, `0`, `-5`, `5000000` |
| Quantity (`--qty`, `--reorder-at`) | whole number from 0 to 100,000 | `0`, `3` | `2.5`, `-1`, `abc` |
| Date (`--acquired`, `--date`) | `YYYY-MM-DD`, a real day, not in the future | `2026-11-02` | `2026-02-30`, `02/11/2026`, `2999-01-01` |
| Condition | `like_new`, `good`, `fair` or `poor` | `"Like New"` or `like-new` → `like_new` | `mint` |
| Rarity | 1 (uncommon) to 5 (unique) | `4` | `0`, `6` |

## How prices and alerts work

Each kind of book works out its own selling price and its own alerts. `--price` is always the base price: for used and collector books, that's what a new copy costs in a shop.

| Kind | Selling price | Alert |
|---|---|---|
| `new` | the base price | **restock** when the copies in stock fall to `--reorder-at` or below |
| `used` | base price × condition: like_new 0.8, good 0.6, fair 0.4, poor 0.25 | **clearance** when nothing has sold for 90 days (counted from the arrival date if it never sold) |
| `collector` | base price × rarity: 1 → 1.2, 2 → 1.5, 3 → 2.0, 4 → 3.0, 5 → 5.0, then × 1.5 if signed | **high value** when the selling price is €500 or more |

Example: a signed collector book of rarity 4 with a base price of €250 sells at 250 × 3.0 × 1.5 = **€1,125**.

---

## add

Adds a book, after checking every value, and gives it the next free id.

```text
bookstore add new       TITLE --author A --genre G --shelf S --cost C --price P --isbn I --publisher P [--qty N] [--acquired DATE] [--reorder-at N]
bookstore add used      TITLE --author A --genre G --shelf S --cost C --price P --condition C [--isbn I] [--qty N] [--acquired DATE]
bookstore add collector TITLE --author A --genre G --shelf S --cost C --price P --rarity R [--signed] [--isbn I] [--qty N] [--acquired DATE]
```

| Option | new | used | collector | What it is |
|---|---|---|---|---|
| `TITLE` | needed | needed | needed | the title, right after the kind |
| `--author` | needed | needed | needed | author name |
| `--genre` | needed | needed | needed | for example `fiction` |
| `--shelf` | needed | needed | needed | shelf code, for example `FIC-B04` |
| `--cost` | needed | needed | needed | what the shop paid per copy, in euros |
| `--price` | needed | needed | needed | base price per copy, in euros |
| `--qty` | default 1 | default 1 | default 1 | copies in stock |
| `--acquired` | default today | default today | default today | arrival date |
| `--isbn` | needed | optional | optional | many old books have none |
| `--publisher` | needed | | | who the shop reorders from |
| `--reorder-at` | default 2 | | | the stock level that raises a restock alert |
| `--condition` | | needed | | `like_new`, `good`, `fair` or `poor` |
| `--rarity` | | | needed | 1 to 5 |
| `--signed` | | | optional | a flag with no value: the copy is signed |

Examples:

```bash
uv run bookstore add new "The Road" --author "cormac mccarthy" --genre fiction --shelf fic-a05 --cost 9.50 --price 16.90 --qty 4 --isbn 978-0-307-38789-9 --publisher Vintage --reorder-at 2
uv run bookstore add used "Cien años de soledad" --author "Gabriel García Márquez" --genre fiction --shelf FIC-B04 --cost 4 --price 20 --condition good
uv run bookstore add collector "Ficciones" --author "Jorge Luis Borges" --genre fiction --shelf RAR-C02 --cost 300 --price 180 --rarity 3 --signed --acquired 2026-11-20
```

```text
Added #37: The Road
```

The first one is saved as author `Cormac Mccarthy` (typed all in lower case, so capitalised word by word) and shelf `FIC-A05`. Type `"Cormac McCarthy"` to keep the capital C.

In the shell, `add` on its own asks for each value instead (see [The interactive shell](#the-interactive-shell)).

## list

Lists every book, or only those that match the filters. Filters can be combined.

```text
bookstore list [--kind new|used|collector] [--genre GENRE] [--search TEXT]
```

| Option | What it does |
|---|---|
| `--kind` | only this kind of book |
| `--genre` | only this genre, in any case: `Fiction` finds `fiction` |
| `--search` | text found anywhere in the title or the author, ignoring case |

```bash
uv run bookstore list
uv run bookstore list --kind collector
uv run bookstore list --genre "science fiction"
uv run bookstore list --search orwell
uv run bookstore list --kind used --genre fiction --search the
```

```text
#2  1984 — George Orwell  [new]  €9.99  0 in stock
#17  1984 — George Orwell  [used]  €5.99  1 in stock
Total: 2
```

Each line is the id, title, author, kind, selling price and copies in stock. With no match: `No books found.`

## show

Shows every detail of one book: its fields, selling price, copies sold, last sale and alerts.

```text
bookstore show ID
```

```bash
uv run bookstore show 1
```

```text
ID             1
Kind           new
Title          Dune
Author         Frank Herbert
Genre          science fiction
ISBN           9780441172719
Shelf code     SCI-A04
Cost price     11.60
Base price     18.90
Quantity       2
Acquired on    2026-06-06
Publisher      Ace
Reorder at     2
Selling price  18.90
Units sold     42
Last sold      2026-11-27
Alerts         restock
```

## update

Changes only the fields given; everything else stays as it is. Each value goes through the same checks as in `add`.

```text
bookstore update ID [--title T] [--author A] [--genre G] [--shelf S] [--cost C] [--price P] [--qty N] [--isbn I]
                    [--publisher P] [--reorder-at N]     (new books)
                    [--condition C]                      (used books)
                    [--rarity R] [--signed | --no-signed] (collector books)
```

```bash
uv run bookstore update 27 --price 18 --qty 3
uv run bookstore update 1 --publisher "Ace Books" --reorder-at 5
uv run bookstore update 18 --condition "like new"
uv run bookstore update 31 --no-signed
```

```text
Updated #27: Base price, Quantity
#27  The Great Gatsby — F. Scott Fitzgerald  [used]  €7.20  3 in stock
```

It prints which fields changed, then the book as it is now. With no option it stops with `Error: Nothing to update: give at least one option, for example --price 12.50.` A field the kind doesn't have, such as `--condition` on a new book, is refused.

## delete

Deletes one book.

```text
bookstore delete ID
```

```bash
uv run bookstore delete 36
```

```text
Deleted #36: The Hitchhiker's Guide to the Galaxy
```

In the shell it asks first: `Delete #36 The Hitchhiker's Guide to the Galaxy? [y/N]`, and only `y` or `yes` deletes. Deleted by mistake? `undo` brings the book back.

## sell

Records a sale at today's selling price, and takes the copies out of stock.

```text
bookstore sell ID [--qty N] [--date YYYY-MM-DD]
```

| Option | Default | Rule |
|---|---|---|
| `--qty` | 1 | at least 1, and no more than the copies in stock |
| `--date` | today | not in the future, and not before the book arrived |

```bash
uv run bookstore sell 1
uv run bookstore sell 3 --qty 2
uv run bookstore sell 20 --date 2026-12-01
```

```text
Sold 2 x #3 Sapiens for €49.98
```

The sale keeps its own price and cost, so its profit stays right if the book's prices change later. Selling more than is in stock stops with `Error: Only 2 copies of 'Dune' in stock, cannot sell 99.`

## undo

Puts the books back as they were before the last change, and says what it undid.

```text
bookstore undo
```

```text
Undid "Sold 2 x #3 Sapiens": the shop has 36 books.
```

- It undoes `add`, `update`, `delete`, `sell` and `import`. A whole import counts as one change, so one `undo` takes every imported book out again.
- Only the last change can be undone, and only once. A second `undo` says `Error: Nothing to undo: the last change was already undone, or nothing was changed yet.`
- `list`, `show`, `report`, `export` and `backup` change nothing, so they don't affect what `undo` undoes.
- If the data file was broken by hand after the last change, `undo` still works and repairs it.

## import

Adds the books of a CSV file saved from a spreadsheet, cleaning each row first, and prints a cleaning report.

```text
bookstore import FILE [--dry-run]
```

| Option | What it does |
|---|---|
| `FILE` | the CSV file; its first line names the columns |
| `--dry-run` | prints the cleaning report and saves nothing, so you can fix the spreadsheet first |

```bash
uv run bookstore import data/messy_shop.csv --dry-run
uv run bookstore import data/messy_shop.csv
```

```text
Cleaning report for data/messy_shop.csv
Read 14 rows: 7 to add, 5 rejected, 2 duplicates removed.
Fixed 6 of the rows to add: Kind (4), Acquired on (3), Author (2), ISBN (2), Cost price (2), Base price (2), Title (1), Genre (1), Shelf code (1), Condition (1).
Rejected:
  line 9: Publisher is empty: type at least one character.
  line 10: Price "gratis" is not a number: type an amount in euros greater than 0, for example 12.50.
  line 11: Shelf code "SHELF 4" is not in the right format: type 3 letters, a hyphen, a letter and 2 digits, for example FIC-B04.
  line 12: ISBN 978-84-376-1234-5 has the wrong check digit: the last character should be 8, so check it for a typo.
  line 13: Kind "comic" is not allowed: type one of new, used, collector.
Duplicates removed:
  line 7: Dune is already in the shop as #1
  line 8: Los detectives salvajes is already on line 2
Ignored columns: Notes.
Imported 7 books from data/messy_shop.csv: #37 to #43. Type undo to take them out again.
```

**The columns.** `kind`, `title`, `author`, `genre`, `shelf`, `cost` and `price` are needed; `isbn`, `qty`, `acquired`, `publisher`, `reorder_at`, `condition`, `rarity` and `signed` are read when they are there; any other column is ignored and named in the report. Names are read loosely: case, spaces and symbols don't matter (`Shelf Code`, `Cost (€)`), and these other names work too:

| Column | Also read as |
|---|---|
| `kind` | `type` |
| `title` | `book` |
| `author` | `writer` |
| `genre` | `category` |
| `isbn` | `isbn_10`, `isbn_13` |
| `shelf` | `shelf_code`, `location` |
| `cost` | `cost_price` |
| `price` | `base_price`, `retail_price` |
| `qty` | `quantity`, `stock`, `copies` |
| `acquired` | `acquired_on`, `date` |
| `reorder_at` | `reorder` |

**What it fixes before checking.** Spaces around values, `€` and `EUR` in prices, decimal commas, dates written day first (`1/7/2026`, `01.07.2026`), kinds written `NEW`, `Second-hand` (used) or `Rare` (collector), and `yes`, `y`, `x` or `sí` in the `signed` column. An empty cell gets the value's default, as a missing option does in `add`.

**What it rejects.** Any row that still fails a check, with its line in the file and the reason. Empty rows are skipped.

**Duplicates.** A row is a duplicate when the shop, or an earlier row, already has the same kind, title, author and ISBN (ignoring case), plus the same condition for a used book and the same "signed" for a collector book.

**The files it reads.** CSV saved from Excel, LibreOffice or Google Sheets: commas, semicolons or tabs between the cells, Excel's `sep=;` first line, UTF-8 (with or without Excel's mark), Windows-1252, and Excel's "Unicode text". A quote that is never closed is reported with its line.

## report

Runs one of the three reports and prints it as a table.

```text
bookstore report valuation|alerts|ranking [--days N] [--top N]
```

| Report | What it shows |
|---|---|
| `valuation` | per kind and genre: copies in stock, what they cost, what they sell for, and the margin; then the median and mean margin |
| `alerts` | today's to-do list: every restock, clearance and high-value alert, one row each |
| `ranking` | the bestsellers of the last `--days` days, then the dead stock (books in stock that sold nothing in that period), then a bar chart of the bestsellers' copies sold |

| Option | Default | Rule | Used by |
|---|---|---|---|
| `--days` | 90 | 1 to 3650 | `ranking` |
| `--top` | 5 | 1 to 100,000 | `ranking` |

```bash
uv run bookstore report valuation
uv run bookstore report alerts
uv run bookstore report ranking
uv run bookstore report ranking --days 30 --top 3
```

```text
Bestsellers vs. dead stock over the last 90 days
Group       Rank  ID  Title                                 Units sold
----------------------------------------------------------------------
bestseller     1   1  Dune                                          32
bestseller     2   3  Sapiens                                       30
...
Copies sold
Dune                         ██████████████████████████████ 32
Sapiens                      ████████████████████████████ 30
```

A group with nothing in stock shows a margin of 0.00 in the valuation, and is left out of the median and mean.

## export

Saves the book list or a report as a CSV file in `exports/`, named with the date and time.

```text
bookstore export books|valuation|alerts|ranking
```

```bash
uv run bookstore export books
uv run bookstore export valuation
```

```text
Exported 36 rows to exports/books_20261214_173511.csv
```

- `books` has one row per book, with every field, the selling price and the copies sold.
- `ranking` uses the default period of 90 days and the top 5.
- A text cell that a spreadsheet would run as a formula, such as a title that starts with `=`, gets a `'` in front, so opening the file in Excel never runs it.
- With nothing to export: `Error: No rows to export`.

## backup

Copies the data file to `data/backups/records_<date>_<time>.json`.

```text
bookstore backup
```

```text
Backup saved to data/backups/records_20261214_175059.json
```

To go back to a backup, copy it over `data/records.json`. With no data file yet: `Error: No data file to back up`.

---

## The interactive shell

```bash
uv run bookstore
```

```text
Bookstore: interactive mode
36 books, 142 copies in stock. 12 alerts: 5 restock, 4 clearance, 3 high value (type "report alerts").
Type a command as you would after "bookstore", for example: list --kind used
"add" on its own asks for each field, "help" lists the commands, "quit" leaves.
bookstore>
```

Every command above works the same at the `bookstore>` prompt, without `bookstore` in front, and the data is saved after every change. On top of them:

| Type | What it does |
|---|---|
| `help` | lists every command |
| `help sell` or `sell --help` | shows the options of one command |
| `add` (on its own) | asks for each value, one at a time (below) |
| `delete 36` | asks `Delete #36 …? [y/N]` first; only `y` or `yes` deletes |
| `quit`, `exit` or Ctrl-D | leaves (on Windows, Ctrl-Z then Enter also works) |
| Ctrl-C | cancels the line being typed, or the guided add, without leaving |
| ↑ and ↓ | earlier lines (macOS, Linux, PowerShell and Windows Terminal) |
| Tab | completes command names and their choices (macOS and Linux) |

**The guided add.** Type `add` alone and it asks, in order: the kind, title, author, genre, shelf code, cost, base price, copies (Enter for 1), arrival date (Enter for today), then for a new book the ISBN, publisher and reorder level (Enter for 2), for a used book the ISBN (Enter to skip) and condition, and for a collector book the ISBN (Enter to skip), rarity and whether it is signed (Enter for no). Each answer is checked as soon as it's typed, and a wrong one is explained and asked again:

```text
What the shop paid per copy, in euros: abc
  Price "abc" is not a number: type an amount in euros greater than 0, for example 12.50. Try again.
What the shop paid per copy, in euros: 2
```

**Mistakes never end the session.** A typo gets a suggestion (`lst` → `maybe you meant 'list'?`), an error is one red line, and the prompt comes back.

**Good to know:**

- Colours show in a real terminal (PowerShell, Windows Terminal, macOS and Linux terminals), not in Git Bash or when the output goes to a file. Set `NO_COLOR=1` to turn them off.
- File paths work with `/` or `\`: `import data\messy_shop.csv` works on Windows.
- Accents and other alphabets are read and saved correctly everywhere, Git Bash included.

## Errors and exit codes

The tool never shows a Python traceback. Each problem is one line that says what to type instead.

| Exit code | When | Example |
|---|---|---|
| 0 | the command worked | |
| 1 | a value, an id or a file was wrong | `Error: No book with id 999` |
| 2 | the command itself was mistyped (argparse) | `bookstore: error: argument COMMAND: invalid choice: 'lst', maybe you meant 'list'?` |

A broken data file is never overwritten. Every command stops with a line such as `Error: Corrupted data in data/records.json (…). Check data/backups for backups, or use undo to go back to the books before the last change.` A file the tool can't use (read-only, open in another program, or a folder where a file should be) gives `Error: Cannot use data/records.json: Permission denied. …`

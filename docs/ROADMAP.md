# Roadmap

**Deadline: to be confirmed** by the professor. Each line below becomes one GitHub issue, assigned to its owner. Phases overlap: start the next one as soon as what you need from the previous one has merged.

## Phase 0 · Setup (day 1)

| Owner | Task |
|---|---|
| Yohannes | Create the GitHub repository **empty** (no README, license or .gitignore) and push this skeleton to `main` |
| Yohannes | Settings → General → Pull Requests: allow **merge commits** only (untick squash and rebase), tick "Automatically delete head branches" |
| Yohannes | Settings → Rules: protect `main`, require a pull request with 1 approval, require the status check **Format, lint and tests**, block force pushes, no bypass (the rules apply to the owner too) |
| Yohannes | Settings → Collaborators: invite Alejandro, Ella, Jack and Vinsensius |
| Yohannes | A project board (To do · In progress · In review · Done) and one issue per line of this roadmap |
| Everyone | First PR: add your GitHub username to the Team table in the README. It tests the whole workflow and gives everyone a first commit |
| Everyone | Meeting led by Alejandro: agree on [record-format.md](record-format.md) and the draft constants |

## Phase 1 · Core: done when the data survives a restart

| Owner | Task |
|---|---|
| Alejandro | `Book`: `__init__`, `to_dict()`, `from_dict()`, `__str__`, `__repr__`. **Merge this first, within a few days**: everyone else builds on it |
| Alejandro | `NewBook`, `UsedBook`, `CollectorBook`: `__init__` with `super()`, `to_dict()`, `selling_price()` |
| Jack | `storage.load_books()` and `save_books()`, including the missing and the corrupted file |
| Jack | `Inventory.__init__`, `books()`, `add()`, `get()`, `remove()` |
| Ella | `clean_text()`, `validate_title()`, `validate_author()`, `validate_genre()` |
| Ella | `validate_price()`, `validate_quantity()`, `validate_date()` |
| Vinsensius | `scripts/make_sample_data.py` → `data/sample.json`: ≥ 30 records of the three kinds, sales over six months |
| Yohannes | `cmd_add` and `cmd_list` end to end: validators → `Book.from_dict()` → inventory → storage |

## Phase 2 · Features: done when every minimum requirement works

| Owner | Task |
|---|---|
| Alejandro | `alerts()` in the three subclasses, `record_sale()`, `units_sold()`, `last_sold_on()`, `stock_value()`, `margin_percent()` |
| Jack | `Inventory.update()`, `sell()`, `search()`, `genres()` |
| Jack | `storage.export_csv()` and `backup()` |
| Ella | `validate_isbn()` (regex and check digit), `validate_shelf_code()` |
| Ella | `validate_condition()`, `validate_rarity()` |
| Vinsensius | `valuation()` |
| Vinsensius | `action_alerts()` and `ranking()` |
| Yohannes | `cmd_show`, `cmd_update`, `cmd_delete`, `cmd_sell` |
| Yohannes | `cmd_report`, `cmd_export`, `cmd_backup`, and printing report rows as a table |

## Phase 3 · Polish and pitch: done when a 5-minute pitch with a live demo is rehearsed

| Owner | Task |
|---|---|
| Ella | "Try to break it" sweep: every bad input from the brief, one issue per crash found |
| Ella | The 3 slides, with everyone's input, and timing the rehearsal |
| Everyone | Your rows of the requirements map and your commands in the README |
| Everyone | Your speaking part of the pitch, and one review of a module you didn't write |
| Yohannes | Fresh-clone test: clone into a new folder, `uv sync`, run every command in the README |
| Yohannes | The `.zip` for Blackboard: slides (PDF and original) and a text file with the repository link |

## Extra credit: only once Phase 2 is done

| Owner | Task |
|---|---|
| Jack | Import a messy CSV of books and print a cleaning report (rows read, fixed, rejected, duplicates) |
| Vinsensius | `statistics` (median and mean margins) and ASCII bar charts in the reports |
| Yohannes | A JSON config file for the thresholds and file paths |
| Everyone | More tests for your own module |

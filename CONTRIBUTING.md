# How we work

Five people, one codebase, no slop. These rules keep the code consistent, make everyone's work visible in the Git history, and make sure each of us can explain any part of the project after the pitch.

## 1. One-time setup

1. **Accept the GitHub invitation** to the repository. Work in the main repository, **not a fork**.
2. **Make sure your commits count as yours.** The email Git uses must be one of the emails listed in GitHub → Settings → Emails, or your commits will not show on your profile:

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "an-email-listed-on-your-github-account"
   ```

   If you keep your email private on GitHub, use the `…@users.noreply.github.com` address shown on that page.
3. **Install [uv](https://docs.astral.sh/uv/)**, then:

   ```bash
   git clone https://github.com/TedXpro/BookStore
   cd BookStore
   uv sync
   uv run pytest
   uv run bookstore --help
   ```

## 2. The workflow, for every change

Every change goes through its own branch and a pull request (PR). GitHub enforces these rules on `main` (the rulesets are in `.github/rulesets/`):

- no direct pushes, force pushes or deletion: only pull requests
- one approving review, and every review conversation resolved
- CI green: **Format, lint and tests**, and **Branch and issue link** (the branch is named after one issue, and the PR links it)
- merge commits only, and **only Yohannes (the repository admin) can merge**

1. **Pick one of your issues** on the project board. No issue, no work: if it doesn't exist, ask for it first.
2. **Start from an up-to-date `main`** and create a branch named after the issue:

   ```bash
   git switch main
   git pull
   git switch -c feat/12-isbn-validator
   ```

   Prefixes: `feat/` new behaviour · `fix/` a bug · `test/` tests only · `docs/` documentation · `refactor/` same behaviour, better code · `chore/` setup and tooling. The name is always `<prefix>/<issue number>-<short-name>` in lower case, one branch per issue: CI rejects any other name.
3. **Commit small and often**, every time one step works:

   ```bash
   git add src/bookstore/validators.py tests/test_validators.py
   git commit -m "feat: check the ISBN-13 check digit"
   ```

   Messages start with the same prefixes (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`) and say what the commit does, in the imperative: "add", not "added" or "adding". Never `git add .` without checking `git status` first.
4. **Run the checks before you push.** CI runs exactly these, and a red CI blocks the merge:

   ```bash
   uv run ruff format
   uv run ruff check --fix
   uv run pytest
   ```

5. **Push and open the PR:** `git push -u origin feat/12-isbn-validator`, then open the PR on GitHub, fill in the template and write `Closes #12` (or `Part of #1` for a shared issue). CI checks that the description links the issue in the branch name.
6. **Get one review from a teammate.** Answer the comments with new commits on the same branch, and resolve every conversation.
7. **Don't merge.** Once CI is green and the PR is approved, Yohannes merges it with a merge commit: GitHub only lets the repository admin merge into `main`. After the merge, `git switch main` and `git pull`.

**If `main` moved while you worked:** `git switch main`, `git pull`, `git switch your-branch`, `git merge main`, fix any conflicts, run the checks and push.

**Pair programming:** the person typing commits, and adds the partner on the last line of the message so that both get credit:

```text
feat: add the ranking report

Co-authored-by: Partner Name <partner-github-email>
```

Never send your code to someone else to commit: it would count as theirs.

**Commit regularly.** The grade looks at commits from every member *over time*: aim for commits every week, not one big push before the deadline.

## 3. Code rules

### Each module has one job

| Module | Does | Never |
|---|---|---|
| `main.py` | parses arguments, calls the other layers, prints what `display.py` returns and every error | computes, validates or opens files |
| `display.py` | turns books and report rows into text (with colours on a terminal), and returns it | prints, opens files or computes numbers |
| `shell.py` | the interactive `bookstore>` prompt: reads lines and runs them with `main.py`'s parser and run function | imports `main.py`, computes, validates or opens files |
| `questions.py` | the questions of the shell's guided add, each checked by a validator | prints, reads input or opens files |
| `completion.py` | Tab completion in the shell, where Python has `readline` | prints or opens files |
| `validators.py` | checks and cleans raw text, raises `ValueError` with a clear message | prints or opens files |
| `cleaning.py` | turns raw text into records with the validators: one book for `add`, every row of a CSV for `import`, with the cleaning report | prints or opens files |
| `models.py` | the book classes: fields, prices, alerts, `to_dict()` / `from_dict()` | prints, opens files or reads arguments |
| `inventory.py` | adds, finds, updates, removes, sells and searches books | prints or opens files |
| `storage.py` | the only module that reads or writes files (JSON, CSV, backups, the undo copy) | prints or computes reports |
| `reports.py` | turns books into rows: lists of flat dicts | prints or opens files |

Ruff blocks any `print()` outside `main.py` and `shell.py`; reviewers check the rest.

### Modules

These come from Session XIII:

- **Dependencies go one way.** `main.py` imports `inventory`, `storage`, `reports`, `validators`, `cleaning`, `display` and `shell`; those import `models`, and `cleaning` also imports `validators`. `display` imports `cleaning` only for the type of its report. `shell` imports only `display`, `questions` (which imports `validators`) and `completion`, and gets everything else from `main.py` as arguments. `models.py` and `completion.py` import nothing from the project, and nothing imports `main.py`. This way there are never circular imports.
- **Absolute imports**, grouped and sorted (standard library, then the project): `from bookstore.models import Book`. Ruff sorts them for you.
- **No work at import time:** nothing at the top level of a module reads files, prints or computes. Constants only.
- **No `utils.py` or `helpers.py` catch-all.** A new module only when a clear new responsibility appears, like `display.py` for what the terminal shows. Talk to the team before adding one.

### Sizes

Guidelines, not hard limits: going over one is a hint that something has two jobs.

| What | Guideline | When it's over |
|---|---|---|
| Function | about 30 lines, one job, at most 3 levels of nesting | split it into helpers with clear names |
| Module | about 300 lines | it probably has two responsibilities: talk to the team about splitting it |
| Pull request | about 300 changed lines | split it into smaller PRs on the same issue |

Ruff already enforces the hard limits on every function: at most 12 branches, 50 statements and 6 `return`s.

### Style

- **Type hints and a docstring** ([Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)) on every module, class and function. Ruff enforces it.
- **Names say what things are:** `units_sold`, not `x`, `data2` or `temp`. Functions are verbs (`validate_isbn`), booleans read as questions (`has_isbn`), constants are `UPPER_CASE`.
- **No magic numbers:** `if days > self.CLEARANCE_AFTER_DAYS`, not `if days > 90`. Prices, thresholds and rules are class constants in `models.py`.
- **One function, one job.** If a function needs comments to explain its parts, split it.
- **No duplicated logic.** If another module already does it, call it. If it's almost right, talk to its owner.
- **Pythonic:** comprehensions to build lists and dicts, `sorted(..., key=lambda ...)`, `enumerate()` and `zip()`; never `for i in range(len(...))`.
- **Errors:** raise specific exceptions (`ValueError`, `KeyError`, `FileNotFoundError`) with a message the user understands; `main.run_safely()` turns them, and any other `OSError` such as a locked file, into one `Error:` line. Never a bare `except:` or `except Exception:` (ruff blocks both), never `pass` in an `except`.
- **No dead code:** no commented-out code, no unused imports or variables, no leftover debug prints. Git remembers old code for us.
- **Standard library only in `src/`.** Never add anything to `dependencies` in `pyproject.toml`. Dev tools (ruff, pytest) live in the `dev` group and are never imported by the app.
- **Contracts:** the function signatures in the skeleton and [docs/record-format.md](docs/record-format.md) are what the other members code against. You can change them, but only in a PR that updates every caller and the docs, reviewed by the owners it affects.

### Tests

- Every function with logic in `validators.py`, `models.py`, `inventory.py` and `reports.py` gets tests in the matching file in `tests/`, **in the same PR**.
- Test the bad inputs too: empty text, letters where numbers go, negative numbers, unknown ids.
- Every test runs, none is skipped: `uv run pytest` must pass in full before you push.
- Shared test records live in `tests/conftest.py`: use the `records` and `today` fixtures instead of building your own.

## 4. Reviews

- **Review within 24 hours** of being asked, so nobody is blocked.
- **Rotate reviewers:** over the project, everyone reviews every module at least once. After the pitch, anyone can be asked about any part of the code.
- **Run it:** check the template's checklist, then try the branch yourself (`git fetch`, `git switch <branch>`, `uv run bookstore ...`) with at least one bad input.
- **The explain-it rule:** a reviewer can ask "walk me through this" on any line. If the author can't explain it, it doesn't merge, however well it works.
- **Be specific and kind:** "this repeats `clean_text()`, can you call it instead?" helps; "messy" doesn't.

## 5. Using AI

AI tools are allowed, and the course encourages using them critically, on three conditions:

1. **You understand and can explain every line** you commit. The explain-it rule applies to AI-written code exactly as to your own.
2. **It follows these rules and our structure.** Don't paste a whole generated module: ask for one function at a time, then adapt it to our names, layers and contracts.
3. **You disclose it:** add a row to the "AI use" table in the README saying which tool you used and for what.

## 6. Definition of done

An issue is done when Yohannes has merged its PR, and a PR merges only when:

- [ ] CI is green: format, lint and tests, branch and issue link
- [ ] tests cover the new logic, including bad inputs
- [ ] a teammate approved it
- [ ] the README is up to date (commands table, requirements map)

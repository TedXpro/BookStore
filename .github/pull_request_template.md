## What this PR does

<!-- One or two sentences. -->

Closes #

<!-- The number must match the issue in your branch name (feat/12-... → Closes #12). For a shared issue such as #1, write "Part of #1" instead. -->

## How I tested it

<!-- The commands you ran, including at least one bad input. -->

## Checklist

- [ ] One issue only, under ~300 changed lines
- [ ] `uv run ruff format`, `uv run ruff check` and `uv run pytest` pass on my machine
- [ ] Every new function has type hints and a docstring
- [ ] Layers respected: no `print` outside `main.py`, no file access outside `storage.py`
- [ ] Tests added or updated for the new logic, including bad inputs
- [ ] README updated if a command or a requirement changed (commands table, requirements map)
- [ ] I can explain every line of this PR without notes

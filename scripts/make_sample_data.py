"""Generate data/sample.json: at least 30 synthetic books with their sales histories.

Owner: Vinsensius. Use `random` with a fixed seed so that everyone gets the same file,
mix the three kinds, and spread the sales over the last six months so that every report
has something to show: a few bestsellers, some dead stock, books below their reorder
threshold and a couple of high-value collector books. Every record must follow
docs/record-format.md. Invented data only: no real customers or staff.

Run it from the project root with:  uv run python scripts/make_sample_data.py
"""

from pathlib import Path

SAMPLE_FILE = Path("data/sample.json")
SEED = 42
HOW_MANY = 36


def main() -> None:
    """Build the records and write them to SAMPLE_FILE."""
    raise NotImplementedError


if __name__ == "__main__":
    main()

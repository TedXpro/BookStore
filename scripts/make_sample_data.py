"""Generate data/sample.json: at least 30 synthetic books with their sales histories.

Owner: Vinsensius. Use `random` with a fixed seed so that everyone gets the same file,
mix the three kinds, and spread the sales over the last six months so that every report
has something to show: a few bestsellers, some dead stock, books below their reorder
threshold and a couple of high-value collector books. Every record must follow
docs/record-format.md. Invented data only: no real customers or staff.

The titles, authors and ISBNs are real books, so the shop looks real; the stock lines,
prices, dates and sales are invented. Each catalog entry has a demand profile that decides
what the reports will say about it: "bestseller", "steady", "slow", "fresh" or "dead".

Run it from the project root with:  uv run python scripts/make_sample_data.py
"""

import json
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from bookstore.models import CollectorBook, UsedBook
from bookstore.validators import validate_isbn

SAMPLE_FILE = Path("data/sample.json")
SEED = 42
# Fixed, not date.today(), so that the file is the same whoever runs it and whenever.
# It matches the `today` fixture in tests/conftest.py.
TODAY = date(2026, 12, 1)

# Shelf codes are SECTION-AISLE+SHELF: the section comes from the genre (collector books
# all sit in the rare-books room), the aisle from the kind, as in docs/record-format.md.
SECTIONS = {
    "fiction": "FIC",
    "science fiction": "SCI",
    "fantasy": "FAN",
    "mystery": "MYS",
    "history": "HIS",
    "biography": "BIO",
    "philosophy": "PHI",
    "children": "KID",
    "poetry": "POE",
}
RARE_BOOKS_SECTION = "RAR"
AISLES = {"new": "A", "used": "B", "collector": "C"}
SHELVES = (1, 12)

# What the shop pays, as a share of the selling price.
COST_SHARE = {"new": (0.55, 0.65), "used": (0.2, 0.5), "collector": (0.4, 0.6)}
REORDER_AT = (2, 5)
EXTRA_NEW_COPIES = (2, 10)
USED_COPIES = (1, 2)
COLLECTOR_COPIES = 1
RECENT_SALE_DAYS = 30


@dataclass(frozen=True)
class Demand:
    """How a stock line sells: how many sales, how big, and how many days ago.

    Attributes:
        events: Smallest and largest number of sales.
        max_copies: Most copies in a single sale.
        newest: The most recent a sale can be, in days before TODAY.
        oldest: The oldest a sale can be, in days before TODAY.
        sells_recently: True to make sure one sale falls in the last RECENT_SALE_DAYS days.
        acquired: Range of days before TODAY when the copies arrived.
    """

    events: tuple[int, int]
    max_copies: int
    newest: int
    oldest: int
    sells_recently: bool
    acquired: tuple[int, int]


# Every sale falls within the last six months (at most 180 days ago).
DEMAND = {
    "bestseller": Demand((18, 26), 3, 1, 175, True, (176, 182)),
    "steady": Demand((4, 8), 1, 1, 175, True, (176, 182)),
    "slow": Demand((1, 2), 1, 100, 170, False, (171, 182)),
    "fresh": Demand((1, 2), 1, 1, 12, False, (13, 25)),
    "dead": Demand((0, 0), 0, 0, 0, False, (110, 200)),
}


@dataclass(frozen=True)
class Title:
    """One catalog entry: the facts about the book, and how it sells in this shop.

    Attributes:
        kind: "new", "used" or "collector".
        title: Book title.
        author: Author name in title case.
        genre: Genre in lower case, a key of SECTIONS.
        isbn: ISBN-13 without hyphens, or None.
        base_price: Euros per copy before the kind's pricing rule.
        demand: A key of DEMAND.
        extra: The kind's own fields (publisher and low_stock, condition, rarity and signed).
    """

    kind: str
    title: str
    author: str
    genre: str
    isbn: str | None
    base_price: float
    demand: str
    extra: dict[str, object]


# fmt: off
# Each table lists the shared facts first (title, author, genre, isbn, base_price, demand),
# then the kind's own fields.

# ... publisher, low_stock (True: at or below the reorder level, so a "restock" alert)
NEW_BOOKS = (
    ("Dune", "Frank Herbert", "science fiction", "9780441172719",
     18.9, "bestseller", "Ace", True),
    ("1984", "George Orwell", "fiction", "9780451524935",
     9.99, "bestseller", "Signet Classic", True),
    ("Sapiens", "Yuval Noah Harari", "history", "9780062316097",
     24.99, "bestseller", "Harper", False),
    ("And Then There Were None", "Agatha Christie", "mystery", "9780062073488",
     15.99, "bestseller", "William Morrow", True),
    ("The Hobbit", "J.R.R. Tolkien", "fantasy", "9780547928227",
     14.99, "steady", "Houghton Mifflin Harcourt", True),
    ("Man's Search for Meaning", "Viktor E. Frankl", "philosophy", "9780807014271",
     12.0, "steady", "Beacon Press", True),
    ("The Name of the Wind", "Patrick Rothfuss", "fantasy", "9780756404741",
     10.99, "steady", "DAW", False),
    ("The Girl with the Dragon Tattoo", "Stieg Larsson", "mystery", "9780307454546",
     16.0, "steady", "Vintage", False),
    ("Educated", "Tara Westover", "biography", "9780399590504",
     28.0, "steady", "Random House", False),
    ("The Very Hungry Caterpillar", "Eric Carle", "children", "9780399226908",
     10.99, "steady", "Philomel Books", False),
    ("Meditations", "Marcus Aurelius", "philosophy", "9780812968255",
     13.0, "slow", "Modern Library", False),
    ("Matilda", "Roald Dahl", "children", "9780142410370",
     8.99, "fresh", "Puffin", False),
    ("Neuromancer", "William Gibson", "science fiction", "9780441569595",
     17.0, "fresh", "Ace", False),
    ("Steve Jobs", "Walter Isaacson", "biography", "9781451648539",
     35.0, "dead", "Simon & Schuster", False),
    ("Milk and Honey", "Rupi Kaur", "poetry", "9781449474256",
     14.99, "dead", "Andrews McMeel", False),
    ("Guns, Germs, and Steel", "Jared Diamond", "history", "9780393317558",
     22.0, "dead", "W. W. Norton", False),
)

# ... condition ("slow" and "dead" used books go 90+ days unsold, so a "clearance" alert)
USED_BOOKS = (
    ("1984", "George Orwell", "fiction", "9780451524935",
     9.99, "steady", "good"),
    ("Cien años de soledad", "Gabriel García Márquez", "fiction", "9788437604947",
     20.0, "steady", "good"),
    ("To Kill a Mockingbird", "Harper Lee", "fiction", "9780060935467",
     15.99, "steady", "like_new"),
    ("Pride and Prejudice", "Jane Austen", "fiction", "9780141439518",
     10.99, "steady", "good"),
    ("Brave New World", "Aldous Huxley", "fiction", "9780060850524",
     16.99, "steady", "good"),
    ("Crime and Punishment", "Fyodor Dostoevsky", "fiction", "9780679734505",
     18.0, "steady", "fair"),
    ("The Brothers Karamazov", "Fyodor Dostoevsky", "fiction", "9780374528379",
     20.0, "steady", "good"),
    ("The Left Hand of Darkness", "Ursula K. Le Guin", "science fiction", "9780441478125",
     17.0, "steady", "like_new"),
    ("The Odyssey", "Homer", "poetry", "9780140268867",
     18.0, "steady", "like_new"),
    ("Charlotte's Web", "E. B. White", "children", "9780064400558",
     8.99, "fresh", "good"),
    ("The Great Gatsby", "F. Scott Fitzgerald", "fiction", "9780743273565",
     17.0, "slow", "fair"),
    ("Foundation", "Isaac Asimov", "science fiction", "9780553293357",
     8.99, "slow", "fair"),
    ("Ender's Game", "Orson Scott Card", "science fiction", "9780812550702",
     8.99, "dead", "poor"),
    ("Rayuela", "Julio Cortázar", "fiction", None,
     15.0, "dead", "fair"),
)

# ... rarity, signed. Early editions, so no ISBN. The first three are worth 500 euros or
# more (a "high value" alert).
COLLECTOR_BOOKS = (
    ("El Aleph", "Jorge Luis Borges", "fiction", None,
     250.0, "dead", 4, True),
    ("Pedro Páramo", "Juan Rulfo", "fiction", None,
     190.0, "dead", 4, False),
    ("Rayuela", "Julio Cortázar", "fiction", None,
     180.0, "dead", 3, True),
    ("The Lord of the Rings", "J.R.R. Tolkien", "fantasy", None,
     120.0, "dead", 3, False),
    ("Fahrenheit 451", "Ray Bradbury", "science fiction", None,
     90.0, "dead", 2, True),
    ("The Hitchhiker's Guide to the Galaxy", "Douglas Adams", "science fiction", None,
     60.0, "slow", 1, False),
)
# fmt: on

CATALOG = (
    [
        Title("new", *facts, {"publisher": publisher, "low_stock": low_stock})
        for *facts, publisher, low_stock in NEW_BOOKS
    ]
    + [Title("used", *facts, {"condition": condition}) for *facts, condition in USED_BOOKS]
    + [
        Title("collector", *facts, {"rarity": rarity, "signed": signed})
        for *facts, rarity, signed in COLLECTOR_BOOKS
    ]
)


def selling_price(entry: Title) -> float:
    """Return what a customer pays for one copy, by the rules of docs/record-format.md.

    It reads the multipliers from models.py, so the constants live in one place. Once the
    Book hierarchy is merged, Book.from_dict(record).selling_price() can replace it.

    Args:
        entry: The catalog entry to price.
    """
    price = entry.base_price
    if entry.kind == "used":
        price *= UsedBook.CONDITION_MULTIPLIERS[str(entry.extra["condition"])]
    elif entry.kind == "collector":
        price *= CollectorBook.RARITY_MULTIPLIERS[int(entry.extra["rarity"])]
        if entry.extra["signed"]:
            price *= CollectorBook.SIGNED_MULTIPLIER
    return round(price, 2)


def make_sales(demand: Demand, unit_price: float, unit_cost: float) -> list[dict[str, object]]:
    """Return a random sales history for this demand, oldest first, one entry per day.

    Sales lean towards recent days, so that bestsellers also lead the 30-day ranking.

    Args:
        demand: How the book sells.
        unit_price: The selling price recorded with each sale.
        unit_cost: The cost price recorded with each sale.
    """
    events = random.randint(*demand.events)
    days_ago = [
        round(random.triangular(demand.newest, demand.oldest, demand.newest)) for _ in range(events)
    ]
    if demand.sells_recently and days_ago:
        days_ago[0] = random.randint(demand.newest, RECENT_SALE_DAYS)
    copies_by_day: Counter[int] = Counter()
    for day in days_ago:
        copies_by_day[day] += random.randint(1, demand.max_copies)
    return [
        {
            "date": (TODAY - timedelta(days=day)).isoformat(),
            "quantity": copies,
            "unit_price": unit_price,
            "unit_cost": unit_cost,
        }
        for day, copies in sorted(copies_by_day.items(), reverse=True)
    ]


def make_quantity_fields(entry: Title) -> dict[str, int]:
    """Return the copies in stock, plus reorder_at for a new book.

    A new book marked low_stock ends at or below its reorder level, so it gets a "restock"
    alert; any other new book has a comfortable stock.

    Args:
        entry: The catalog entry.
    """
    if entry.kind == "used":
        return {"quantity": random.randint(*USED_COPIES)}
    if entry.kind == "collector":
        return {"quantity": COLLECTOR_COPIES}
    reorder_at = random.randint(*REORDER_AT)
    if entry.extra["low_stock"]:
        quantity = random.randint(0, reorder_at)
    else:
        quantity = reorder_at + random.randint(*EXTRA_NEW_COPIES)
    return {"quantity": quantity, "reorder_at": reorder_at}


def make_shelf_code(entry: Title) -> str:
    """Return a shelf code such as FIC-B04 for the entry's genre and kind.

    Args:
        entry: The catalog entry.
    """
    section = RARE_BOOKS_SECTION if entry.kind == "collector" else SECTIONS[entry.genre]
    return f"{section}-{AISLES[entry.kind]}{random.randint(*SHELVES):02d}"


def make_record(book_id: int, entry: Title) -> dict[str, object]:
    """Return one stock line in the format of docs/record-format.md, keys in its order.

    Args:
        book_id: The record's id.
        entry: The catalog entry to turn into a record.
    """
    demand = DEMAND[entry.demand]
    price = selling_price(entry)
    cost = round(price * random.uniform(*COST_SHARE[entry.kind]), 2)
    stock = make_quantity_fields(entry)
    acquired_on = TODAY - timedelta(days=random.randint(*demand.acquired))
    record: dict[str, object] = {
        "id": book_id,
        "kind": entry.kind,
        "title": entry.title,
        "author": entry.author,
        "genre": entry.genre,
        "isbn": validate_isbn(entry.isbn) if entry.isbn else None,
        "shelf_code": make_shelf_code(entry),
        "cost_price": cost,
        "base_price": entry.base_price,
        "quantity": stock["quantity"],
        "acquired_on": acquired_on.isoformat(),
        "sales": make_sales(demand, price, cost),
    }
    if entry.kind == "new":
        record |= {"publisher": entry.extra["publisher"], "reorder_at": stock["reorder_at"]}
    elif entry.kind == "used":
        record["condition"] = entry.extra["condition"]
    else:
        record |= {"rarity": entry.extra["rarity"], "signed": entry.extra["signed"]}
    return record


def main() -> None:
    """Build the records and write them to SAMPLE_FILE."""
    random.seed(SEED)
    records = [make_record(book_id, entry) for book_id, entry in enumerate(CATALOG, start=1)]
    SAMPLE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SAMPLE_FILE.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"Wrote {len(records)} books to {SAMPLE_FILE}")


if __name__ == "__main__":
    main()

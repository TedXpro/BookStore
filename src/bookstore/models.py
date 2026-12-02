"""The book records: a base class and one subclass per kind of edition.

Owner: Alejandro. Every kind is saved as one JSON object in the format of
docs/record-format.md: to_dict() must produce exactly that format, and from_dict() must
read it back. Models never print and never touch files.
"""

from datetime import date


class Book:
    """One stock line in the shop: a title in one edition, with its sales history.

    Book holds what every kind shares. The shop only stores the subclasses (NewBook,
    UsedBook and CollectorBook), and each one decides its own price and alerts.

    Args:
        title: Book title.
        author: Author name.
        genre: Genre in lower case, for example "fiction".
        shelf_code: Where the copies sit, for example "FIC-B04".
        cost_price: What the shop paid per copy, in euros.
        base_price: Price per copy before the kind's own pricing rule, in euros.
        quantity: Copies in stock.
        acquired_on: The day the copies arrived in the shop.
        isbn: ISBN-10 or ISBN-13 without hyphens, or None when the book has none.
        sales: Past sales, each {"date": "YYYY-MM-DD", "quantity": int, "unit_price": float,
            "unit_cost": float}.
        book_id: Unique id given by Inventory.add(); None until the book is added.
    """

    kind = "book"

    def __init__(
        self,
        *,
        title: str,
        author: str,
        genre: str,
        shelf_code: str,
        cost_price: float,
        base_price: float,
        quantity: int,
        acquired_on: date,
        isbn: str | None = None,
        sales: list[dict[str, object]] | None = None,
        book_id: int | None = None,
    ) -> None:
        raise NotImplementedError

    def selling_price(self) -> float:
        """Return what a customer pays for one copy today; each subclass overrides it."""
        raise NotImplementedError

    def alerts(self, today: date) -> list[str]:
        """Return the actions this book needs, such as ["restock"]; each subclass overrides it.

        Args:
            today: The date to check against, passed in so that tests can fix it.
        """
        raise NotImplementedError

    def record_sale(self, quantity: int, sold_on: date) -> float:
        """Take copies out of stock, add the sale to the history and return its total.

        The sale is recorded at the current selling_price() as its unit_price, and with the
        current cost_price as its unit_cost, so its profit stays right if the cost changes.

        Args:
            quantity: Copies sold, at least 1.
            sold_on: The day of the sale.

        Raises:
            ValueError: If there are not enough copies in stock.
        """
        raise NotImplementedError

    def units_sold(self, since: date | None = None) -> int:
        """Return the copies sold on or after `since`, or all copies ever sold when it is None.

        Args:
            since: The first day to count.
        """
        raise NotImplementedError

    def last_sold_on(self) -> date | None:
        """Return the day of the most recent sale, or None if no copy was ever sold."""
        raise NotImplementedError

    def stock_value(self) -> float:
        """Return the retail value of the copies in stock: quantity times selling price."""
        raise NotImplementedError

    @staticmethod
    def margin_percent(cost: float, price: float) -> float:
        """Return the profit margin, in percent, of selling at `price` what cost `cost`.

        Args:
            cost: What the shop paid.
            price: What the customer pays.

        Raises:
            ValueError: If price is 0 or less.
        """
        raise NotImplementedError

    def to_dict(self) -> dict[str, object]:
        """Return the fields every kind shares as a JSON-ready dict; subclasses add theirs."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Book:
        """Rebuild the right subclass from a saved dict, chosen by its "kind" field.

        Args:
            data: One record in the format of docs/record-format.md.

        Raises:
            KeyError: If a required field is missing.
            ValueError: If "kind" is unknown or a value has the wrong format.
        """
        raise NotImplementedError

    def __str__(self) -> str:
        """Return one line for the list command: id, title, author, kind, price and stock."""
        raise NotImplementedError

    def __repr__(self) -> str:
        """Return a developer view, for example NewBook(book_id=1, title='Dune')."""
        raise NotImplementedError


class NewBook(Book):
    """A new copy bought from a publisher and sold at the standard retail price.

    Takes every argument of Book, plus:

    Args:
        publisher: Who the shop reorders from.
        reorder_at: Reorder when the stock falls to this quantity or below.
    """

    kind = "new"

    def __init__(
        self,
        *,
        title: str,
        author: str,
        genre: str,
        shelf_code: str,
        cost_price: float,
        base_price: float,
        quantity: int,
        acquired_on: date,
        publisher: str,
        reorder_at: int,
        isbn: str | None = None,
        sales: list[dict[str, object]] | None = None,
        book_id: int | None = None,
    ) -> None:
        raise NotImplementedError

    def selling_price(self) -> float:
        """Return the base price: new books sell at the standard retail price."""
        raise NotImplementedError

    def alerts(self, today: date) -> list[str]:
        """Return ["restock"] when the quantity is at or below reorder_at, else [].

        Args:
            today: Not needed for new books, but every kind takes it.
        """
        raise NotImplementedError

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "publisher" and "reorder_at"."""
        raise NotImplementedError


class UsedBook(Book):
    """A second-hand copy, priced by its condition and flagged for clearance when it stalls.

    Takes every argument of Book, plus:

    Args:
        condition: One of the keys of CONDITION_MULTIPLIERS.
    """

    kind = "used"
    # Agreed values (issue #2): to change one, also update docs/record-format.md.
    CONDITION_MULTIPLIERS: dict[str, float] = {
        "like_new": 0.8,
        "good": 0.6,
        "fair": 0.4,
        "poor": 0.25,
    }
    CLEARANCE_AFTER_DAYS = 90

    def __init__(
        self,
        *,
        title: str,
        author: str,
        genre: str,
        shelf_code: str,
        cost_price: float,
        base_price: float,
        quantity: int,
        acquired_on: date,
        condition: str,
        isbn: str | None = None,
        sales: list[dict[str, object]] | None = None,
        book_id: int | None = None,
    ) -> None:
        raise NotImplementedError

    def selling_price(self) -> float:
        """Return the base price times the multiplier of the book's condition."""
        raise NotImplementedError

    def alerts(self, today: date) -> list[str]:
        """Return ["clearance"] when no copy sold in the last CLEARANCE_AFTER_DAYS days, else [].

        A book that never sold counts from acquired_on.

        Args:
            today: The date to count the days back from.
        """
        raise NotImplementedError

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "condition"."""
        raise NotImplementedError


class CollectorBook(Book):
    """A rare or signed edition, priced with premiums and tracked as high value.

    Takes every argument of Book, plus:

    Args:
        rarity: From 1 (uncommon) to 5 (unique), a key of RARITY_MULTIPLIERS.
        signed: True when the copy is signed.
    """

    kind = "collector"
    # Agreed values (issue #2): to change one, also update docs/record-format.md.
    RARITY_MULTIPLIERS: dict[int, float] = {1: 1.2, 2: 1.5, 3: 2.0, 4: 3.0, 5: 5.0}
    SIGNED_MULTIPLIER = 1.5
    HIGH_VALUE_FROM = 500.0

    def __init__(
        self,
        *,
        title: str,
        author: str,
        genre: str,
        shelf_code: str,
        cost_price: float,
        base_price: float,
        quantity: int,
        acquired_on: date,
        rarity: int,
        signed: bool,
        isbn: str | None = None,
        sales: list[dict[str, object]] | None = None,
        book_id: int | None = None,
    ) -> None:
        raise NotImplementedError

    def selling_price(self) -> float:
        """Return the base price times the rarity multiplier, times SIGNED_MULTIPLIER if signed."""
        raise NotImplementedError

    def alerts(self, today: date) -> list[str]:
        """Return ["high value"] when the selling price is at least HIGH_VALUE_FROM, else [].

        Args:
            today: Not needed for collector books, but every kind takes it.
        """
        raise NotImplementedError

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "rarity" and "signed"."""
        raise NotImplementedError

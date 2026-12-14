"""The book records: a base class and one subclass per kind of edition.

Owner: Alejandro. Every kind is saved as one JSON object in the format of
docs/record-format.md: to_dict() must produce exactly that format, and from_dict() must
read it back. Models never print and never touch files.
"""

import math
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
    PRICE_DECIMALS = 2  # prices are in euros and cents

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
        if not isinstance(acquired_on, date):
            raise ValueError(f"acquired_on must be a date, got {acquired_on!r}.")
        self.title = self._check_text("title", title)
        self.author = self._check_text("author", author)
        self.genre = self._check_text("genre", genre)
        self.shelf_code = self._check_text("shelf_code", shelf_code)
        self.cost_price = self._check_price("cost_price", cost_price)
        self.base_price = self._check_price("base_price", base_price)
        self.quantity = self._check_count("quantity", quantity)
        self.acquired_on = acquired_on
        if isbn is not None and not isinstance(isbn, str):
            raise ValueError(f"isbn must be text or None, got {isbn!r}.")
        self.isbn = isbn
        # A new list for every book, with checked copies of the sales, so no two books share one.
        self.sales = [self._check_sale(sale) for sale in sales] if sales is not None else []
        self.book_id = book_id

    @staticmethod
    def _check_text(name: str, value: str) -> str:
        """Return the text unchanged, or raise ValueError if it is empty.

        Cleaning the text is the job of validators.py; this only refuses what no book can have.

        Args:
            name: The field name, for the error message.
            value: The text to check.
        """
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must not be empty, got {value!r}.")
        return value

    @staticmethod
    def _check_price(name: str, value: float) -> float:
        """Return the price as a float, or raise ValueError if it is not a positive number.

        Args:
            name: The field name, for the error message.
            value: The price to check, in euros.
        """
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number, got {value!r}.")
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a positive number, got {value!r}.")
        return float(value)

    @staticmethod
    def _check_count(name: str, value: int) -> int:
        """Return the count, or raise ValueError if it is not a whole number of 0 or more.

        Args:
            name: The field name, for the error message.
            value: The count to check.
        """
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a whole number of 0 or more, got {value!r}.")
        return value

    @classmethod
    def _check_sale(cls, sale: dict[str, object]) -> dict[str, object]:
        """Return a copy of one sale, or raise ValueError if it is not in the record format.

        A sale written by hand into the data file, with a missing field or text where a
        number goes, would otherwise break the reports later on.

        Args:
            sale: {"date": "YYYY-MM-DD", "quantity": int, "unit_price": float,
                "unit_cost": float}.
        """
        fields = ("date", "quantity", "unit_price", "unit_cost")
        if not isinstance(sale, dict) or any(field not in sale for field in fields):
            raise ValueError(f"A sale needs {', '.join(fields)}, got {sale!r}.")
        try:
            date.fromisoformat(str(sale["date"]))
        except ValueError:
            raise ValueError(f"A sale date must be YYYY-MM-DD, got {sale['date']!r}.") from None
        if cls._check_count("sale quantity", sale["quantity"]) == 0:
            raise ValueError("A sale quantity must be at least 1, got 0.")
        cls._check_price("unit_price", sale["unit_price"])
        cls._check_price("unit_cost", sale["unit_cost"])
        return dict(sale)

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
            ValueError: If quantity is not a whole number of 1 or more, if there are not
                enough copies in stock, or if sold_on is before the book arrived.
        """
        if self._check_count("quantity", quantity) == 0:
            raise ValueError("quantity must be at least 1, got 0.")
        if quantity > self.quantity:
            raise ValueError(
                f"Only {self.quantity} copies of {self.title!r} in stock, cannot sell {quantity}."
            )
        if not isinstance(sold_on, date) or sold_on < self.acquired_on:
            raise ValueError(f"A sale must be on or after {self.acquired_on}, got {sold_on!r}.")
        unit_price = self.selling_price()
        self.sales.append(
            {
                "date": sold_on.isoformat(),
                "quantity": quantity,
                "unit_price": unit_price,
                "unit_cost": self.cost_price,
            }
        )
        # Keep the history oldest first, even when a sale is recorded late.
        self.sales.sort(key=lambda sale: sale["date"])
        self.quantity -= quantity
        return round(quantity * unit_price, self.PRICE_DECIMALS)

    def units_sold(self, since: date | None = None) -> int:
        """Return the copies sold on or after `since`, or all copies ever sold when it is None.

        Args:
            since: The first day to count.
        """
        return sum(
            sale["quantity"]
            for sale in self.sales
            if since is None or date.fromisoformat(sale["date"]) >= since
        )

    def last_sold_on(self) -> date | None:
        """Return the day of the most recent sale, or None if no copy was ever sold."""
        if not self.sales:
            return None
        return max(date.fromisoformat(sale["date"]) for sale in self.sales)

    def stock_value(self) -> float:
        """Return the retail value of the copies in stock: quantity times selling price."""
        return round(self.quantity * self.selling_price(), self.PRICE_DECIMALS)

    @staticmethod
    def margin_percent(cost: float, price: float) -> float:
        """Return the profit margin, in percent, of selling at `price` what cost `cost`.

        The margin is the share of the price that is profit: (price - cost) / price * 100.
        It is negative when the book sells below its cost. It is not rounded, so that
        reports can add margins up before rounding.

        Args:
            cost: What the shop paid.
            price: What the customer pays.

        Raises:
            ValueError: If price is 0 or less.
        """
        if not math.isfinite(price) or price <= 0:
            raise ValueError(f"price must be a positive number, got {price!r}.")
        return (price - cost) / price * 100

    def to_dict(self) -> dict[str, object]:
        """Return the fields every kind shares as a JSON-ready dict; subclasses add theirs."""
        return {
            "id": self.book_id,
            "kind": self.kind,
            "title": self.title,
            "author": self.author,
            "genre": self.genre,
            "isbn": self.isbn,
            "shelf_code": self.shelf_code,
            "cost_price": self.cost_price,
            "base_price": self.base_price,
            "quantity": self.quantity,
            "acquired_on": self.acquired_on.isoformat(),
            "sales": [dict(sale) for sale in self.sales],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Book:
        """Rebuild the right subclass from a saved dict, chosen by its "kind" field.

        The book is built through its constructor, so a loaded record is checked like a new one.

        Args:
            data: One record in the format of docs/record-format.md.

        Raises:
            KeyError: If a required field is missing.
            ValueError: If "kind" is unknown or a value has the wrong format.
        """
        book_classes = {
            book_class.kind: book_class for book_class in (NewBook, UsedBook, CollectorBook)
        }
        book_class = book_classes.get(data["kind"])
        if book_class is None:
            raise ValueError(f"Unknown kind: {data['kind']!r}.")
        shared_fields = {
            "book_id": data["id"],
            "title": data["title"],
            "author": data["author"],
            "genre": data["genre"],
            "isbn": data["isbn"],
            "shelf_code": data["shelf_code"],
            "cost_price": data["cost_price"],
            "base_price": data["base_price"],
            "quantity": data["quantity"],
            "acquired_on": date.fromisoformat(str(data["acquired_on"])),
            "sales": data["sales"],
        }
        extra_fields = {name: data[name] for name in book_class.EXTRA_FIELDS}
        # ** passes every key of each dict as a keyword argument: title=..., author=...
        return book_class(**shared_fields, **extra_fields)

    def __str__(self) -> str:
        """Return one line for the list command: id, title, author, kind, price and stock."""
        return (
            f"#{self.book_id}  {self.title} — {self.author}  [{self.kind}]  "
            f"€{self.selling_price():.2f}  {self.quantity} in stock"
        )

    def __repr__(self) -> str:
        """Return a developer view, for example NewBook(book_id=1, title='Dune')."""
        return f"{type(self).__name__}(book_id={self.book_id!r}, title={self.title!r})"


class NewBook(Book):
    """A new copy bought from a publisher and sold at the standard retail price.

    Takes every argument of Book, plus:

    Args:
        publisher: Who the shop reorders from.
        reorder_at: Reorder when the stock falls to this quantity or below.
    """

    kind = "new"
    EXTRA_FIELDS = ("publisher", "reorder_at")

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
        super().__init__(
            title=title,
            author=author,
            genre=genre,
            shelf_code=shelf_code,
            cost_price=cost_price,
            base_price=base_price,
            quantity=quantity,
            acquired_on=acquired_on,
            isbn=isbn,
            sales=sales,
            book_id=book_id,
        )
        self.publisher = self._check_text("publisher", publisher)
        self.reorder_at = self._check_count("reorder_at", reorder_at)

    def selling_price(self) -> float:
        """Return the base price: new books sell at the standard retail price."""
        return round(self.base_price, self.PRICE_DECIMALS)

    def alerts(self, today: date) -> list[str]:
        """Return ["restock"] when the quantity is at or below reorder_at, else [].

        Args:
            today: Not needed for new books, but every kind takes it.
        """
        return ["restock"] if self.quantity <= self.reorder_at else []

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "publisher" and "reorder_at"."""
        data = super().to_dict()
        data["publisher"] = self.publisher
        data["reorder_at"] = self.reorder_at
        return data


class UsedBook(Book):
    """A second-hand copy, priced by its condition and flagged for clearance when it stalls.

    Takes every argument of Book, plus:

    Args:
        condition: One of the keys of CONDITION_MULTIPLIERS.
    """

    kind = "used"
    EXTRA_FIELDS = ("condition",)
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
        super().__init__(
            title=title,
            author=author,
            genre=genre,
            shelf_code=shelf_code,
            cost_price=cost_price,
            base_price=base_price,
            quantity=quantity,
            acquired_on=acquired_on,
            isbn=isbn,
            sales=sales,
            book_id=book_id,
        )
        if condition not in self.CONDITION_MULTIPLIERS:
            raise ValueError(
                f"condition must be one of {', '.join(self.CONDITION_MULTIPLIERS)}, "
                f"got {condition!r}."
            )
        self.condition = condition

    def selling_price(self) -> float:
        """Return the base price times the multiplier of the book's condition."""
        price = self.base_price * self.CONDITION_MULTIPLIERS[self.condition]
        return round(price, self.PRICE_DECIMALS)

    def alerts(self, today: date) -> list[str]:
        """Return ["clearance"] when no copy sold in the last CLEARANCE_AFTER_DAYS days, else [].

        A book that never sold counts from acquired_on. Exactly CLEARANCE_AFTER_DAYS days
        without a sale is already enough for the alert.

        Args:
            today: The date to count the days back from.
        """
        last_activity = self.last_sold_on() or self.acquired_on
        days_unsold = (today - last_activity).days
        return ["clearance"] if days_unsold >= self.CLEARANCE_AFTER_DAYS else []

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "condition"."""
        data = super().to_dict()
        data["condition"] = self.condition
        return data


class CollectorBook(Book):
    """A rare or signed edition, priced with premiums and tracked as high value.

    Takes every argument of Book, plus:

    Args:
        rarity: From 1 (uncommon) to 5 (unique), a key of RARITY_MULTIPLIERS.
        signed: True when the copy is signed.
    """

    kind = "collector"
    EXTRA_FIELDS = ("rarity", "signed")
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
        super().__init__(
            title=title,
            author=author,
            genre=genre,
            shelf_code=shelf_code,
            cost_price=cost_price,
            base_price=base_price,
            quantity=quantity,
            acquired_on=acquired_on,
            isbn=isbn,
            sales=sales,
            book_id=book_id,
        )
        # bool is a kind of int, so True would pass as rarity 1 without the first check.
        if isinstance(rarity, bool) or rarity not in self.RARITY_MULTIPLIERS:
            raise ValueError(f"rarity must be a whole number from 1 to 5, got {rarity!r}.")
        if not isinstance(signed, bool):
            raise ValueError(f"signed must be true or false, got {signed!r}.")
        self.rarity = rarity
        self.signed = signed

    def selling_price(self) -> float:
        """Return the base price times the rarity multiplier, times SIGNED_MULTIPLIER if signed."""
        price = self.base_price * self.RARITY_MULTIPLIERS[self.rarity]
        if self.signed:
            price *= self.SIGNED_MULTIPLIER
        return round(price, self.PRICE_DECIMALS)

    def alerts(self, today: date) -> list[str]:
        """Return ["high value"] when the selling price is at least HIGH_VALUE_FROM, else [].

        Args:
            today: Not needed for collector books, but every kind takes it.
        """
        return ["high value"] if self.selling_price() >= self.HIGH_VALUE_FROM else []

    def to_dict(self) -> dict[str, object]:
        """Return Book.to_dict() plus "rarity" and "signed"."""
        data = super().to_dict()
        data["rarity"] = self.rarity
        data["signed"] = self.signed
        return data

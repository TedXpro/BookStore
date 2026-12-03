"""The shop's stock: every book, looked up by id, and the operations on it.

Owner: Jack. Inventory never prints and never touches files: it changes the books in
memory, and main.py asks storage.py to save the result.
"""

from datetime import date

from bookstore.models import Book


class Inventory:
    """Every book in the shop, kept in a dict by id for fast lookup.

    Args:
        books: The books loaded from storage.
    """

    def __init__(self, books: list[Book]) -> None:
        self._books = {}
        for book in books:
            self._books[book.book_id] = book

    def books(self) -> list[Book]:
        """Return every book, ordered by id."""
        result = []
        for book_id in sorted(self._books):
            result.append(self._books[book_id])
        return result

    def add(self, book: Book) -> int:
        """Give the book the next free id, store it and return that id.

        Args:
            book: A book whose book_id is still None.
        """
        next_id = max(self._books.keys(), default=0) + 1
        book.book_id = next_id
        self._books[next_id] = book
        return next_id

    def get(self, book_id: int) -> Book:
        """Return the book with this id.

        Args:
            book_id: The id shown by the list command.

        Raises:
            KeyError: If no book has this id.
        """
        if book_id not in self._books:
            raise KeyError(f"No book with id {book_id}")
        return self._books[book_id]

    def update(self, book_id: int, changes: dict[str, object]) -> Book:
        """Apply field changes that main.py has already validated, and return the book.

        Args:
            book_id: The book to change.
            changes: Field name to new value, for example {"base_price": 22.0}.

        Raises:
            KeyError: If no book has this id.
            ValueError: If a field does not exist for this kind of book.
        """
        book = self.get(book_id)
        allowed_fields = {
            "title",
            "author",
            "genre",
            "shelf_code",
            "cost_price",
            "base_price",
            "quantity",
            "isbn",
        } | set(getattr(book, "EXTRA_FIELDS", ()))
        for field in changes:
            if field not in allowed_fields:
                raise ValueError(f"Invalid field {field} for {book.kind} book")
        for field, value in changes.items():
            setattr(book, field, value)
        return book

    def remove(self, book_id: int) -> Book:
        """Delete a book and return it, so main.py can say what was deleted.

        Args:
            book_id: The book to delete.

        Raises:
            KeyError: If no book has this id.
        """
        if book_id not in self._books:
            raise KeyError(f"No book with id {book_id}")
        return self._books.pop(book_id)

    def sell(self, book_id: int, quantity: int, sold_on: date) -> float:
        """Sell copies of a book and return the total price of the sale.

        Args:
            book_id: The book sold.
            quantity: Copies sold.
            sold_on: The day of the sale.

        Raises:
            KeyError: If no book has this id.
            ValueError: If there are not enough copies in stock.
        """
        book = self.get(book_id)
        return book.record_sale(quantity, sold_on)

    def search(
        self,
        *,
        kind: str | None = None,
        genre: str | None = None,
        text: str | None = None,
    ) -> list[Book]:
        """Return the books that match every filter given, ordered by id.

        Args:
            kind: "new", "used" or "collector".
            genre: Genre to match exactly, in lower case.
            text: Text to find in the title or the author, ignoring case.
        """
        return [
            book
            for book in self.books()
            if (kind is None or book.kind == kind)
            and (genre is None or book.genre == genre)
            and (
                text is None
                or text.lower() in book.title.lower()
                or text.lower() in book.author.lower()
            )
        ]

    def genres(self) -> set[str]:
        """Return the distinct genres in the shop."""
        return {book.genre for book in self._books.values()}

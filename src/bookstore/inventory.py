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
        raise NotImplementedError

    def books(self) -> list[Book]:
        """Return every book, ordered by id."""
        raise NotImplementedError

    def add(self, book: Book) -> int:
        """Give the book the next free id, store it and return that id.

        Args:
            book: A book whose book_id is still None.
        """
        raise NotImplementedError

    def get(self, book_id: int) -> Book:
        """Return the book with this id.

        Args:
            book_id: The id shown by the list command.

        Raises:
            KeyError: If no book has this id.
        """
        raise NotImplementedError

    def update(self, book_id: int, changes: dict[str, object]) -> Book:
        """Apply field changes that main.py has already validated, and return the book.

        Args:
            book_id: The book to change.
            changes: Field name to new value, for example {"base_price": 22.0}.

        Raises:
            KeyError: If no book has this id.
            ValueError: If a field does not exist for this kind of book.
        """
        raise NotImplementedError

    def remove(self, book_id: int) -> Book:
        """Delete a book and return it, so main.py can say what was deleted.

        Args:
            book_id: The book to delete.

        Raises:
            KeyError: If no book has this id.
        """
        raise NotImplementedError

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
        raise NotImplementedError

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
        raise NotImplementedError

    def genres(self) -> set[str]:
        """Return the distinct genres in the shop."""
        raise NotImplementedError

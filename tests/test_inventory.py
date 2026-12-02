"""Tests for inventory.py (owner: Jack).

Core inventory operations are tested here.
"""

import pytest

from bookstore.inventory import Inventory
from bookstore.models import Book, UsedBook


def make_inventory(records):
    return Inventory([Book.from_dict(record) for record in records])


def test_unknown_id_raises_key_error(records):
    with pytest.raises(KeyError):
        make_inventory(records).get(999)


def test_add_gives_the_next_free_id(records):
    inventory = make_inventory(records)
    book = Book.from_dict({**records[0], "id": None})
    assert inventory.add(book) == 4
    assert book.book_id == 4
    assert inventory.get(4) is book


def test_add_to_empty_inventory(records):
    inventory = Inventory([])
    book = Book.from_dict({**records[0], "id": None})
    assert inventory.add(book) == 1
    assert book.book_id == 1
    assert inventory.books() == [book]


def test_get_existing_book(records):
    inventory = make_inventory(records)
    book = inventory.get(1)
    assert book.book_id == 1
    assert book.title == records[0]["title"]


def test_empty_inventory():
    inventory = Inventory([])
    assert inventory.books() == []


def test_books_are_ordered_by_id(records):
    inventory = make_inventory(records[::-1])
    books = inventory.books()
    assert [book.book_id for book in books] == [1, 2, 3]


def test_remove_existing_book(records):
    inventory = make_inventory(records)
    book = inventory.get(2)
    removed = inventory.remove(2)
    assert removed is book
    with pytest.raises(KeyError):
        inventory.get(2)


def test_remove_missing_book(records):
    inventory = make_inventory(records)
    with pytest.raises(KeyError):
        inventory.remove(999)


def test_search_filters_by_kind(records):
    found = make_inventory(records).search(kind="used")
    assert [book.title for book in found] == ["Cien años de soledad"]


def test_genres_are_unique(records):
    assert make_inventory(records).genres() == {"science fiction", "fiction"}


def test_update_price(records):
    inventory = make_inventory(records)
    book = inventory.update(1, {"base_price": 25.0})
    assert book.base_price == 25.0
    assert book.title == records[0]["title"]


def test_update_condition(records):
    inventory = make_inventory(records)
    book = inventory.update(2, {"condition": "fair"})
    assert isinstance(book, UsedBook)
    assert book.condition == "fair"


def test_update_unknown_field(records):
    inventory = make_inventory(records)
    with pytest.raises(ValueError):
        inventory.update(1, {"colour": "blue"})


def test_update_wrong_kind_field(records):
    inventory = make_inventory(records)
    with pytest.raises(ValueError):
        inventory.update(1, {"condition": "fair"})


def test_sell_book(records, today):
    inventory = make_inventory(records)
    total = inventory.sell(1, 1, today)
    book = inventory.get(1)

    assert total == records[0]["base_price"]
    assert book.quantity == records[0]["quantity"] - 1
    assert len(book.sales) == len(records[0]["sales"]) + 1


def test_sell_insufficient_stock(records, today):
    inventory = make_inventory(records)

    with pytest.raises(ValueError):
        inventory.sell(1, 3, today)

    assert inventory.get(1).quantity == records[0]["quantity"]


def test_search_filters_by_genre(records):
    found = make_inventory(records).search(genre="fiction")
    assert [book.book_id for book in found] == [2, 3]


def test_search_ignores_case(records):
    found = make_inventory(records).search(text="DUNE")
    assert [book.book_id for book in found] == [1]


def test_search_combined_filters(records):
    found = make_inventory(records).search(kind="used", genre="fiction", text="GARCÍA")
    assert [book.book_id for book in found] == [2]

"""Tests for inventory.py (owner: Jack).

Core inventory operations are tested here.
Advanced inventory tests remain skipped pending issue #12.
"""

import pytest

from bookstore.inventory import Inventory
from bookstore.models import Book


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


@pytest.mark.skip(reason="Pending issue #12")
def test_search_filters_by_kind(records):
    found = make_inventory(records).search(kind="used")
    assert [book.title for book in found] == ["Cien años de soledad"]


@pytest.mark.skip(reason="Pending issue #12")
def test_genres_are_unique(records):
    assert make_inventory(records).genres() == {"science fiction", "fiction"}

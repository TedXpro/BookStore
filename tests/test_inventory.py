"""Tests for inventory.py (owner: Jack).

These examples show what the inventory must do. Delete the pytestmark line once the
inventory and the models are implemented, then keep adding tests.
"""

import pytest

from bookstore.inventory import Inventory
from bookstore.models import Book

pytestmark = pytest.mark.skip(reason="inventory.py is not implemented yet")


def make_inventory(records):
    return Inventory([Book.from_dict(record) for record in records])


def test_unknown_id_raises_key_error(records):
    with pytest.raises(KeyError):
        make_inventory(records).get(999)


def test_add_gives_the_next_free_id(records):
    inventory = make_inventory(records)
    book = Book.from_dict({**records[0], "id": None})
    assert inventory.add(book) == 4


def test_search_filters_by_kind(records):
    found = make_inventory(records).search(kind="used")
    assert [book.title for book in found] == ["Cien años de soledad"]


def test_genres_are_unique(records):
    assert make_inventory(records).genres() == {"science fiction", "fiction"}

"""Shared test data: one record of each kind, in the format of docs/record-format.md."""

from datetime import date

import pytest


@pytest.fixture
def today() -> date:
    """A fixed "today", so that the alerts and the ranking give the same result every run."""
    return date(2026, 12, 1)


@pytest.fixture
def records() -> list[dict[str, object]]:
    """A new book below its reorder threshold, a used book unsold for months, a rare signed book."""
    return [
        {
            "id": 1,
            "kind": "new",
            "title": "Dune",
            "author": "Frank Herbert",
            "genre": "science fiction",
            "isbn": "9780441172719",
            "shelf_code": "SCI-A02",
            "cost_price": 10.4,
            "base_price": 18.9,
            "quantity": 2,
            "acquired_on": "2026-10-01",
            "sales": [{"date": "2026-11-20", "quantity": 3, "unit_price": 18.9, "unit_cost": 10.4}],
            "publisher": "Ace",
            "reorder_at": 3,
        },
        {
            "id": 2,
            "kind": "used",
            "title": "Cien años de soledad",
            "author": "Gabriel García Márquez",
            "genre": "fiction",
            "isbn": "9788437604947",
            "shelf_code": "FIC-B04",
            "cost_price": 4.0,
            "base_price": 20.0,
            "quantity": 1,
            "acquired_on": "2026-06-10",
            "sales": [{"date": "2026-07-02", "quantity": 1, "unit_price": 12.0, "unit_cost": 4.0}],
            "condition": "good",
        },
        {
            "id": 3,
            "kind": "collector",
            "title": "Ficciones",
            "author": "Jorge Luis Borges",
            "genre": "fiction",
            "isbn": None,
            "shelf_code": "RAR-C01",
            "cost_price": 600.0,
            "base_price": 900.0,
            "quantity": 1,
            "acquired_on": "2026-03-15",
            "sales": [],
            "rarity": 4,
            "signed": True,
        },
    ]

"""Tests for data/sample.json (owner: Vinsensius): it must follow docs/record-format.md.

The ISBN test is skipped until the validators are merged; delete its skip mark then.
"""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from bookstore.models import Book
from bookstore.validators import validate_isbn

SAMPLE_FILE = Path(__file__).parent.parent / "data" / "sample.json"
SHARED_FIELDS = [
    "id",
    "kind",
    "title",
    "author",
    "genre",
    "isbn",
    "shelf_code",
    "cost_price",
    "base_price",
    "quantity",
    "acquired_on",
    "sales",
]
EXTRA_FIELDS = {
    "new": ["publisher", "reorder_at"],
    "used": ["condition"],
    "collector": ["rarity", "signed"],
}


@pytest.fixture(scope="module")
def sample() -> list[dict]:
    return json.loads(SAMPLE_FILE.read_text(encoding="utf-8"))


def test_at_least_30_books_of_every_kind_and_several_genres(sample):
    assert len(sample) >= 30
    assert {record["kind"] for record in sample} == set(EXTRA_FIELDS)
    assert len({record["genre"] for record in sample}) >= 5


def test_ids_are_unique(sample):
    ids = [record["id"] for record in sample]
    assert len(ids) == len(set(ids))


def test_every_record_has_exactly_the_fields_of_its_kind_in_order(sample):
    for record in sample:
        assert list(record) == SHARED_FIELDS + EXTRA_FIELDS[record["kind"]], record["id"]


def test_values_follow_the_record_format(sample):
    for record in sample:
        assert re.fullmatch(r"[A-Z]{3}-[A-Z]\d{2}", record["shelf_code"])
        assert record["genre"] == record["genre"].lower()
        assert record["cost_price"] > 0
        assert record["base_price"] > 0
        assert record["quantity"] >= 0
        date.fromisoformat(record["acquired_on"])
        if record["kind"] == "new":
            assert record["isbn"] is not None


def test_sales_happen_after_the_books_arrive(sample, today):
    for record in sample:
        arrived = date.fromisoformat(record["acquired_on"])
        for sale in record["sales"]:
            assert arrived < date.fromisoformat(sale["date"]) <= today
            assert sale["quantity"] >= 1
            assert sale["unit_price"] > 0
            assert sale["unit_cost"] == record["cost_price"]  # the sample never changes costs


@pytest.mark.skip(reason="validators.py is not implemented yet")
def test_every_isbn_has_a_valid_check_digit(sample):
    for record in sample:
        if record["isbn"] is not None:
            assert validate_isbn(record["isbn"]) == record["isbn"]


def test_every_record_loads_and_saves_unchanged(sample):
    for record in sample:
        assert Book.from_dict(record).to_dict() == record


def test_every_sale_was_made_at_the_price_the_models_give(sample):
    for record in sample:
        price = Book.from_dict(record).selling_price()
        assert all(sale["unit_price"] == price for sale in record["sales"]), record["title"]

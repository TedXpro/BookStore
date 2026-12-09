import csv
import json

import pytest

from bookstore import storage
from bookstore.models import Book


@pytest.fixture(autouse=True)
def undo_file_in_tmp_path(tmp_path, monkeypatch):
    """Keep the undo copy that every save writes out of the project's data folder."""
    monkeypatch.setattr(storage, "UNDO_FILE", tmp_path / "undo.json")


def test_missing_file(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    assert storage.load_books() == []


def test_save_and_load(tmp_path, monkeypatch, records):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    books = [Book.from_dict(record) for record in records]
    storage.save_books(books, change="Added 3 books")
    loaded = storage.load_books()
    assert file.exists()
    assert [book.to_dict() for book in loaded] == [book.to_dict() for book in books]


def test_corrupted_json(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    original = "{broken json"
    file.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError) as exc:
        storage.load_books()
    assert str(file) in str(exc.value)
    assert str(storage.BACKUP_DIR) in str(exc.value)
    assert file.read_text(encoding="utf-8") == original


def test_broken_record(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    original = '[{"id": 1, "kind": "new"}]'
    file.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_books()
    assert file.read_text(encoding="utf-8") == original


def test_invalid_structure(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    original = '{"id": 1, "kind": "new"}'
    file.write_text(original, encoding="utf-8")
    with pytest.raises(ValueError):
        storage.load_books()


def test_save_creates_directory(tmp_path, monkeypatch):
    file = tmp_path / "data" / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    assert not file.parent.exists()
    storage.save_books([], change="Deleted every book")
    assert file.parent.exists()
    assert file.exists()


def test_save_empty_inventory(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    storage.save_books([], change="Deleted every book")
    assert storage.load_books() == []


def test_export_csv(tmp_path, monkeypatch):
    folder = tmp_path / "exports"
    monkeypatch.setattr(storage, "EXPORT_DIR", folder)
    rows = [
        {"title": "Dune", "price": 20},
        {"title": "1984", "price": 15},
    ]
    file = storage.export_csv(rows, "books")
    assert file.exists()
    assert file.parent == folder
    assert file.name.startswith("books_")
    assert file.suffix == ".csv"
    with file.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["title", "price"]
        loaded = list(reader)
    assert loaded == [{"title": "Dune", "price": "20"}, {"title": "1984", "price": "15"}]


def test_export_empty_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "EXPORT_DIR", tmp_path)
    with pytest.raises(ValueError):
        storage.export_csv([], "books")


def test_export_creates_directory(tmp_path, monkeypatch):
    folder = tmp_path / "exports"
    monkeypatch.setattr(storage, "EXPORT_DIR", folder)
    rows = [{"title": "Dune", "price": 20}]
    assert not folder.exists()
    storage.export_csv(rows, "books")
    assert folder.exists()


def test_backup(tmp_path, monkeypatch):
    source = tmp_path / "records.json"
    folder = tmp_path / "backups"
    monkeypatch.setattr(storage, "DATA_FILE", source)
    monkeypatch.setattr(storage, "BACKUP_DIR", folder)
    original = '[{"id": 1, "title": "Dune"}]'
    source.write_text(original, encoding="utf-8")
    file = storage.backup()
    assert file.exists()
    assert file.parent == folder
    assert file.name.startswith("records_")
    assert file.suffix == ".json"
    assert file.read_text(encoding="utf-8") == original
    assert source.read_text(encoding="utf-8") == original


def test_backup_missing_file(tmp_path, monkeypatch):
    source = tmp_path / "records.json"
    folder = tmp_path / "backups"
    monkeypatch.setattr(storage, "DATA_FILE", source)
    monkeypatch.setattr(storage, "BACKUP_DIR", folder)
    with pytest.raises(FileNotFoundError):
        storage.backup()


def test_backup_creates_directory(tmp_path, monkeypatch):
    source = tmp_path / "records.json"
    folder = tmp_path / "backups"
    monkeypatch.setattr(storage, "DATA_FILE", source)
    monkeypatch.setattr(storage, "BACKUP_DIR", folder)
    source.write_text("[]", encoding="utf-8")
    assert not folder.exists()
    storage.backup()
    assert folder.exists()


# --- undo -----------------------------------------------------------------------------------


def test_save_keeps_the_books_as_they_were_for_undo(tmp_path, monkeypatch, records):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    file.write_text(json.dumps(records), encoding="utf-8")
    storage.save_books([], change="Deleted every book")
    saved = json.loads(storage.UNDO_FILE.read_text(encoding="utf-8"))
    assert saved == {"change": "Deleted every book", "records": records}


def test_undo_puts_the_books_back_and_says_what_it_undid(tmp_path, monkeypatch, records):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    file.write_text(json.dumps(records), encoding="utf-8")
    storage.save_books([], change="Deleted every book")
    assert storage.undo() == "Deleted every book"
    assert [book.to_dict() for book in storage.load_books()] == records
    assert not storage.UNDO_FILE.exists()


def test_undo_of_the_first_save_empties_the_shop(tmp_path, monkeypatch, records):
    monkeypatch.setattr(storage, "DATA_FILE", tmp_path / "records.json")
    storage.save_books([Book.from_dict(records[0])], change="Added #1: Dune")
    storage.undo()
    assert storage.load_books() == []


def test_only_the_last_change_can_be_undone(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DATA_FILE", tmp_path / "records.json")
    storage.save_books([], change="Deleted every book")
    storage.undo()
    with pytest.raises(FileNotFoundError, match="Nothing to undo"):
        storage.undo()


def test_a_broken_undo_copy_changes_nothing(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    file.write_text("[]", encoding="utf-8")
    storage.UNDO_FILE.write_text("{broken json", encoding="utf-8")
    with pytest.raises(ValueError, match="nothing was undone"):
        storage.undo()
    assert file.read_text(encoding="utf-8") == "[]"


# --- read_csv -------------------------------------------------------------------------------


def write_csv(folder, text, encoding="utf-8"):
    """Write text to shop.csv with this encoding, as a spreadsheet would, and return the path."""
    file = folder / "shop.csv"
    file.write_bytes(text.encode(encoding))
    return file


@pytest.mark.parametrize(
    ("text", "encoding"),
    [
        ("Title,Author\nRayuela,Julio Cortázar\n", "utf-8"),
        ("Title;Author\r\nRayuela;Julio Cortázar\r\n", "utf-8"),  # Excel where "," is decimal
        ("﻿Title,Author\nRayuela,Julio Cortázar\n", "utf-8"),  # Excel's "CSV UTF-8"
        ("Title,Author\nRayuela,Julio Cortázar\n", "cp1252"),  # older Excel on Windows
    ],
)
def test_read_csv_reads_what_spreadsheets_save(tmp_path, text, encoding):
    file = write_csv(tmp_path, text, encoding)
    assert storage.read_csv(file) == [{"Title": "Rayuela", "Author": "Julio Cortázar"}]


def test_read_csv_keeps_comma_decimals_in_a_semicolon_file(tmp_path):
    file = write_csv(tmp_path, "Title;Price\nDune;18,90\n")
    assert storage.read_csv(file) == [{"Title": "Dune", "Price": "18,90"}]


def test_read_csv_fills_missing_cells_and_drops_extra_ones(tmp_path):
    file = write_csv(tmp_path, "Title,Price,Qty\nDune,18.90\nEmma,9,2,on the counter\n")
    assert storage.read_csv(file) == [
        {"Title": "Dune", "Price": "18.90", "Qty": ""},
        {"Title": "Emma", "Price": "9", "Qty": "2"},
    ]


def test_read_csv_of_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="No CSV file at"):
        storage.read_csv(tmp_path / "nowhere.csv")


def test_read_csv_of_an_empty_file(tmp_path):
    with pytest.raises(ValueError, match="is empty"):
        storage.read_csv(write_csv(tmp_path, ""))


def test_read_csv_of_a_file_that_is_not_text(tmp_path):
    file = tmp_path / "photo.csv"
    file.write_bytes(b"\x81\x8d\x8f\x90\x9d")  # bytes that neither UTF-8 nor Windows-1252 has
    with pytest.raises(ValueError, match="not a text file"):
        storage.read_csv(file)

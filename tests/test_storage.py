import csv

import pytest

from bookstore import storage
from bookstore.models import Book


def test_missing_file(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    assert storage.load_books() == []


def test_save_and_load(tmp_path, monkeypatch, records):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    books = [Book.from_dict(record) for record in records]
    storage.save_books(books)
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
    storage.save_books([])
    assert file.parent.exists()
    assert file.exists()


def test_save_empty_inventory(tmp_path, monkeypatch):
    file = tmp_path / "records.json"
    monkeypatch.setattr(storage, "DATA_FILE", file)
    storage.save_books([])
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

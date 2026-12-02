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

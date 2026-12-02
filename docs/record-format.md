# Record format

> **Status: agreed.** This is a contract, and everything depends on it: `to_dict()`/`from_dict()`, storage, the sample data, the reports and the tests. To change it later, open a PR that updates this file, `tests/conftest.py` and every module that reads the changed field, and ask every owner to review it.

`data/records.json` holds one JSON **list**. Each item is one **stock line**: one title, in one edition (and one condition, for used books), with its quantity and its sales history.

Every field below is **required**: a record without one of them is rejected when it is loaded. The only optional value is `isbn`, which may be `null` for used and collector books.

## Fields every kind has

| Field | Type | Rule |
|---|---|---|
| `id` | int | Unique, given by `Inventory.add()`. Not the ISBN: the same ISBN can be a new copy, a used copy and a signed edition. In Python the attribute is `book_id`, because `id` is a built-in function. |
| `kind` | str | `"new"`, `"used"` or `"collector"`. `Book.from_dict()` uses it to pick the subclass. |
| `title` | str | 1 to 120 characters, spaces cleaned. |
| `author` | str | Title case. |
| `genre` | str | Lower case, for example `"science fiction"`. |
| `isbn` | str or `null` | Digits only (no hyphens), 10 or 13 characters, valid check digit. Required for new books; `null` is allowed for used and collector books, since many older books have none. |
| `shelf_code` | str | `AAA-A00`: 3-letter section, hyphen, aisle letter, 2-digit shelf. Example: `FIC-B04`. |
| `cost_price` | float | Euros per copy the shop paid, greater than 0. |
| `base_price` | float | Euros per copy before the kind's pricing rule, greater than 0. For used and collector books it is the normal retail price of a new copy, which the multipliers below apply to, not the second-hand price. |
| `quantity` | int | Copies in stock, 0 or more. |
| `acquired_on` | str | `YYYY-MM-DD`, the day the copies arrived. |
| `sales` | list | Each sale is `{"date": "YYYY-MM-DD", "quantity": int, "unit_price": float, "unit_cost": float}`, with `unit_price` being the selling price and `unit_cost` the book's `cost_price` at the time of the sale. Storing the cost keeps the profit of past sales right when `cost_price` changes later. `quantity` is 1 or more, both prices greater than 0, oldest sale first. An empty list means no copy was sold yet. |

## Extra fields per kind

| Kind | Extra fields | Selling price | Alert |
|---|---|---|---|
| `new` | `publisher` (str, not empty), `reorder_at` (int, 0 or more) | `base_price` | `"restock"` when `quantity <= reorder_at` |
| `used` | `condition`: `like_new`, `good`, `fair` or `poor` | `base_price × CONDITION_MULTIPLIERS[condition]` | `"clearance"` when nothing sold for `CLEARANCE_AFTER_DAYS` days (counted from `acquired_on` if it never sold) |
| `collector` | `rarity` (int 1–5), `signed` (bool) | `base_price × RARITY_MULTIPLIERS[rarity]`, × `SIGNED_MULTIPLIER` if signed | `"high value"` when the selling price is at least `HIGH_VALUE_FROM` |

## Constants (class attributes in `models.py`)

| Constant | Value |
|---|---|
| `UsedBook.CONDITION_MULTIPLIERS` | like_new 0.8 · good 0.6 · fair 0.4 · poor 0.25 |
| `UsedBook.CLEARANCE_AFTER_DAYS` | 90 |
| `CollectorBook.RARITY_MULTIPLIERS` | 1 → 1.2 · 2 → 1.5 · 3 → 2.0 · 4 → 3.0 · 5 → 5.0 |
| `CollectorBook.SIGNED_MULTIPLIER` | 1.5 |
| `CollectorBook.HIGH_VALUE_FROM` | 500.0 euros |

## One example of each kind

These are the same records as `tests/conftest.py`.

```json
[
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
    "reorder_at": 3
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
    "condition": "good"
  },
  {
    "id": 3,
    "kind": "collector",
    "title": "Ficciones",
    "author": "Jorge Luis Borges",
    "genre": "fiction",
    "isbn": null,
    "shelf_code": "RAR-C01",
    "cost_price": 600.0,
    "base_price": 900.0,
    "quantity": 1,
    "acquired_on": "2026-03-15",
    "sales": [],
    "rarity": 4,
    "signed": true
  }
]
```

"""
Verification script for Milestone 5 — ClothingRepository & Model Layer.

Exercises full CRUD against the real SQLite file, confirms each operation
emits the correct signal with the correct payload, and confirms cascade
behavior on delete (ON DELETE CASCADE into compatibility). No UI involved,
per the roadmap's instruction that Milestone 5 is "verified via a small
script or unit-test harness."

Run with: python -m tests.test_clothing_repository
(requires a QApplication instance for Qt signals to function, created
below).
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from database.connection import bootstrap_database, get_connection
from models.clothing_item import ClothingItem
from models.enums import BackgroundRemovalStatus
from repositories.clothing_repository import ClothingRepository


def run() -> None:
    # QApplication is required for Qt signals to be deliverable, even with
    # no windows shown.
    app = QApplication.instance() or QApplication(sys.argv)

    bootstrap_database()
    repo = ClothingRepository()

    # Track signal emissions
    emitted = {"added": [], "updated": [], "deleted": [], "favorite": []}
    repo.item_added.connect(lambda item_id: emitted["added"].append(item_id))
    repo.item_updated.connect(lambda item_id: emitted["updated"].append(item_id))
    repo.item_deleted.connect(lambda item_id: emitted["deleted"].append(item_id))
    repo.favorite_changed.connect(
        lambda item_id, fav: emitted["favorite"].append((item_id, fav))
    )

    # Use the first real seeded category (categories are fixed, seeded in M1)
    connection = get_connection()
    category_row = connection.execute("SELECT id FROM categories LIMIT 1;").fetchone()
    connection.close()
    assert category_row is not None, "No categories found — was bootstrap_database() run?"
    category_id = category_row["id"]

    # --- CREATE ---
    item = ClothingItem(
        id=None,
        category_id=category_id,
        name="Test Blue Shirt",
        brand="TestBrand",
        color="Blue",
        size="M",
        price=29.99,
        purchase_date="2026-01-01",
        background_removal_status=BackgroundRemovalStatus.PENDING,
    )
    new_id = repo.create(item)
    print(f"CREATE: new item id = {new_id}")
    assert new_id is not None
    assert emitted["added"] == [new_id], f"item_added signal mismatch: {emitted['added']}"
    print("PASS: create() works and emits item_added with correct id")

    # --- READ (get_by_id) ---
    fetched = repo.get_by_id(new_id)
    assert fetched is not None
    assert fetched.name == "Test Blue Shirt"
    assert fetched.brand == "TestBrand"
    assert fetched.wear_count == 0
    assert fetched.is_favorite is False
    assert fetched.background_removal_status == BackgroundRemovalStatus.PENDING
    print("PASS: get_by_id() returns correct ClothingItem with correct field types")

    # --- READ (get_by_category) ---
    by_category = repo.get_by_category(category_id)
    assert any(i.id == new_id for i in by_category)
    print("PASS: get_by_category() includes the new item")

    # --- UPDATE ---
    fetched.name = "Updated Blue Shirt"
    fetched.price = 19.99
    repo.update(fetched)
    assert emitted["updated"] == [new_id], f"item_updated signal mismatch: {emitted['updated']}"
    re_fetched = repo.get_by_id(new_id)
    assert re_fetched.name == "Updated Blue Shirt"
    assert re_fetched.price == 19.99
    print("PASS: update() persists changes and emits item_updated")

    # --- set_favorite ---
    repo.set_favorite(new_id, True)
    assert emitted["favorite"] == [(new_id, True)], f"favorite_changed mismatch: {emitted['favorite']}"
    refavorited = repo.get_by_id(new_id)
    assert refavorited.is_favorite is True
    print("PASS: set_favorite() persists and emits favorite_changed")

    # --- DELETE + cascade verification ---
    # Create a second item and a compatibility link to verify cascade.
    item2 = ClothingItem(id=None, category_id=category_id, name="Test Item 2")
    item2_id = repo.create(item2)

    connection = get_connection()
    a, b = sorted([new_id, item2_id])
    connection.execute(
        "INSERT INTO compatibility (item_id_a, item_id_b) VALUES (?, ?);", (a, b)
    )
    connection.commit()
    link_count_before = connection.execute(
        "SELECT COUNT(*) FROM compatibility WHERE item_id_a = ? OR item_id_b = ?;", (a, a)
    ).fetchone()[0]
    connection.close()
    assert link_count_before == 1
    print("PASS: compatibility link created for cascade test")

    repo.delete(new_id)
    assert emitted["deleted"] == [new_id], f"item_deleted signal mismatch: {emitted['deleted']}"
    assert repo.get_by_id(new_id) is None
    print("PASS: delete() removes the item and emits item_deleted")

    connection = get_connection()
    link_count_after = connection.execute(
        "SELECT COUNT(*) FROM compatibility WHERE item_id_a = ? OR item_id_b = ?;", (a, a)
    ).fetchone()[0]
    connection.close()
    assert link_count_after == 0, "ON DELETE CASCADE did not remove the compatibility row"
    print("PASS: deleting a clothing item cascades into compatibility (ON DELETE CASCADE confirmed)")

    # Clean up item2
    repo.delete(item2_id)

    print()
    print("ALL MILESTONE 5 ACCEPTANCE CRITERIA PASSED")


if __name__ == "__main__":
    run()

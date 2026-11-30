"""Repaired version of test_flaky_before.py: the same three checks, now ORDER-INDEPENDENT.

Repair:
1. Isolation - every test receives a fresh Bookstore from a function-scoped fixture (no module-level state).
2. Controlled dependencies - a test that needs an existing order creates it itself (Arrange step)
   instead of relying on another test having run first.
"""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({"BOOK-A": 3})


def test_initial_stock_available(shop):
    assert shop.stock["BOOK-A"] == 3


def test_place_order(shop):
    shop.place("O1", "BOOK-A", 2, 100)
    assert shop.stock["BOOK-A"] == 1
    assert shop.orders["O1"]["status"] == "PLACED"


def test_cancel_order(shop):
    shop.place("O1", "BOOK-A", 2, 100)  # arrange its own precondition
    shop.cancel("O1")
    assert shop.stock["BOOK-A"] == 3
    assert shop.orders["O1"]["status"] == "CANCELLED"

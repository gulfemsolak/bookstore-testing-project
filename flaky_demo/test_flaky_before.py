"""ORDER-DEPENDENT tests (deliberately flaky; NOT part of the main suite, see pytest.ini testpaths).

All three tests share ONE module-level Bookstore. Each test silently relies on what earlier tests did to it:
- test_initial_stock_available assumes nobody has ordered yet (full stock 3);
- test_place_order assumes order ID "O1" is still free and stock is still 3;
- test_cancel_order assumes "O1" was already placed by another test.
They pass only in an order such as initial -> place -> cancel, and fail in most other orders.
"""
from bookstore.orders import Bookstore

shop = Bookstore({"BOOK-A": 3})  # shared mutable state: the cause of the flakiness


def test_initial_stock_available():
    assert shop.stock["BOOK-A"] == 3


def test_place_order():
    shop.place("O1", "BOOK-A", 2, 100)
    assert shop.stock["BOOK-A"] == 1
    assert shop.orders["O1"]["status"] == "PLACED"


def test_cancel_order():
    shop.cancel("O1")  # KeyError if "O1" was not placed before; ValueError if it is already cancelled
    assert shop.stock["BOOK-A"] == 3
    assert shop.orders["O1"]["status"] == "CANCELLED"

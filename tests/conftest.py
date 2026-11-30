"""Shared fixtures. Every fixture builds a NEW Bookstore, so no mutable state is shared between tests."""
import copy

import pytest

from bookstore.orders import Bookstore

INITIAL_STOCK = {"BOOK-A": 10, "BOOK-B": 3, "BOOK-Z": 0}


@pytest.fixture
def shop():
    """A fresh Bookstore: BOOK-A stock 10, BOOK-B stock 3, BOOK-Z stock 0 (EP-K1)."""
    return Bookstore(dict(INITIAL_STOCK))


@pytest.fixture
def snapshot():
    """Return a function that deep-copies (stock, orders) so a test can assert they did not change."""

    def take(store):
        return copy.deepcopy(store.stock), copy.deepcopy(store.orders)

    return take

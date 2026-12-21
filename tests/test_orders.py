"""Order placement tests (REQ-O1, REQ-O2, REQ-O3), derived from docs/01_test_design.md sections 1, 2.2 and 2.3.

Fixture inventory (tests/conftest.py): BOOK-A = 10, BOOK-B = 3, BOOK-Z = 0.
"""
import pytest

from bookstore.orders import Bookstore


# ---------------------------------------------------------------------------
# Valid orders: stock decreases, total stored, status PLACED
# ---------------------------------------------------------------------------
@pytest.mark.req("REQ-O1", "REQ-O3")
@pytest.mark.parametrize(
    "quantity,stock_after",
    [
        pytest.param(1, 9, id="BV-11-qty-1"),
        pytest.param(9, 1, id="BV-12-qty-stock-minus-1"),
        pytest.param(10, 0, id="BV-13-qty-equals-stock"),
    ],
)
def test_valid_quantity_boundaries(shop, quantity, stock_after):
    """BV-11..BV-13 (EP-Q2, EP-K2, EP-I1, EP-SK1, EP-U2): ordering up to and exactly the stock is allowed."""
    total = shop.place("O1", "BOOK-A", quantity, 100)
    assert shop.stock["BOOK-A"] == stock_after
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.orders["O1"]["quantity"] == quantity
    assert shop.orders["O1"]["sku"] == "BOOK-A"
    # subtotal quantity*100 < 10 000 for non-premium -> no discount, shipping 1 000
    assert total == quantity * 100 + 1000
    assert shop.orders["O1"]["total"] == total
    # other SKUs are untouched
    assert shop.stock["BOOK-B"] == 3 and shop.stock["BOOK-Z"] == 0


@pytest.mark.req("REQ-O1", "REQ-O3")
def test_minimum_unit_price_accepted(shop):
    """BV-16 (EP-U2): unit price 1 is valid; total = 1 - 0 + 1 000 = 1 001."""
    assert shop.place("O1", "BOOK-A", 1, 1) == 1001
    assert shop.orders["O1"] == {"sku": "BOOK-A", "quantity": 1, "total": 1001, "status": "PLACED"}
    assert shop.stock["BOOK-A"] == 9


@pytest.mark.req("REQ-O3", "REQ-P2", "REQ-P5")
@pytest.mark.parametrize(
    "quantity,unit_price,flags,expected_total",
    [
        pytest.param(2, 5000, dict(premium=True), 9000, id="SC-03-premium-2x5000"),
        pytest.param(3, 2500, dict(coupon=True, express=True), 8625, id="SC-04-coupon-express-3x2500"),
    ],
)
def test_order_stores_calculated_total(shop, quantity, unit_price, flags, expected_total):
    """SC-03 / SC-04: the stored total is the pricing total of quantity*unit_price with the order's flags."""
    returned = shop.place("O1", "BOOK-A", quantity, unit_price, **flags)
    assert returned == expected_total
    assert shop.orders["O1"]["total"] == expected_total
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.stock["BOOK-A"] == 10 - quantity


@pytest.mark.req("REQ-O1", "REQ-O3")
def test_multiple_orders_accumulate_stock_reduction(shop):
    """EP-Q2 / EP-I1: two orders on one SKU both reduce stock; the second may take exactly the remainder."""
    shop.place("O1", "BOOK-B", 2, 100)
    shop.place("O2", "BOOK-B", 1, 100)
    assert shop.stock["BOOK-B"] == 0
    assert set(shop.orders) == {"O1", "O2"}


@pytest.mark.req("REQ-O3")
def test_store_does_not_modify_callers_stock_dict():
    """EP-Q2: placing an order reduces the store's stock, not the dict the caller passed in."""
    initial = {"BOOK-A": 10}
    store = Bookstore(initial)
    store.place("O1", "BOOK-A", 4, 100)
    assert store.stock["BOOK-A"] == 6
    assert initial == {"BOOK-A": 10}


# ---------------------------------------------------------------------------
# Invalid orders: ValueError and NO change to stock or orders (REQ-O2)
# ---------------------------------------------------------------------------
@pytest.mark.req("REQ-O1", "REQ-O2")
@pytest.mark.parametrize(
    "sku,quantity,unit_price",
    [
        pytest.param("BOOK-A", 0, 100, id="BV-10-qty-0"),
        pytest.param("BOOK-A", -1, 100, id="EP-Q1-qty-negative"),
        pytest.param("BOOK-A", 11, 100, id="BV-14-qty-stock-plus-1"),
        pytest.param("BOOK-A", 50, 100, id="EP-Q3-qty-far-above-stock"),
        pytest.param("BOOK-A", 1, 0, id="BV-15-price-0"),
        pytest.param("BOOK-A", 1, -100, id="EP-U1-price-negative"),
        pytest.param("BOOK-Z", 1, 100, id="BV-17-EP-K1-stock-0"),
        pytest.param("NO-SUCH-SKU", 1, 100, id="EP-SK2-unknown-sku"),
    ],
)
def test_invalid_order_rejected_without_side_effects(shop, snapshot, sku, quantity, unit_price):
    """ST-02: invalid inputs raise ValueError; stock and orders are exactly as before."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", sku, quantity, unit_price)
    assert snapshot(shop) == before
    assert "O1" not in shop.orders


@pytest.mark.req("REQ-O1", "REQ-O2")
def test_invalid_order_after_valid_order_leaves_state_unchanged(shop, snapshot):
    """ST-02 / EP-Q3: after a valid order, an order exceeding the REMAINING stock is rejected without side effects."""
    shop.place("O1", "BOOK-B", 2, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O2", "BOOK-B", 2, 100)  # only 1 left
    assert snapshot(shop) == before


@pytest.mark.req("REQ-O1", "REQ-O2")
def test_duplicate_order_id_rejected(shop, snapshot):
    """ST-07 / EP-I2: reusing the ID of a PLACED order raises ValueError; first order and stock are kept."""
    shop.place("O1", "BOOK-A", 2, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "BOOK-B", 1, 500)
    assert snapshot(shop) == before
    assert shop.orders["O1"]["sku"] == "BOOK-A"


@pytest.mark.req("REQ-O1", "REQ-O2")
def test_duplicate_order_id_rejected_even_if_otherwise_valid_same_sku(shop, snapshot):
    """ST-07 / EP-I2: duplicate ID with identical arguments is still rejected (no double reservation)."""
    shop.place("O1", "BOOK-A", 2, 100)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "BOOK-A", 2, 100)
    assert snapshot(shop) == before
    assert shop.stock["BOOK-A"] == 8

"""Order lifecycle tests (REQ-O4..REQ-O7), one test per row of the state-transition table
(docs/01_test_design.md section 5, ST-01..ST-13).

Fixture inventory (tests/conftest.py): BOOK-A = 10, BOOK-B = 3, BOOK-Z = 0.
"""
import pytest


def _placed(shop, order_id="O1", qty=4):
    shop.place(order_id, "BOOK-A", qty, 100)
    return shop


def _shipped(shop):
    _placed(shop).ship("O1")
    return shop


def _cancelled(shop):
    _placed(shop).cancel("O1")
    return shop


# ---------------------------------------------------------------------------
# Valid transitions
# ---------------------------------------------------------------------------
@pytest.mark.req("REQ-O3")
def test_place_enters_placed(shop):
    """ST-01: NONE --place--> PLACED, stock -q."""
    _placed(shop)
    assert shop.orders["O1"]["status"] == "PLACED"
    assert shop.stock["BOOK-A"] == 6


@pytest.mark.req("REQ-O4")
def test_ship_placed_order(shop):
    """ST-05: PLACED --ship--> SHIPPED, stock unchanged, other order fields unchanged."""
    _placed(shop)
    stock_before = dict(shop.stock)
    total_before = shop.orders["O1"]["total"]
    shop.ship("O1")
    assert shop.orders["O1"]["status"] == "SHIPPED"
    assert shop.stock == stock_before
    assert shop.orders["O1"]["total"] == total_before


@pytest.mark.req("REQ-O5")
def test_cancel_placed_order_restores_stock(shop):
    """ST-06: PLACED --cancel--> CANCELLED, stock +q (back to the initial 10)."""
    _placed(shop)
    shop.cancel("O1")
    assert shop.orders["O1"]["status"] == "CANCELLED"
    assert shop.stock["BOOK-A"] == 10


@pytest.mark.req("REQ-O5")
def test_cancel_restores_only_that_orders_quantity(shop):
    """SC-05 / ST-06: with two orders on one SKU, cancelling one restores only its quantity."""
    shop.place("O1", "BOOK-A", 4, 100)
    shop.place("O2", "BOOK-A", 3, 100)
    shop.cancel("O1")
    # 10 - 4 - 3 + 4 = 7 (restoring nothing would give 3, restoring both orders would give 10)
    assert shop.stock["BOOK-A"] == 7
    assert shop.orders["O2"]["status"] == "PLACED"


# ---------------------------------------------------------------------------
# Invalid transitions from terminal states: ValueError, nothing changes (REQ-O6)
# ---------------------------------------------------------------------------
TERMINAL_CASES = [
    pytest.param(_shipped, "ship", "SHIPPED", id="ST-08-shipped-ship"),
    pytest.param(_shipped, "cancel", "SHIPPED", id="ST-09-shipped-cancel"),
    pytest.param(_cancelled, "ship", "CANCELLED", id="ST-11-cancelled-ship"),
    pytest.param(_cancelled, "cancel", "CANCELLED", id="ST-12-cancelled-cancel"),
]


@pytest.mark.req("REQ-O4", "REQ-O6")
@pytest.mark.parametrize("setup,event,state", TERMINAL_CASES)
def test_terminal_state_rejects_events(shop, snapshot, setup, event, state):
    """ST-08, ST-09, ST-11, ST-12: only PLACED orders can be shipped/cancelled; status, stock and orders unchanged."""
    setup(shop)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        getattr(shop, event)("O1")
    assert shop.orders["O1"]["status"] == state
    assert snapshot(shop) == before


@pytest.mark.req("REQ-O5", "REQ-O6")
def test_cancel_restores_stock_exactly_once(shop):
    """ST-12: a second cancel raises ValueError and does NOT add the quantity again."""
    _placed(shop)
    shop.cancel("O1")
    assert shop.stock["BOOK-A"] == 10
    with pytest.raises(ValueError):
        shop.cancel("O1")
    assert shop.stock["BOOK-A"] == 10
    assert shop.orders["O1"]["status"] == "CANCELLED"


@pytest.mark.req("REQ-O1", "REQ-O2", "REQ-O6")
@pytest.mark.parametrize(
    "setup,state",
    [
        pytest.param(_shipped, "SHIPPED", id="ST-10-shipped-place-same-id"),
        pytest.param(_cancelled, "CANCELLED", id="ST-13-cancelled-place-same-id"),
    ],
)
def test_terminal_order_id_cannot_be_reused(shop, snapshot, setup, state):
    """ST-10 / ST-13 (EP-I2): an ID of a terminal order is still taken; place raises and nothing changes."""
    setup(shop)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place("O1", "BOOK-A", 1, 100)
    assert shop.orders["O1"]["status"] == state
    assert snapshot(shop) == before


# ---------------------------------------------------------------------------
# Unknown order IDs: KeyError (REQ-O7)
# ---------------------------------------------------------------------------
@pytest.mark.req("REQ-O7")
@pytest.mark.parametrize("event", [pytest.param("ship", id="ST-03-ship"), pytest.param("cancel", id="ST-04-cancel")])
@pytest.mark.parametrize("populated", [False, True], ids=["empty", "other-orders-exist"])
def test_unknown_order_id_raises_key_error(shop, snapshot, event, populated):
    """ST-03 / ST-04 (EP-L2): ship/cancel of an unknown ID raises KeyError and changes nothing."""
    if populated:
        _placed(shop)
    before = snapshot(shop)
    with pytest.raises(KeyError):
        getattr(shop, event)("UNKNOWN")
    assert snapshot(shop) == before


@pytest.mark.req("REQ-O4", "REQ-O5")
@pytest.mark.parametrize("event,state", [("ship", "SHIPPED"), ("cancel", "CANCELLED")])
def test_transition_affects_only_target_order(shop, event, state):
    """ST-05 / ST-06 (EP-L1): a transition on one known order leaves other orders in PLACED."""
    shop.place("O1", "BOOK-A", 1, 100)
    shop.place("O2", "BOOK-B", 1, 100)
    getattr(shop, event)("O1")
    assert shop.orders["O1"]["status"] == state
    assert shop.orders["O2"]["status"] == "PLACED"

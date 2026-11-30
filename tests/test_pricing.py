"""Pricing tests (REQ-P1..REQ-P5), derived from docs/01_test_design.md sections 1-4.

Expected values are hand-calculated literals from the requirements, not recomputed with a formula.
"""
import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee

P, NP = True, False  # premium / non-premium, for readability

# ---------------------------------------------------------------------------
# REQ-P1: negative subtotals are rejected, zero is valid
# ---------------------------------------------------------------------------
FLAG_COMBOS = [(p, c, e) for p in (True, False) for c in (True, False) for e in (True, False)]
FLAG_IDS = [f"p{int(p)}c{int(c)}e{int(e)}" for p, c, e in FLAG_COMBOS]


@pytest.mark.req("REQ-P1")
@pytest.mark.parametrize("subtotal", [-1, -500], ids=["BV-01", "EP-S1"])
@pytest.mark.parametrize("premium,coupon,express", FLAG_COMBOS, ids=FLAG_IDS)
def test_negative_subtotal_rejected_by_all_pricing_functions(subtotal, premium, coupon, express):
    """Negative subtotal (boundary -1 and representative -500, see case id) raises ValueError for every flag combination.

    Handled outside both decision tables.
    """
    with pytest.raises(ValueError):
        discount_rate(subtotal, premium, coupon)
    with pytest.raises(ValueError):
        shipping_fee(subtotal, premium, express)
    with pytest.raises(ValueError):
        order_total(subtotal, premium, coupon, express)


@pytest.mark.req("REQ-P1", "REQ-P2", "REQ-P4", "REQ-P5")
@pytest.mark.parametrize(
    "premium,expected_rate,expected_ship,expected_total",
    [(NP, 0, 1000, 1000), (P, 10, 500, 500)],
    ids=["BV-02-nonpremium", "BV-02b-premium"],
)
def test_zero_subtotal_is_valid(premium, expected_rate, expected_ship, expected_total):
    """BV-02 / BV-02b: subtotal 0 is valid; total is shipping only."""
    assert discount_rate(0, premium, False) == expected_rate
    assert shipping_fee(0, premium, False) == expected_ship
    assert order_total(0, premium, False, False) == expected_total


# ---------------------------------------------------------------------------
# REQ-P2 / REQ-P3: discount decision table (complete, 8 rules; reduced rule in id)
# ---------------------------------------------------------------------------
DISCOUNT_TABLE = [
    # subtotal, premium, coupon, rate, total(express=False)
    pytest.param(12000, P, True, 15, 10700, id="DTD-R1-M1-premium-ge10000-coupon"),
    pytest.param(12000, P, False, 15, 10700, id="DTD-R2-M1-premium-ge10000"),
    pytest.param(12000, NP, True, 5, 12400, id="DTD-R3-M3-nonpremium-ge10000-coupon"),
    pytest.param(12000, NP, False, 0, 13000, id="DTD-R4-M4-nonpremium-ge10000"),
    pytest.param(5000, P, True, 10, 5000, id="DTD-R5-M2-premium-lt10000-coupon"),
    pytest.param(5000, P, False, 10, 5000, id="DTD-R6-M2-premium-lt10000"),
    pytest.param(5000, NP, True, 5, 5750, id="DTD-R7-M3-nonpremium-lt10000-coupon"),
    pytest.param(5000, NP, False, 0, 6000, id="DTD-R8-M4-nonpremium-lt10000"),
]


@pytest.mark.req("REQ-P2", "REQ-P3")
@pytest.mark.parametrize("subtotal,premium,coupon,rate,total", DISCOUNT_TABLE)
def test_discount_decision_table_rate(subtotal, premium, coupon, rate, total):
    """Discount decision table (DTD-R1..R8 / DTD-M1..M4): exact discount percentage; premium+coupon never stack.

    Partitions: EP-S2, EP-S3, EP-P1, EP-P2, EP-C1, EP-C2.
    """
    assert discount_rate(subtotal, premium, coupon) == rate


@pytest.mark.req("REQ-P2", "REQ-P3", "REQ-P5")
@pytest.mark.parametrize("subtotal,premium,coupon,rate,total", DISCOUNT_TABLE)
def test_discount_decision_table_total(subtotal, premium, coupon, rate, total):
    """Discount decision table (DTD-R1..R8): the discount is applied in the order total (express=False)."""
    assert order_total(subtotal, premium, coupon, False) == total


# ---------------------------------------------------------------------------
# REQ-P4: shipping decision table (complete, 8 rules; reduced rule in id)
# ---------------------------------------------------------------------------
SHIPPING_TABLE = [
    # subtotal, premium, express, fee, total(coupon=False)
    pytest.param(20000, P, True, 0, 17000, id="DTS-R1-M1-ge15000-premium-express"),
    pytest.param(20000, P, False, 0, 17000, id="DTS-R2-M1-ge15000-premium"),
    pytest.param(20000, NP, True, 0, 20000, id="DTS-R3-M1-ge15000-nonpremium-express"),
    pytest.param(20000, NP, False, 0, 20000, id="DTS-R4-M1-ge15000-nonpremium"),
    pytest.param(8000, P, True, 500, 7700, id="DTS-R5-M2-lt15000-premium-express"),
    pytest.param(8000, P, False, 500, 7700, id="DTS-R6-M2-lt15000-premium"),
    pytest.param(8000, NP, True, 1500, 9500, id="DTS-R7-M3-lt15000-nonpremium-express"),
    pytest.param(8000, NP, False, 1000, 9000, id="DTS-R8-M4-lt15000-nonpremium"),
]


@pytest.mark.req("REQ-P4")
@pytest.mark.parametrize("subtotal,premium,express,fee,total", SHIPPING_TABLE)
def test_shipping_decision_table_fee(subtotal, premium, express, fee, total):
    """Shipping decision table (DTS-R1..R8 / DTS-M1..M4): exact shipping fee.

    Partitions: EP-S2, EP-S4, EP-P1, EP-P2, EP-E1, EP-E2.
    """
    assert shipping_fee(subtotal, premium, express) == fee


@pytest.mark.req("REQ-P4", "REQ-P5")
@pytest.mark.parametrize("subtotal,premium,express,fee,total", SHIPPING_TABLE)
def test_shipping_decision_table_total(subtotal, premium, express, fee, total):
    """Shipping decision table (DTS-R1..R8): shipping is added to the order total (coupon=False)."""
    assert order_total(subtotal, premium, False, express) == total


# ---------------------------------------------------------------------------
# Boundary values on subtotal (BV-03..BV-09), floor rounding and original-subtotal rule
# ---------------------------------------------------------------------------
@pytest.mark.req("REQ-P2", "REQ-P4", "REQ-P5")
@pytest.mark.parametrize(
    "subtotal,premium,coupon,express,rate,fee,total",
    [
        pytest.param(1, P, False, False, 10, 500, 501, id="BV-03-1-premium-floor-to-0"),
        pytest.param(9999, P, False, False, 10, 500, 9500, id="BV-04-9999-premium-floor-999"),
        pytest.param(10000, P, False, False, 15, 500, 9000, id="BV-05-10000-premium"),
        pytest.param(10001, P, False, False, 15, 500, 9001, id="BV-06-10001-premium"),
        pytest.param(14999, NP, False, True, 0, 1500, 16499, id="BV-07-14999-express"),
        pytest.param(14999, P, False, False, 15, 500, 13250, id="BV-07b-14999-premium"),
        pytest.param(15000, NP, False, True, 0, 0, 15000, id="BV-08-15000-express-free"),
        pytest.param(15000, P, False, False, 15, 0, 12750, id="BV-08b-15000-premium-free"),
        pytest.param(15001, NP, False, False, 0, 0, 15001, id="BV-09-15001-free"),
    ],
)
def test_subtotal_boundaries(subtotal, premium, coupon, express, rate, fee, total):
    """BV-03..BV-09: rate, fee and total exactly at and around the 10 000 and 15 000 thresholds."""
    assert discount_rate(subtotal, premium, coupon) == rate
    assert shipping_fee(subtotal, premium, express) == fee
    assert order_total(subtotal, premium, coupon, express) == total


@pytest.mark.req("REQ-P5")
def test_discount_rounded_down_for_coupon():
    """SC-01: non-premium coupon, 9 999 -> 5 % = 499.95 is floored to 499; total 9 999 - 499 + 1 000 = 10 500."""
    assert order_total(9999, False, True, False) == 10500


@pytest.mark.req("REQ-P5", "REQ-P4")
def test_shipping_based_on_original_subtotal():
    """SC-02: premium 16 000 -> discounted 13 600 (< 15 000) but shipping is still free (original subtotal)."""
    assert order_total(16000, True, False, False) == 13600
    assert order_total(16000, True, False, True) == 13600

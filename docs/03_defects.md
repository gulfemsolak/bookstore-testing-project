# 03 — Defect Reports

The expanded suite (commit `b086b8e`) was run against the **original** implementation (tag `baseline`, `bookstore/`
unchanged). Result: **6 failed, 92 passed** (`evidence/02_expanded_on_original.txt`).
Each failure was compared with the requirement it checks (the requirements are the oracle, not the code):

| Failing test (node id) | Message (original code) | Verdict |
|---|---|---|
| `tests/test_pricing.py::test_subtotal_boundaries[BV-05-10000-premium]` | `assert 10 == 15` (`discount_rate(10000, True, False)`) | real defect **D1** |
| `tests/test_orders.py::test_order_stores_calculated_total[SC-03-premium-2x5000]` | `assert 9500 == 9000` | real defect **D1** (same root cause) |
| `tests/test_orders.py::test_valid_quantity_boundaries[BV-13-qty-equals-stock]` | `ValueError: insufficient stock` | real defect **D2** |
| `tests/test_orders.py::test_multiple_orders_accumulate_stock_reduction` | `ValueError: insufficient stock` | real defect **D2** (same root cause) |
| `tests/test_lifecycle.py::test_terminal_state_rejects_events[ST-09-shipped-cancel]` | `Failed: DID NOT RAISE <class 'ValueError'>` | real defect **D3** |
| `tests/test_lifecycle.py::test_cancel_restores_only_that_orders_quantity` | `assert 7 == 6` | **test error TB1** (not a defect) |

Progress (all raw outputs are in `evidence/`):

| Step | Commit | Result | Evidence |
|---|---|---|---|
| Expanded suite on original code | `b086b8e` | 6 failed, 92 passed | `02_expanded_on_original.txt` |
| Test oracle corrected (TB1) | `2d7028e` | 5 failed, 93 passed | `02b_after_test_correction_TB1.txt` |
| Fix D1 | `07d7adb` | 3 failed, 95 passed | `03_after_fix_D1.txt` |
| Fix D2 | `fd5f995` | 1 failed, 97 passed | `03_after_fix_D2.txt` |
| Fix D3 | `d77e8a1` | 98 passed | `03_after_fix_D3.txt` |
| Final run (tag `fixed`) | see `git log` | 98 passed | `04_final_pytest.txt` |

---

## D1 — Premium 15 % discount not applied at exactly 10 000 cents

| Field | Value |
|---|---|
| Requirement | **REQ-P2**: premium customers get 15 % for subtotals **≥ 10 000** |
| Location | `bookstore/pricing.py`, line 4 (`discount_rate`) |
| Reproducing tests | `tests/test_pricing.py::test_subtotal_boundaries[BV-05-10000-premium]`, `tests/test_orders.py::test_order_stores_calculated_total[SC-03-premium-2x5000]` |
| Steps | `discount_rate(10000, premium=True, coupon=False)`; or `Bookstore({'BOOK-A': 10}).place('O1', 'BOOK-A', 2, 5000, premium=True)` |
| Expected | rate `15`; order total 10 000 − 1 500 + 500 = **9 000** |
| Actual | rate `10`; order total 10 000 − 1 000 + 500 = **9 500** |
| Root cause | Off-by-one relational operator: `subtotal > 10000` excludes the boundary value 10 000 |
| Correction | `if premium and subtotal >= 10000:` |
| Fix commit | `07d7adb` — *Fix D1: premium 15% discount must apply from exactly 10 000 cents (REQ-P2)* |

The starter suite could not find D1 because it has no premium test. Equivalence-class tests with a
mid-range value (e.g. 12 000) would also pass. Only the boundary value BV-05 exposes the defect.

## D2 — Ordering exactly the available stock is rejected

| Field | Value |
|---|---|
| Requirement | **REQ-O1**: sufficient stock is required; ordering **exactly** the available stock is permitted |
| Location | `bookstore/orders.py`, line 14 (`Bookstore.place`) |
| Reproducing tests | `tests/test_orders.py::test_valid_quantity_boundaries[BV-13-qty-equals-stock]`, `tests/test_orders.py::test_multiple_orders_accumulate_stock_reduction` |
| Steps | `shop = Bookstore({'BOOK-A': 10}); shop.place('O1', 'BOOK-A', 10, 100)` |
| Expected | order placed, returns 2 000, stock `BOOK-A` → 0, status `PLACED` |
| Actual | `ValueError: insufficient stock`; stock stays 10 |
| Root cause | Off-by-one relational operator: `quantity >= stock` treats "equal" as insufficient |
| Correction | `if quantity > self.stock[sku]:` |
| Fix commit | `fd5f995` — *Fix D2: allow ordering exactly the available stock (REQ-O1)* |

Found by the boundary values BV-13 (quantity = stock) and by taking the *remaining* stock with a second order.
BV-12 (stock − 1) and BV-14 (stock + 1) pass on the original code, so only the "on" point detects the defect.

## D3 — A SHIPPED order can be cancelled (and its stock restored)

| Field | Value |
|---|---|
| Requirement | **REQ-O4**: only `PLACED` orders can be shipped or cancelled; **REQ-O6**: `SHIPPED` is terminal, and invalid transitions raise `ValueError` and must not change state or inventory |
| Location | `bookstore/orders.py`, line 30 (`Bookstore.cancel`) |
| Reproducing test | `tests/test_lifecycle.py::test_terminal_state_rejects_events[ST-09-shipped-cancel]` |
| Steps | `shop = Bookstore({'BOOK-A': 10}); shop.place('O1', 'BOOK-A', 4, 100); shop.ship('O1'); shop.cancel('O1')` |
| Expected | `ValueError`; status stays `SHIPPED`; stock stays 6 |
| Actual | no exception; status becomes `CANCELLED`; stock goes back to 10, so 4 books that were already shipped are put back into inventory |
| Root cause | The guard rejects only the `CANCELLED` state (`status == 'CANCELLED'`) instead of allowing only `PLACED`, so the `SHIPPED → cancel` row of the state table is not handled |
| Correction | `if order['status'] != 'PLACED':` (same guard style as `ship`) |
| Fix commit | `d77e8a1` — *Fix D3: only PLACED orders can be cancelled (REQ-O4, REQ-O6)* |

Found by the complete state-transition table (row ST-09). A test of only the "happy path" lifecycle would not
have exercised this (state, event) pair.

---

## TB1 — Test error (not a defect): wrong hand-calculated expected value

| Field | Value |
|---|---|
| Test | `tests/test_lifecycle.py::test_cancel_restores_only_that_orders_quantity` (SC-05, REQ-O5) |
| Observation | `assert 7 == 6` on the original code |
| Analysis | Stock 10, order O1 takes 4, order O2 takes 3 → 3 left; cancelling O1 restores 4 → **7**. The expected value 6 in the test was an arithmetic mistake (the test's own comment `10 - 4 - 3 + 4` gives 7). The implementation's value agrees with REQ-O5. |
| Correction | Expected value changed to 7, with a comment that 3 (nothing restored) and 10 (both restored) are the wrong outcomes this test distinguishes. The assertion is **not** weakened: it is still an exact value. |
| Commit | `2d7028e` — made **before** any implementation fix, so it cannot have been adjusted to fit a fix |

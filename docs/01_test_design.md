# 01 — Systematic Test Design

All test cases in this document are derived **only from the functional requirements**
(REQ-P1…P5, REQ-O1…O7), i.e. black-box. The implementation was consulted only for the public interface
(function names, parameters and the shape of a stored order record), never for expected values.

## 0. Interface assumptions

| Item | Assumption (public interface) |
|---|---|
| `discount_rate(subtotal, premium, coupon)` | Returns the discount **percentage** as an integer (e.g. `15`). |
| `shipping_fee(subtotal, premium, express)` | Returns the shipping fee in cents. |
| `order_total(subtotal, premium, coupon, express)` | Returns subtotal − ⌊subtotal × rate / 100⌋ + shipping, in cents. |
| `Bookstore(stock)` | `stock` is a dict SKU → nonnegative int. State is exposed via `.stock` and `.orders`. |
| `place(order_id, sku, quantity, unit_price, premium=False, coupon=False, express=False)` | Order subtotal = `quantity × unit_price`. Returns the total. Stores `{'sku', 'quantity', 'total', 'status'}`. |
| `ship(order_id)`, `cancel(order_id)` | Change the status as in the state-transition table below. |

REQ-P1 ("negative subtotals raise `ValueError`") applies to **every** pricing function that receives a subtotal.

Expected values are written as literal numbers in the tests, worked out by hand from the requirements.
They are never computed with a formula copied from the code.

---

## 1. Equivalence partitions

| ID | Input | Partition | Valid? | Expected behaviour | Req |
|---|---|---|---|---|---|
| EP-S1 | subtotal | < 0 | invalid | `ValueError` | REQ-P1 |
| EP-S2 | subtotal | 0 … 9 999 | valid | premium 10 %, no free shipping | REQ-P2, REQ-P4 |
| EP-S3 | subtotal | 10 000 … 14 999 | valid | premium 15 %, no free shipping | REQ-P2, REQ-P4 |
| EP-S4 | subtotal | ≥ 15 000 | valid | premium 15 %, free shipping | REQ-P2, REQ-P4 |
| EP-P1 | premium | True | valid | premium discount / premium shipping | REQ-P2, REQ-P4 |
| EP-P2 | premium | False | valid | coupon / express rules apply | REQ-P2, REQ-P4 |
| EP-C1 | coupon | True | valid | 5 % if non-premium, ignored if premium | REQ-P2, REQ-P3 |
| EP-C2 | coupon | False | valid | no coupon discount | REQ-P2 |
| EP-E1 | express | True | valid | 1 500 if non-premium and below 15 000 | REQ-P4 |
| EP-E2 | express | False | valid | standard shipping | REQ-P4 |
| EP-Q1 | quantity | ≤ 0 | invalid | `ValueError`, no state change | REQ-O1, REQ-O2 |
| EP-Q2 | quantity | 1 … stock | valid | order placed | REQ-O1, REQ-O3 |
| EP-Q3 | quantity | > stock | invalid | `ValueError`, no state change | REQ-O1, REQ-O2 |
| EP-U1 | unit price | ≤ 0 | invalid | `ValueError`, no state change | REQ-O1, REQ-O2 |
| EP-U2 | unit price | ≥ 1 | valid | order placed | REQ-O1 |
| EP-K1 | stock of SKU | = 0 | (state) | every order for it is invalid | REQ-O1 |
| EP-K2 | stock of SKU | > 0 | (state) | orders up to stock are valid | REQ-O1 |
| EP-I1 | order ID | not yet used | valid | order placed | REQ-O1 |
| EP-I2 | order ID | already used (any status) | invalid | `ValueError`, no state change | REQ-O1, REQ-O2 |
| EP-SK1 | SKU | exists in inventory | valid | order placed | REQ-O1 |
| EP-SK2 | SKU | unknown | invalid | `ValueError`, no state change | REQ-O1, REQ-O2 |
| EP-L1 | order ID for ship/cancel | known | valid | transition rules (state-transition table) | REQ-O4–O6 |
| EP-L2 | order ID for ship/cancel | unknown | invalid | `KeyError` | REQ-O7 |

Representative values (valid): subtotal 5 000 (EP-S2), 12 000 (EP-S3), 20 000 (EP-S4). Invalid: subtotal −500 (EP-S1),
quantity −1 (EP-Q1), unit price −100 (EP-U1).

---

## 2. Boundary value analysis

### 2.1 Subtotal (pricing)

| ID | Subtotal | Flags (premium, coupon, express) | Rate | Discount | Shipping | Total | Boundary / req |
|---|---|---|---|---|---|---|---|
| BV-01 | −1 | any | — | — | — | `ValueError` | just below 0, REQ-P1 |
| BV-02 | 0 | (F, F, F) | 0 | 0 | 1 000 | 1 000 | 0 is valid, REQ-P1 |
| BV-02b | 0 | (T, F, F) | 10 | 0 | 500 | 500 | 0 valid for premium |
| BV-03 | 1 | (T, F, F) | 10 | ⌊0.1⌋ = 0 | 500 | 501 | just above 0, floor |
| BV-04 | 9 999 | (T, F, F) | 10 | ⌊999.9⌋ = **999** | 500 | 9 500 | below 10 000, **floor rounding** |
| BV-05 | 10 000 | (T, F, F) | 15 | 1 500 | 500 | 9 000 | on 10 000 |
| BV-06 | 10 001 | (T, F, F) | 15 | ⌊1 500.15⌋ = 1 500 | 500 | 9 001 | above 10 000 |
| BV-07 | 14 999 | (F, F, T) | 0 | 0 | 1 500 | 16 499 | below 15 000 |
| BV-07b | 14 999 | (T, F, F) | 15 | ⌊2 249.85⌋ = 2 249 | 500 | 13 250 | below 15 000, premium |
| BV-08 | 15 000 | (F, F, T) | 0 | 0 | 0 | 15 000 | on 15 000 |
| BV-08b | 15 000 | (T, F, F) | 15 | 2 250 | 0 | 12 750 | on 15 000, premium |
| BV-09 | 15 001 | (F, F, F) | 0 | 0 | 0 | 15 001 | above 15 000 |

### 2.2 Order inputs (inventory: `BOOK-A` stock 10, `BOOK-Z` stock 0)

| ID | Input | Value | Expected | Req |
|---|---|---|---|---|
| BV-10 | quantity | 0 | `ValueError`, stock/orders unchanged | REQ-O1, O2 |
| BV-11 | quantity | 1 | placed, stock 10 → 9 | REQ-O1, O3 |
| BV-12 | quantity | stock − 1 = 9 | placed, stock → 1 | REQ-O1, O3 |
| BV-13 | quantity | stock = 10 | placed, stock → 0 (exact stock allowed) | REQ-O1, O3 |
| BV-14 | quantity | stock + 1 = 11 | `ValueError`, unchanged | REQ-O1, O2 |
| BV-15 | unit price | 0 | `ValueError`, unchanged | REQ-O1, O2 |
| BV-16 | unit price | 1 | placed; total = 1 − 0 + 1 000 = 1 001 | REQ-O1, O3 |
| BV-17 | stock | 0 (`BOOK-Z`), quantity 1 | `ValueError`, unchanged | REQ-O1, O2 |

### 2.3 Special cases

| ID | Case | Expected | Req |
|---|---|---|---|
| SC-01 | Floor rounding, coupon: (F, T, F), subtotal 9 999 | 5 % → ⌊499.95⌋ = 499; total 9 999 − 499 + 1 000 = **10 500** | REQ-P5 |
| SC-02 | Shipping uses the **original** subtotal: (T, F, F), subtotal 16 000 | discount 2 400 → 13 600 (< 15 000), shipping still 0 → **13 600** | REQ-P5 |
| SC-03 | Stored total for an order: 2 × 5 000, premium | 10 000 → 15 % → 8 500 + 500 = **9 000**; status `PLACED` | REQ-O3 |
| SC-04 | Stored total, non-premium coupon express: 3 × 2 500 | 7 500 − 375 + 1 500 = **8 625** | REQ-O3 |
| SC-05 | Two orders of one SKU; cancel one | only that order's quantity is restored | REQ-O5 |

---

## 3. Decision table — discount (subtotal ≥ 0)

Conditions: **C1** subtotal ≥ 10 000, **C2** premium, **C3** coupon. Action: discount rate.

### 3.1 Complete table (2³ = 8 rules)

| Rule | DTD-R1 | DTD-R2 | DTD-R3 | DTD-R4 | DTD-R5 | DTD-R6 | DTD-R7 | DTD-R8 |
|---|---|---|---|---|---|---|---|---|
| C1 subtotal ≥ 10 000 | T | T | T | T | F | F | F | F |
| C2 premium | T | T | F | F | T | T | F | F |
| C3 coupon | T | F | T | F | T | F | T | F |
| **Rate** | **15 %** | **15 %** | **5 %** | **0 %** | **10 %** | **10 %** | **5 %** | **0 %** |
| Test subtotal | 12 000 | 12 000 | 12 000 | 12 000 | 5 000 | 5 000 | 5 000 | 5 000 |
| Expected total (express F) | 10 700 | 10 700 | 12 400 | 13 000 | 5 000 | 5 000 | 5 750 | 6 000 |

Expected totals: R1/R2 12 000 − 1 800 + 500; R3 12 000 − 600 + 1 000; R4 12 000 + 1 000; R5/R6 5 000 − 500 + 500;
R7 5 000 − 250 + 1 000; R8 5 000 + 1 000.

### 3.2 Reduced table (`–` = don't care)

| Rule | DTD-M1 | DTD-M2 | DTD-M3 | DTD-M4 |
|---|---|---|---|---|
| C1 subtotal ≥ 10 000 | T | F | – | – |
| C2 premium | T | T | F | F |
| C3 coupon | – | – | T | F |
| **Rate** | **15 %** | **10 %** | **5 %** | **0 %** |
| Merges | R1, R2 | R5, R6 | R3, R7 | R4, R8 |

Justification:
- **DTD-M1 (R1+R2)** and **DTD-M2 (R5+R6)**: when the customer is premium, the coupon is irrelevant because premium
  and coupon discounts do not stack (REQ-P3). The rate depends only on C1.
- **DTD-M3 (R3+R7)** and **DTD-M4 (R4+R8)**: for non-premium customers, REQ-P2 makes the rate depend only on the
  coupon (5 % / 0 %). The 10 000 threshold applies to premium customers only, so C1 is irrelevant.

The reduced table drives no extra tests. Every complete rule is tested, and each test id names both its complete
rule and its reduced rule (e.g. `DTD-R1-M1`), so the merges can be checked against real results.

**Negative subtotal** (EP-S1, BV-01) is handled outside the table. For any combination of C2/C3,
`discount_rate`, `shipping_fee` and `order_total` raise `ValueError` (REQ-P1).

---

## 4. Decision table — shipping (subtotal ≥ 0)

Conditions: **C1** subtotal ≥ 15 000, **C2** premium, **C3** express. Action: shipping fee.

### 4.1 Complete table

| Rule | DTS-R1 | DTS-R2 | DTS-R3 | DTS-R4 | DTS-R5 | DTS-R6 | DTS-R7 | DTS-R8 |
|---|---|---|---|---|---|---|---|---|
| C1 subtotal ≥ 15 000 | T | T | T | T | F | F | F | F |
| C2 premium | T | T | F | F | T | T | F | F |
| C3 express | T | F | T | F | T | F | T | F |
| **Fee** | **0** | **0** | **0** | **0** | **500** | **500** | **1 500** | **1 000** |
| Test subtotal | 20 000 | 20 000 | 20 000 | 20 000 | 8 000 | 8 000 | 8 000 | 8 000 |
| Expected total (coupon F) | 17 000 | 17 000 | 20 000 | 20 000 | 7 700 | 7 700 | 9 500 | 9 000 |

Expected totals: R1/R2 20 000 − 3 000; R3/R4 20 000; R5/R6 8 000 − 800 + 500; R7 8 000 + 1 500; R8 8 000 + 1 000.

### 4.2 Reduced table

| Rule | DTS-M1 | DTS-M2 | DTS-M3 | DTS-M4 |
|---|---|---|---|---|
| C1 subtotal ≥ 15 000 | T | F | F | F |
| C2 premium | – | T | F | F |
| C3 express | – | – | T | F |
| **Fee** | **0** | **500** | **1 500** | **1 000** |
| Merges | R1–R4 | R5, R6 | R7 | R8 |

Justification:
- **DTS-M1 (R1–R4)**: shipping is free for every subtotal ≥ 15 000 (REQ-P4), whatever the customer type or express flag.
- **DTS-M2 (R5+R6)**: below 15 000, premium customers always pay 500. The express surcharge is defined only for
  non-premium customers, so C3 is irrelevant.
- **DTS-M3 / DTS-M4**: for non-premium customers below 15 000, express decides between 1 500 and 1 000. No merge.

**Negative subtotal** is handled separately: `shipping_fee` raises `ValueError` (REQ-P1, BV-01).

---

## 5. State-transition table — order lifecycle

States: **NONE** (the order ID is unknown), **PLACED**, **SHIPPED**, **CANCELLED**. Events: `place`, `ship`, `cancel`.
*q* = the order's quantity.

| ID | From state | Event | Guard | To state | Result | Stock effect | Req |
|---|---|---|---|---|---|---|---|
| ST-01 | NONE | place | all inputs valid | PLACED | returns total | −q | REQ-O1, O3 |
| ST-02 | NONE | place | any input invalid | NONE | `ValueError` | none, orders unchanged | REQ-O2 |
| ST-03 | NONE | ship | — | NONE | `KeyError` | none | REQ-O7 |
| ST-04 | NONE | cancel | — | NONE | `KeyError` | none | REQ-O7 |
| ST-05 | PLACED | ship | — | SHIPPED | — | none | REQ-O4 |
| ST-06 | PLACED | cancel | — | CANCELLED | — | +q (once) | REQ-O5 |
| ST-07 | PLACED | place (same ID) | — | PLACED | `ValueError` | none | REQ-O1, O2 |
| ST-08 | SHIPPED | ship | — | SHIPPED | `ValueError` | none | REQ-O6 |
| ST-09 | SHIPPED | cancel | — | SHIPPED | `ValueError` | none | REQ-O6 |
| ST-10 | SHIPPED | place (same ID) | — | SHIPPED | `ValueError` | none | REQ-O1, O2, O6 |
| ST-11 | CANCELLED | ship | — | CANCELLED | `ValueError` | none | REQ-O6 |
| ST-12 | CANCELLED | cancel | — | CANCELLED | `ValueError` | none (**no second restore**) | REQ-O5, O6 |
| ST-13 | CANCELLED | place (same ID) | — | CANCELLED | `ValueError` | none | REQ-O1, O2, O6 |

Every (state, event) pair is listed, so the table is complete. ST-01, ST-05 and ST-06 are the only valid
transitions. All other rows (ST-02–ST-04, ST-07–ST-13) are rejected events, which must raise the stated exception
and leave status, stock and orders unchanged.

```mermaid
stateDiagram-v2
    [*] --> PLACED: place (valid) / stock -= q
    PLACED --> SHIPPED: ship / stock unchanged
    PLACED --> CANCELLED: cancel / stock += q
    SHIPPED --> SHIPPED: ship, cancel / ValueError
    CANCELLED --> CANCELLED: ship, cancel / ValueError
    SHIPPED --> [*]
    CANCELLED --> [*]
```

---

## 6. Mapping to tests

Each ID above (EP-*, BV-*, SC-*, DTD-*, DTS-*, ST-*) appears in the parametrize id or the docstring of at least one
test. `tools/traceability.py` extracts these IDs from the collected tests and writes `docs/02_traceability.md`.
That file also lists every design ID defined here that **no** test references (the target is none).

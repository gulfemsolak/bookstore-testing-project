::: {custom-style="Title"}
![](img/logo.png){width=35%}
:::

::: {custom-style="Title"}
Online Bookstore Project Report
:::

::: {custom-style="Subtitle"}
Software Testing
:::

| | |
|---|---|
| **Students** | Gülfem Solak, Heval Söğüt |
| **Student IDs** | 230315011, 220315060 |
| **Course** | Software Testing |
| **Repository** | https://github.com/gulfemsolak/bookstore-testing-project (public; tags `baseline`, `fixed`) |

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

```{=openxml}
<w:sdt><w:sdtPr><w:docPartObj><w:docPartGallery w:val="Table of Contents"/><w:docPartUnique/></w:docPartObj></w:sdtPr><w:sdtContent><w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>Table of Contents</w:t></w:r></w:p><w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \o "1-2" \h \z \u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Open in Word and choose Update Field (or press F9) to build the table of contents.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:sdtContent></w:sdt>
```

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Executive summary

This report documents a three-week test engineering project on the Online Bookstore Python application
(`bookstore/pricing.py`, `bookstore/orders.py`). The functional requirements in the project brief were used as the
test oracle. The supplied implementation was treated as a system under test, not as the specification.

| Area | Result |
|---|---|
| Test design | 23 equivalence partitions, 20 boundary values and 5 special cases, complete and reduced decision tables for discount and shipping (8 → 4 rules each), 13-row state-transition table |
| Test suite | 99 tests (97 new + 2 unchanged starter tests), every test mapped to a requirement; all 12 requirements and all 85 design IDs covered |
| Defects | 6 failures on the original code → **3 real defects** (D1–D3) and 1 test error (TB1); each defect fixed in its own commit |
| Coverage | Starter suite: statement **60.0 %**, branch **42.3 %**. Final suite: statement **100.0 %**, branch **100.0 %** |
| Mutation | 23 mutants (1 equivalent). Mutation score: starter **13.6 %**, expanded **100.0 %** |
| CI | 3 GitHub Actions runs recorded: green → red (injected fault, 4 failed) → green after revert |
| Flaky test | Order-dependent demo: **1/10** runs passed before the repair, **10/10** after |

Key findings:

- Boundary-value and state-transition tests found all three defects. Equivalence-class tests with mid-range values
  did not.
- 100 % statement and branch coverage did not guarantee fault detection. The expanded suite reached 100 %/100 % on
  the original code while 3 defects were present.
- Mutation score separated the two suites far more clearly than coverage did (13.6 % vs 100 %).

A checklist mapping every item of the brief to the section that addresses it is given in Appendix C.

# 1. Contribution statement

This project was carried out jointly by Gülfem Solak (230315011) and Heval Söğüt (220315060). Both members worked
together on every phase of the project: the test design (equivalence partitions, boundary values, decision tables
and the state-transition table), the test implementation and traceability, the defect analysis and fixes, the
coverage and mutation experiments, the CI runs, the flaky-test investigation and this report. Design decisions were
discussed and agreed jointly, and the work was done in shared sessions. Most commits were pushed from one member's
account during these sessions; the later additions (the stock-dict isolation test and the report revision for joint
authorship) were committed from Heval's account. Both members contributed equally, reviewed all tests and results,
and can explain every part of the work.

# 2. Introduction and setup

The project evaluates and improves a small Python application (`bookstore/pricing.py`, `bookstore/orders.py`). The
supplied implementation is **not** the specification. All expected results were derived from the functional
requirements in the project brief, which were numbered for traceability:

| ID | Requirement |
|---|---|
| REQ-P1 | Negative subtotals raise `ValueError`; zero is valid. |
| REQ-P2 | Premium: 15 % for subtotals ≥ 10 000 cents, otherwise 10 %. Non-premium: 5 % with coupon, otherwise 0 %. |
| REQ-P3 | Premium and coupon discounts do not stack. |
| REQ-P4 | Free shipping for subtotals ≥ 15 000. Below: premium 500; non-premium express 1 500; otherwise 1 000. |
| REQ-P5 | Total = subtotal − discount + shipping; discount rounded down; shipping based on the original subtotal. |
| REQ-O1 | New order needs unique ID, existing SKU, positive quantity and unit price, sufficient stock (exact stock allowed). |
| REQ-O2 | Invalid orders raise `ValueError` and change neither inventory nor orders. |
| REQ-O3 | A successful order decreases stock, stores its calculated total and enters `PLACED`. |
| REQ-O4 | Only `PLACED` orders can be shipped or cancelled; shipping → `SHIPPED`, stock unchanged. |
| REQ-O5 | Cancelling → `CANCELLED`, restores the reserved stock exactly once. |
| REQ-O6 | `SHIPPED`/`CANCELLED` are terminal; invalid transitions raise `ValueError` and change nothing. |
| REQ-O7 | Shipping or cancelling an unknown order ID raises `KeyError`. |

**Environment.**

| Item | Local | CI |
|---|---|---|
| OS | macOS (Apple Silicon), zsh | `ubuntu-latest` |
| Python | 3.12.15 (installed with `uv`, project `.venv`) | 3.12.16 (`actions/setup-python@v5`) |
| Tools | pytest 8.4.2, pytest-cov 7.1.0, coverage 7.18.0 | identical versions |

`evidence/00_python_version.txt` records the local Python version. Git history is the audit trail: the starter code
is the first commit (tag `baseline`), the corrected code is tagged `fixed`, and every raw output is stored in
`evidence/`.

# 3. Baseline results

The untouched starter project (commit `af364b0`, including `.github/`) was committed and tagged `baseline` before
any change. On it, the two starter tests pass (`evidence/01_baseline_pytest.txt`):

```
tests/test_starter.py::test_standard_shipping PASSED
tests/test_starter.py::test_order_reduces_stock PASSED
2 passed
```

Coverage of the starter suite (`evidence/01_baseline_coverage.txt`):

```
Name                    Stmts   Miss Branch BrPart  Cover   Missing
bookstore/orders.py        27     12     10      3    49%   11, 13, 15, 23-26, 29-33
bookstore/pricing.py       23      8     16      8    59%   3, 5, 7, 9, 15, 17, 19, 21
TOTAL                      50     20     26     11    54%
```

That is statement coverage 30/50 = 60.0 % and branch coverage 11/26 = 42.3 % (Section 7). The starter suite has no
premium, coupon, express, invalid-input, shipping or cancellation test.

![Figure 1: GitHub commits page with the baseline commit (S01)](../evidence/screenshots/S01_github_baseline_commit.png){width=100%}

![Figure 2: `baseline` tag on GitHub (S01b)](../evidence/screenshots/S01b_github_baseline_tag.png){width=100%}

![Figure 3: Baseline `pytest -v` (run in a clean worktree of the `baseline` commit) (S02a)](../evidence/screenshots/S02a_baseline_pytest_v.png){width=100%}

![Figure 4: Baseline coverage report (S02)](../evidence/screenshots/S02_baseline_terminal.png){width=100%}

# 4. Test design

The design was written before the implementation was studied. Only the public interface (function names,
parameters, shape of a stored order) was taken from the code. Expected values are hand-calculated literals.


All test cases in this document are derived **only from the functional requirements**
(REQ-P1…P5, REQ-O1…O7), i.e. black-box. The implementation was consulted only for the public interface
(function names, parameters and the shape of a stored order record), never for expected values.

## 4.1 Interface assumptions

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

## 4.2 Equivalence partitions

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

## 4.3 Boundary value analysis

### 4.3.1 Subtotal (pricing)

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

### 4.3.2 Order inputs (inventory: `BOOK-A` stock 10, `BOOK-Z` stock 0)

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

### 4.3.3 Special cases

| ID | Case | Expected | Req |
|---|---|---|---|
| SC-01 | Floor rounding, coupon: (F, T, F), subtotal 9 999 | 5 % → ⌊499.95⌋ = 499; total 9 999 − 499 + 1 000 = **10 500** | REQ-P5 |
| SC-02 | Shipping uses the **original** subtotal: (T, F, F), subtotal 16 000 | discount 2 400 → 13 600 (< 15 000), shipping still 0 → **13 600** | REQ-P5 |
| SC-03 | Stored total for an order: 2 × 5 000, premium | 10 000 → 15 % → 8 500 + 500 = **9 000**; status `PLACED` | REQ-O3 |
| SC-04 | Stored total, non-premium coupon express: 3 × 2 500 | 7 500 − 375 + 1 500 = **8 625** | REQ-O3 |
| SC-05 | Two orders of one SKU; cancel one | only that order's quantity is restored | REQ-O5 |

---

## 4.4 Decision table — discount (subtotal ≥ 0)

Conditions: **C1** subtotal ≥ 10 000, **C2** premium, **C3** coupon. Action: discount rate.

### 4.4.1 Complete table (2³ = 8 rules)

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

### 4.4.2 Reduced table (`–` = don't care)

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

## 4.5 Decision table — shipping (subtotal ≥ 0)

Conditions: **C1** subtotal ≥ 15 000, **C2** premium, **C3** express. Action: shipping fee.

### 4.5.1 Complete table

| Rule | DTS-R1 | DTS-R2 | DTS-R3 | DTS-R4 | DTS-R5 | DTS-R6 | DTS-R7 | DTS-R8 |
|---|---|---|---|---|---|---|---|---|
| C1 subtotal ≥ 15 000 | T | T | T | T | F | F | F | F |
| C2 premium | T | T | F | F | T | T | F | F |
| C3 express | T | F | T | F | T | F | T | F |
| **Fee** | **0** | **0** | **0** | **0** | **500** | **500** | **1 500** | **1 000** |
| Test subtotal | 20 000 | 20 000 | 20 000 | 20 000 | 8 000 | 8 000 | 8 000 | 8 000 |
| Expected total (coupon F) | 17 000 | 17 000 | 20 000 | 20 000 | 7 700 | 7 700 | 9 500 | 9 000 |

Expected totals: R1/R2 20 000 − 3 000; R3/R4 20 000; R5/R6 8 000 − 800 + 500; R7 8 000 + 1 500; R8 8 000 + 1 000.

### 4.5.2 Reduced table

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

## 4.6 State-transition table — order lifecycle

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

```text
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

## 4.7 Mapping to tests

Each ID above (EP-*, BV-*, SC-*, DTD-*, DTS-*, ST-*) appears in the parametrize id or the docstring of at least one
test. `tools/traceability.py` extracts these IDs from the collected tests and writes `docs/02_traceability.md`.
That file also lists every design ID defined here that **no** test references (the target is none).

# 5. Test implementation and traceability

**Structure.**
- `tests/test_pricing.py`: REQ-P1…P5. Both decision tables are fully parametrized (8 + 8 rules), plus all
  subtotal boundaries and the special cases.
- `tests/test_orders.py`: REQ-O1…O3.
- `tests/test_lifecycle.py`: REQ-O4…O7, one test per state-table row.
- `tests/test_starter.py`: left unchanged.

**Conventions.**
- **Independence.** `tests/conftest.py` gives each test a **fresh** `Bookstore` (BOOK-A 10, BOOK-B 3, BOOK-Z 0);
  one test builds its own.
  No mutable state is shared, so any test order gives the same result (Section 10).
- **Readable ids.** `pytest.mark.parametrize` ids carry the design IDs, e.g. `DTD-R3-M3-nonpremium-ge10000-coupon`,
  `BV-13-qty-equals-stock`, `ST-09-shipped-cancel`.
- **Exact assertions.**
  - Rates, fees and totals are checked as exact integers.
  - After a successful order the tests assert the stored total, status, quantity and SKU.
  - Every error case uses `pytest.raises(ValueError)` or `pytest.raises(KeyError)`. It also compares a **deep-copy
    snapshot** of `stock` and `orders` before and after the call (REQ-O2, REQ-O6).
  - "Restores exactly once" is checked by a second cancel that must raise without increasing stock again.
- **Traceability.** Every test carries `@pytest.mark.req("REQ-…")` (registered in `pytest.ini`).
  `tools/traceability.py` collects the suite, reads the markers and the design IDs from the test ids/docstrings,
  and writes `docs/02_traceability.md`. That file also lists every design ID in the design document that **no**
  test references. The result is **none**.

**Result:** 99 collected tests (97 tagged + 2 unchanged starter tests). All 12 requirements and all 85 design IDs
are covered.

The 99th test, `test_store_does_not_modify_callers_stock_dict`, was added after the runs recorded in Sections 6–10,
which therefore show 98 tests. It checks that placing an order does not change the stock dictionary passed in by the
caller, and it fails if the `dict(stock)` copy in the constructor is removed. The brief does not state this behaviour
explicitly, so it is a robustness check related to REQ-O3.

| Requirement | # tests | Design IDs exercised |
|---|---|---|
| REQ-P1 | 18 | BV-01, BV-02, BV-02b, EP-S1 |
| REQ-P2 | 29 | BV-02, BV-02b, BV-03, BV-04, BV-05, BV-06, BV-07, BV-07b, BV-08, BV-08b, BV-09, DTD-M1, DTD-M2, DTD-M3, DTD-M4, DTD-R1, DTD-R2, DTD-R3, DTD-R4, DTD-R5, DTD-R6, DTD-R7, DTD-R8, EP-C1, EP-C2, EP-P1, EP-P2, EP-S2, EP-S3, SC-03, SC-04 |
| REQ-P3 | 16 | DTD-M1, DTD-M2, DTD-M3, DTD-M4, DTD-R1, DTD-R2, DTD-R3, DTD-R4, DTD-R5, DTD-R6, DTD-R7, DTD-R8, EP-C1, EP-C2, EP-P1, EP-P2, EP-S2, EP-S3 |
| REQ-P4 | 28 | BV-02, BV-02b, BV-03, BV-04, BV-05, BV-06, BV-07, BV-07b, BV-08, BV-08b, BV-09, DTS-M1, DTS-M2, DTS-M3, DTS-M4, DTS-R1, DTS-R2, DTS-R3, DTS-R4, DTS-R5, DTS-R6, DTS-R7, DTS-R8, EP-E1, EP-E2, EP-P1, EP-P2, EP-S2, EP-S4, SC-02 |
| REQ-P5 | 31 | BV-02, BV-02b, BV-03, BV-04, BV-05, BV-06, BV-07, BV-07b, BV-08, BV-08b, BV-09, DTD-M1, DTD-M2, DTD-M3, DTD-M4, DTD-R1, DTD-R2, DTD-R3, DTD-R4, DTD-R5, DTD-R6, DTD-R7, DTD-R8, DTS-M1, DTS-M2, DTS-M3, DTS-M4, DTS-R1, DTS-R2, DTS-R3, DTS-R4, DTS-R5, DTS-R6, DTS-R7, DTS-R8, SC-01, SC-02, SC-03, SC-04 |
| REQ-O1 | 18 | BV-10, BV-11, BV-12, BV-13, BV-14, BV-15, BV-16, BV-17, EP-I1, EP-I2, EP-K1, EP-K2, EP-Q1, EP-Q2, EP-Q3, EP-SK1, EP-SK2, EP-U1, EP-U2, ST-02, ST-07, ST-10, ST-13 |
| REQ-O2 | 13 | BV-10, BV-14, BV-15, BV-17, EP-I2, EP-K1, EP-Q1, EP-Q3, EP-SK2, EP-U1, ST-02, ST-07, ST-10, ST-13 |
| REQ-O3 | 9 | BV-11, BV-12, BV-13, BV-16, EP-I1, EP-K2, EP-Q2, EP-SK1, EP-U2, SC-03, SC-04, ST-01 |
| REQ-O4 | 7 | EP-L1, ST-05, ST-06, ST-08, ST-09, ST-11, ST-12 |
| REQ-O5 | 5 | EP-L1, SC-05, ST-05, ST-06, ST-12 |
| REQ-O6 | 7 | EP-I2, ST-08, ST-09, ST-10, ST-11, ST-12, ST-13 |
| REQ-O7 | 4 | EP-L2, ST-03, ST-04 |

The full matrix, listing every test node id per requirement and per design ID, is in `docs/02_traceability.md`.

# 6. Defect discovery, reproduction and correction

The expanded suite was committed first (`b086b8e`), then run against the **original** implementation and the
output was saved and committed **before any fix** (`49587a7`, `evidence/02_expanded_on_original.txt`):
**6 failed, 92 passed**. Excerpt of the failures:

```
tests/test_pricing.py::test_subtotal_boundaries[BV-05-10000-premium]
E   assert 10 == 15
E    +  where 10 = discount_rate(10000, True, False)
tests/test_orders.py::test_order_stores_calculated_total[SC-03-premium-2x5000]
E   assert 9500 == 9000
tests/test_orders.py::test_valid_quantity_boundaries[BV-13-qty-equals-stock]
bookstore/orders.py:15: in place
    raise ValueError('insufficient stock')
E   ValueError: insufficient stock
tests/test_orders.py::test_multiple_orders_accumulate_stock_reduction
E   ValueError: insufficient stock
tests/test_lifecycle.py::test_terminal_state_rejects_events[ST-09-shipped-cancel]
E   Failed: DID NOT RAISE <class 'ValueError'>
tests/test_lifecycle.py::test_cancel_restores_only_that_orders_quantity
E   assert 7 == 6
```

![Figure 5: Expanded suite on the original code: 6 failed, 92 passed (S03)](../evidence/screenshots/S03_expanded_failures_original.png){width=100%}

![Figure 6: The same failures detected by CI when the expanded suite was pushed (S03b)](../evidence/screenshots/S03b_ci_expanded_on_original_red.png){width=100%}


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

![Figure 7: `git log --oneline --decorate`: separate fix commits and tags (S04)](../evidence/screenshots/S04_git_log_fix_commits.png){width=100%}

![Figure 8: Final suite: 98 passed (S05)](../evidence/screenshots/S05_final_all_pass.png){width=100%}

# 7. Coverage measurement and interpretation

All numbers below come from `coverage.xml` files produced by pytest-cov 7.1.0 / coverage 7.18.0 with branch
coverage enabled (`--cov=bookstore --cov-branch`). They were recomputed with `tools/coverage_calc.py`
(output: `evidence/05b_coverage_calc.txt`).

## 7.1 Formulas

- **Statement coverage** = covered statements / executable statements = `lines-covered / lines-valid`
- **Branch coverage** = covered branch outcomes / all branch outcomes = `branches-covered / branches-valid`.
  Each `if` has two outcomes (true → next line, false → jump), so the 13 decisions in `bookstore/` give 26 outcomes.
- The **"Cover" column** of the terminal report is **neither** of these. With `--cov-branch`, coverage.py reports
  a **combined** value: (covered statements + covered branch outcomes) / (statements + branch outcomes).
  For the baseline: (30 + 11) / (50 + 26) = 41 / 76 = **53.9 %**, shown as `54%`. Statement coverage alone is 60.0 %
  and branch coverage alone 42.3 %, so the single figure hides that branches are much weaker than statements.
- `BrPart` in the terminal report counts **lines** with a partially covered decision. It does not count missed
  outcomes. For example, the baseline shows `BrPart 11`, but 15 outcomes are missed (some decisions miss both outcomes
  because the line is never reached).

## 7.2 Before / after

| # | Suite | Code | Statements | Statement % | Branches | Branch % | Combined ("Cover") | Evidence |
|---|---|---|---|---|---|---|---|---|
| a | starter (2 tests) | original (`baseline`) | 30 / 50 | **60.0 %** | 11 / 26 | **42.3 %** | 53.9 % (54 %) | `01_baseline_coverage.txt`, `coverage_baseline_original.xml` |
| – | expanded (98 tests) | original | 50 / 50 | 100.0 % | 26 / 26 | 100.0 % | 100 % | `02_expanded_on_original_coverage.txt`, `coverage_expanded_original.xml` |
| b | starter (2 tests) | corrected (`fixed`) | 30 / 50 | **60.0 %** | 11 / 26 | **42.3 %** | 53.9 % (54 %) | `05a_starter_on_fixed_coverage.txt`, `coverage_starter_fixed.xml` |
| c | full (98 tests) | corrected | 50 / 50 | **100.0 %** | 26 / 26 | **100.0 %** | 100 % | `05_final_coverage.txt`, `coverage_final.xml`, `htmlcov/` |

Per file, starter suite (a and b are identical):

| File | Statement | Branch | Combined |
|---|---|---|---|
| `orders.py` | 15 / 27 = 55.6 % | 3 / 10 = 30.0 % | 48.6 % (49 %) |
| `pricing.py` | 15 / 23 = 65.2 % | 8 / 16 = 50.0 % | 59.0 % (59 %) |

The three corrections (D1–D3) changed operators inside existing conditions, not the control structure, so the
number of statements and branches stayed at 50 / 26 and the starter suite's coverage did not change (a = b).

Row c is the final measurement. The terminal report below shows `Miss = 0` and `BrPart = 0` for both files, i.e.
all 50 statements and all 26 branch outcomes were executed (the XML counts are converted to percentages with
`tools/coverage_calc.py`, `evidence/05b_coverage_calc.txt`):

![Figure 9: Final coverage report (corrected code, full suite) (S06)](../evidence/screenshots/S06_final_coverage.png){width=100%}

## 7.3 What the starter suite missed

Missing lines from `term-missing` (baseline): `orders.py 11, 13, 15, 23-26, 29-33` and
`pricing.py 3, 5, 7, 9, 15, 17, 19, 21`. Missed branch outcomes come from the `missing-branches` attributes in
`coverage_baseline_original.xml`:

| File:line | Decision | Missed outcome(s) | Meaning | Covered in the full suite by |
|---|---|---|---|---|
| orders.py:10 | `order_id in self.orders` | → 11 (true) | duplicate ID never tried | ST-07, ST-10, ST-13 (EP-I2) |
| orders.py:12 | unknown SKU / qty ≤ 0 / price ≤ 0 | → 13 (true) | no invalid input | BV-10, BV-15, EP-Q1, EP-U1, EP-SK2 (ST-02) |
| orders.py:14 | stock check | → 15 (true) | never ran out of stock | BV-14, BV-17, EP-Q3 |
| orders.py:24 | `ship` guard | → 25 and → 26 (line never reached) | `ship` never called | ST-05, ST-08, ST-11 |
| orders.py:30 | `cancel` guard | → 31 and → 32 (line never reached) | `cancel` never called | ST-06, ST-09, ST-12, SC-05 |
| (orders.py:23, 29) | `self.orders[order_id]` lookup | statements not run (no decision) | `ship`/`cancel` never called, so the `KeyError` path (REQ-O7) is also untested | ST-03, ST-04 (EP-L2) |
| pricing.py:2 | `subtotal < 0` in `discount_rate` | → 3 | no negative subtotal | BV-01, EP-S1 |
| pricing.py:4 | premium and ≥ 10 000 | → 5 | no premium customer | BV-05, BV-06, DTD-R1/R2 |
| pricing.py:6 | premium | → 7 | no premium customer | BV-03, BV-04, DTD-R5/R6 |
| pricing.py:8 | coupon | → 9 | no coupon | DTD-R3/R7, SC-01 |
| pricing.py:14 | `subtotal < 0` in `shipping_fee` | → 15 | no negative subtotal | BV-01, EP-S1 |
| pricing.py:16 | subtotal ≥ 15 000 | → 17 | no free shipping | BV-08, BV-09, DTS-R1..R4 |
| pricing.py:18 | premium | → 19 | no premium customer | DTS-R5/R6 |
| pricing.py:20 | express | → 21 | no express shipping | BV-07, DTS-R7 |

Total missed: 7 outcomes in `orders.py` + 8 in `pricing.py` = 15 = 26 − 11.

## 7.4 Targeted tests and remaining gaps

No test had to be added *for coverage*. The suite designed from the requirements (EP, BVA, both decision tables
and the state table) already reached 100 % statement and 100 % branch coverage on the **original** code, before any
fix. Every missed outcome above maps to a design row that was written independently of the coverage report, which
shows the design is complete with respect to the code's decisions. **There are no remaining gaps** in the final
measurement (c): 0 missing lines, 0 partial branches.

## 7.5 Interpretation: coverage is not fault detection

- The expanded suite reached **100 % / 100 %** on the original code while **6 tests failed** and 3 defects were
  present. Coverage measures what was *executed*, not what was *checked*.
- The starter suite **executes the defective lines** but still passes:
  - `pricing.py:4` (D1) runs in `test_order_reduces_stock` (via `order_total`, non-premium → false outcome).
  - `orders.py:14` (D2) runs in the same test with quantity 2 < stock 5.
  - Neither test uses the boundary inputs (premium at exactly 10 000, quantity = stock) or the state pair
    (SHIPPED, cancel) that expose the faults.
- D1 and D2 are boundary faults. Any test that covers the branch with a value away from the boundary (12 000, or
  stock − 1) gets the same coverage without detecting them. Only BVA picked the "on" point.
- Branch coverage is stricter than statement coverage (42.3 % vs 60.0 % for the starter suite), but 100 % branch
  coverage still does not show that the **conditions** are correct. The mutation experiment (`05_mutation.md`)
  measures this directly.

# 8. Mutation experiment

## 8.1 Setup

| Item | Value |
|---|---|
| Baseline | corrected implementation, commit `2ad2b32` (tag `fixed` + coverage docs; `bookstore/` identical to `fixed`) |
| Baseline check | the runner first runs both suites on the unmutated code and aborts unless both pass (starter `2 passed`, full `98 passed`, see `evidence/06_mutation_round1.txt`) |
| Mutants | 23 single-change mutants in `mutation/mutants.py` (13 in `pricing.py`, 10 in `orders.py`) |
| Operators | relational 7, arithmetic 5, logical/Boolean 6, constant replacement 5 |
| Runner | `python mutation/run_mutation.py --round N` |
| Suites | starter = `tests/test_starter.py` (2 tests); full = `tests/` (98 tests), each run separately, timeout 60 s |

How the runner works (`mutation/run_mutation.py`):

1. It refuses to start unless `git diff bookstore/` is clean and both suites pass on the baseline.
2. For each mutant it checks that the original text occurs **exactly once** on the stated line. Otherwise the mutant
   is classified *invalid* and not run.
3. It replaces the text on that line only and runs each suite in a fresh `python -m pytest` process. Exit code 0 means
   *survived*, 1 means *killed*, a timeout means *timeout*, and any other code (e.g. an import error) means *invalid*.
4. It collects the **killing tests** from pytest's `FAILED`/`ERROR` summary lines.
5. It **always** restores the file (original bytes in `finally`, then `git checkout -- <file>`), and after the
   last mutant it verifies `git diff --exit-code bookstore/`.
6. Child processes run with `PYTHONDONTWRITEBYTECODE=1`, and `bookstore/__pycache__` is deleted before every run.
   `.pyc` files are validated by source mtime (1-second resolution) and size, so without this a same-size mutant
   (e.g. `return 15` → `return 10`) could be evaluated using stale bytecode.

A survivor is classified **equivalent** only when the mutant carries a written semantic justification in
`mutants.py`. All other survivors stay *survived* and count against the score.

**Mutation score** = killed / (killed + non-equivalent survived) × 100. Equivalent, invalid and timeout mutants
are reported separately and excluded.

## 8.2 Results — round 1 (`mutation/results_round1.md`, `evidence/06_mutation_round1.txt`)

| ID | Operator | Location | Original → mutated | Line run by starter | Starter | Full | # killing tests (full) |
|---|---|---|---|---|---|---|---|
| M01 | relational | pricing.py:2 | `subtotal < 0` → `subtotal <= 0` | yes | survived | killed | 2 |
| M02 | relational | pricing.py:4 | `subtotal >= 10000` → `subtotal > 10000` (= D1) | yes | survived | killed | 2 |
| M03 | relational | pricing.py:16 | `subtotal >= 15000` → `subtotal > 15000` | yes | survived | killed | 2 |
| M04 | logical | pricing.py:4 | `premium and subtotal` → `premium or subtotal` | yes | survived | killed | 18 |
| M05 | logical | pricing.py:20 | `if express:` → `if not express:` | yes | **killed** | killed | 17 |
| M06 | constant | pricing.py:5 | `return 15` → `return 10` | no | survived | killed | 12 |
| M07 | constant | pricing.py:19 | `return 500` → `return 1000` | no | survived | killed | 15 |
| M08 | constant | pricing.py:16 | `15000` → `16000` | yes | survived | killed | 3 |
| M09 | arithmetic | pricing.py:26 | `// 100` → `/ 100` | yes | survived | killed | 5 |
| M10 | arithmetic | pricing.py:27 | `subtotal - discount` → `subtotal + discount` | yes | survived | killed | 19 |
| M11 | arithmetic | pricing.py:27 | `shipping_fee(subtotal,` → `shipping_fee(subtotal - discount,` | yes | survived | killed | 2 |
| M12 | constant | pricing.py:14 | `subtotal < 0` → `subtotal < -1` | yes | survived | killed | 8 |
| M23 | logical | pricing.py:8 | `if coupon:` → `if coupon or premium:` | yes | equivalent | equivalent | 0 |
| M13 | relational | orders.py:12 | `quantity <= 0` → `quantity < 0` | yes | survived | killed | 1 |
| M14 | relational | orders.py:14 | `quantity > self.stock` → `quantity >= self.stock` (= D2) | yes | survived | killed | 2 |
| M15 | relational | orders.py:12 | `unit_price <= 0` → `unit_price < 0` | yes | survived | killed | 1 |
| M16 | logical | orders.py:12 | `self.stock or quantity` → `self.stock and quantity` | yes | survived | killed | 2 |
| M17 | logical | orders.py:10 | `order_id in self.orders` → `order_id not in self.orders` | yes | **killed** | killed | 26 |
| M18 | constant | orders.py:30 | `!= 'PLACED'` → `!= 'SHIPPED'` | no | survived | killed | 8 |
| M19 | arithmetic | orders.py:17 | `-= quantity` → `+= quantity` | yes | **killed** | killed | 14 |
| M20 | arithmetic | orders.py:32 | `+= order` → `-= order` | no | survived | killed | 3 |
| M21 | logical (Boolean constant) | orders.py:9 | `express=False` → `express=True` | no* | survived | killed | 4 |
| M22 | relational | orders.py:24 | `!= 'PLACED'` → `== 'PLACED'` | no | survived | killed | 6 |

\* Line 9 is the continuation of the `def place(...)` header. coverage.py attributes the default arguments to the
`def` line (8), so line 9 is never listed as executed even though the defaults are evaluated.

The killing test **node ids** for every mutant are listed in `mutation/results_round1.md` and in the
`full_killers` / `starter_killers` columns of `mutation/results_round1.csv`. Examples:

| Mutant | Killed by (full suite) |
|---|---|
| M02 (D1 re-introduced) | `test_subtotal_boundaries[BV-05-10000-premium]`, `test_order_stores_calculated_total[SC-03-premium-2x5000]` |
| M14 (D2 re-introduced) | `test_valid_quantity_boundaries[BV-13-qty-equals-stock]`, `test_multiple_orders_accumulate_stock_reduction` |
| M11 (shipping on discounted subtotal) | `test_shipping_based_on_original_subtotal` (SC-02), `test_subtotal_boundaries[BV-08b-15000-premium-free]` |
| M09 (no rounding down) | `test_discount_rounded_down_for_coupon` (SC-01), BV-03, BV-04, BV-06, BV-07b |
| M13 (quantity 0 accepted) | only `test_invalid_order_rejected_without_side_effects[BV-10-qty-0]` |
| M15 (price 0 accepted) | only `test_invalid_order_rejected_without_side_effects[BV-15-price-0]` |
| M05 (starter) | `tests/test_starter.py::test_standard_shipping` |
| M17, M19 (starter) | `tests/test_starter.py::test_order_reduces_stock` |

### Scores

| Suite | Killed | Survived (non-eq.) | Equivalent | Invalid | Timeout | Mutation score |
|---|---|---|---|---|---|---|
| Starter (2 tests) | 3 | 19 | 1 | 0 | 0 | 3 / (3 + 19) = **13.6 %** |
| Full (98 tests) | 22 | 0 | 1 | 0 | 0 | 22 / (22 + 0) = **100.0 %** |

The summary lines printed by `mutation/run_mutation.py` are shown below for both rounds. The counts and scores
in the table above are taken from these lines (round 2 is discussed under "Round 2" below):

![Figure 10: Mutation round 1 and round 2 summaries (S14)](../evidence/screenshots/S14_mutation_summary.png){width=100%}

### Equivalent mutant M23

`if coupon:` → `if coupon or premium:` (pricing.py:8). Line 8 is reachable **only when `premium` is False**: for
every premium customer, line 4 returns 15 or line 6 returns 10 first. So at line 8, `coupon or premium` evaluates to
`coupon or False`, which equals `coupon`, in every reachable state. No input can tell the mutant apart from the
original. It survived both suites in both rounds, which is consistent with this argument. If any test had killed
it, the justification would have been proven wrong.

## 8.3 Round 2

Step 6 of the plan says: add targeted tests for every **non-equivalent survivor of the full suite** and rerun.
Round 1 left **no** such survivor (0 survived, 1 equivalent), so **no targeted test was required and none was
added**. Adding tests anyway would not change the result and would not be justified by the data.

Round 2 was still executed with the identical mutant set as a **reproducibility check**
(`mutation/results_round2.md`, `evidence/06_mutation_round2.txt`). It gave the same classification **and the same
killing tests** for all 23 mutants (scripted comparison of both CSV files: 0 differences), with scores of 13.6 %
(starter) and 100.0 % (full). This shows the experiment is deterministic. Each test uses a fresh fixture, so test
order or leftover state cannot change a mutant's outcome.

Weak spots, although nothing survived: M13 and M15 are each killed by **one** test (BV-10, BV-15). Removing those
two boundary cases would let both mutants survive. This is evidence that the BVA "on/zero" values carry real
fault-detection weight and are not redundant with the EP representatives (quantity −1, price −100).

## 8.4 Starter vs expanded suite

| Operator | Mutants | Starter killed | Full killed |
|---|---|---|---|
| relational | 7 | 0 | 7 |
| arithmetic | 5 | 1 (M19) | 5 |
| logical / Boolean | 6 (1 equivalent) | 2 (M05, M17) | 5 |
| constant | 5 | 0 | 5 |
| **total (non-equivalent)** | **22** | **3** | **22** |

- The starter suite kills **no relational mutant**. Every relational mutant sits on a boundary (0, 10 000, 15 000,
  stock, PLACED), and the starter tests use only one mid-range value per function.
- The two original defects D1 and D2 are relational mutants (M02, M14). The starter suite cannot detect them,
  even when they are put back on purpose.
- The starter suite kills only mutants that change something its two assertions check directly: the standard
  shipping fee (M05) and the stock after one order (M17, M19).

## 8.5 Coverage vs mutation score

| Suite | Statement cov. | Branch cov. | Mutation score |
|---|---|---|---|
| Starter | 60.0 % | 42.3 % | 13.6 % |
| Full | 100.0 % | 100.0 % | 100.0 % |

Coverage measures which code **executed**. The mutation score measures whether the tests **notice when that code
is wrong**. They are different properties:

- **13 of the 19 starter survivors are on lines the starter suite executes** (column "Line run by starter" = yes:
  M01–M04, M08–M16). So the mutated code runs, but no assertion detects the change.
- Concrete example: **M10** turns `subtotal - discount` into `subtotal + discount` on `pricing.py:27`. The starter test
  `test_order_reduces_stock` executes that line every time it places an order, so the line counts as covered.
  The mutant still survives, because the test never checks the returned or stored total. Only `shop.stock`
  is asserted.
- The same applies at 100 % coverage. The expanded suite already had **100 % statement and branch coverage on the
  original code, yet 6 tests failed**. Coverage alone would have given the original code a "perfect" score while it
  contained D1–D3. What found the defects was the **assertions on exact boundary values and states**, not the amount
  of code executed.
- Conversely, mutation score depends on assertion strength *and* input choice. M13/M15 are killed only because BVA
  added the value 0, and M11 only because SC-02 checks the REQ-P5 rule "shipping on the original subtotal".

**Limitations.**
- 23 hand-written mutants are a sample. They cover the four required operator families and every decision in the
  code, but not every possible single change.
- Exception-type mutations, error-message changes and removal of the `dict(stock)` copy were not modelled. The
  requirements do not specify the error messages or whether the constructor copies its argument.
- A 100 % score means only that *these* mutants are detected. It does not prove the code correct.

# 9. Continuous integration evidence

## 9.1 Workflow inspection (`.github/workflows/tests.yml`)

The workflow is used **unchanged** from the starter project (`git diff baseline HEAD -- .github/` is empty). It
worked as supplied, so there was no reason to modify it.

```yaml
name: Bookstore tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install -r requirements.txt
      - run: python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: coverage
          path: coverage.xml
```

| Aspect | Setting | Effect |
|---|---|---|
| Triggers | `push`, `pull_request` | Every push to any branch (and any tag push, e.g. `baseline`, `fixed`) and every pull request runs the suite. Regressions are caught on the commit that introduces them. |
| Runner | `ubuntu-latest` | A fresh Linux VM per run, so no state is carried over from earlier runs or from the developer machine (macOS locally). |
| Python | 3.12 via `actions/setup-python@v5` | Same minor version as the local `.venv` (3.12.15), so local and CI results are comparable. |
| Installation | `python -m pip install -r requirements.txt` | Installs `pytest>=8,<9` and `pytest-cov>=5,<8`, the same constraints as locally. |
| Test + coverage | `python -m pytest -v --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml` | Runs the whole suite (`pytest.ini` → `testpaths = tests`, so `flaky_demo/` is **not** collected) with branch coverage. A failing test gives exit code 1, which fails the step and the job. |
| Artifact | `upload-artifact@v4`, name `coverage`, path `coverage.xml`, `if: always()` | The coverage report is uploaded **even when the test step fails**. A failed run (Run 2) still provides its coverage report. |

Notes and limitations:
- There is no dependency caching and no OS/Python matrix. This is sufficient for a 50-statement package with
  runs of about 15 s, but a real project would test more Python versions.
- Version ranges in `requirements.txt` are not pinned exactly, so CI could pick up a newer pytest/pytest-cov
  than the one used locally (pytest 8.4.2, pytest-cov 7.1.0).

## 9.2 CI runs

| Run | Purpose | Commit | Result | Run URL | Evidence |
|---|---|---|---|---|---|
| 1 | Corrected code, full suite | `971a76a` | ✅ success, 98 passed, coverage 100 % | https://github.com/gulfemsolak/bookstore-testing-project/actions/runs/46460950783 | `evidence/07_ci_run1.txt`, S08, S11 |
| 2 | Temporary injected fault: free-shipping threshold `>= 15000` → `>= 20000` (`pricing.py:16`) | `2734ba1` | ❌ failure, **4 failed, 94 passed**, exit code 1 | https://github.com/gulfemsolak/bookstore-testing-project/actions/runs/46462406471 | `evidence/08_ci_run2_failed.txt`, S09 |
| 3 | Fault reverted with `git revert` | `7afc9d3` | ✅ success, 98 passed, coverage 100 % | https://github.com/gulfemsolak/bookstore-testing-project/actions/runs/46462537020 | `evidence/09_ci_run3.txt`, S10 |

The Actions run list shows the three runs in order: green (Run 1), red (Run 2, injected fault) and green again
(Run 3, after the revert):

![Figure 11: GitHub Actions run list: green → red → green (S07)](../evidence/screenshots/S07_actions_run_list.png){width=100%}

**Run 1.** The log of the pytest step of the successful run ends with the coverage table (50 statements,
26 branches, 0 missed, 100 %) on Linux with Python 3.12.16, and the summary line `98 passed`:

![Figure 12: Run 1 (green): pytest step log with coverage and 98 passed (S08)](../evidence/screenshots/S08_ci_run1_green.png){width=100%}

The run summary page shows the status *Success* and the `coverage` artifact uploaded by the last step. The
warning annotation is the Node.js 20 deprecation notice explained at the end of this section:

![Figure 13: `coverage` artifact on the run summary page (S11)](../evidence/screenshots/S11_ci_artifact.png){width=100%}

### Run 2 in detail

The injected fault was chosen as a realistic regression: someone changes a business constant without updating
the requirement. The failed log (`gh run view --log-failed`) shows exactly the tests designed for the 15 000
boundary. The red log of Run 2 is shown below:

![Figure 14: Run 2 (red): failing tests in the pytest step log (S09)](../evidence/screenshots/S09_ci_run2_red_log.png){width=100%}

The four failing tests and their messages:

| Failing test | CI message | Design ID |
|---|---|---|
| `test_subtotal_boundaries[BV-08-15000-express-free]` | `assert 1500 == 0` | BV-08 (on the boundary, non-premium express) |
| `test_subtotal_boundaries[BV-08b-15000-premium-free]` | `assert 500 == 0` | BV-08b (on the boundary, premium) |
| `test_subtotal_boundaries[BV-09-15001-free]` | `assert 1000 == 0` | BV-09 (just above the boundary) |
| `test_shipping_based_on_original_subtotal` | `assert 14100 == 13600` | SC-02 (REQ-P5, 16 000 premium) |

The decision-table tests DTS-R1..R4 use subtotal 20 000, which is still ≥ 20 000, so they passed. The fault was
only visible at the boundary values. This is another argument for BVA, and it matches mutant M08
(`15000` → `16000`) in the mutation experiment. The starter suite would have **passed** with this fault: its only
shipping test uses 5 000. The `coverage` artifact was uploaded for the failed run as well (`if: always()`).

Before pushing, the fault was confirmed locally (`4 failed, 94 passed`). After `git revert`,
`git diff fixed HEAD -- bookstore/` was empty and the local suite passed (`98 passed`) before Run 3 was pushed.
Run 3 is green again, which confirms the restored code:

![Figure 15: Run 3 (green after revert) (S10)](../evidence/screenshots/S10_ci_run3_green.png){width=100%}

### Environment observed in CI

- `ubuntu-latest`, Python **3.12.16** (local: 3.12.15). pytest 8.4.2, pytest-cov 7.1.0 and coverage 7.18.0 were
  installed, the same versions as locally.
- Annotation on every run: *"Node.js 20 is deprecated … actions/checkout@v4, actions/setup-python@v5,
  actions/upload-artifact@v4 … forced to run on Node.js 24"*. This is a warning about the action versions, not a
  failure. All three actions ran correctly, so the workflow was left unchanged. Moving to newer major versions of
  the actions would remove the warning.

Earlier runs, for context (not part of the 3-run demonstration):
- `b086b8e` (expanded suite on the **original** code) failed with `6 failed, 92 passed`: CI detected the
  original defects as soon as the new tests were pushed.
- All pushes after the fixes (`f8c83a9`, `2ad2b32`, `b9994aa`) passed.
- Pushing the tags `baseline` and `fixed` also triggered runs (tag pushes are `push` events); both passed.

# 10. Flaky-test investigation

Files: `flaky_demo/test_flaky_before.py`, `flaky_demo/test_flaky_after.py`, `flaky_demo/run_repeated.py`.
`flaky_demo/` is **not** part of the main suite: `pytest.ini` sets `testpaths = tests`, so neither a local
`python -m pytest` nor the CI workflow collects it. The deliberately flaky file never affects `main` or CI.

## 10.1 The flaky tests and their cause

`test_flaky_before.py` creates **one module-level `Bookstore({"BOOK-A": 3})`** shared by three tests:

| Test | Hidden assumption about the shared object |
|---|---|
| `test_initial_stock_available` | nobody has ordered yet → stock is 3 |
| `test_place_order` | order ID `O1` is free and stock is 3 → after ordering 2, stock is 1 |
| `test_cancel_order` | `O1` was **already placed by another test** → cancelling restores stock to 3 |

Each test is correct in isolation. Their outcome, however, depends on **which tests ran before them**. This is an
order-dependent (state-polluting) flaky test: the shared mutable state is the root cause, and test order is the
trigger. Theoretical analysis of the 3! = 6 possible orders (I = initial, P = place, C = cancel):

| Order | Outcome | Why |
|---|---|---|
| I → P → C | PASS | intended order |
| P → C → I | PASS | cancel restores the stock to 3 before I runs |
| P → I → C | FAIL: I | I sees stock 1 |
| I → C → P | FAIL: C | `KeyError`, `O1` does not exist yet |
| C → I → P | FAIL: C | `KeyError` |
| C → P → I | FAIL: C, I | `KeyError`; then I sees stock 1 |

So only 2 of 6 orders pass. The default file order (I → P → C) happens to be one of them. Run normally, the file
**always passes**, which is why order-dependent tests stay hidden until the order changes (a new test is added,
tests are run in parallel, run with `-k`, or with a random-order plugin).

## 10.2 Detection

`run_repeated.py` collects the node ids and runs the file **10 times**. Each run uses a **shuffled order**
(`random.Random(seed).shuffle`) with a logged seed (2027…2036, base seed 2026), so any run can be reproduced with
`--seed`. The shuffled node ids are passed to pytest in that order. The script reads the executed order back from
the `-v` output and asserts that it equals the requested order, so the "Execution order" column is verified, not
assumed.

### Before the repair (`evidence/10_flaky_before.txt`)

| Run | Seed | Execution order | Result | Failed tests |
|---|---|---|---|---|
| 1 | 2027 | cancel_order → place_order → initial_stock_available | FAIL | cancel_order, initial_stock_available |
| 2 | 2028 | cancel_order → initial_stock_available → place_order | FAIL | cancel_order |
| 3 | 2029 | initial_stock_available → place_order → cancel_order | PASS | — |
| 4 | 2030 | initial_stock_available → cancel_order → place_order | FAIL | cancel_order |
| 5 | 2031 | place_order → initial_stock_available → cancel_order | FAIL | initial_stock_available |
| 6 | 2032 | cancel_order → place_order → initial_stock_available | FAIL | cancel_order, initial_stock_available |
| 7 | 2033 | cancel_order → initial_stock_available → place_order | FAIL | cancel_order |
| 8 | 2034 | cancel_order → place_order → initial_stock_available | FAIL | cancel_order, initial_stock_available |
| 9 | 2035 | cancel_order → initial_stock_available → place_order | FAIL | cancel_order |
| 10 | 2036 | cancel_order → place_order → initial_stock_available | FAIL | cancel_order, initial_stock_available |

**1 / 10 runs passed, 9 / 10 failed**, across 5 distinct orders. Every observed result matches the theoretical
table above. The second passing order (P → C → I) was not drawn by these seeds. The terminal output of the
10 runs before the repair:

![Figure 16: 10 shuffled runs before the repair (S12)](../evidence/screenshots/S12_flaky_before_10runs.png){width=100%}

## 10.3 Repair

`test_flaky_after.py` keeps the **same three checks and the same assertions**. Two things change:

1. **Isolation.** The module-level object is replaced by a function-scoped `shop` fixture, so every test receives
   a **fresh** `Bookstore({"BOOK-A": 3})`. State cannot leak between tests.
2. **Controlled dependencies.** `test_cancel_order` no longer relies on another test having placed `O1`. It
   places the order itself as its *Arrange* step, then cancels and asserts.

The tests are not deleted, skipped, retried or weakened. The repair removes the cause (shared state). It does not
hide the symptom.

### After the repair (`evidence/11_flaky_after.txt`, same seeds and therefore the same orders)

| Run | Seed | Execution order | Result | Failed tests |
|---|---|---|---|---|
| 1 | 2027 | cancel_order → place_order → initial_stock_available | PASS | — |
| 2 | 2028 | cancel_order → initial_stock_available → place_order | PASS | — |
| 3 | 2029 | initial_stock_available → place_order → cancel_order | PASS | — |
| 4 | 2030 | initial_stock_available → cancel_order → place_order | PASS | — |
| 5 | 2031 | place_order → initial_stock_available → cancel_order | PASS | — |
| 6 | 2032 | cancel_order → place_order → initial_stock_available | PASS | — |
| 7 | 2033 | cancel_order → initial_stock_available → place_order | PASS | — |
| 8 | 2034 | cancel_order → place_order → initial_stock_available | PASS | — |
| 9 | 2035 | cancel_order → initial_stock_available → place_order | PASS | — |
| 10 | 2036 | cancel_order → place_order → initial_stock_available | PASS | — |

**10 / 10 runs passed**, including every order that failed before. The terminal output of the same 10 runs
after the repair:

![Figure 17: 10 shuffled runs after the repair (S13)](../evidence/screenshots/S13_flaky_after_10runs.png){width=100%}

## 10.4 Why no unstable test remains in the final suite

- **Design rule.** Every test in `tests/` gets its `Bookstore` from the function-scoped `shop` fixture in
  `tests/conftest.py` (or builds its own). There is no module- or session-level mutable object. Parametrize data
  is immutable (ints, bools, strings, tuples). Helper functions such as `_placed()` only act on the fixture passed
  to them.
- **No other sources of non-determinism.** The code under test uses no time, randomness, network, file system,
  threads or global state, so there is nothing that could vary from run to run.
- **Empirical check** (`evidence/12_main_suite_order_check.txt`): the full suite (98 tests) was run in **reverse
  order** and in **5 random orders** (seeds 3001–3005). All 6 runs gave `98 passed`.
- **Mutation rounds 1 and 2**, run in fresh processes, produced identical classifications and identical killing
  tests for all 23 mutants (see `05_mutation.md`).
- **CI.** Every push after the fixes, except the intentional fault in Run 2, was green on a fresh runner.
- The flaky example itself is kept only in `flaky_demo/`, outside `testpaths`, as documentation.

# 11. Conclusion

**Which tests were most effective.**
- The **boundary-value tests** found two of the three defects. BV-05 (premium at exactly 10 000) found D1 and BV-13
  (quantity = stock) found D2. Their direct neighbours (9 999, 10 001; stock − 1, stock + 1) passed on the faulty
  code.
- The **complete state-transition table** found D3. The row (SHIPPED, cancel) is easy to forget when only the
  normal lifecycle is tested.
- The same kinds of tests dominated the mutation experiment. Every relational mutant was killed only by
  boundary or state tests. Two mutants (M13, M15) are killed by a single BVA test each. The injected CI fault
  (free-shipping threshold) was detected only by BV-08, BV-08b, BV-09 and SC-02.
- The snapshot assertions ("nothing changed") turned the REQ-O2/REQ-O6 side-effect requirements into checkable
  oracles.

**Did high coverage guarantee fault detection?** No.
- The expanded suite already had 100 % statement and 100 % branch coverage on the **original** code, while the
  code contained three defects.
- The starter suite executes the defective lines of D1 and D2 and still passes.
- In the mutation experiment, 13 of the 19 mutants that survived the starter suite are on lines the starter suite
  executes.
- Coverage shows what was run. Detecting faults needs the right inputs (boundaries, states) and exact assertions.
  Mutation score (13.6 % vs 100 %) separated the two suites far more clearly than coverage did (60 %/42 % vs
  100 %/100 %).

**How CI supported regression testing.**
- The workflow ran on every push in a clean Ubuntu environment with the same Python minor version and tool
  versions.
- It flagged the original defects as soon as the new tests were pushed (6 failed).
- It confirmed the corrected code (Run 1), rejected a realistic regression within seconds (Run 2: 4 failed,
  exit code 1, coverage artifact still uploaded) and confirmed the restoration (Run 3).
- Because the suite is deterministic (Section 10), a red run means a real regression, not noise.

**Remaining limitations.**
- Input types other than those in the brief are out of scope and untested (e.g. non-integer prices).
- The 23 mutants are a hand-picked sample, so a 100 % mutation score is not a proof of correctness.
- Round 2 of the mutation experiment had no surviving non-equivalent mutant to target, so it served as a
  reproducibility check rather than an improvement step.
- Error messages are not specified and therefore not asserted.
- CI tests a single OS and Python version, and `requirements.txt` uses version ranges rather than exact pins.
- The project is a single-threaded, in-memory model. Concurrency and persistence are not covered.

# 12. Reproduction instructions

From the repository root (`bookstore_project/`), with Python 3.12:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -v                                         # 99 passed
python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
python tools/coverage_calc.py coverage.xml                  # statement 50/50, branch 26/26
bash tools/run_baseline.sh                                  # starter suite on tag `baseline`: 2 passed, 54 %
python mutation/run_mutation.py --round 1                   # 13.6 % starter, 100.0 % full
python flaky_demo/run_repeated.py flaky_demo/test_flaky_before.py   # mixed PASS/FAIL
python flaky_demo/run_repeated.py flaky_demo/test_flaky_after.py    # 10/10 PASS
python tools/traceability.py                                # regenerates docs/02_traceability.md
```

To reproduce the **failing run on the original code**, check out the commit that recorded it
(`git checkout 49587a7`, then `python -m pytest -v`, then `git checkout main`). It contains the original
implementation and the expanded tests before the TB1 correction. To see the original code only:
`git diff baseline fixed -- bookstore/` shows the three one-line corrections.

The DOCX report is generated from `report/report.md` with `python tools/build_report.py`. This needs
`pip install -r requirements-report.txt`, which is not required for the tests.

# Appendix A — Troubleshooting log


Problems that came up during the project, how they were found, and what was done. Nothing was hidden or rerun
silently. Where a run was repeated, the earlier output is kept in `evidence/`.

| # | Phase | Problem | Diagnosis | Resolution |
|---|---|---|---|---|
| T1 | 0 | `python3.12` not found; only Python 3.14.0 installed | `which python3.12` → not found; the CI workflow requires 3.12 | Installed CPython 3.12.15 with `uv python install 3.12` and created `.venv` from it, so local and CI versions match |
| T2 | 0 | macOS `.DS_Store` was included in the first commit | `git ls-files` showed `.DS_Store`, which is not in the starter ZIP | Removed it from the baseline commit **before the first push** (`git rm --cached`, `commit --amend`, re-tag). `.DS_Store` was added to `.gitignore` in the next commit. The pushed `baseline` (`af364b0`) contains exactly the 8 files of the starter ZIP. |
| T3 | A | Duplicate files `"<name> 2.txt"`, `".coverage 2"`, `".git/index 2"` appeared | The project folder is on the iCloud-synced Desktop; iCloud creates conflict copies | Verified with `cmp` that every copy was byte-identical to its original, deleted the copies, `git fsck` reported no problems. The user chose to keep the project on the Desktop. |
| T4 | A | `tools/traceability.py` failed with `ModuleNotFoundError: No module named 'bookstore'` | Running a script puts `tools/` (not the repo root) on `sys.path`, unlike `python -m pytest` | The script inserts the repository root into `sys.path` |
| T5 | A | Traceability counted docstring ID ranges (e.g. `BV-03..BV-09`) for every parametrized case | Visible in the first generated matrix (BV-03 attributed to 9 tests) | IDs in a case's own parametrize id take priority; docstring IDs only add ID kinds the case id does not name |
| T6 | A | Re-taking screenshot S02 with a long one-line command failed (`argument -p: expected one argument`, `command not found: --force`) | The terminal wrapped the pasted command, splitting `-p no:cacheprovider` and `--force` onto new lines; a temporary worktree was left behind | Removed the worktree (`git worktree remove --force`, `prune`) and added `tools/run_baseline.sh`, so the check is one short command |
| T7 | A | Screenshot S02 (first version) showed `configfile: pytest.ini` | `git checkout baseline` keeps untracked files, so the later `pytest.ini` was still present | `tools/run_baseline.sh` runs the baseline in a clean temporary `git worktree`; S02/S02a were retaken with it |
| T8 | B1 | One failing test was a test error, not a defect | `test_cancel_restores_only_that_orders_quantity` expected 6, but 10 − 4 − 3 + 4 = 7 | Documented as TB1 in `docs/03_defects.md` and corrected in its own commit (`2d7028e`) **before** any code fix |
| T9 | B3 | First mutation run printed an empty summary column | The summary regex looked for lines starting with `=`, which `pytest -q` does not print | Fixed the parser and reran round 1. The kill/survive classifications of the first attempt were identical (same 3/22 and 22/22 scores); its output is kept in `troubleshooting_06_mutation_round1_attempt1.txt`. Equivalent mutant M23 and the "line run by starter" column were added before the rerun. |
| T10 | B3 | Possible stale bytecode during mutation testing | `.pyc` validity is checked by source mtime (1 s) + size; a same-size mutant restored within one second could be served from a stale cache | Mutant runs use `PYTHONDONTWRITEBYTECODE=1`, and `bookstore/__pycache__` is deleted before each pytest run |
| T11 | D | `evidence/04_git_log_after_fixes.txt` (written with `tee` right after tagging `fixed`) was missing at packaging time and had never been committed | The file was created after the B1 commit and was later absent from disk; the iCloud-synced folder (T3) is the likely cause, but this could not be confirmed | Regenerated from `git log --oneline --decorate` (the history itself is unchanged and is also shown in screenshot S04); the file header states that it was regenerated |

# Appendix B — Evidence index

| File | Content |
|---|---|
| `evidence/00_python_version.txt` | local Python version |
| `evidence/01_baseline_pytest.txt`, `01_baseline_coverage.txt`, `coverage_baseline_original.xml` | starter suite on the original code |
| `evidence/02_expanded_on_original.txt`, `02_expanded_on_original_coverage.txt`, `coverage_expanded_original.xml` | expanded suite on the original code (6 failed) |
| `evidence/02b_after_test_correction_TB1.txt` | after correcting TB1 (5 failed) |
| `evidence/03_after_fix_D1.txt` … `03_after_fix_D3.txt` | after each fix (3, 1, 0 failed) |
| `evidence/04_final_pytest.txt`, `04_git_log_after_fixes.txt` | final run (98 passed), commit history |
| `evidence/05a_starter_on_fixed_coverage.txt`, `coverage_starter_fixed.xml` | starter suite on the corrected code |
| `evidence/05_final_coverage.txt`, `coverage_final.xml`, `htmlcov/` | full suite on the corrected code |
| `evidence/05b_coverage_calc.txt` | statement/branch calculation for all four XML reports |
| `evidence/06_mutation_round1.txt`, `06_mutation_round2.txt` (+ `mutation/results_round*.csv/.md`) | mutation logs |
| `evidence/07_ci_run1.txt`, `08_ci_run2_failed.txt`, `09_ci_run3.txt` | CI runs 1–3 |
| `evidence/10_flaky_before.txt`, `11_flaky_after.txt`, `12_main_suite_order_check.txt` | flaky-test investigation |
| `evidence/screenshots/` | S01–S14 |
| `evidence/troubleshooting.md` | Appendix A |

# Appendix C — Compliance with the project brief

| Brief requirement | Where addressed | Status |
|---|---|---|
| Baseline preserved in an initial commit (incl. `.github`), baseline results recorded | Section 3, Figures 1–4, 7 | ✓ |
| Equivalence partitions and boundary values (valid and invalid) | 4.2, 4.3 | ✓ |
| Complete and reduced decision tables for discount and shipping, don't-care symbols, justified reductions, negative subtotal separate | 4.4, 4.5 | ✓ |
| State-transition table incl. invalid transitions | 4.6 | ✓ |
| pytest tests: meaningful assertions, `pytest.raises`, independent fixtures, mapping to requirements | Section 5 | ✓ |
| All failures recorded before fixing; defect reports (requirement, test, expected, actual, correction) | Section 6, Figures 5–6 | ✓ |
| Each defect fixed in a separate commit; baseline still accessible | Section 6, Figure 7 | ✓ |
| Statement and branch coverage before/after, calculated separately; missed outcomes and remaining gaps explained | 7.1–7.4 | ✓ |
| ≥ 8 single-change mutants (relational, arithmetic, Boolean, constant), one at a time, restored | 8.1 (23 mutants) | ✓ |
| Mutant table (ID, file/line, original/modified, outcome, classification, killing tests) | 8.2 | ✓ |
| Starter vs expanded suite on the same mutants; mutation score; equivalent/invalid/timeout counted separately | 8.2, 8.4 | ✓ |
| Additional tests for surviving non-equivalent mutants and repetition; coverage vs mutation explained | 8.3, 8.5 | ✓ (no survivors; round 2 repeated) |
| CI workflow inspected (trigger, runner, Python, installation, tests, coverage, artifact) | 9.1 | ✓ |
| Three CI runs: success, injected fault, restored | 9.2, Figures 11–15 | ✓ |
| Flaky/order-dependent demo, cause, repair, ≥ 10 runs before and after, no unstable test left | Section 10 | ✓ |
| Conclusion: most effective tests, coverage vs detection, CI, limitations | Section 11 | ✓ |
| Names, student IDs, repository link, contribution statement, run instructions, troubleshooting | Cover, 1, 12, App. A | ✓ |

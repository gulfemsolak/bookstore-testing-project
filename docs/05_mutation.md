# 05 — Mutation Experiment

## 1. Setup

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

## 2. Results — round 1 (`mutation/results_round1.md`, `evidence/06_mutation_round1.txt`)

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

![S14 — mutation round 1 and round 2 summaries](../evidence/screenshots/S14_mutation_summary.png)

### Equivalent mutant M23

`if coupon:` → `if coupon or premium:` (pricing.py:8). Line 8 is reachable **only when `premium` is False**: for
every premium customer, line 4 returns 15 or line 6 returns 10 first. So at line 8, `coupon or premium` evaluates to
`coupon or False`, which equals `coupon`, in every reachable state. No input can tell the mutant apart from the
original. It survived both suites in both rounds, which is consistent with this argument. If any test had killed
it, the justification would have been proven wrong.

## 3. Round 2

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

## 4. Starter vs expanded suite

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

## 5. Coverage vs mutation score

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

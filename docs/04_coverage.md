# 04 — Coverage Measurement and Interpretation

All numbers below come from `coverage.xml` files produced by pytest-cov 7.1.0 / coverage 7.18.0 with branch
coverage enabled (`--cov=bookstore --cov-branch`). They were recomputed with `tools/coverage_calc.py`
(output: `evidence/05b_coverage_calc.txt`).

## 1. Formulas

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

## 2. Before / after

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

![S06 — final coverage report (corrected code, full suite)](../evidence/screenshots/S06_final_coverage.png)

## 3. What the starter suite missed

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

## 4. Targeted tests and remaining gaps

No test had to be added *for coverage*. The suite designed from the requirements (EP, BVA, both decision tables
and the state table) already reached 100 % statement and 100 % branch coverage on the **original** code, before any
fix. Every missed outcome above maps to a design row that was written independently of the coverage report, which
shows the design is complete with respect to the code's decisions. **There are no remaining gaps** in the final
measurement (c): 0 missing lines, 0 partial branches.

## 5. Interpretation: coverage is not fault detection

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

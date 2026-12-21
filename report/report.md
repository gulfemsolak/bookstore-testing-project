---
title: "Online Bookstore — Test Engineering Project Report"
subtitle: "Software Testing — joint project"
author: "Gülfem Solak (230315011), Heval Söğüt (220315060)"
date: "21 December 2026"
---

| | |
|---|---|
| **Students** | Gülfem Solak (230315011); Heval Söğüt (220315060) |
| **Course** | Software Testing — Online Bookstore three-week test engineering project |
| **Repository** | https://github.com/gulfemsolak/bookstore-testing-project (public; tags `baseline`, `fixed`) |
| **Date** | 21 December 2026 |

# 1. Contribution statement

This is a joint project by Gülfem Solak and Heval Söğüt. It covers the test design (equivalence partitions,
boundary values, decision tables, state-transition table), the test implementation, the defect analysis and fixes,
the coverage and mutation experiments, the CI runs, the flaky-test investigation, and this report.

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

![S01 — GitHub commits page with the baseline commit](../evidence/screenshots/S01_github_baseline_commit.png)

![S01b — `baseline` tag on GitHub](../evidence/screenshots/S01b_github_baseline_tag.png)

![S02a — baseline `pytest -v` (run in a clean worktree of the `baseline` commit)](../evidence/screenshots/S02a_baseline_pytest_v.png)

![S02 — baseline coverage report](../evidence/screenshots/S02_baseline_terminal.png)

# 4. Test design

The design was written before the implementation was studied. Only the public interface (function names,
parameters, shape of a stored order) was taken from the code. Expected values are hand-calculated literals.

{{include:docs/01_test_design.md}}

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

{{traceability_summary}}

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

![S03 — expanded suite on the original code: 6 failed, 92 passed](../evidence/screenshots/S03_expanded_failures_original.png)

![S03b — the same failures detected by CI when the expanded suite was pushed](../evidence/screenshots/S03b_ci_expanded_on_original_red.png)

{{include:docs/03_defects.md}}

![S04 — `git log --oneline --decorate`: separate fix commits and tags](../evidence/screenshots/S04_git_log_fix_commits.png)

![S05 — final suite: 98 passed](../evidence/screenshots/S05_final_all_pass.png)

{{include:docs/04_coverage.md|# 7. Coverage measurement and interpretation}}

![S06 — final coverage report (corrected code, full suite)](../evidence/screenshots/S06_final_coverage.png)

{{include:docs/05_mutation.md|# 8. Mutation experiment}}

![S14 — mutation round 1 and round 2 summaries](../evidence/screenshots/S14_mutation_summary.png)

{{include:docs/06_ci.md|# 9. Continuous integration evidence}}

![S07 — GitHub Actions run list: green → red → green](../evidence/screenshots/S07_actions_run_list.png)

![S08 — Run 1 (green): job steps and pytest output](../evidence/screenshots/S08_ci_run1_green.png)

![S09 — Run 2 (red): failing tests in the pytest step log](../evidence/screenshots/S09_ci_run2_red_log.png)

![S10 — Run 3 (green after revert)](../evidence/screenshots/S10_ci_run3_green.png)

![S11 — `coverage` artifact on the run summary page](../evidence/screenshots/S11_ci_artifact.png)

{{include:docs/07_flaky.md|# 10. Flaky-test investigation}}

![S12 — 10 shuffled runs before the repair](../evidence/screenshots/S12_flaky_before_10runs.png)

![S13 — 10 shuffled runs after the repair](../evidence/screenshots/S13_flaky_after_10runs.png)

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

{{include:evidence/troubleshooting.md}}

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

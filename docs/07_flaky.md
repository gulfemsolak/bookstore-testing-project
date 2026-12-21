# 07 — Flaky / Order-Dependent Test Investigation

Files: `flaky_demo/test_flaky_before.py`, `flaky_demo/test_flaky_after.py`, `flaky_demo/run_repeated.py`.
`flaky_demo/` is **not** part of the main suite: `pytest.ini` sets `testpaths = tests`, so neither a local
`python -m pytest` nor the CI workflow collects it. The deliberately flaky file never affects `main` or CI.

## 1. The flaky tests and their cause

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

## 2. Detection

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

![S12 — 10 shuffled runs before the repair](../evidence/screenshots/S12_flaky_before_10runs.png)

## 3. Repair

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

![S13 — 10 shuffled runs after the repair](../evidence/screenshots/S13_flaky_after_10runs.png)

## 4. Why no unstable test remains in the final suite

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

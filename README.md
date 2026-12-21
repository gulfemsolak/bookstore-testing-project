# Online Bookstore — Test Engineering Project

Systematic testing of a small Python bookstore (pricing + order lifecycle): black-box test design (EP, BVA,
decision tables, state-transition table), defect discovery and correction, coverage, a mutation experiment,
CI on GitHub Actions and a flaky-test investigation.

Authors: Gülfem Solak (230315011) and Heval Söğüt (220315060), joint project.
Repository: https://github.com/gulfemsolak/bookstore-testing-project (tags: `baseline` = untouched starter code,
`fixed` = corrected code).

## Setup (Python 3.12)

Run all commands from this directory (the one containing `requirements.txt`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Running the tests

```bash
python -m pytest -v                                                   # full suite (99 tests)
python -m pytest tests/test_starter.py -v                             # original starter tests only
python -m pytest -m "req" -v                                          # tests tagged with a requirement
python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml --cov-report=html
python tools/coverage_calc.py coverage.xml                            # statement and branch coverage separately
python tools/traceability.py                                          # regenerate docs/02_traceability.md
bash tools/run_baseline.sh                                            # starter suite on the untouched `baseline` commit
```

`pytest.ini` sets `testpaths = tests`, so the deliberately flaky demo in `flaky_demo/` is never collected by
default. It is not collected in CI either.

## Mutation experiment

```bash
python mutation/run_mutation.py --round 1          # all mutants in mutation/mutants.py
python mutation/run_mutation.py --round 2 --only M02,M14   # optional subset
```

The runner requires a clean `bookstore/` and a passing baseline. It applies one mutant at a time, runs the starter
suite and the full suite (timeout 60 s), records the killing tests, always restores the file and finally checks
`git diff --exit-code bookstore/`. Outputs: `mutation/results_round<N>.csv|.md`, `evidence/06_mutation_round<N>.txt`.

## Flaky-test demo

```bash
python flaky_demo/run_repeated.py flaky_demo/test_flaky_before.py --out evidence/10_flaky_before.txt
python flaky_demo/run_repeated.py flaky_demo/test_flaky_after.py  --out evidence/11_flaky_after.txt
python flaky_demo/run_repeated.py flaky_demo/test_flaky_before.py --seed 2027   # repeat one logged run
```

## Report and submission

```bash
python -m pip install -r requirements-report.txt   # pypandoc_binary (bundles pandoc); report build only, not needed for tests/CI
python tools/build_report.py                       # report/report.md -> report/Bookstore_Test_Report.docx
python tools/make_submission.py                    # -> ../Bookstore_Submission_230315011.zip
```

## Repository layout

| Path | Content |
|---|---|
| `bookstore/` | application under test (`pricing.py`, `orders.py`), corrected in commits D1–D3 |
| `tests/` | `test_starter.py` (unchanged), `test_pricing.py`, `test_orders.py`, `test_lifecycle.py`, `conftest.py` |
| `pytest.ini` | `testpaths = tests`, `req` marker |
| `.github/workflows/tests.yml` | CI workflow (unchanged from the starter) |
| `docs/01_test_design.md` | EP, BVA, decision tables (complete + reduced), state-transition table |
| `docs/02_traceability.md` | generated requirement → test → design-ID matrix |
| `docs/03_defects.md` | defect reports D1–D3 and test error TB1 |
| `docs/04_coverage.md` | coverage before/after, statement vs branch, interpretation |
| `docs/05_mutation.md` | mutation experiment, scores, starter vs expanded |
| `docs/06_ci.md` | workflow inspection and the three CI runs |
| `docs/07_flaky.md` | order-dependent test, repair, 10-run tables |
| `mutation/` | mutant catalogue, runner, round 1/2 results |
| `flaky_demo/` | flaky tests before/after and the repeated-run script |
| `tools/` | traceability, coverage calculator, baseline runner, report builder, submission packer |
| `evidence/` | raw terminal outputs, coverage XML/HTML, CI logs, screenshots, troubleshooting log |
| `report/` | `report.md` and the generated `Bookstore_Test_Report.docx` |

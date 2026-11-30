"""Run a test file N times, each time in a randomly shuffled test order, and record the outcome per run.

The shuffled node ids are passed to pytest on the command line. pytest runs them in that order, and the executed
order is read back from the `-v` output to confirm it. Every run's seed is logged, so any run can be repeated
exactly with `--seed`.

Usage (from the repository root):
    python flaky_demo/run_repeated.py flaky_demo/test_flaky_before.py --out evidence/10_flaky_before.txt
    python flaky_demo/run_repeated.py flaky_demo/test_flaky_after.py  --out evidence/11_flaky_after.txt
Options: --runs 10 (default), --base-seed 2026 (seed of run i = base-seed + i), --seed S (single run with seed S)
"""
import argparse
import random
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYTEST = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider"]
RESULT_RE = re.compile(r"^(\S+::(\w+)) (PASSED|FAILED|ERROR)", re.M)


def collect(test_file):
    out = subprocess.run([*PYTEST, "--collect-only", "-q", test_file], cwd=ROOT, capture_output=True,
                         text=True).stdout
    return [ln.strip() for ln in out.splitlines() if "::" in ln]


def run_once(node_ids, seed):
    order = list(node_ids)
    random.Random(seed).shuffle(order)
    res = subprocess.run([*PYTEST, "-v", *order], cwd=ROOT, capture_output=True, text=True)
    executed = RESULT_RE.findall(res.stdout)
    planned = [n.split("::")[-1] for n in order]
    actual = [name for _, name, _ in executed]
    assert actual == planned, f"pytest did not keep the requested order: {actual} != {planned}"
    failed = [name for _, name, status in executed if status != "PASSED"]
    return planned, ("PASS" if res.returncode == 0 else "FAIL"), failed


def short(name):
    return name.replace("test_", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("test_file")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--base-seed", type=int, default=2026)
    ap.add_argument("--seed", type=int, help="run a single time with this seed")
    ap.add_argument("--out", help="also write the table to this file")
    args = ap.parse_args()

    node_ids = collect(args.test_file)
    seeds = [args.seed] if args.seed is not None else [args.base_seed + i for i in range(1, args.runs + 1)]
    lines = [f"# {args.test_file}: {len(seeds)} runs with shuffled order — {time.strftime('%Y-%m-%d %H:%M:%S')}",
             f"python {sys.version.split()[0]}; tests: {', '.join(n.split('::')[-1] for n in node_ids)}", "",
             "| Run | Seed | Execution order | Result | Failed tests |", "|---|---|---|---|---|"]
    print("\n".join(lines), flush=True)
    passes = 0
    for i, seed in enumerate(seeds, 1):
        order, result, failed = run_once(node_ids, seed)
        passes += result == "PASS"
        row = (f"| {i} | {seed} | {' → '.join(short(n) for n in order)} | {result} | "
               f"{', '.join(short(n) for n in failed) or '—'} |")
        lines.append(row)
        print(row, flush=True)
    summary = f"\nSummary: {passes}/{len(seeds)} runs passed, {len(seeds) - passes}/{len(seeds)} failed."
    distinct = len({ln.split('|')[3] for ln in lines if ln.startswith('| ') and ln[2].isdigit()})
    summary += f" Distinct orders observed: {distinct}."
    lines.append(summary)
    print(summary)
    if args.out:
        (ROOT / args.out).write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()

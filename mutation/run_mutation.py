"""Mutation runner: applies one mutant at a time and runs the starter suite and the full suite against it.

Usage (from the repository root, with .venv active):
    python mutation/run_mutation.py --round 1
    python mutation/run_mutation.py --round 2 --only M05,M11     # optional subset

Outputs:
    mutation/results_round<N>.csv, mutation/results_round<N>.md, evidence/06_mutation_round<N>.txt

Safety: every mutated file is restored in a `finally` block (original bytes, then `git checkout -- <file>`),
and the script ends by checking that `git diff --exit-code bookstore/` is clean.
"""
import argparse
import csv
import os
import shutil
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mutation"))
from mutants import MUTANTS  # noqa: E402

SUITES = {"starter": ["tests/test_starter.py"], "full": ["tests"]}
TIMEOUT_S = 60
# .pyc validation uses source mtime (1 s resolution) + size, so a same-size mutant restored within the same second
# could be served from stale bytecode. Never write bytecode in the child processes and clear any existing cache.
CHILD_ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
FAILED_RE = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.M)

_log_lines = []


def log(msg=""):
    print(msg, flush=True)
    _log_lines.append(msg)


def run_suite(paths):
    """Run pytest on `paths`. Returns (outcome, killing node ids, summary line)."""
    cmd = [sys.executable, "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider", "--no-header", *paths]
    try:
        shutil.rmtree(ROOT / "bookstore" / "__pycache__", ignore_errors=True)
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=TIMEOUT_S, env=CHILD_ENV)
    except subprocess.TimeoutExpired:
        return "timeout", [], f"timeout after {TIMEOUT_S}s"
    out = res.stdout + res.stderr
    summary = next((ln.strip("= ") for ln in reversed(out.splitlines())
                    if re.search(r"\d+ (passed|failed|error)", ln)), "")
    if res.returncode == 0:
        return "survived", [], summary
    if res.returncode == 1:
        return "killed", sorted(set(FAILED_RE.findall(out))), summary
    # 2 = interrupted / collection error (e.g. mutant breaks import), 3/4 = internal / usage error
    return "error", sorted(set(FAILED_RE.findall(out))), f"pytest exit code {res.returncode}: {summary}"


def starter_covered_lines():
    """Lines executed by the starter suite on the corrected code (evidence/coverage_starter_fixed.xml)."""
    import xml.etree.ElementTree as ET  # parses a locally generated coverage report only
    xml = ROOT / "evidence" / "coverage_starter_fixed.xml"
    if not xml.exists():
        return None
    covered = set()
    for cls in ET.parse(xml).getroot().iter("class"):
        for ln in cls.iter("line"):
            if int(ln.get("hits", "0")) > 0:
                covered.add((Path(cls.get("filename")).name, int(ln.get("number"))))
    return covered


def git_clean():
    return subprocess.run(["git", "diff", "--quiet", "--exit-code", "--", "bookstore/"], cwd=ROOT).returncode == 0


def classify(outcome, mutant):
    if outcome == "survived" and mutant["equivalent"]:
        return "equivalent"
    if outcome == "error":
        return "invalid"
    return outcome


def score(rows, suite):
    k = sum(r[f"{suite}_class"] == "killed" for r in rows)
    s = sum(r[f"{suite}_class"] == "survived" for r in rows)
    return k, s, (100.0 * k / (k + s) if k + s else float("nan"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--only", default="", help="comma-separated mutant IDs (default: all)")
    args = ap.parse_args()
    mutants = [m for m in MUTANTS if not args.only or m["id"] in args.only.split(",")]

    log(f"# Mutation round {args.round} — {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log(f"python {sys.version.split()[0]}, timeout {TIMEOUT_S}s, {len(mutants)} mutants")
    if not git_clean():
        sys.exit("bookstore/ has uncommitted changes; refusing to run (baseline must be the committed code)")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True).stdout.strip()
    log(f"baseline commit: {commit}")
    for suite, paths in SUITES.items():
        outcome, failed, summary = run_suite(paths)
        log(f"baseline {suite} suite: {summary}")
        if outcome != "survived":
            sys.exit(f"baseline {suite} suite does not pass ({summary}); mutation analysis needs a green baseline")
    log()

    covered = starter_covered_lines()
    rows = []
    for m in mutants:
        path = ROOT / m["file"]
        original_bytes = path.read_bytes()
        row = dict(id=m["id"], file=m["file"], line=m["line"], operator=m["operator"],
                   original=m["original"], mutated=m["mutated"], note=m["note"])
        try:
            lines = original_bytes.decode().splitlines(keepends=True)
            target = lines[m["line"] - 1] if 0 < m["line"] <= len(lines) else ""
            if target.count(m["original"]) != 1:
                for suite in SUITES:
                    row.update({f"{suite}_class": "invalid", f"{suite}_killers": "",
                                f"{suite}_summary": f"original text occurs {target.count(m['original'])}x on line"})
            else:
                lines[m["line"] - 1] = target.replace(m["original"], m["mutated"])
                path.write_text("".join(lines))
                for suite, paths in SUITES.items():
                    outcome, killers, summary = run_suite(paths)
                    row[f"{suite}_class"] = classify(outcome, m)
                    row[f"{suite}_killers"] = " ".join(killers)
                    row[f"{suite}_summary"] = summary
        finally:
            path.write_bytes(original_bytes)
            subprocess.run(["git", "checkout", "--", m["file"]], cwd=ROOT, check=True)
        row["line_run_by_starter"] = ("?" if covered is None
                                      else "yes" if (Path(m["file"]).name, m["line"]) in covered else "no")
        row["equivalent_justification"] = m["equivalent"] or ""
        rows.append(row)
        log(f"{m['id']} {m['operator']:<10} {m['file']}:{m['line']}  `{m['original']}` -> `{m['mutated']}`")
        for suite in SUITES:
            n = len(row[f"{suite}_killers"].split()) if row[f"{suite}_killers"] else 0
            log(f"    {suite:<7}: {row[f'{suite}_class']:<10} ({row[f'{suite}_summary']}; killing tests: {n})")

    if not git_clean():
        sys.exit("ERROR: bookstore/ is not clean after the run")
    log("\ngit diff --exit-code bookstore/: clean (all mutants removed)")

    log("\n## Summary")
    for suite in SUITES:
        k, s, sc = score(rows, suite)
        counts = {c: sum(r[f"{suite}_class"] == c for r in rows) for c in
                  ("killed", "survived", "equivalent", "invalid", "timeout")}
        log(f"{suite:<7}: " + ", ".join(f"{c}={n}" for c, n in counts.items())
            + f" | mutation score = {k}/({k}+{s}) = {sc:.1f} %")

    out = ROOT / "mutation" / f"results_round{args.round}"
    with open(out.with_suffix(".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    md = [f"# Mutation results — round {args.round}", "", f"Baseline commit `{commit}`.", "",
          "| ID | Op | Location | Original → mutated | Line run by starter | Starter | Full | Killing tests (full suite) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        killers = "<br>".join(f"`{k.split('::', 1)[1]}`" for k in r["full_killers"].split()) or "—"
        md.append(f"| {r['id']} | {r['operator']} | {Path(r['file']).name}:{r['line']} | "
                  f"`{r['original']}` → `{r['mutated']}` | {r['line_run_by_starter']} | {r['starter_class']} | "
                  f"{r['full_class']} | {killers} |")
    md += ["", "| Suite | Killed | Survived (non-equivalent) | Equivalent | Invalid | Timeout | Score |",
           "|---|---|---|---|---|---|---|"]
    for suite in SUITES:
        k, s, sc = score(rows, suite)
        c = lambda x: sum(r[f"{suite}_class"] == x for r in rows)  # noqa: E731
        md.append(f"| {suite} | {k} | {s} | {c('equivalent')} | {c('invalid')} | {c('timeout')} | "
                  f"{k}/({k}+{s}) = **{sc:.1f} %** |")
    eq = [r for r in rows if r["equivalent_justification"]]
    if eq:
        md += ["", "Equivalent-mutant justifications:", ""]
        md += [f"- **{r['id']}**: {r['equivalent_justification']}" for r in eq]
    out.with_suffix(".md").write_text("\n".join(md) + "\n")
    ev = ROOT / "evidence" / f"06_mutation_round{args.round}.txt"
    ev.write_text("\n".join(_log_lines) + "\n")
    print(f"\nwrote {out.with_suffix('.csv').relative_to(ROOT)}, {out.with_suffix('.md').relative_to(ROOT)}, "
          f"{ev.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

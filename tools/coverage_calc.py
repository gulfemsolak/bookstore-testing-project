"""Compute statement and branch coverage separately from one or more Cobertura `coverage.xml` files.

    statement coverage = lines-covered    / lines-valid
    branch coverage    = branches-covered / branches-valid
    combined ("Cover" column of `--cov-report=term`) =
        (covered statements + covered branches) / (statements + branches)

Usage:  python tools/coverage_calc.py evidence/coverage_baseline_original.xml evidence/coverage_final.xml ...
"""
import re
import sys
import xml.etree.ElementTree as ET  # only parses coverage.xml files generated locally by pytest-cov


def pct(num, den):
    return 100.0 * num / den if den else 100.0


def file_counts(cls):
    """Per-file counts from <line> elements (branch lines carry condition-coverage="50% (1/2)")."""
    lines = cls.findall("./lines/line")
    stmts = len(lines)
    covered = sum(1 for ln in lines if int(ln.get("hits", "0")) > 0)
    br_valid = br_cov = 0
    for ln in lines:
        if ln.get("branch") == "true":
            m = re.search(r"\((\d+)/(\d+)\)", ln.get("condition-coverage", ""))
            if m:
                br_cov += int(m.group(1))
                br_valid += int(m.group(2))
    return stmts, covered, br_valid, br_cov


def report(path):
    root = ET.parse(path).getroot()
    lv, lc = int(root.get("lines-valid")), int(root.get("lines-covered"))
    bv, bc = int(root.get("branches-valid")), int(root.get("branches-covered"))
    print(f"== {path}")
    print(f"{'file':<24}{'stmts':>6}{'cov':>5}{'stmt%':>8}{'branches':>10}{'cov':>5}{'branch%':>9}{'combined%':>11}")
    for cls in root.iter("class"):
        s, c, b, bcov = file_counts(cls)
        print(f"{cls.get('filename'):<24}{s:>6}{c:>5}{pct(c, s):>7.1f}%{b:>10}{bcov:>5}{pct(bcov, b):>8.1f}%"
              f"{pct(c + bcov, s + b):>10.1f}%")
    print(f"{'TOTAL':<24}{lv:>6}{lc:>5}{pct(lc, lv):>7.1f}%{bv:>10}{bc:>5}{pct(bc, bv):>8.1f}%"
          f"{pct(lc + bc, lv + bv):>10.1f}%")
    print(f"  statement coverage = {lc}/{lv} = {pct(lc, lv):.2f} %")
    print(f"  branch coverage    = {bc}/{bv} = {pct(bc, bv):.2f} %")
    print(f"  combined (term 'Cover') = ({lc} + {bc}) / ({lv} + {bv}) = {pct(lc + bc, lv + bv):.2f} %")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        report(p)

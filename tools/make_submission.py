"""Create the single submission ZIP: ../Bookstore_Submission_<StudentID>.zip (next to the repository folder).

File selection = `git ls-files --cached --others --exclude-standard`, i.e. every tracked file plus new files that
.gitignore does not exclude (so .venv, caches, .coverage, root coverage.xml/htmlcov are left out automatically),
followed by an explicit safety filter against virtual environments, caches, VCS data and credentials.
The ZIP contains one top-level folder `bookstore_project/`. Its contents are listed and checked after writing.

Usage: python tools/make_submission.py [--student-id 230315011]
"""
import argparse
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
EXCLUDED_PARTS = {".venv", "venv", "__pycache__", ".pytest_cache", ".git", ".mypy_cache", ".idea", ".vscode"}
EXCLUDED_NAMES = {".coverage", ".DS_Store", ".env", "credentials.json", "id_rsa", "reference.docx"}
EXCLUDED_SUFFIXES = {".pyc", ".pem", ".key", ".tmp"}
REQUIRED = [".github/workflows/tests.yml", "requirements.txt", "README.md", "pytest.ini", "bookstore/pricing.py",
            "bookstore/orders.py", "tests/test_starter.py", "tests/test_pricing.py", "tests/test_orders.py",
            "tests/test_lifecycle.py", "tests/conftest.py", "docs/01_test_design.md", "docs/02_traceability.md",
            "docs/03_defects.md", "docs/04_coverage.md", "docs/05_mutation.md", "docs/06_ci.md", "docs/07_flaky.md",
            "mutation/mutants.py", "mutation/run_mutation.py", "mutation/results_round1.csv",
            "mutation/results_round2.csv", "flaky_demo/test_flaky_before.py", "flaky_demo/test_flaky_after.py",
            "flaky_demo/run_repeated.py", "evidence/troubleshooting.md", "evidence/htmlcov/index.html",
            "report/Bookstore_Test_Report.docx"]


def excluded(rel):
    p = PurePosixPath(rel)
    return (any(part in EXCLUDED_PARTS for part in p.parts) or p.name in EXCLUDED_NAMES
            or p.suffix in EXCLUDED_SUFFIXES or (len(p.parts) == 1 and p.name in {"coverage.xml"})
            or p.parts[0] == "htmlcov" or p.name.startswith("~$"))  # ~$*: Office lock files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--student-id", default="230315011")
    args = ap.parse_args()
    files = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.splitlines()
    files = sorted(f for f in files if (ROOT / f).is_file() and not excluded(f))
    out = ROOT.parent / f"Bookstore_Submission_{args.student_id}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(ROOT / f, f"bookstore_project/{f}")

    with zipfile.ZipFile(out) as z:
        names = [n.split("/", 1)[1] for n in z.namelist()]
    for n in names:
        print(n)
    bad = [n for n in names if excluded(n)]
    missing = [r for r in REQUIRED if r not in names]
    print(f"\n{out.name}: {len(names)} files, {out.stat().st_size / 1024:.0f} KiB")
    print(f"excluded-pattern files inside ZIP: {bad or 'none'}")
    print(f"required files missing: {missing or 'none'}")
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.exit(main())

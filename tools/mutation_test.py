"""Controlled mutation experiment (Phase B).

Applies ONE single-change mutant at a time to the corrected implementation,
runs a test suite, records the outcome and always restores the original file.

Usage (from bookstore_project/):
    python tools/mutation_test.py starter    -> tests/test_starter.py only
    python tools/mutation_test.py expanded   -> whole tests/ directory
Writes evidence/mutation_<suite>.csv and prints a log.
"""
import csv
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

SUITES = {
    "starter": ["tests/test_starter.py"],
    "expanded": ["tests"],
}

# id, file, line, original, mutated, operator, equivalence justification
MUTANTS = [
    ("M01", "bookstore/pricing.py", 2,  "subtotal < 0", "subtotal <= 0", "ROR", ""),
    ("M02", "bookstore/pricing.py", 4,  "subtotal >= 10000", "subtotal > 10000", "ROR", ""),
    ("M03", "bookstore/pricing.py", 4,  "premium and subtotal", "premium or subtotal", "LCR (Boolean)", ""),
    ("M04", "bookstore/pricing.py", 5,  "return 15", "return 20", "CRP (constant)", ""),
    ("M05", "bookstore/pricing.py", 9,  "return 5", "return 0", "CRP (constant)", ""),
    ("M06", "bookstore/pricing.py", 14, "subtotal < 0", "subtotal < -1", "CRP (constant)", ""),
    ("M07", "bookstore/pricing.py", 16, "subtotal >= 15000", "subtotal > 15000", "ROR", ""),
    ("M08", "bookstore/pricing.py", 19, "return 500", "return 1000", "CRP (constant)", ""),
    ("M09", "bookstore/pricing.py", 20, "if express:", "if not express:", "Boolean negation", ""),
    ("M10", "bookstore/pricing.py", 26, "// 100", "/ 100", "AOR", ""),
    ("M11", "bookstore/pricing.py", 27, "subtotal - discount", "subtotal + discount", "AOR", ""),
    ("M12", "bookstore/orders.py", 12, "quantity <= 0", "quantity < 1", "ROR + constant",
     "Quantities are integers (brief section 4), so q <= 0 and q < 1 accept exactly the same inputs."),
    ("M13", "bookstore/orders.py", 12, "quantity <= 0", "quantity < 0", "ROR", ""),
    ("M14", "bookstore/orders.py", 12, "unit_price <= 0", "unit_price < 0", "ROR", ""),
    ("M15", "bookstore/orders.py", 14, "quantity > self.stock[sku]", "quantity >= self.stock[sku]", "ROR", ""),
    ("M16", "bookstore/orders.py", 17, "self.stock[sku] -= quantity", "self.stock[sku] += quantity", "AOR", ""),
    ("M17", "bookstore/orders.py", 16, "premium, coupon, express)", "premium, coupon, False)", "Boolean constant", ""),
    ("M18", "bookstore/orders.py", 24, "!= 'PLACED'", "== 'PLACED'", "ROR", ""),
    ("M19", "bookstore/orders.py", 30, "!= 'PLACED'", "!= 'CANCELLED'", "CRP (constant)", ""),
    ("M20", "bookstore/orders.py", 32, "+= order['quantity']", "-= order['quantity']", "AOR", ""),
    # Round 2: probing mutants aimed at code that round 1 killed with only one test
    ("M21", "bookstore/pricing.py", 6,  "if premium:", "if True:", "Boolean constant", ""),
    ("M22", "bookstore/orders.py", 12, "unit_price <= 0", "unit_price <= 1", "CRP (constant)", ""),
    ("M23", "bookstore/orders.py", 12, "quantity <= 0", "quantity <= 1", "CRP (constant)", ""),
    ("M24", "bookstore/orders.py", 16, "premium, coupon, express)", "premium, False, express)", "Boolean constant", ""),
    ("M25", "bookstore/orders.py", 16, "(quantity * unit_price, premium", "(quantity * unit_price, False", "Boolean constant", ""),
    ("M26", "bookstore/orders.py", 32, "+= order['quantity']", "= order['quantity']", "AOR (assignment)", ""),
    ("M27", "bookstore/pricing.py", 27, "shipping_fee(subtotal,", "shipping_fee(subtotal - discount,", "AOR (insertion)", ""),
    ("M28", "bookstore/pricing.py", 18, "if premium:", "if not premium:", "Boolean negation", ""),
]

# Never write .pyc files: a mutant and the original can have the same size and
# timestamp, so Python could otherwise reuse the mutant's bytecode after restore.
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")


def clear_bytecode():
    for d in ROOT.rglob("__pycache__"):
        if ".venv" not in d.parts:
            shutil.rmtree(d, ignore_errors=True)


def read_raw(path):
    with open(path, encoding="utf-8", newline="") as fh:      # keep LF/CRLF exactly
        return fh.read()


def write_raw(path, text):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def run_suite(paths, timeout=60):
    clear_bytecode()
    cmd = [sys.executable, "-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider", *paths]
    try:
        proc = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout", [], ""
    out = proc.stdout + proc.stderr
    failed = sorted(set(re.findall(r"^FAILED (\S+)", out, re.M)))
    if proc.returncode == 0:
        return "passed", failed, out
    if proc.returncode == 1:
        return "failed", failed, out
    return "error", failed, out          # collection / syntax / import error


def main():
    suite = sys.argv[1] if len(sys.argv) > 1 else "expanded"
    paths = SUITES[suite]
    status, _, out = run_suite(paths)
    if status != "passed":
        sys.exit(f"Baseline suite '{suite}' does not pass on the current code:\n{out}")
    rows = []
    for mid, fname, line, orig, mut, op, eq_note in MUTANTS:
        path = ROOT / fname
        original_text = read_raw(path)
        lines = original_text.splitlines(keepends=True)
        assert lines[line - 1].count(orig) == 1, f"{mid}: '{orig}' not found once on line {line}"
        lines[line - 1] = lines[line - 1].replace(orig, mut)
        try:
            write_raw(path, "".join(lines))
            status, failed, out = run_suite(paths)
        finally:
            write_raw(path, original_text)          # always restore the baseline
        if status == "failed":
            outcome, cls = "tests failed", "killed"
        elif status == "timeout":
            outcome, cls = "timeout", "timeout"
        elif status == "error":
            outcome, cls = "collection error", "invalid"
        else:
            outcome = "all tests passed"
            cls = "equivalent" if eq_note else "survived"
        killers = "; ".join(f.split("::", 1)[1] if "::" in f else f for f in failed)
        rows.append({"suite": suite, "mutant": mid, "file": fname, "line": line,
                     "original": orig, "mutated": mut, "operator": op,
                     "outcome": outcome, "classification": cls,
                     "killing_tests": killers, "n_killing": len(failed),
                     "equivalence_justification": eq_note})
        print(f"{mid:4} {fname}:{line:<3} {orig!r:32} -> {mut!r:34} {cls:10} ({len(failed)} failing tests)")

    killed = sum(r["classification"] == "killed" for r in rows)
    survived = sum(r["classification"] == "survived" for r in rows)
    excluded = {c: sum(r["classification"] == c for r in rows)
                for c in ("equivalent", "invalid", "timeout")}
    score = 100 * killed / (killed + survived) if killed + survived else 0.0
    print(f"\nSuite={suite}  mutants={len(rows)}  killed={killed}  survived={survived}  "
          f"excluded={excluded}  mutation score={killed}/{killed + survived} = {score:.1f}%")
    r1 = [r for r in rows if int(r["mutant"][1:]) <= 20]
    k1 = sum(r["classification"] == "killed" for r in r1)
    s1 = sum(r["classification"] == "survived" for r in r1)
    print(f"Round 1 only (M01-M20): killed={k1} survived={s1}  score={k1}/{k1 + s1} = "
          f"{100 * k1 / (k1 + s1) if k1 + s1 else 0:.1f}%")
    out_csv = ROOT / "evidence" / f"mutation_{suite}.csv"
    out_csv.parent.mkdir(exist_ok=True)
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {out_csv.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
"""Scan part modules for question tuples and validate every sanity pair.

Run:  python3 scripts/gen/scan_sanity.py [module-name ...]
Finds W<n>_questions and M<n>_questions lists (and WEEKS_1_4 lists) and
reports each sanity (stdin, expected) pair whose solver output differs.
"""

import importlib
import io
import os
import re
import sys
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def run(fn, stdin_text):
    out, err = io.StringIO(), io.StringIO()
    saved = sys.stdin
    sys.stdin = io.StringIO(stdin_text)
    try:
        with redirect_stderr(err), redirect_stdout(out):
            fn()
    finally:
        sys.stdin = saved
    if err.getvalue().strip():
        return "STDERR:" + err.getvalue()
    return out.getvalue().rstrip("\n")


def scan(modname):
    try:
        mod = importlib.import_module(modname)
    except Exception as e:  # noqa: BLE001
        print("[%s] import failed: %r" % (modname, e))
        return False
    found = 0
    bad = 0
    tables = []
    for attr in dir(mod):
        if re.fullmatch(r"[MW]\d+_questions", attr):
            tables.append((attr, getattr(mod, attr)))
        elif attr == "WEEKS_1_4":
            for spec in getattr(mod, attr):
                tables.append(("W%d" % spec["order"], spec["questions"]))
    for tname, questions in tables:
        for spec in questions:
            title, solver = spec[0], spec[2]
            expect = spec[4]
            if expect is None:
                continue
            stdin_text, expected = expect
            if isinstance(stdin_text, list):
                stdin_text = "\n".join(stdin_text)
            found += 1
            try:
                got = run(solver, stdin_text.rstrip("\n"))
            except Exception as e:  # noqa: BLE001
                got = "EXC: %s: %s" % (type(e).__name__, e)
            if got != expected.rstrip("\n"):
                bad += 1
                print("[%s/%s] %s\n  expected: %r\n  got     : %r" % (modname, tname, title, expected, got))
    print("[%s] checked %d sanity pairs, %d bad" % (modname, found, bad))
    return found > 0 and bad == 0


if __name__ == "__main__":
    names = sys.argv[1:] or [
        "placement_part1", "placement_part2", "placement_part3",
        "advanced_part1", "advanced_part2", "third_year",
    ]
    results = [scan(n) for n in names]
    sys.exit(0 if all(results) else 1)

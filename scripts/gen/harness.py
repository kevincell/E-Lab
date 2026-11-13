"""Question-bank generation harness.

Every question is defined with a *reference solver* (a small Python function
that reads stdin and writes stdout, exactly like a student's program). Test
cases are derived by running the solver, so generated `expected_output` values
stay consistent with its printed formats. This is not an independent proof of
correctness: handwritten sanity assertions and semantic edge checks are required.

Usage (run on the host, no Django needed):
    python3 scripts/gen/validate_banks.py
"""

import io
import json
import os
import sys
from contextlib import redirect_stdout, redirect_stderr


def run_solver(fn, stdin_text):
    """Run a reference solver against `stdin_text` and capture its stdout."""
    out = io.StringIO()
    err = io.StringIO()
    saved = sys.stdin
    sys.stdin = io.StringIO(stdin_text)
    try:
        with redirect_stderr(err), redirect_stdout(out):
            fn()
    finally:
        sys.stdin = saved
    if err.getvalue().strip():
        raise RuntimeError("solver wrote to stderr: %r" % err.getvalue())
    return out.getvalue()


C_STARTER = (
    "#include <stdio.h>\n\nint main(void)\n{\n"
    "    /* Read from stdin. Do not print prompts unless required. */\n"
    "    return 0;\n}"
)


class Q:
    """One question definition."""

    def __init__(
        self,
        title,
        topic,
        difficulty,
        level_range,
        description_format="fmt-simple",
        description=None,
        solve=None,
        cases=None,
        starter=None,
        time_limit=2.0,
        mandatory=False,
        expect=None,
        level=None,
    ):
        self.title = title
        self.topic = topic
        self.difficulty = difficulty
        self.level_range = level_range
        self.solve = solve
        self.cases = [c if isinstance(c, str) else "\n".join(map(str, c)) for c in cases]
        self.starter = starter or C_STARTER
        self.time_limit = time_limit
        self.mandatory = mandatory
        self.expect = expect  # optional (stdin, expected) sanity assertion
        self.level = level
        self.description = description

    def build(self, question_id, csv_level, topic_default):
        cases = []
        for raw in self.cases:
            out = run_solver(self.solve, raw)
            cases.append({"input": raw, "expected_output": out, "is_sample": False})
        if cases:
            cases[0]["is_sample"] = True
        if self.expect is not None:
            stdin_text, expected = self.expect
            stdin_text = "\n".join(stdin_text) if isinstance(stdin_text, list) else stdin_text
            got = run_solver(self.solve, stdin_text)
            got = got.rstrip("\n")
            expected = expected.rstrip("\n")
            if got != expected:
                raise AssertionError(
                    "sanity check failed for %s:\nexpected %r\ngot %r" % (self.title, expected, got)
                )
            if not any(c["input"].rstrip("\n") == stdin_text.rstrip("\n") for c in cases):
                # The independent fixture must also be judged, not merely
                # checked during generation and then omitted from the bank.
                cases.append({"input": stdin_text, "expected_output": expected + "\n" if expected else "", "is_sample": False})
        if not cases or not any(not c["is_sample"] for c in cases):
            raise AssertionError("Both public and distinct hidden tests are required for " + self.title)
        # Difficulty is a programmatic fact; keep it consistent with the label.
        diff = self.difficulty
        return {
            "question_id": question_id,
            "title": self.title,
            "topic": self.topic or topic_default,
            "level": self.level or csv_level,
            "level_range": self.level_range,
            "difficulty": diff,
            "description": self.description,
            "starter_code": self.starter,
            "time_limit": self.time_limit,
            "memory_limit_kb": 128000,
            "max_score": 1,
            "is_active": True,
            "is_mandatory": self.mandatory,
            "allow_multiple_languages": True,
            "test_cases": cases,
        }


def make_bank(category, modules, questions_per_module):
    """modules: list of dicts with module/module_order/description/topic/questions."""
    bank = {"category": category, "modules": []}
    for index, spec in enumerate(modules, start=1):
        topic_default = spec["topic"]
        built = []
        for i, q in enumerate(spec["questions"], start=1):
            qid = "%s-W%02d-Q%02d" % ("".join(w[0] for w in category.split("-")).upper(), spec["module_order"], i)
            built.append(q.build(qid, spec.get("csv_level", spec["module_order"]), topic_default))
        bank["modules"].append(
            {
                "module": spec["module"],
                "module_order": spec["module_order"],
                "description": spec["description"],
                "topic": spec["topic"],
                "questions": built,
            }
        )
    return bank


def write_bank(path, bank):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(bank, f, indent=1)
        f.write("\n")
    print("wrote %s (%d modules, %d questions)" % (
        path,
        len(bank["modules"]),
        sum(len(m["questions"]) for m in bank["modules"]),
    ))


def verify_bank(bank):
    """Re-run every test case against its solver; raise if anything drifts."""
    for mod in bank["modules"]:
        for q in mod["questions"]:
            solver = None
            for spec in mod["_specs"]:
                if spec.title == q["title"]:
                    solver = spec.solve
                    break
            for tc in q["test_cases"]:
                got = run_solver(solver, tc["input"])
                if got != tc["expected_output"]:
                    raise AssertionError(
                        "drift in %s: %r != %r" % (q["title"], got, tc["expected_output"])
                    )

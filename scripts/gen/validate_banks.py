"""Validate all shipped banks without Django, a database or live LLM services.

Checks deterministic rebuilds and schema/pool invariants, then runs the
independent semantic assertions. Rebuild agreement alone is not correctness.
Run: python3 scripts/gen/validate_banks.py
"""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from scripts.gen import build_advanced, build_dbms, build_placement, build_third_year, test_bank_semantics  # noqa: E402
from scripts.gen.scan_sanity import scan  # noqa: E402


BUILDERS = (
    ("placement_training_questions.json", build_placement, 11, 109),
    ("advanced_placement_training_questions.json", build_advanced, 10, 80),
    ("third_year_training_questions.json", build_third_year, 6, 30),
    ("dbms_questions.json", build_dbms, 3, 36),
)


def validate_bank(filename, builder, module_count, question_count):
    bank = json.loads((ROOT / "data" / filename).read_text())
    rebuilt = builder.assemble()
    if bank != rebuilt:
        raise AssertionError(f"{filename} differs from its reference rebuild; rerun {builder.__name__}.")
    modules = bank["modules"]
    assert len(modules) == module_count, filename
    assert sum(len(m["questions"]) for m in modules) == question_count, filename
    assert len({m["module_order"] for m in modules}) == len(modules), filename
    identities = set()
    fingerprints = set()
    tests = 0
    for module in modules:
        assert module["module"].strip() and module["topic"].strip(), filename
        questions = module["questions"]
        assert sum(q["is_mandatory"] for q in questions) == 1, module["module"]
        assert len({q["title"] for q in questions}) == len(questions), module["module"]
        if bank["category"] == "dbms_sql":
            assert set(Counter(q["difficulty"] for q in questions)) == {"easy", "medium", "hard"}, module["module"]
        for question in questions:
            title = question["title"]
            assert question["question_id"] not in identities, title
            identities.add(question["question_id"])
            assert question["topic"] == module["topic"], title
            assert question["level_range"].lower() == question["difficulty"], title
            assert question["description"].strip(), title
            assert question["time_limit"] > 0 and question["memory_limit_kb"] > 0, title
            cases = question["test_cases"]
            assert any(c["is_sample"] for c in cases), title
            assert any(not c["is_sample"] for c in cases), title
            assert len({c["input"].rstrip("\n") for c in cases}) >= 2, title
            for case in cases:
                assert isinstance(case["input"], str) and isinstance(case["expected_output"], str), title
                assert isinstance(case["is_sample"], bool), title
            fingerprint = json.dumps([question["description"], cases], sort_keys=True)
            assert fingerprint not in fingerprints, f"Duplicate task: {title}"
            fingerprints.add(fingerprint)
            tests += len(cases)
    print(f"{filename}: {len(modules)} modules, {question_count} questions, {tests} tests; rebuild and invariants passed")


def main():
    for spec in BUILDERS:
        validate_bank(*spec)
    scans = [scan(name) for name in (
        "placement_part1", "placement_part2", "placement_part3", "advanced_part1", "advanced_part2", "third_year",
    )]
    assert all(scans), "A handwritten sanity assertion failed."
    result = unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(test_bank_semantics))
    if not result.wasSuccessful():
        raise SystemExit(1)
    edges = sum(len(cases) for cases in test_bank_semantics.THIRD_YEAR_EDGES.values())
    print(f"All banks validated, including {edges} handwritten subject edges and 72 SQL edge/empty expectations.")


if __name__ == "__main__":
    main()

"""Build data/placement_training_questions.json from the per-week definitions.

Run:  python3 scripts/gen/build_placement.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from harness import Q, write_bank  # noqa: E402
from placement_part1 import WEEKS_1_4  # noqa: E402
from placement_part2 import (W5_questions, W5_descriptions, W6_questions, W6_descriptions,  # noqa: E402
                             W7_questions, W7_descriptions, W8_questions, W8_descriptions)
from placement_part3 import (W9_questions, W9_descriptions, W10_questions, W10_descriptions,  # noqa: E402
                             W11_questions, W11_descriptions)

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root

EXTRA_WEEK_SPECS = [
    (5, "Week 5: Strings and Pointers", "String Manipulation and Text Parsing",
     "Strings as arrays, standard-library helpers and text parsing classes of problems."),
    (6, "Week 6: Language Deep Dive and STL", "Collections, Sets, Maps",
     "Sets, maps, frequency patterns and clean, library-driven code."),
    (7, "Week 7: Structures and Recursion", "Records/Structures and Recursive Functions",
     "Struct-style records and the classic recursive patterns."),
    (8, "Week 8: Searching and Sorting", "Linear and Binary Search, Sorting",
     "Search positions, sorting orders and merge logic."),
]


def build_generic(week, title_name, topic, desc, questions, descriptions):
    out = []
    mandatory_at = len(questions) // 2  # exactly one showcase question per module
    levelranges = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
    for i, spec in enumerate(questions, start=1):
        title, difficulty, solver, cases, expect = spec[0], spec[1], spec[2], spec[3], spec[4]
        q = Q(
            title=title,
            topic=topic,
            difficulty=difficulty,
            level_range=levelranges[difficulty],
            description=descriptions[title],
            solve=solver,
            cases=cases,
            expect=expect,
            mandatory=(i - 1 == mandatory_at),
        )
        qid = "PT-W%02d-%02d" % (week, i)
        out.append(q.build(qid, week, topic))
    return {
        "module": title_name,
        "module_order": week,
        "topic": topic,
        "description": desc,
        "questions": out,
    }


def repos_part1():
    """Convert part1 (solvers + questions tuples) into the generic shape."""
    modules = []
    for spec in WEEKS_1_4:
        mods = build_generic(spec["order"], spec["name"], spec["topic"], spec["description"],
                             spec["questions"], spec["descriptions"])
        modules.append(mods)
    return modules


def assemble():
    modules = repos_part1()
    extra_topics = {week: (name, topic, desc) for week, name, topic, desc in EXTRA_WEEK_SPECS}
    week_tables = [
        (5, W5_questions, W5_descriptions),
        (6, W6_questions, W6_descriptions),
        (7, W7_questions, W7_descriptions),
        (8, W8_questions, W8_descriptions),
        (9, W9_questions, W9_descriptions),
        (10, W10_questions, W10_descriptions),
        (11, W11_questions, W11_descriptions),
    ]
    for week, questions, descriptions in week_tables:
        name, topic, desc = extra_topics.get(week, (None, None, None))
        modules.append(build_generic(
            week,
            ("Week %d: Data Structure Practice" % week) if name is None else name,
            topic or "Stacks, Queues and Lists",
            desc or "Simulations with stacks, queues and lists.",
            questions,
            descriptions,
        ))
    return {"category": "placement_training", "modules": modules}


def main():
    bank = assemble()
    write_bank(os.path.join(BASE, "data", "placement_training_questions.json"), bank)


if __name__ == "__main__":
    main()

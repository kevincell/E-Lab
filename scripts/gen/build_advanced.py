"""Build data/advanced_placement_training_questions.json from the week files.

Run:  python3 scripts/gen/build_advanced.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from harness import Q, write_bank  # noqa: E402
from advanced_part1 import (W1_questions, W1_desc, W2_questions, W2_desc, W3_questions, W3_desc,  # noqa: E402
                            W4_questions, W4_desc, W5_questions, W5_desc)
from advanced_part2 import (W6_questions, W6_desc, W7_questions, W7_desc, W8_questions, W8_desc,  # noqa: E402
                            W9_questions, W9_desc, W10_questions, W10_desc)

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # repo root

ADVANCED_WEEK_SPECS = [
    (1, "Week 1: Complexity Analysis", "Complexity Analysis and Growth",
     "Growth classes, loop analysis and the classic complexity exponentials."),
    (2, "Week 2: Arrays and Strings — Sliding Windows", "Arrays, Strings and Sliding Windows",
     "Prefix sums, two-pointer windows and the classic array/string invariants."),
    (3, "Week 3: Recursion and Backtracking", "Recursion and Backtracking",
     "Generating functionally: subsets, orderings, countable structures."),
    (4, "Week 4: Linked Lists, Stacks and Queues", "Linked Lists, Stacks and Queues",
     "Pointer manipulation, stack invariants and histogram problems."),
    (5, "Week 5: Binary Trees and BST", "Binary Trees and BST",
     "Traversals, parent-array representations and BST insertion."),
    (6, "Week 6: Graphs and Heaps", "Graphs and Heaps",
     "BFS/DFS, components, bipartiteness, shortest paths and heap selection."),
    (7, "Week 7: Hashing and Searching", "Hashing and Searching",
     "Hash-map run patterns and binary-search verdicts."),
    (8, "Week 8: Sorting, Greedy and Dynamic Programming", "Dynamic Programming and Greedy Algorithms",
     "Classic DP and greedy scheduling tables."),
    (9, "Week 9: OOP and Low-Level Design", "Object-Oriented Programming and Design",
     "Stdin-simulated class designs tested end to end."),
    (10, "Week 10: Operating Systems Fundamentals", "Operating Systems Fundamentals",
     "Scheduling simulations and page-replacement counts."),
]


def build_module(spec, questions, descriptions):
    week, name, topic, desc = spec
    out = []
    mandatory_at = len(questions) // 2  # exactly one showcase question per module
    levelranges = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
    for i, entry in enumerate(questions, start=1):
        title, difficulty, solver, cases, expect = entry[0], entry[1], entry[2], entry[3], entry[4]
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
        qid = "ADV-W%02d-%02d" % (week, i)
        out.append(q.build(qid, week, topic))
    return {
        "module": name,
        "module_order": week,
        "topic": topic,
        "description": desc,
        "questions": out,
    }


def assemble():
    tables = [
        (W1_questions, W1_desc), (W2_questions, W2_desc), (W3_questions, W3_desc),
        (W4_questions, W4_desc), (W5_questions, W5_desc), (W6_questions, W6_desc),
        (W7_questions, W7_desc), (W8_questions, W8_desc), (W9_questions, W9_desc),
        (W10_questions, W10_desc),
    ]
    spec_module = []
    for i, (questions, descriptions) in enumerate(tables):
        spec_module.append(build_module(ADVANCED_WEEK_SPECS[i], questions, descriptions))
    return {"category": "advanced_placement_training", "modules": spec_module}


def main():
    bank = assemble()
    write_bank(os.path.join(BASE, "data", "advanced_placement_training_questions.json"), bank)


if __name__ == "__main__":
    main()

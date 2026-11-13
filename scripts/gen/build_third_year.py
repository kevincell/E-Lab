"""Build data/third_year_training_questions.json from third_year.py.

Run:  python3 scripts/gen/build_third_year.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from harness import Q, write_bank  # noqa: E402
from third_year import (  # noqa: E402
    M21_questions, M21_desc,
    M22_questions, M22_desc,
    M23_questions, M23_desc,
    M24_questions, M24_desc,
    M25_questions, M25_desc,
    M26_questions, M26_desc,
)

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

THIRD_YEAR_MODULES = [
    (21, "Compiler Design", "Compiler Design",
     "Lexical analysis, parsing and expression evaluation foundations."),
    (22, "Computer Networks", "Computer Networks",
     "Error detection, framing and transport protocol reasoning."),
    (23, "Software Engineering", "Software Engineering",
     "Quality and estimation metrics used in software projects."),
    (24, "Database Management Systems", "Database Management Systems",
     "Integrity, joins, concurrency control and query-oriented thinking."),
    (25, "Artificial Intelligence", "Artificial Intelligence",
     "Search heuristics, game reasoning and probabilistic inference."),
    (26, "Machine Learning", "Machine Learning",
     "Regression, classification and clustering fundamentals."),
]


def build_module(spec, questions, descriptions):
    order, name, topic, desc = spec
    out = []
    mandatory_at = len(questions) // 2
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
        qid = "TY-M%02d-%02d" % (order, i)
        out.append(q.build(qid, order, topic))
    return {
        "module": name,
        "module_order": order,
        "topic": topic,
        "description": desc,
        "questions": out,
    }


def assemble():
    tables = [
        (M21_questions, M21_desc),
        (M22_questions, M22_desc),
        (M23_questions, M23_desc),
        (M24_questions, M24_desc),
        (M25_questions, M25_desc),
        (M26_questions, M26_desc),
    ]
    modules = [build_module(THIRD_YEAR_MODULES[i], q, d) for i, (q, d) in enumerate(tables)]
    return {"category": "third_year_training", "modules": modules}


def main():
    bank = assemble()
    write_bank(os.path.join(BASE, "data", "third_year_training_questions.json"), bank)


if __name__ == "__main__":
    main()

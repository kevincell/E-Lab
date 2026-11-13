"""Independent, handwritten expectations; never obtain goldens from the solver.

Run with `python3 -m unittest scripts.gen.test_bank_semantics` or validate_banks.py.
These assertions complement (not replace) solution/test consistency checks.
"""
import unittest

from scripts.gen import build_dbms, third_year
from scripts.gen.harness import run_solver


# Each of the 30 subject questions has at least one independently calculated
# edge expectation. Inputs here intentionally cover more than the public sample.
THIRD_YEAR_EDGES = {
    "Infix Expression Evaluator": [
        ("10/3+1", "4"), ("8/2/2", "2"), ("42", "42"),
        ("9-12*3+7", "-20"), ("1000-999/2", "501"),
        ("9007199254740993/1", "9007199254740993"),
    ],
    "Postfix Expression Value": [
        ("2 9 - 3 /", "-2"), ("2 9 - 3 / 2 *", "-4"),
        ("9007199254740993 1 /", "9007199254740993"),
    ],
    "Lexer: Words and Numbers": [("x1 003 -7 0", "2 2"), ("123", "0 1")],
    "DFA Acceptance Verdict": [("01", "Accept"), ("10101", "Accept"), ("010", "Reject"), ("0", "Reject")],
    "Unique Parse Tree Count": [("1", "1"), ("15", "9694845")],
    "Hamming Distance Between Codewords": [("01010\n10101", "5"), ("1\n1", "0")],
    "Parity Check Verdict": [("1111", "Even"), ("0", "Even")],
    "One's Complement Checksum": [
        ("65535", "0"), ("65535 65535", "0"), ("65534 1", "0"),
        ("65535 1", "65534"), ("40000 40000", "51070"),
        ("65535 65535 1", "65534"), ("0 0", "65535"), ("", "65535"),
    ],
    "Sliding Window Protocol Rounds": [("0 1 5", "0 0"), ("13 4 2", "4 8")],
    "Frame Bit Stuffing": [("1111111111", "111110111110"), ("01111110", "011111010")],
    "Cyclomatic Complexity": [("1 0", "1"), ("8 10", "4")],
    "Decision Count in Pseudocode": [("3\n\nif x then\nfor i do", "3"), ("0", "1")],
    "Effort by COCOMO (Organic)": [("1", "2.40"), ("10", "26.93")],
    "Aggregate Defect Density": [("1\n0 0", "Undefined"), ("3\n1 1\n1 1\n8 2", "0.40")],
    "Function Point Adjustment": [("100 " + " ".join(["1"] * 14), "79.0")],
    "Deduplicate by Primary Key": [("3\n01 a\n1 b\n2 c", "01 a\n2 c"), ("0", "")],
    "Inner Join Cardinality": [("3\n1 a\n1 b\n1 c\n2\n1 x\n1 y", "6"), ("0\n0", "0")],
    "Two-Phase Lock Verdicts": [
        ("5\n1 R x\n2 R x\n1 W x\n2 R y\n2 W y", "GRANTED\nGRANTED\nWAIT\nGRANTED\nGRANTED"),
    ],
    "Range Count via Sorted Index": [("3\n1 2 3\n2\n5 0\n2 2", "0 1")],
    "Grouped Grade Report": [("3\nbob 0\nann 11\nann 10", "ann 2 10\nbob 1 0")],
    "Vacuum World Action Count": [("1", "1"), ("0", "0"), ("1000", "4")],
    "A* Manhattan Heuristic": [("-1 -2 2 2", "7")],
    "K-Nearest Neighbours Verdict": [
        ("1 2\n1 0 1\n-1 0 0\n0 0", "0"),
        ("2 2\n0 0 0\n1 1 1\n0 0", "0"),
        ("3 3\n0 0 0\n1 1 1\n2 2 1\n1 0", "1"),
    ],
    "Two-Ply Minimax on a Tree": [("2\n-8 -3\n-5 -7", "-7")],
    "Naive Bayes Posterior": [("0 90 100", "Undefined"), ("0 90 0", "0.0"), ("100 90 90", "100.0"), ("1 99 95", "16.7")],
    "Least Squares Slope": [
        ("2\n7 1\n7 9", "Undefined"), ("1\n4 8", "Undefined"),
        ("3\n9007199254740992 1\n9007199254740993 4\n9007199254740994 7", "3.00"),
    ],
    "Feature Median and Mode": [("-4 -3 -2 -1", "-3 -4"), ("3 3 3", "3 3")],
    "Nearest Centroid Classifier": [
        ("1\n3 4 1\n2\n0 0\n3 4", "1\n1"),
        ("6\n0 0 0\n0 0 0\n2 0 0\n1 0 1\n1 0 1\n2 0 1\n2\n1 0\n2 0", "0\n1"),
    ],
    "Accuracy and Precision": [("0 0 0 0", "0.00 0.00"), ("0 8 0 2", "0.80 0.00")],
    "One K-Means Step": [
        ("2 2\n1 1\n2 2\n0 0\n100 100", "1 1\n100 100"),
        ("2 0\n-1 -1\n9 9", "-1 -1\n9 9"),
        ("2 1\n1 0\n0 0\n2 0", "1 0\n2 0"),
        ("1 2\n-1 -1\n-2 -2\n0 0", "-2 -2"),
    ],
}

# Outputs are calculated from the EDGE rows by hand, including ordering and
# empty SQLite fields. They must not be regenerated from REFERENCE_QUERIES.
DBMS_EDGE_EXPECTED = {
    "List All Students": "1|AlA|CSE|100|2\n2|anna|CSE|100|3\n3|Bea|ECE|80|1\n4|ida|IT|80|4\n5|Zed|MECH|60|2\n6|uma|CSE||3\n7|Dana|ECE|70|2\n8|mira|CSE|90|1\n",
    "Student Names Only": "AlA\nanna\nBea\nida\nZed\numa\nDana\nmira\n",
    "High Scorers": "1|AlA\n2|anna\n8|mira\n",
    "Students in CSE Department": "AlA|100\nanna|100\nmira|90\numa|\n",
    "Top Three by Marks": "AlA|100\nanna|100\nmira|90\n",
    "Distinct Departments": "CSE\nECE\nIT\nMECH\n",
    "Students in Year Range": "AlA|2\nDana|2\nZed|2\nanna|3\numa|3\n",
    "Name Pattern Match": "2|anna\n3|Bea\n4|ida\n6|uma\n7|Dana\n8|mira\n",
    "Marks Outside Passing Band": "Zed|60\nAlA|100\nanna|100\n",
    "Department Membership Filter": "AlA|CSE\nanna|CSE\nmira|CSE\numa|CSE\nBea|ECE\nDana|ECE\n",
    "Second Highest Marks": "90\n",
    "Computed Grade Label": "AlA|A\nanna|A\nBea|B\nida|B\nZed|C\numa|C\nDana|B\nmira|A\n",
    "Count Employees": "7\n",
    "Maximum Salary": "90000\n",
    "Average Salary Overall": "50000.0\n",
    "Employees Per Department": "HR|2\nIT|3\nSales|2\n",
    "Total Salary by Department": "IT|210000\nSales|100000\nHR|40000\n",
    "Departments With More Than One Employee": "HR|2\nIT|3\nSales|2\n",
    "Departments With High Average Salary": "IT\n",
    "Min and Max Salary Per Department": "HR|20000|20000\nIT|30000|90000\nSales|50000|50000\n",
    "Salary Sum in IT": "210000\n",
    "Departments Ordered by Headcount": "IT|3\nHR|2\nSales|2\n",
    "Average of Qualifying Department Salaries": "60000.0\n",
    "Highest Paid Employee Per Department": "HR|Fox|20000\nHR|Lia|20000\nIT|Ada|90000\nIT|Bea|90000\nSales|Dee|50000\nSales|Eon|50000\n",
    "Customer Orders (Inner Join)": "Alex|100\nAlex|300\nAlex|500\nAlex|700\nNoor|400\nMina|0\nAlex|\nAlex|200\nLuz|700\n",
    "All Customers With Optional Orders": "Alex|100\nAlex|300\nAlex|200\nAlex|500\nAlex|700\nAlex|\nNoor|400\nZara|\nMina|0\nLuz|700\n",
    "Total Spent Per Customer": "Alex|600\nAlex|1200\nLuz|700\nMina|0\nNoor|400\nZara|\n",
    "Customers Who Placed Orders": "Alex\nLuz\nMina\nNoor\n",
    "Customers With No Orders": "Zara\n",
    "Paid Order Totals by Customer": "Alex|700\nLuz|700\nAlex|400\nNoor|400\nMina|0\n",
    "Orders Above Customer Average": "102|300\n104|700\n",
    "City With Highest Total Paid Amount": "East|1100\nWest|1100\n",
    "Customer Order Counts Including Zero": "Alex|3\nAlex|3\nLuz|1\nMina|1\nNoor|1\nZara|0\n",
    "Customers Spending More Than 400": "Alex\nAlex\nLuz\n",
    "Latest Order Per Customer": "Alex|200\nAlex|\nLuz|700\nMina|0\nNoor|400\n",
    "Pending Order Customers": "Alex\n",
}


class ThirdYearSemanticTests(unittest.TestCase):
    def test_all_subject_solvers_against_handwritten_edges(self):
        solvers = {entry[0]: entry[2] for order in range(21, 27) for entry in getattr(third_year, f"M{order}_questions")}
        self.assertEqual(set(solvers), set(THIRD_YEAR_EDGES))
        for title, cases in THIRD_YEAR_EDGES.items():
            for stdin, expected in cases:
                with self.subTest(title=title, stdin=stdin):
                    self.assertEqual(run_solver(solvers[title], stdin).rstrip("\n"), expected)

    def test_malformed_knn_cannot_pass_vacuously(self):
        with self.assertRaises(ValueError):
            run_solver(third_year.knn_majority, "3\n0 0 0\n4 4 0\n10 10 1\n1\n1 1")
        for stdin in ("0 1\n0 0 0\n0 0", "2 1\n0 0 0\n0 0", "1 1\n0 0 8\n0 0"):
            with self.subTest(stdin=stdin), self.assertRaises(ValueError):
                run_solver(third_year.knn_majority, stdin)

    def test_invalid_expressions_and_word_width_are_rejected(self):
        for stdin in ("1+", "1 2+3", "-1+2", "1/0"):
            with self.subTest(stdin=stdin), self.assertRaises(ValueError):
                run_solver(third_year.infix_evaluator, stdin)
        for stdin in ("1 2", "2 +", "1 0 /"):
            with self.subTest(stdin=stdin), self.assertRaises(ValueError):
                run_solver(third_year.postfix_evaluator, stdin)
        with self.assertRaises(ValueError):
            run_solver(third_year.ones_complement_checksum, "65536")


class DbmsSemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = build_dbms.assemble()

    def test_all_sql_questions_have_handwritten_edge_outputs(self):
        questions = {q["title"]: q for m in self.bank["modules"] for q in m["questions"]}
        self.assertEqual(set(questions), set(DBMS_EDGE_EXPECTED))
        for title, expected in DBMS_EDGE_EXPECTED.items():
            with self.subTest(title=title):
                test = questions[title]["test_cases"][-2]
                self.assertFalse(test["is_sample"])
                self.assertEqual(test["expected_output"], expected)
                self.assertEqual(build_dbms.run_sql(test["input"], build_dbms.REFERENCE_QUERIES[title]), expected)

    def test_empty_tables_have_true_empty_or_null_aggregate_results(self):
        null_aggregates = {"Maximum Salary", "Average Salary Overall", "Salary Sum in IT", "Average of Qualifying Department Salaries"}
        for module in self.bank["modules"]:
            for question in module["questions"]:
                title = question["title"]
                expected = "0\n" if title == "Count Employees" else "\n" if title in null_aggregates else ""
                with self.subTest(title=title):
                    self.assertEqual(question["test_cases"][-1]["expected_output"], expected)

    def test_one_distinct_mark_is_not_a_second_highest(self):
        query = build_dbms.REFERENCE_QUERIES["Second Highest Marks"]
        schema = build_dbms.SCHEMA1_EMPTY + "INSERT INTO students VALUES (1,'A','CS',100,1),(2,'B','CS',100,1),(3,'C','CS',NULL,1);"
        self.assertEqual(build_dbms.run_sql(schema, query), "")

    def test_task_slugs_do_not_change_when_questions_are_reordered(self):
        module = self.bank["modules"][0]
        before = {q["title"]: q["slug"] for q in module["questions"]}
        reordered = {**module, "questions": [dict(q) for q in reversed(module["questions"])]}
        build_dbms.assign_slugs_and_meta([reordered])
        self.assertEqual({q["title"]: q["slug"] for q in reordered["questions"]}, before)


if __name__ == "__main__":
    unittest.main()

"""Generate data/dbms_questions.json with solver-verified SQL outputs.

Run:  python3 scripts/gen/build_dbms.py
Requires sqlite3 in PATH.
"""

import json
import os
import re
import subprocess
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REFERENCE_QUERIES = {}


def run_sql(setup_sql, query_sql):
    with tempfile.TemporaryDirectory() as d:
        db = os.path.join(d, "test.db")
        script = setup_sql.rstrip() + "\n" + query_sql.rstrip() + "\n"
        script_path = os.path.join(d, "q.sql")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(script)
        p = subprocess.run(
            ["sqlite3", "-batch", db, ".read q.sql"],
            cwd=d,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if p.returncode != 0:
            raise RuntimeError("sqlite3 failed: %s\n%s\n---\n%s" % (p.stderr, setup_sql, query_sql))
        # sqlite3 -batch prints newline-terminated rows; keep as-is but normalize to end with \n
        out = p.stdout
        if out and not out.endswith("\n"):
            out += "\n"
        return out


def q(title, difficulty, topic, desc, starter, cases):
    # cases: list of (setup_sql, query_sql, is_sample)
    query = cases[0][1]
    if any(case[1] != query for case in cases):
        raise ValueError("Reference query must be the same for every fixture: " + title)
    REFERENCE_QUERIES[title] = query
    # Exercise ties, NULLs, duplicate names and empty tables, not just the
    # public rows. Handwritten checks live in test_bank_semantics.py.
    extra = EDGE_SCHEMAS[cases[0][0]]
    cases = [*cases, *((setup, query, False) for setup in extra)]
    test_cases = []
    for setup, query, sample in cases:
        expected = run_sql(setup, query)
        test_cases.append({"input": setup, "expected_output": expected, "is_sample": bool(sample)})
    levelranges = {"easy": "Easy", "medium": "Medium", "hard": "Hard"}
    return {
        "title": title,
        "topic": topic,
        "difficulty": difficulty,
        "level_range": levelranges[difficulty],
        "description": desc,
        "starter_code": starter or "-- Write your SQL query below\n",
        "time_limit": 2.0,
        "memory_limit_kb": 128000,
        "max_score": 1,
        "is_active": True,
        "is_mandatory": False,
        "allow_multiple_languages": False,
        "test_cases": test_cases,
    }


SCHEMA1 = """CREATE TABLE students (
  id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT,
  marks INTEGER,
  year INTEGER
);
INSERT INTO students VALUES
  (1,'Asha','CSE',88,2),
  (2,'Bala','ECE',72,1),
  (3,'Chinmay','CSE',91,3),
  (4,'Divya','MECH',65,2),
  (5,'Eshan','CSE',78,1),
  (6,'Farah','ECE',84,3),
  (7,'Gopi','MECH',55,1),
  (8,'Hema','CSE',95,4);"""

SCHEMA1_ALT = """CREATE TABLE students (
  id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT,
  marks INTEGER,
  year INTEGER
);
INSERT INTO students VALUES
  (1,'Ivan','IT',60,1),
  (2,'Jaya','IT',92,2),
  (3,'Kiran','CSE',70,2),
  (4,'Leela','ECE',70,3),
  (5,'Mohan','CSE',40,1);"""

SCHEMA2 = """CREATE TABLE employees (
  id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT,
  salary INTEGER,
  manager_id INTEGER
);
INSERT INTO employees VALUES
  (1,'Arun','HR',50000,NULL),
  (2,'Bhavya','IT',70000,1),
  (3,'Charu','IT',90000,1),
  (4,'Deepak','Sales',60000,1),
  (5,'Elena','HR',55000,1),
  (6,'Faisal','Sales',45000,4),
  (7,'Geeta','IT',70000,3);"""

SCHEMA2_ALT = """CREATE TABLE employees (
  id INTEGER PRIMARY KEY,
  name TEXT,
  dept TEXT,
  salary INTEGER,
  manager_id INTEGER
);
INSERT INTO employees VALUES
  (1,'Mira','HR',40000,NULL),
  (2,'Nikhil','IT',80000,1),
  (3,'Omar','IT',80000,1),
  (4,'Pooja','Sales',30000,1);"""

SCHEMA3 = """CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT,
  city TEXT
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER,
  amount INTEGER,
  status TEXT
);
INSERT INTO customers VALUES
  (1,'Anita','Chennai'),
  (2,'Bharat','Delhi'),
  (3,'Chetan','Mumbai'),
  (4,'Dia','Chennai');
INSERT INTO orders VALUES
  (101,1,250,'PAID'),
  (102,1,300,'PAID'),
  (103,2,500,'PENDING'),
  (104,3,150,'PAID'),
  (105,2,200,'PAID');"""

SCHEMA3_ALT = """CREATE TABLE customers (
  id INTEGER PRIMARY KEY,
  name TEXT,
  city TEXT
);
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER,
  amount INTEGER,
  status TEXT
);
INSERT INTO customers VALUES
  (1,'Ravi','Pune'),
  (2,'Sara','Pune'),
  (3,'Tara','Goa');
INSERT INTO orders VALUES
  (201,1,100,'PAID'),
  (202,1,100,'PAID');"""

SCHEMA1_EMPTY = SCHEMA1.split("INSERT INTO", 1)[0]
SCHEMA2_EMPTY = SCHEMA2.split("INSERT INTO", 1)[0]
SCHEMA3_EMPTY = SCHEMA3.split("INSERT INTO", 1)[0]

SCHEMA1_EDGE = SCHEMA1_EMPTY + """INSERT INTO students VALUES
  (1,'AlA','CSE',100,2),
  (2,'anna','CSE',100,3),
  (3,'Bea','ECE',80,1),
  (4,'ida','IT',80,4),
  (5,'Zed','MECH',60,2),
  (6,'uma','CSE',NULL,3),
  (7,'Dana','ECE',70,2),
  (8,'mira','CSE',90,1);"""

SCHEMA2_EDGE = SCHEMA2_EMPTY + """INSERT INTO employees VALUES
  (1,'Lia','HR',20000,NULL),
  (2,'Ada','IT',90000,1),
  (3,'Bea','IT',90000,2),
  (4,'Cal','IT',30000,2),
  (5,'Dee','Sales',50000,1),
  (6,'Eon','Sales',50000,5),
  (7,'Fox','HR',20000,1);"""

SCHEMA3_EDGE = SCHEMA3_EMPTY + """INSERT INTO customers VALUES
  (1,'Alex','East'), (2,'Alex','West'), (3,'Noor','West'),
  (4,'Zara','East'), (5,'Mina','North'), (6,'Luz','East');
INSERT INTO orders VALUES
  (101,1,100,'PAID'), (102,1,300,'PAID'),
  (103,2,500,'PENDING'), (104,2,700,'PAID'), (105,3,400,'PAID'),
  (106,NULL,999,'PAID'), (107,5,0,'PAID'), (108,2,NULL,'PAID'),
  (109,1,200,'PENDING'), (110,6,700,'PAID');"""

EDGE_SCHEMAS = {
    SCHEMA1: (SCHEMA1_EDGE, SCHEMA1_EMPTY),
    SCHEMA2: (SCHEMA2_EDGE, SCHEMA2_EMPTY),
    SCHEMA3: (SCHEMA3_EDGE, SCHEMA3_EMPTY),
}


def module1():
    topic = "SQL Basics: SELECT, WHERE, ORDER BY"
    qs = []
    qs.append(q(
        "List All Students", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve all columns for every student, ordered by `id` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT * FROM students ORDER BY id;", True),
         (SCHEMA1_ALT, "SELECT * FROM students ORDER BY id;", False)],
    ))
    qs.append(q(
        "Student Names Only", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve only the `name` of every student, ordered by `id` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name FROM students ORDER BY id;", True),
         (SCHEMA1_ALT, "SELECT name FROM students ORDER BY id;", False)],
    ))
    qs.append(q(
        "High Scorers", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve the `id` and `name` of students with `marks` greater than 80, ordered by `id` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT id, name FROM students WHERE marks > 80 ORDER BY id;", True),
         (SCHEMA1_ALT, "SELECT id, name FROM students WHERE marks > 80 ORDER BY id;", False)],
    ))
    qs.append(q(
        "Students in CSE Department", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `name` and `marks` of students in the `CSE` department, ordered by `marks` descending, then `name` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, marks FROM students WHERE dept = 'CSE' ORDER BY marks DESC, name ASC;", True),
         (SCHEMA1_ALT, "SELECT name, marks FROM students WHERE dept = 'CSE' ORDER BY marks DESC, name ASC;", False)],
    ))
    qs.append(q(
        "Top Three by Marks", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `name` and `marks` of the top 3 students by `marks` (highest first). Break ties by `name` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, marks FROM students ORDER BY marks DESC, name ASC LIMIT 3;", True),
         (SCHEMA1_ALT, "SELECT name, marks FROM students ORDER BY marks DESC, name ASC LIMIT 3;", False)],
    ))
    qs.append(q(
        "Distinct Departments", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList all distinct department names, ordered alphabetically." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT DISTINCT dept FROM students ORDER BY dept;", True),
         (SCHEMA1_ALT, "SELECT DISTINCT dept FROM students ORDER BY dept;", False)],
    ))
    qs.append(q(
        "Students in Year Range", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `name` and `year` of students whose `year` is between 2 and 3 inclusive, ordered by `year` ascending, then `name` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, year FROM students WHERE year BETWEEN 2 AND 3 ORDER BY year ASC, name ASC;", True),
         (SCHEMA1_ALT, "SELECT name, year FROM students WHERE year BETWEEN 2 AND 3 ORDER BY year ASC, name ASC;", False)],
    ))
    qs.append(q(
        "Name Pattern Match", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `id` and `name` of students whose name ends with the letter `a` (lowercase), ordered by `id` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT id, name FROM students WHERE name GLOB '*a' ORDER BY id;", True),
         (SCHEMA1_ALT, "SELECT id, name FROM students WHERE name GLOB '*a' ORDER BY id;", False)],
    ))
    qs.append(q(
        "Marks Outside Passing Band", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `name` and `marks` of students whose `marks` are NOT between 70 and 90 inclusive, ordered by `marks` ascending, then `name` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, marks FROM students WHERE marks NOT BETWEEN 70 AND 90 ORDER BY marks ASC, name ASC;", True),
         (SCHEMA1_ALT, "SELECT name, marks FROM students WHERE marks NOT BETWEEN 70 AND 90 ORDER BY marks ASC, name ASC;", False)],
    ))
    qs.append(q(
        "Department Membership Filter", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve `name` and `dept` of students in `CSE` or `ECE`, ordered by `dept` ascending, then `name` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, dept FROM students WHERE dept IN ('CSE','ECE') ORDER BY dept ASC, name ASC;", True),
         (SCHEMA1_ALT, "SELECT name, dept FROM students WHERE dept IN ('CSE','ECE') ORDER BY dept ASC, name ASC;", False)],
    ))
    qs.append(q(
        "Second Highest Marks", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nRetrieve the second distinct highest non-NULL `marks` value (a single column named `marks`). If fewer than two distinct non-NULL values exist, return no rows." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT DISTINCT marks FROM students WHERE marks IS NOT NULL ORDER BY marks DESC LIMIT 1 OFFSET 1;", True),
         (SCHEMA1_ALT, "SELECT DISTINCT marks FROM students WHERE marks IS NOT NULL ORDER BY marks DESC LIMIT 1 OFFSET 1;", False)],
    ))
    qs.append(q(
        "Computed Grade Label", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor every student return `name` and a `grade` column: `A` if marks >= 85, `B` if marks >= 70, else `C`. Order by `id` ascending." % SCHEMA1,
        "-- Write your query here\n",
        [(SCHEMA1, "SELECT name, CASE WHEN marks >= 85 THEN 'A' WHEN marks >= 70 THEN 'B' ELSE 'C' END AS grade FROM students ORDER BY id;", True),
         (SCHEMA1_ALT, "SELECT name, CASE WHEN marks >= 85 THEN 'A' WHEN marks >= 70 THEN 'B' ELSE 'C' END AS grade FROM students ORDER BY id;", False)],
    ))
    return qs


def module2():
    topic = "Aggregations, GROUP BY, HAVING"
    qs = []
    qs.append(q(
        "Count Employees", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the total number of employees as a single column named `total`." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT COUNT(*) AS total FROM employees;", True),
         (SCHEMA2_ALT, "SELECT COUNT(*) AS total FROM employees;", False)],
    ))
    qs.append(q(
        "Maximum Salary", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the highest salary in the company as `max_salary`." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT MAX(salary) AS max_salary FROM employees;", True),
         (SCHEMA2_ALT, "SELECT MAX(salary) AS max_salary FROM employees;", False)],
    ))
    qs.append(q(
        "Average Salary Overall", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the average salary of all employees as `avg_salary`. Use SQLite's AVG directly without rounding or integer conversion; AVG ignores NULL salaries." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT AVG(salary) AS avg_salary FROM employees;", True),
         (SCHEMA2_ALT, "SELECT AVG(salary) AS avg_salary FROM employees;", False)],
    ))
    qs.append(q(
        "Employees Per Department", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList each `dept` and the number of employees in it as `emp_count`, ordered by `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept ORDER BY dept;", True),
         (SCHEMA2_ALT, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept ORDER BY dept;", False)],
    ))
    qs.append(q(
        "Total Salary by Department", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList each `dept` and its total salary as `total_salary`, ordered by `total_salary` descending, then `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept, SUM(salary) AS total_salary FROM employees GROUP BY dept ORDER BY total_salary DESC, dept ASC;", True),
         (SCHEMA2_ALT, "SELECT dept, SUM(salary) AS total_salary FROM employees GROUP BY dept ORDER BY total_salary DESC, dept ASC;", False)],
    ))
    qs.append(q(
        "Departments With More Than One Employee", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList departments having more than 1 employee as `dept` and `emp_count`, ordered by `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept HAVING COUNT(*) > 1 ORDER BY dept;", True),
         (SCHEMA2_ALT, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept HAVING COUNT(*) > 1 ORDER BY dept;", False)],
    ))
    qs.append(q(
        "Departments With High Average Salary", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList departments whose average salary is greater than 60000 as `dept`, ordered by `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept FROM employees GROUP BY dept HAVING AVG(salary) > 60000 ORDER BY dept;", True),
         (SCHEMA2_ALT, "SELECT dept FROM employees GROUP BY dept HAVING AVG(salary) > 60000 ORDER BY dept;", False)],
    ))
    qs.append(q(
        "Min and Max Salary Per Department", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor each department return `dept`, `min_salary`, and `max_salary`, ordered by `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept, MIN(salary) AS min_salary, MAX(salary) AS max_salary FROM employees GROUP BY dept ORDER BY dept;", True),
         (SCHEMA2_ALT, "SELECT dept, MIN(salary) AS min_salary, MAX(salary) AS max_salary FROM employees GROUP BY dept ORDER BY dept;", False)],
    ))
    qs.append(q(
        "Salary Sum in IT", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the total salary paid to the `IT` department as `it_total`." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT SUM(salary) AS it_total FROM employees WHERE dept = 'IT';", True),
         (SCHEMA2_ALT, "SELECT SUM(salary) AS it_total FROM employees WHERE dept = 'IT';", False)],
    ))
    qs.append(q(
        "Departments Ordered by Headcount", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn `dept` and `emp_count` for all departments, ordered by `emp_count` descending, then `dept` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept ORDER BY emp_count DESC, dept ASC;", True),
         (SCHEMA2_ALT, "SELECT dept, COUNT(*) AS emp_count FROM employees GROUP BY dept ORDER BY emp_count DESC, dept ASC;", False)],
    ))
    qs.append(q(
        "Average of Qualifying Department Salaries", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nCompute the average of per-department average salaries, considering only departments whose average salary is >= 50000. Return it as `avg_of_dept_avgs`." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT AVG(dept_avg) AS avg_of_dept_avgs FROM (SELECT AVG(salary) AS dept_avg FROM employees GROUP BY dept HAVING AVG(salary) >= 50000);", True),
         (SCHEMA2_ALT, "SELECT AVG(dept_avg) AS avg_of_dept_avgs FROM (SELECT AVG(salary) AS dept_avg FROM employees GROUP BY dept HAVING AVG(salary) >= 50000);", False)],
    ))
    qs.append(q(
        "Highest Paid Employee Per Department", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor each department, return `dept`, `name`, and `salary` of the employee(s) earning the maximum salary in that department. Order by `dept` ascending, then `name` ascending." % SCHEMA2,
        "-- Write your query here\n",
        [(SCHEMA2, "SELECT e.dept, e.name, e.salary FROM employees e WHERE e.salary = (SELECT MAX(salary) FROM employees e2 WHERE e2.dept = e.dept) ORDER BY e.dept ASC, e.name ASC;", True),
         (SCHEMA2_ALT, "SELECT e.dept, e.name, e.salary FROM employees e WHERE e.salary = (SELECT MAX(salary) FROM employees e2 WHERE e2.dept = e.dept) ORDER BY e.dept ASC, e.name ASC;", False)],
    ))
    return qs


def module3():
    topic = "JOINs and Subqueries"
    qs = []
    qs.append(q(
        "Customer Orders (Inner Join)", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList `customers.name` and `orders.amount` for every order, ordered by `orders.id` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, o.amount FROM customers c INNER JOIN orders o ON c.id = o.customer_id ORDER BY o.id;", True),
         (SCHEMA3_ALT, "SELECT c.name, o.amount FROM customers c INNER JOIN orders o ON c.id = o.customer_id ORDER BY o.id;", False)],
    ))
    qs.append(q(
        "All Customers With Optional Orders", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nList every customer name and their order amount (NULL/empty when none), using a LEFT JOIN. Order by `customers.id` ascending, then `orders.id` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, o.amount FROM customers c LEFT JOIN orders o ON c.id = o.customer_id ORDER BY c.id, o.id;", True),
         (SCHEMA3_ALT, "SELECT c.name, o.amount FROM customers c LEFT JOIN orders o ON c.id = o.customer_id ORDER BY c.id, o.id;", False)],
    ))
    qs.append(q(
        "Total Spent Per Customer", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor each customer return `name` and total amount spent as `total_spent` across all their orders. Customers with no orders should appear with NULL total. Order by `name` ascending, then customer `id` ascending. Treat same-named customers as separate customers." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, SUM(o.amount) AS total_spent FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name ORDER BY c.name, c.id;", True),
         (SCHEMA3_ALT, "SELECT c.name, SUM(o.amount) AS total_spent FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name ORDER BY c.name, c.id;", False)],
    ))
    qs.append(q(
        "Customers Who Placed Orders", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the distinct names of customers who have placed at least one order, ordered by name ascending. Use a subquery or IN." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT DISTINCT name FROM customers WHERE id IN (SELECT customer_id FROM orders) ORDER BY name;", True),
         (SCHEMA3_ALT, "SELECT DISTINCT name FROM customers WHERE id IN (SELECT customer_id FROM orders) ORDER BY name;", False)],
    ))
    qs.append(q(
        "Customers With No Orders", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn the names of customers who have not placed any orders, ordered by name ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY c.name;", True),
         (SCHEMA3_ALT, "SELECT c.name FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id) ORDER BY c.name;", False)],
    ))
    qs.append(q(
        "Paid Order Totals by Customer", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor each customer who has at least one `PAID` order, return `name` and the sum of their PAID order amounts as `paid_total`, ordered by `paid_total` descending, then `name` ascending, then customer `id` ascending. Group customers by id, not by name alone." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, SUM(o.amount) AS paid_total FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'PAID' GROUP BY c.id, c.name ORDER BY paid_total DESC, c.name ASC, c.id ASC;", True),
         (SCHEMA3_ALT, "SELECT c.name, SUM(o.amount) AS paid_total FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'PAID' GROUP BY c.id, c.name ORDER BY paid_total DESC, c.name ASC, c.id ASC;", False)],
    ))
    qs.append(q(
        "Orders Above Customer Average", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn `orders.id` and `orders.amount` for orders whose amount is strictly greater than the average amount of that same customer's orders, across all statuses. Ignore NULL amounts when computing an average and exclude orders with NULL customer_id. Order by `orders.id` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT o.id, o.amount FROM orders o WHERE o.amount > (SELECT AVG(o2.amount) FROM orders o2 WHERE o2.customer_id = o.customer_id) ORDER BY o.id;", True),
         (SCHEMA3_ALT, "SELECT o.id, o.amount FROM orders o WHERE o.amount > (SELECT AVG(o2.amount) FROM orders o2 WHERE o2.customer_id = o.customer_id) ORDER BY o.id;", False)],
    ))
    qs.append(q(
        "City With Highest Total Paid Amount", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFind the `city` (or cities, if tied) with the highest total PAID order amount. Return `city` and `total_paid`, ordered by `city` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "WITH city_totals AS (SELECT c.city, SUM(o.amount) AS total_paid FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status='PAID' GROUP BY c.city) SELECT city, total_paid FROM city_totals WHERE total_paid = (SELECT MAX(total_paid) FROM city_totals) ORDER BY city;", True),
         (SCHEMA3_ALT, "WITH city_totals AS (SELECT c.city, SUM(o.amount) AS total_paid FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status='PAID' GROUP BY c.city) SELECT city, total_paid FROM city_totals WHERE total_paid = (SELECT MAX(total_paid) FROM city_totals) ORDER BY city;", False)],
    ))
    qs.append(q(
        "Customer Order Counts Including Zero", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn each customer's `name` and their number of orders as `order_count` (including customers with zero). Order by `order_count` descending, then `name` ascending, then customer `id` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, COUNT(o.id) AS order_count FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name ORDER BY order_count DESC, c.name ASC, c.id ASC;", True),
         (SCHEMA3_ALT, "SELECT c.name, COUNT(o.id) AS order_count FROM customers c LEFT JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name ORDER BY order_count DESC, c.name ASC, c.id ASC;", False)],
    ))
    qs.append(q(
        "Customers Spending More Than 400", "medium", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn names of customers whose total spending across all orders is strictly greater than 400, ordered by name ascending, then customer id ascending. Evaluate each customer's total separately even when names repeat." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name HAVING SUM(o.amount) > 400 ORDER BY c.name, c.id;", True),
         (SCHEMA3_ALT, "SELECT c.name FROM customers c JOIN orders o ON c.id = o.customer_id GROUP BY c.id, c.name HAVING SUM(o.amount) > 400 ORDER BY c.name, c.id;", False)],
    ))
    qs.append(q(
        "Latest Order Per Customer", "hard", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nFor each customer who has at least one order, return `name` and the `amount` of their order with the highest `orders.id`. Order by `name` ascending, then customer `id` ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT c.name, o.amount FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.id = (SELECT MAX(o2.id) FROM orders o2 WHERE o2.customer_id = c.id) ORDER BY c.name, c.id;", True),
         (SCHEMA3_ALT, "SELECT c.name, o.amount FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.id = (SELECT MAX(o2.id) FROM orders o2 WHERE o2.customer_id = c.id) ORDER BY c.name, c.id;", False)],
    ))
    qs.append(q(
        "Pending Order Customers", "easy", topic,
        "### Database Schema\n```sql\n%s\n```\n\n### Task\nReturn distinct customer names who have at least one order with status `PENDING`, ordered by name ascending." % SCHEMA3,
        "-- Write your query here\n",
        [(SCHEMA3, "SELECT DISTINCT c.name FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'PENDING' ORDER BY c.name;", True),
         (SCHEMA3_ALT, "SELECT DISTINCT c.name FROM customers c JOIN orders o ON c.id = o.customer_id WHERE o.status = 'PENDING' ORDER BY c.name;", False)],
    ))
    return qs


def assign_slugs_and_meta(modules):
    for mod in modules:
        order = mod["module_order"]
        mandatory_at = len(mod["questions"]) // 2
        for i, qobj in enumerate(mod["questions"], start=1):
            qobj["question_id"] = "DBMS-M%d-%02d" % (order, i)
            task = re.sub(r"[^a-z0-9]+", "-", qobj["title"].lower()).strip("-")
            qobj["slug"] = "dbms-m%d-%s" % (order, task)
            qobj["csv_level"] = order
            qobj["is_mandatory"] = (i - 1 == mandatory_at)
            qobj["language_id"] = 82


def assemble():
    modules = [
        {"module": "Module 1: SQL Basics", "module_order": 1, "topic": "SQL Basics: SELECT, WHERE, ORDER BY",
         "description": "Retrieve and filter data with SELECT, WHERE, ORDER BY, LIMIT and simple expressions.", "questions": module1()},
        {"module": "Module 2: Aggregations & Grouping", "module_order": 2, "topic": "Aggregations, GROUP BY, HAVING",
         "description": "Summarise data with aggregate functions, GROUP BY and HAVING.", "questions": module2()},
        {"module": "Module 3: Joins & Subqueries", "module_order": 3, "topic": "JOINs and Subqueries",
         "description": "Combine tables and write nested queries for richer results.", "questions": module3()},
    ]
    assign_slugs_and_meta(modules)
    return {"category": "dbms_sql", "modules": modules}


def main():
    bank = assemble()
    path = os.path.join(BASE, "data", "dbms_questions.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(bank, f, indent=1)
        f.write("\n")
    print("wrote %s (%d modules, %d questions)" % (path, len(bank["modules"]), sum(len(m["questions"]) for m in bank["modules"])))


if __name__ == "__main__":
    main()

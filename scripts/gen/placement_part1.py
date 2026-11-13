"""Placement Training — weeks 1-4."""

import sys


def ints():
    """Read every whitespace-separated token from stdin."""
    return sys.stdin.read().split()


def lines():
    return [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]


# ---------------------------------------------------------------- Week 1: operators
def sum_two():
    a, b = ints()[:2]
    print(int(a) + int(b))


def swap_two():
    a, b = ints()[:2]
    print(int(b), int(a))


def last_digit():
    print(abs(int(ints()[0])) % 10)


def ascii_value():
    print(ord(sys.stdin.read().strip()[0]))


def quotient_remainder():
    a, b = map(int, ints()[:2])
    print(a // b, a % b)


def gross_salary():
    print(sum(map(int, ints()[:3])))


def celsius_fahrenheit():
    c = int(ints()[0])
    print(c * 9 // 5 + 32)


def currency_breakdown():
    amt = int(ints()[0])
    parts = []
    for n in (500, 100, 50, 20, 10, 5, 2, 1):
        parts.append(str(amt // n))
        amt %= n
    print(" ".join(parts))


def seconds_hms():
    s = int(ints()[0])
    print("%02d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60))


def average_n():
    toks = ints()
    n = int(toks[0])
    scaled = sum(map(int, toks[1:n + 1])) * 100
    base, frac = divmod(scaled, n)
    if frac * 2 >= n:
        base += 1
    print("%d.%02d" % (base // 100, base % 100))


W1_questions = [
    ("Sum of Two Numbers", "easy", sum_two, ["3 4", "19 81", "-12 5"], ("12 8", "20")),
    ("Swap Two Numbers", "easy", swap_two, ["1 2", "45 -7", "0 1000"], ("10 99", "99 10")),
    ("Last Digit of a Number", "easy", last_digit, ["1234", "908", "-27"], ("9876", "6")),
    ("ASCII Value of a Character", "easy", ascii_value, ["A", "z", "0", "#"], (["G"], "71")),
    ("Quotient and Remainder", "easy", quotient_remainder, ["29 5", "100 10", "18 7"], ("47 7", "6 5")),
    ("Gross Salary", "easy", gross_salary, ["15000 6000 1200", "9000 2000 800"], ("20000 5000 600", "25600")),
    ("Celsius to Fahrenheit", "easy", celsius_fahrenheit, ["0", "100", "-40", "45"], ("30", "86")),
    ("Currency Breakdown", "medium", currency_breakdown, ["1276", "2045", "3", "5000"], ("1245", "2 2 0 2 0 1 0 0")),
    ("Seconds to HH:MM:SS", "medium", seconds_hms, ["3661", "45296", "59"], ("3601", "01:00:01")),
    ("Average of N Numbers", "medium", average_n, ["3\n1 2 5", "4\n10 20 30 41", "1\n9", "5\n2 4 6 8 10"], ("2\n1 2", "1.50")),
]

W1_descriptions = {
    "Sum of Two Numbers": (
        "**Task**\nRead two integers separated by a space and print their sum.\n\n"
        "**Input Format**\nTwo integers A and B.\n\n**Output Format**\nA single integer: A + B."),
    "Swap Two Numbers": (
        "**Task**\nRead two integers and print them after swapping.\n\n"
        "**Input Format**\nTwo integers A and B.\n\n**Output Format**\nTwo space-separated integers: B A."),
    "Last Digit of a Number": (
        "**Task**\nPrint the last (rightmost) digit of an integer; ignore the sign for negative numbers.\n\n"
        "**Input Format**\nOne integer N.\n\n**Output Format**\nA single digit 0-9."),
    "ASCII Value of a Character": (
        "**Task**\nRead a single character and print its ASCII value.\n\n"
        "**Input Format**\nOne character.\n\n**Output Format**\nThe ASCII code."),
    "Quotient and Remainder": (
        "**Task**\nPrint the quotient and the remainder of A divided by B using integer division.\n\n"
        "**Input Format**\nTwo space-separated integers A and B (A >= 0, B > 0).\n\n"
        "**Output Format**\nTwo space-separated integers: quotient then remainder."),
    "Gross Salary": (
        "**Task**\nGross salary is basic pay + HRA + DA; print the total.\n\n"
        "**Input Format**\nThree space-separated integers: basic, HRA, DA.\n\n"
        "**Output Format**\nThe gross salary as one integer."),
    "Celsius to Fahrenheit": (
        "**Task**\nConvert Celsius to Fahrenheit with F = C x 9/5 + 32. The input is always a multiple of 5, so the answer is an integer.\n\n"
        "**Input Format**\nOne integer C (a multiple of 5).\n\n**Output Format**\nThe Fahrenheit value."),
    "Currency Breakdown": (
        "**Task**\nAn ATM dispenses the smallest number of notes from denominations 500, 100, 50, 20, 10, 5, 2 and 1. "
        "Print how many notes of each denomination are used, in that order.\n\n"
        "**Input Format**\nOne positive integer (whole rupees).\n\n"
        "**Output Format**\nEight space-separated integers: counts for 500 100 50 20 10 5 2 1."),
    "Seconds to HH:MM:SS": (
        "**Task**\nConvert a duration given in seconds to digital clock format.\n\n"
        "**Input Format**\nOne integer — total seconds.\n\n**Output Format**\nHH:MM:SS, each field zero-padded to two digits."),
    "Average of N Numbers": (
        "**Task**\nPrint the average of N integers to exactly two decimal places, rounding half cases up (0.005 -> 0.01).\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n"
        "**Output Format**\nThe average with exactly two decimals.\n\n"
        "**Sample**\nInput `3` / `1 2 5` -> Output `2.67`."),
}


# ---------------------------------------------------------------- Week 2: decisions & loops
def even_odd():
    print("Even" if int(ints()[0]) % 2 == 0 else "Odd")


def largest_three():
    print(max(map(int, ints()[:3])))


def leap_year():
    y = int(ints()[0])
    ok = (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
    print("Leap Year" if ok else "Not a Leap Year")


def grade_student():
    m = int(ints()[0])
    if m >= 90:
        print("A")
    elif m >= 75:
        print("B")
    elif m >= 50:
        print("C")
    else:
        print("F")


def factorial():
    n = int(ints()[0])
    r = 1
    for i in range(2, n + 1):
        r *= i
    print(r)


def sum_naturals():
    n = int(ints()[0])
    print(n * (n + 1) // 2)


def prime_check():
    n = int(ints()[0])
    if n < 2:
        print("Not Prime")
        return
    i = 2
    while i * i <= n:
        if n % i == 0:
            print("Not Prime")
            return
        i += 1
    print("Prime")


def reverse_number():
    n = int(ints()[0])
    sgn = -1 if n < 0 else 1
    n = abs(n)
    r = 0
    while n:
        r = r * 10 + n % 10
        n //= 10
    print(sgn * r)


def fibonacci_n():
    n = int(ints()[0])
    a, b = 0, 1
    out = []
    for _ in range(n):
        out.append(str(a))
        a, b = b, a + b
    print(" ".join(out))


def pyramid_pattern():
    rows = int(ints()[0])
    for r in range(1, rows + 1):
        print(" " * (rows - r) + "*" * (2 * r - 1))


W2_questions = [
    ("Even or Odd", "easy", even_odd, ["17", "24"], ("36", "Even")),
    ("Largest of Three Numbers", "easy", largest_three, ["4 19 7", "-5 -2 -9", "8 8 3"], ("3 15 9", "15")),
    ("Leap Year Check", "easy", leap_year, ["2024", "1900", "2000", "1997"], ("2023", "Not a Leap Year")),
    ("Grade a Student", "easy", grade_student, ["92", "61", "49"], ("88", "B")),
    ("Factorial of N", "easy", factorial, ["0", "6", "12"], ("5", "120")),
    ("Sum of First N Natural Numbers", "easy", sum_naturals, ["10", "1", "1000"], ("50", "1275")),
    ("Prime Number Check", "easy", prime_check, ["2", "97", "1", "100"], ("79", "Prime")),
    ("Reverse a Number", "medium", reverse_number, ["120", "-1200", "90890", "7"], ("1002", "2001")),
    ("Fibonacci Series - First N Terms", "medium", fibonacci_n, ["1", "8", "10"], ("6", "0 1 1 2 3 5")),
    ("Star Pyramid", "medium", pyramid_pattern, ["3", "1", "4", "2"], ("2", " *\n***\n")),
]

W2_descriptions = {
    "Even or Odd": (
        "**Task**\nPrint `Even` if the number is even, otherwise `Odd`.\n\n"
        "**Input Format**\nOne integer.\n\n**Output Format**\nThe single word `Even` or `Odd`."),
    "Largest of Three Numbers": (
        "**Task**\nPrint the largest of three integers.\n\n"
        "**Input Format**\nThree space-separated integers.\n\n**Output Format**\nThe largest value."),
    "Leap Year Check": (
        "**Task**\nA leap year is divisible by 4, except century years, which must be divisible by 400. "
        "Print `Leap Year` or `Not a Leap Year`.\n\n"
        "**Input Format**\nA year.\n\n**Output Format**\nThe phrase on its own line."),
    "Grade a Student": (
        "**Task**\nAssign grades: >= 90 -> A, >= 75 -> B, >= 50 -> C, otherwise F.\n\n"
        "**Input Format**\nMarks (0-100).\n\n**Output Format**\nThe single-letter grade."),
    "Factorial of N": (
        "**Task**\nCompute N! for N >= 0 (0! = 1).\n\n"
        "**Input Format**\nOne integer N (0 <= N <= 20).\n\n**Output Format**\nThe factorial."),
    "Sum of First N Natural Numbers": (
        "**Task**\nPrint 1 + 2 + ... + N.\n\n"
        "**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nThe sum."),
    "Prime Number Check": (
        "**Task**\nPrint `Prime` if the number is prime, otherwise `Not Prime`. Numbers below 2 are not prime.\n\n"
        "**Input Format**\nOne integer.\n\n**Output Format**\nThe phrase."),
    "Reverse a Number": (
        "**Task**\nPrint the digits of the integer in reverse order, keeping the sign.\n\n"
        "**Input Format**\nOne integer N.\n\n**Output Format**\nThe reversed integer.\n\n"
        "**Sample**\nInput `-1200` -> Output `-21`."),
    "Fibonacci Series - First N Terms": (
        "**Task**\nPrint the first N Fibonacci terms (0 1 1 2 3 ...), space-separated on one line.\n\n"
        "**Input Format**\nOne integer N (1 <= N <= 30).\n\n**Output Format**\nN space-separated terms."),
    "Star Pyramid": (
        "**Task**\nPrint a centred pyramid: row r (1-indexed, top to bottom) has 2r-1 stars and is padded with\n"
        "R - r leading spaces, where R is the number of rows.\n\n"
        "**Input Format**\nNumber of rows R (1 <= R <= 20).\n\n**Output Format**\nThe pyramid.\n\n"
        "**Sample**\nInput `3` ->\n```\n  *\n ***\n*****\n```"),
}


# ---------------------------------------------------------------- Week 3: logic building
def digit_sum():
    print(sum(int(d) for d in str(abs(int(ints()[0])))))


def count_digits():
    print(len(str(abs(int(ints()[0])))))


def power_xn():
    x, n = map(int, ints()[:2])
    r = 1
    for _ in range(n):
        r *= x
    print(r)


def fizzbuzz():
    n = int(ints()[0])
    out = []
    for i in range(1, n + 1):
        s = ""
        if i % 3 == 0:
            s += "Fizz"
        if i % 5 == 0:
            s += "Buzz"
        out.append(s or str(i))
    print(" ".join(out))


def palindrome_number():
    s = str(abs(int(ints()[0])))
    print("Palindrome" if s == s[::-1] else "Not a Palindrome")


def gcd_two():
    a, b = map(int, ints()[:2])
    while b:
        a, b = b, a % b
    print(a)


def perfect_number():
    n = int(ints()[0])
    if n <= 1:
        print("Not Perfect")
        return
    total = sum(d for d in range(1, n) if n % d == 0)
    print("Perfect" if total == n else "Not Perfect")


def digital_root():
    n = int(ints()[0])
    while n >= 10:
        n = sum(int(d) for d in str(n))
    print(n)


def strong_number():
    n = int(ints()[0])
    facts = [1, 1, 2, 6, 24, 120, 720, 5040, 40320, 362880]
    print("Strong" if sum(facts[int(d)] for d in str(n)) == n else "Not Strong")


def binary_repr():
    n = int(ints()[0])
    print(bin(n)[2:] if n else "0")


W3_questions = [
    ("Digit Sum of a Number", "easy", digit_sum, ["1234", "5", "908"], ("12345", "15")),
    ("Count Digits", "easy", count_digits, ["7", "5230", "1000000"], ("99999", "5")),
    ("X to the Power N", "easy", power_xn, ["2 10", "5 0", "3 12", "2 0"], ("4 5\n1024", "1024")),
    ("FizzBuzz", "easy", fizzbuzz, ["15", "5"], ("15", "1 2 Fizz 4 Buzz Fizz 7 8 Fizz Buzz 11 Fizz 13 14 FizzBuzz")),
    ("Palindrome Number", "medium", palindrome_number, ["1221", "123", "7"], ("131", "Palindrome")),
    ("GCD of Two Numbers", "medium", gcd_two, ["36 60", "17 5", "81 27"], ("270 192", "6")),
    ("Perfect Number Check", "medium", perfect_number, ["28", "6", "12", "1"], ("496", "Perfect")),
    ("Digital Root", "medium", digital_root, ["9875", "0", "38", "9138"], ("9138", "3")),
    ("Strong Number", "medium", strong_number, ["145", "1", "2", "134"], ("40585", "Strong")),
    ("Binary Representation", "medium", binary_repr, ["10", "1", "0", "255", "127"], ("127", "1111111")),
]

W3_descriptions = {
    "Digit Sum of a Number": (
        "**Task**\nSum the digits of a non-negative integer.\n\n"
        "**Input Format**\nOne integer N (N >= 0).\n\n**Output Format**\nSum of digits."),
    "Count Digits": (
        "**Task**\nCount how many digits a non-negative integer has (0 has one digit).\n\n"
        "**Input Format**\nOne integer N (N >= 0).\n\n**Output Format**\nThe digit count."),
    "X to the Power N": (
        "**Task**\nCompute X raised to N by repeated multiplication (no pow()). Ensured to fit in a 64-bit integer.\n\n"
        "**Input Format**\nTwo space-separated integers X and N (N >= 0).\n\n**Output Format**\nX^N."),
    "FizzBuzz": (
        "**Task**\nFor 1..N print each value space-separated; multiples of 3 become `Fizz`, multiples of 5 become\n"
        "`Buzz`, and multiples of both become `FizzBuzz`.\n\n"
        "**Input Format**\nOne integer N (1 <= N <= 100).\n\n**Output Format**\nThe FizzBuzz sequence."),
    "Palindrome Number": (
        "**Task**\nReport `Palindrome` if the number reads the same forwards and backwards, otherwise\n"
        "`Not a Palindrome`. For negative inputs, judge the digits only.\n\n"
        "**Input Format**\nOne integer.\n\n**Output Format**\nThe phrase."),
    "GCD of Two Numbers": (
        "**Task**\nCompute the greatest common divisor of two positive integers.\n\n"
        "**Input Format**\nTwo space-separated integers A B (both > 0).\n\n**Output Format**\nThe GCD."),
    "Perfect Number Check": (
        "**Task**\nA perfect number equals the sum of its proper divisors (28 = 1+2+4+7+14). Print:\n"
        "`Perfect` or `Not Perfect`. 1 is not perfect.\n\n"
        "**Input Format**\nOne positive integer.\n\n**Output Format**\nThe phrase."),
    "Digital Root": (
        "**Task**\nRepeatedly replace the number by the sum of its digits until a single digit remains.\n\n"
        "**Input Format**\nOne non-negative integer.\n\n**Output Format**\nThe digital root (0-9)."),
    "Strong Number": (
        "**Task**\nA strong number equals the sum of the factorials of its digits (145 = 1!+4!+5!). Print\n"
        "`Strong` or `Not Strong`.\n\n"
        "**Input Format**\nOne non-negative integer.\n\n**Output Format**\nThe phrase."),
    "Binary Representation": (
        "**Task**\nPrint the binary representation of a non-negative integer without leading zeros.\n\n"
        "**Input Format**\nOne integer N (N >= 0).\n\n**Output Format**\nThe binary string."),
}


# ---------------------------------------------------------------- Week 4: arrays & matrices
def max_element():
    toks = ints()
    n = int(toks[0])
    print(max(map(int, toks[1:n + 1])))


def sum_even_array():
    toks = ints()
    n = int(toks[0])
    print(sum(v for v in map(int, toks[1:n + 1]) if v % 2 == 0))


def second_largest():
    toks = ints()
    n = int(toks[0])
    vals = list(map(int, toks[1:n + 1]))
    largest, second = None, None
    for v in vals:
        if largest is None or v > largest:
            second = largest
            largest = v
        elif v != largest and (second is None or v > second):
            second = v
    print(second if second is not None else "None")


def linear_search():
    toks = ints()
    n = int(toks[0])
    vals = list(map(int, toks[1:n + 1]))
    key = int(toks[n + 1])
    print(vals.index(key) if key in vals else -1)


def reverse_array():
    toks = ints()
    n = int(toks[0])
    print(" ".join(str(v) for v in reversed(list(map(int, toks[1:n + 1])))))


def sorted_or_not():
    toks = ints()
    n = int(toks[0])
    vals = list(map(int, toks[1:n + 1]))
    print("Sorted" if all(vals[i] <= vals[i + 1] for i in range(n - 1)) else "Not Sorted")


def rotate_right():
    toks = ints()
    n, k = int(toks[0]), int(toks[1])
    vals = list(map(int, toks[2:n + 2]))
    k %= n
    if k:
        vals = vals[-k:] + vals[:-k]
    print(" ".join(map(str, vals)))


def _read_matrix(toks, ptr, r, c):
    rows = []
    for _ in range(r):
        rows.append(list(map(int, toks[ptr:ptr + c])))
        ptr += c
    return rows, ptr


def matrix_add():
    toks = ints()
    r, c = int(toks[0]), int(toks[1])
    a, ptr = _read_matrix(toks, 2, r, c)
    b, _ = _read_matrix(toks, ptr, r, c)
    for i in range(r):
        print(" ".join(str(a[i][j] + b[i][j]) for j in range(c)))


def matrix_multiply():
    toks = ints()
    r1, c1 = map(int, toks[:2])
    a, ptr = _read_matrix(toks, 2, r1, c1)
    r2, c2 = map(int, toks[ptr:ptr + 2]); ptr += 2
    b, _ = _read_matrix(toks, ptr, r2, c2)
    for i in range(r1):
        print(" ".join(str(sum(a[i][k] * b[k][j] for k in range(c1))) for j in range(c2)))


def transpose():
    toks = ints()
    r, c = int(toks[0]), int(toks[1])
    a, _ = _read_matrix(toks, 2, r, c)
    for j in range(c):
        print(" ".join(str(a[i][j]) for i in range(r)))


W4_questions = [
    ("Maximum Element in Array", "easy", max_element, ["5\n3 9 1 9 4", "1\n42"], ("4\n3 1 7 2", "7")),
    ("Sum of Even Numbers in Array", "easy", sum_even_array, ["5\n1 2 3 4 5", "4\n7 9 11 3"], ("6\n2 4 6 8", "20")),
    ("Second Largest Element", "medium", second_largest, ["5\n3 9 1 9 4", "3\n8 8 8", "2\n5 7"], ("4\n1 3 5 7", "5")),
    ("Linear Search", "easy", linear_search, ["5\n3 9 1 9 4\n9", "4\n10 20 30 40\n25"], ("4\n2 6 3 1\n6", "1")),
    ("Reverse the Array", "easy", reverse_array, ["5\n1 2 3 4 5", "3\n-1 0 1"], ("4\n9 8 7 6", "6 7 8 9")),
    ("Sorted or Not", "medium", sorted_or_not, ["4\n1 2 2 5", "4\n3 1 2 4", "5\n1 1 1 1 1"], ("5\n1 1 1 1 1", "Sorted")),
    ("Rotate Array by K", "medium", rotate_right, ["4 2\n1 2 3 4", "5 7\n10 20 30 40 50", "3 0\n1 2 3"], ("5 2\n1 2 3 4 5", "4 5 1 2 3")),
    ("Matrix Addition", "medium", matrix_add, ["2 2\n1 2\n3 4\n5 6\n7 8", "2 3\n1 1 1\n2 2 2\n0 0 1\n1 1 0"], ("2 2\n1 2\n3 4\n1 1\n1 1", "2 3\n4 5")),
    ("Matrix Multiplication", "medium", matrix_multiply, ["2 3\n1 2 3\n4 5 6\n3 2\n7 8\n9 10\n11 12"], ("1 2\n3 5\n2 2\n2 1\n4 3", "26 18")),
    ("Transpose of a Matrix", "medium", transpose, ["2 3\n1 2 3\n4 5 6", "1 1\n9"], ("1 1\n7", "7\n")),
]

W4_descriptions = {
    "Maximum Element in Array": (
        "**Task**\nFind the largest element of the array.\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n**Output Format**\nThe maximum value."),
    "Sum of Even Numbers in Array": (
        "**Task**\nSum the even-valued elements (0 if none).\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n**Output Format**\nThe sum."),
    "Second Largest Element": (
        "**Task**\nFind the second largest distinct value. If there are fewer than two distinct values, print `None`.\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n"
        "**Output Format**\nThe value, or the word `None`."),
    "Linear Search": (
        "**Task**\nPrint the 0-based index of the first occurrence of the key, or `-1`.\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers. Third line: the key.\n\n"
        "**Output Format**\nThe index."),
    "Reverse the Array": (
        "**Task**\nPrint the array reversed, space-separated.\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n**Output Format**\nN integers."),
    "Sorted or Not": (
        "**Task**\nPrint `Sorted` when every element is <= the next one, otherwise `Not Sorted`.\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n**Output Format**\nThe phrase."),
    "Rotate Array by K": (
        "**Task**\nRotate the array right by K steps (reduce K modulo N when K > N).\n\n"
        "**Input Format**\nFirst line: N and K. Second line: N integers.\n\n"
        "**Output Format**\nThe rotated array.\n\n"
        "**Sample**\n`4 2` / `1 2 3 4` -> `3 4 1 2`."),
    "Matrix Addition": (
        "**Task**\nAdd two R x C matrices.\n\n"
        "**Input Format**\nLine 1: R C. Next R lines: rows of A. Next R lines: rows of B.\n\n"
        "**Output Format**\nR lines with C space-separated values each."),
    "Matrix Multiplication": (
        "**Task**\nMultiply matrix A (R1 x C1) with matrix B (R2 x C2, where R2 = C1).\n\n"
        "**Input Format**\nLine 1: R1 C1, then R1 rows of A; then a line with R2 C2, then R2 rows of B.\n\n"
        "**Output Format**\nR1 lines with C2 space-separated values each."),
    "Transpose of a Matrix": (
        "**Task**\nPrint the transpose of an R x C matrix.\n\n"
        "**Input Format**\nLine 1: R C. Then R rows.\n\n"
        "**Output Format**\nC lines with R space-separated values each."),
}

WEEKS_1_4 = [
    {"order": 1, "name": "Week 1: Introduction to Programming",
     "topic": "Variables, Data Types and Operators",
     "description": "Revision of variables, data types, operators and formatted output.",
     "questions": W1_questions, "descriptions": W1_descriptions},
    {"order": 2, "name": "Week 2: Decision Making and Looping",
     "topic": "Conditionals, Loops and Patterns",
     "description": "Conditionals, loops and classic number patterns.",
     "questions": W2_questions, "descriptions": W2_descriptions},
    {"order": 3, "name": "Week 3: Logic Building and Workflows",
     "topic": "Flow Control, Arrays and Math Coding",
     "description": "Digit-play problems and iterative logic building.",
     "questions": W3_questions, "descriptions": W3_descriptions},
    {"order": 4, "name": "Week 4: Functions and Arrays",
     "topic": "Array Operations, Matrix Handling and Searching",
     "description": "Array scans, rotations and 2-D matrix arithmetic.",
     "questions": W4_questions, "descriptions": W4_descriptions},
]

"""Third Year Training — one module per CS/IT subject, 5 questions each."""

import re
import sys
from fractions import Fraction


def ints():
    return sys.stdin.read().split()


def text_lines():
    return [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]


# ---------------------------------------------------------------- Module: Compiler Design
def trunc_div(a, b):
    """Truncate towards zero without first losing integer precision in a float."""
    if b == 0:
        raise ValueError("Division by zero is outside the expression grammar.")
    quotient = abs(a) // abs(b)
    return -quotient if (a < 0) != (b < 0) else quotient


def apply_token(out, op):
    if op not in {"+", "-", "*", "/"} or len(out) < 2:
        raise ValueError("Invalid expression.")
    b = out.pop()
    a = out.pop()
    if op == "+":
        out.append(a + b)
    elif op == "-":
        out.append(a - b)
    elif op == "*":
        out.append(a * b)
    else:
        out.append(trunc_div(a, b))


def infix_evaluator():
    s = text_lines()[0]
    if not re.fullmatch(r"[0-9]+(?:[+*/-][0-9]+)*", s):
        raise ValueError("Expected non-negative integer operands separated by operators.")
    prec = {"+": 1, "-": 1, "*": 2, "/": 2}
    out, ops = [], []
    for token in re.findall(r"[0-9]+|[+*/-]", s):
        if token.isdigit():
            out.append(int(token))
        else:
            while ops and prec[ops[-1]] >= prec[token]:
                apply_token(out, ops.pop())
            ops.append(token)
    while ops:
        apply_token(out, ops.pop())
    print(out[0])


def postfix_evaluator():
    stack = []
    for t in text_lines()[0].split():
        if t.isdigit():
            stack.append(int(t))
        else:
            apply_token(stack, t)
    if len(stack) != 1:
        raise ValueError("Invalid postfix expression.")
    print(stack[0])


def lexer_token_counts():
    words = numbers = 0
    for t in text_lines()[0].split():
        if t.isdigit():
            numbers += 1
        else:
            words += 1
    print(words, numbers)


def dfa_ends_with_01():
    s = text_lines()[0]
    state = 0  # 0 = start/other, 1 = seen trailing '0', 2 = ends with '01'
    for ch in s:
        if state == 0:
            state = 1 if ch == "0" else 0
        elif state == 1:
            state = 2 if ch == "1" else 1
        else:
            state = 1 if ch == "0" else 0
    print("Accept" if state == 2 else "Reject")


def parse_tree_count():
    # Catalan numbers: the number of structurally unique binary trees / parenthesizations.
    n = int(ints()[0])
    c = [1] * (n + 1)
    for i in range(1, n + 1):
        c[i] = sum(c[j] * c[i - 1 - j] for j in range(i))
    print(c[n])


M21_questions = [
    ("Infix Expression Evaluator", "medium", infix_evaluator,
     ["2+3*4-5", "9-2+3*4", "10/3+1", "8/2/2", "9007199254740993/1", "0-10+3"],
     (["6*7-3*2"], "36"), "Infix Expression Evaluator"),
    ("Postfix Expression Value", "easy", postfix_evaluator,
     ["5 1 2 + 4 * + 3 -", "9 3 / 2 +", "4 6 * 2 /", "2 9 - 3 /", "9007199254740993 1 /"],
     (["6 2 /"], "3"), "Postfix Expression Value"),
    ("Lexer: Words and Numbers", "easy", lexer_token_counts,
     ["for i in 2026 loop 99", "x1 y2 77", "print hello"], (["id 42 done"], "2 1"),
     "Lexer: Words and Numbers"),
    ("DFA Acceptance Verdict", "medium", dfa_ends_with_01,
     ["1101", "011", "0101"], (["1001"], "Accept"), "DFA Acceptance Verdict"),
    ("Unique Parse Tree Count", "hard", parse_tree_count,
     ["3", "1", "5"], (["4"], "14"), "Unique Parse Tree Count"),
]

M21_desc = {
    "Infix Expression Evaluator": "**Task**\nEvaluate an infix expression containing non-negative integer operands (possibly multi-digit) and the operators + - * /\nwith the usual precedence (* and / bind tighter) and left-to-right associativity.\nDivision truncates toward zero. There are no parentheses or unary operators. Expressions are valid,\nno division by zero occurs, and operands and intermediate results fit signed 64-bit integers.\n\n**Input Format**\nOne line: the expression without spaces.\n\n**Output Format**\nThe integer result.",
    "Postfix Expression Value": "**Task**\nEvaluate a valid postfix (reverse Polish) expression with a stack of operands.\nOperands are non-negative integers; operators are + - * /. Division truncates toward zero,\nincluding negative intermediate results. No division by zero occurs; operands and intermediate\nresults fit signed 64-bit integers.\n\n**Input Format**\nOne line: space-separated postfix tokens.\n\n**Output Format**\nThe integer result.",
    "Lexer: Words and Numbers": "**Task**\nWork as a tiny lexer: classify each whitespace-separated token as a word or a number\n(digits only), then report the totals.\n\n**Input Format**\nOne line of tokens.\n\n**Output Format**\n`words numbers`.",
    "DFA Acceptance Verdict": "**Task**\nSimulate a three-state DFA that accepts exactly the binary strings over {0,1} that END with\nthe substring `01`. The states track no matching suffix, a trailing 0, or a trailing 01.\nA 0 always moves to the trailing-zero state; a 1 after that state accepts, otherwise it\nreturns to the no-matching-suffix state. Acceptance is decided after the whole input.\n\n**Input Format**\nOne line: a non-empty binary string.\n\n**Output Format**\n`Accept` or `Reject`.",
    "Unique Parse Tree Count": "**Task**\nCount the structurally distinct binary-parse trees for a chain of n operators — equivalently\nthe number of distinct full parenthesizations of n + 1 operands (the n-th Catalan number).\n\n**Input Format**\nOne integer n (1 <= n <= 15).\n\n**Output Format**\nThe Catalan count C(n).",
}


# ---------------------------------------------------------------- Module: Computer Networks
def hamming_distance():
    s1, s2 = text_lines()[:2]
    if len(s1) != len(s2):
        raise ValueError("Codewords must have equal length.")
    print(sum(1 for a, b in zip(s1, s2) if a != b))


def parity_verdict():
    s = text_lines()[0]
    print("Even" if s.count("1") % 2 == 0 else "Odd")


def ones_complement_checksum():
    words = [int(v) for v in ints()]
    if any(not 0 <= word <= 65535 for word in words):
        raise ValueError("Checksum words must fit 16 bits.")
    total = sum(words)
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    print((~total) & 65535)


def sliding_window_rounds():
    n, window, rtt = map(int, ints()[:3])
    rounds = (n + window - 1) // window
    print(rounds, rounds * rtt)


def bit_stuffing():
    s = text_lines()[0]
    out = []
    run = 0
    for ch in s:
        out.append(ch)
        if ch == "1":
            run += 1
            if run == 5:
                out.append("0")
                run = 0
        else:
            run = 0
    print("".join(out))


M22_questions = [
    ("Hamming Distance Between Codewords", "easy", hamming_distance,
     ["1010\n0110", "111000\n111000", "0000\n1111"], (["1100", "1010"], "2"),
     "Hamming Distance Between Codewords"),
    ("Parity Check Verdict", "easy", parity_verdict,
     ["1011001", "111000", "0"], (["1011"], "Odd"), "Parity Check Verdict"),
    ("One's Complement Checksum", "medium", ones_complement_checksum,
     ["0 0", "1 2 3", "65535 1", "65535", "65535 65535", ""], (["40000 40000"], "51070"),
     "One's Complement Checksum"),
    ("Sliding Window Protocol Rounds", "medium", sliding_window_rounds,
     ["10 4 5", "7 7 2", "8 3 4"], (["5 2 3"], "3 9"), "Sliding Window Protocol Rounds"),
    ("Frame Bit Stuffing", "medium", bit_stuffing,
     ["1111101", "0111110", "11011"], (["11111"], "111110"), "Frame Bit Stuffing"),
]

M22_desc = {
    "Hamming Distance Between Codewords": "**Task**\nCompare two equal-length binary codewords bit by bit and print the Hamming distance (the\nnumber of positions in which they differ).\n\n**Input Format**\nTwo lines, one binary string each (same length).\n\n**Output Format**\nThe distance.",
    "Parity Check Verdict": "**Task**\nCount the 1 bits of a frame and report the parity it would use: print `Even` when the number\nof 1s is even, `Odd` otherwise.\n\n**Input Format**\nOne line: a binary string.\n\n**Output Format**\n`Even` or `Odd`.",
    "One's Complement Checksum": "**Task**\nCompute the Internet-style checksum of a stream of 16-bit words given as decimal integers.\nAdd the words using end-around carry: repeatedly add any carry above bit 15 back into the\nlow 16 bits. Then invert the 16 result bits. A folded sum of 65535 has checksum 0.\n\n**Input Format**\nA stream of integers from 0 through 65535 (possibly empty).\n\n**Output Format**\nThe checksum value. An empty stream or all-zero words print 65535.",
    "Sliding Window Protocol Rounds": "**Task**\nWith a window of W packets per transmission round and one round-trip delay RTT per round,\ncompute how many rounds N packets take (ceil(N / W)) and the total time in the same units\n(rounds x RTT).\n\n**Input Format**\nThree integers: N packets, window W, RTT.\n\n**Output Format**\n`rounds total_time`.",
    "Frame Bit Stuffing": "**Task**\nApply bit stuffing to a frame: after every run of five consecutive 1 bits insert a 0 bit,\nso the receiver never mistakes data for the flag pattern. Runs restart counting after the\nstuff bit.\n\n**Input Format**\nOne line: the frame's bits.\n\n**Output Format**\nThe stuffed frame.",
}


# ---------------------------------------------------------------- Module: Software Engineering
def cyclomatic_complexity():
    n, e = map(int, ints()[:2])
    print(e - n + 2)


def decision_count():
    lines = sys.stdin.read().splitlines()
    n = int(lines[0].split()[0])
    keywords = {"if", "elif", "while", "for"}
    count = 0
    for line in lines[1:n + 1]:
        count += sum(1 for t in line.split() if t in keywords)
    print(count + 1)


def cocomo_organic():
    kloc = float(ints()[0])
    print("%.2f" % (2.4 * (kloc ** 1.05)))


def defect_density():
    lines = text_lines()
    m = int(lines[0].split()[0])
    kloc = defects = 0
    for line in lines[1:m + 1]:
        k, d = map(int, line.split())
        kloc += k
        defects += d
    print("%.2f" % (defects / kloc) if kloc else "Undefined")


def function_point_estimate():
    tokens = ints()
    count = int(tokens[0])
    factors = list(map(int, tokens[1:15]))
    print("%.1f" % (count * (0.65 + 0.01 * sum(factors))))


M23_questions = [
    ("Cyclomatic Complexity", "easy", cyclomatic_complexity,
     ["1 0", "5 4", "6 9"], (["4 5"], "3"), "Cyclomatic Complexity"),
    ("Decision Count in Pseudocode", "medium", decision_count,
     ["3\nif x > 0 then\nwhile y do\nelse z", "3\n\nif x then\nfor i do"], (["2\nfor i = 1 to n\nif a then"], "3"),
     "Decision Count in Pseudocode"),
    ("Effort by COCOMO (Organic)", "medium", cocomo_organic,
     ["32", "5"], (["10"], "26.93"), "Effort by COCOMO (Organic)"),
    ("Aggregate Defect Density", "medium", defect_density,
     ["2\n5 10\n5 5", "3\n2 1\n3 4\n5 2", "1\n0 0"], (["2\n4 3\n6 9"], "1.20"),
     "Aggregate Defect Density"),
    ("Function Point Adjustment", "medium", function_point_estimate,
     ["100 3 4 4 3 5 3 4 4 3 5 3 4 4 3"], (["200 3 3 3 3 3 3 3 3 3 3 3 3 3 3"], "214.0"),
     "Function Point Adjustment"),
]

M23_desc = {
    "Cyclomatic Complexity": "**Task**\nMcCabe's metric: analyse a control-flow graph with N nodes and E edges and print its\ncyclomatic complexity E - N + 2.\n\n**Input Format**\nTwo integers: N nodes, E edges.\n\n**Output Format**\nThe complexity.",
    "Decision Count in Pseudocode": "**Task**\nScan pseudocode for decision points: every `if`, `elif`, `while` or `for` token adds one.\nPrint decisions + 1 (the cyclomatic complexity of the code).\n\n**Input Format**\nFirst line: the number of lines N. Then N lines of pseudocode.\n\n**Output Format**\nDecisions + 1.",
    "Effort by COCOMO (Organic)": "**Task**\nApply the organic-mode COCOMO effort model to a project of the given size:\neffort = 2.4 x KLOC^1.05 person-months.\n\n**Input Format**\nOne integer: KLOC.\n\n**Output Format**\nThe effort with exactly 2 decimals.",
    "Aggregate Defect Density": "**Task**\nSum the sizes and defects of all delivered modules and print the overall defect density:\ntotal defects divided by total KLOC. If total KLOC is zero, the density is undefined.\n\n**Input Format**\nFirst line: the number of modules M. Then M lines of non-negative integers `kloc defects`.\n\n**Output Format**\nThe density with exactly 2 decimals, or `Undefined` when total KLOC is zero.",
    "Function Point Adjustment": "**Task**\nAdjust a function point total by the 14 system characteristics: each factor Fi is scored\n1-5. Multiply the unadjusted count by (0.65 + 0.01 x sum of all 14 Fi).\n\n**Input Format**\nFirst: the unadjusted count. Then 14 influence factors.\n\n**Output Format**\nThe adjusted function points with exactly 1 decimal.",
}


# ---------------------------------------------------------------- Module: Database Management Systems
def primary_key_dedup():
    lines = text_lines()
    n = int(lines[0].split()[0])
    seen = set()
    out = []
    for line in lines[1:n + 1]:
        pid = int(line.split()[0])
        if pid not in seen:
            seen.add(pid)
            out.append(line)
    for row in out:
        print(row)


def join_cardinality():
    toks = sys.stdin.read().split()
    ptr = 0
    n = int(toks[ptr]); ptr += 1
    left = {}
    for _ in range(n):
        k = int(toks[ptr]); ptr += 2  # key, payload ignored
        left[k] = left.get(k, 0) + 1
    m = int(toks[ptr]); ptr += 1
    right = {}
    for _ in range(m):
        k = int(toks[ptr]); ptr += 2
        right[k] = right.get(k, 0) + 1
    total = 0
    for k, c in left.items():
        total += c * right.get(k, 0)
    print(total)


def two_phase_locking():
    rows = text_lines()
    r = int(rows[0].split()[0])
    holders = {}
    grants = []
    for line in rows[1:r + 1]:
        pid, mode, key = line.split()
        pid = int(pid)
        held = holders.get(key, [])
        conflict = False
        for hpid, hmode in held:
            if hpid != pid and (hmode == "W" or mode == "W"):
                conflict = True
                break
        if conflict:
            grants.append("WAIT")
        else:
            if (pid, mode) not in held:
                holders.setdefault(key, []).append((pid, mode))
            grants.append("GRANTED")
    for g in grants:
        print(g)


def range_count_index():
    toks = list(map(int, ints()))
    n = toks[0]
    vals = sorted(toks[1:1 + n])
    q = toks[1 + n]
    ptr = 2 + n
    out = []
    import bisect
    for _ in range(q):
        lo, hi = toks[ptr], toks[ptr + 1]
        ptr += 2
        out.append(str(max(0, bisect.bisect_right(vals, hi) - bisect.bisect_left(vals, lo))))
    print(" ".join(out))


def grouped_grades():
    lines = text_lines()
    n = int(lines[0].split()[0])
    agg = {}
    for line in lines[1:n + 1]:
        name, grade = line.split()[0], int(line.split()[1])
        cnt, tot = agg.get(name, (0, 0))
        agg[name] = (cnt + 1, tot + grade)
    for name in sorted(agg):
        cnt, tot = agg[name]
        print("%s %d %d" % (name, cnt, tot // cnt))


M24_questions = [
    ("Deduplicate by Primary Key", "easy", primary_key_dedup,
     ["3\n1 ann\n2 bob\n1 ann", "4\n10 x\n11 y\n10 z\n12 w", "3\n01 ann\n1 bob\n2 cy", "0"], (["2\n7 a\n7 b"], "7 a"),
     "Deduplicate by Primary Key"),
    ("Inner Join Cardinality", "medium", join_cardinality,
     ["2\n1 x\n1 y\n2\n1 p\n3 q", "3\n5 a\n5 b\n6 c\n2\n5 d\n6 e"],
     (["1\n2 v\n1\n2 w"], "1"), "Inner Join Cardinality"),
    ("Two-Phase Lock Verdicts", "hard", two_phase_locking,
     ["3\n1 W x\n2 R x\n1 R x", "4\n1 R k\n2 W k\n3 W k\n4 R k"],
     (["2\n1 W a\n2 W b"], "GRANTED\nGRANTED"), "Two-Phase Lock Verdicts"),
    ("Range Count via Sorted Index", "easy", range_count_index,
     ["5\n1 3 5 7 9\n2\n1 4\n5 9", "4\n2 4 4 8\n3\n2 4\n5 5\n1 10", "3\n1 2 3\n1\n5 0"],
     (["3\n10 20 30\n2\n20 30\n15 35"], "2 2"), "Range Count via Sorted Index"),
    ("Grouped Grade Report", "medium", grouped_grades,
     ["3\nann 80\nbob 70\nann 90", "4\nann 80\nbob 70\nann 90\nbob 60"],
     (["2\nzoe 10\nzoe 11"], "zoe 2 10"), "Grouped Grade Report"),
]

M24_desc = {
    "Deduplicate by Primary Key": "**Task**\nRead table rows `id name` and enforce an integer primary key on `id`: keep the first row for every\nnumeric id and print the surviving rows in insertion order, retaining the first row's text.\nLeading zeros do not make a new key (01 and 1 are the same key).\n\n**Input Format**\nFirst line: N rows. Then N lines `id name`, with an integer id and one-word name.\n\n**Output Format**\nThe deduplicated rows, one `id name` per line.",
    "Inner Join Cardinality": "**Task**\nTwo relations join on their first column. Count how many pairs of rows (one from each side)\nshare the join key — the row count an inner join over the key would produce.\n\n**Input Format**\nFirst the left side: a count N, then N lines `key payload`; then a count M, then M lines\n`key payload` for the right side.\n\n**Output Format**\nThe joined row count.",
    "Two-Phase Lock Verdicts": "**Task**\nGrant or wait on lock requests with two-phase-locking semantics. A write (W) on a key needs\nno other holder by a different pid; a read (R) conflicts only with another pid's W. Repeat\nrequests by the SAME pid on a key it already holds are granted again.\n\n**Input Format**\nFirst line: R requests. Then R lines `pid mode key`.\n\n**Output Format**\n`GRANTED` or `WAIT`, one per request.",
    "Range Count via Sorted Index": "**Task**\nA sorted index over N keys answers range queries in O(log N). For each query `[lo, hi]`\nprint how many indexed keys fall inside (inclusive). A reversed range (lo > hi) contains no keys.\n\n**Input Format**\nFirst line: N. Second line: N keys (may repeat). Third line: the query count Q. Then Q\nlines `lo hi`.\n\n**Output Format**\nSpace-separated counts.",
    "Grouped Grade Report": "**Task**\nAggregate a grade sheet with GROUP BY semantics: for every student print how many marks they\nhave and the average mark floored to an integer. Report students in alphabetical order.\n\n**Input Format**\nFirst line: N rows. Then N lines `name grade`.\n\n**Output Format**\nOne `name count avg_floored` line per student, sorted by name.",
}


# ---------------------------------------------------------------- Module: Artificial Intelligence
def vacuum_world_actions():
    cells = text_lines()[0]
    dirt = cells.count("1")
    print(len(cells) - 1 + dirt)


def manhattan_heuristic():
    x1, y1, x2, y2 = map(int, ints()[:4])
    print(abs(x1 - x2) + abs(y1 - y2))


def knn_majority():
    toks = list(map(int, ints()))
    ptr = 0
    k, m = toks[ptr], toks[ptr + 1]
    if not 1 <= k <= m or len(toks) != 2 + 3 * m + 2:
        raise ValueError("Expected K M, M labelled points and exactly one query, with 1 <= K <= M.")
    ptr += 2
    pts = []
    for _ in range(m):
        x, y, lab = toks[ptr], toks[ptr + 1], toks[ptr + 2]
        if lab not in (0, 1):
            raise ValueError("KNN labels must be 0 or 1.")
        ptr += 3
        pts.append((x, y, lab))
    qx, qy = toks[ptr], toks[ptr + 1]
    ranked = sorted(pts, key=lambda p: ((p[0] - qx) ** 2 + (p[1] - qy) ** 2, p[2]))
    top = ranked[:k]
    ones = sum(1 for p in top if p[2] == 1)
    # majority wins; an exact split vote resolves to 0 (per the task statement)
    print(1 if ones * 2 > k else 0)


def minimax_two_ply():
    toks = list(map(int, ints()))
    b = toks[0]
    best = None
    for g in range(b):
        leaves = toks[1 + g * b: 1 + (g + 1) * b]
        val = min(leaves)
        if best is None or val > best:
            best = val
    print(best)


def naive_bayes_posterior():
    prior, sens, spec = map(int, ints()[:3])
    num = sens * prior
    den = num + (100 - spec) * (100 - prior)
    print("%.1f" % (100 * num / den) if den else "Undefined")


M25_questions = [
    ("Vacuum World Action Count", "easy", vacuum_world_actions,
     ["0000", "1111", "1001"], (["101"], "4"), "Vacuum World Action Count"),
    ("A* Manhattan Heuristic", "easy", manhattan_heuristic,
     ["1 2 4 6", "0 0 5 3"], (["2 3 2 9"], "6"), "A* Manhattan Heuristic"),
    ("K-Nearest Neighbours Verdict", "medium", knn_majority,
     ["3 3\n0 0 0\n1 1 1\n2 2 1\n1 0", "1 4\n0 0 0\n5 5 1\n1 1 0\n4 4 1\n2 0", "1 2\n1 0 1\n-1 0 0\n0 0", "2 2\n0 0 0\n1 1 1\n0 0"],
     (["3 3\n0 0 0\n4 4 0\n10 10 1\n1 1"], "0"), "K-Nearest Neighbours Verdict"),
    ("Two-Ply Minimax on a Tree", "medium", minimax_two_ply,
     ["2\n8 3\n5 7"], (["3\n4 2 6\n9 1 5\n3 8 2"], "2"), "Two-Ply Minimax on a Tree"),
    ("Naive Bayes Posterior", "hard", naive_bayes_posterior,
     ["1 99 99", "50 90 90", "0 90 100", "0 90 0", "100 90 90"], (["1 99 95"], "16.7"), "Naive Bayes Posterior"),
]

M25_desc = {
    "Vacuum World Action Count": "**Task**\nA simple reflex vacuum agent walks a row of cells left to right. Each move between cells\ncosts 1 action; sucking a dirty cell (a `1`) also costs 1 action. Count the total actions\nthe agent performs to reach the far right with every cell clean.\n\n**Input Format**\nOne line: the cell states `0` (clean) / `1` (dirty).\n\n**Output Format**\nThe action count.",
    "A* Manhattan Heuristic": "**Task**\nCompute the classic Manhattan heuristic between a search state and the goal: |dx| + |dy|.\n\n**Input Format**\nFour integers: x1 y1 x2 y2.\n\n**Output Format**\nThe heuristic value.",
    "K-Nearest Neighbours Verdict": "**Task**\nClassify a query point with k-nearest neighbours over labelled 2-D points (Euclidean\ndistance). Distance ties break by the smaller label, and a split vote resolves to 0.\n\n**Input Format**\nFirst line: K and M (1 <= K <= M). Then M lines `x y label` (label 0 or 1).\nLast line: the single query `x y`. All coordinates are integers.\n\n**Output Format**\nThe predicted label (0 or 1).",
    "Two-Ply Minimax on a Tree": "**Task**\nRun minimax on a two-level game tree: the MIN player controls each branch (picks the\nsmallest leaf), the MAX player then picks the best branch. Print the value the root picks.\n\n**Input Format**\nFirst line: the branching factor B. Then B lines, each containing B leaf scores.\n\n**Output Format**\nThe root's value.",
    "Naive Bayes Posterior": "**Task**\nBayes' rule with percentages: given the prior P(disease), the test sensitivity P(pos | dis),\nand the specificity (P(neg | healthy)), print the posterior P(disease | pos) as a percentage.\nIf a positive test has zero probability, this conditional probability is undefined.\n\n**Input Format**\nThree integers from 0 through 100: prior, sensitivity, specificity (all in percent).\n\n**Output Format**\nThe posterior percentage with exactly 1 decimal, or `Undefined` when P(pos) is zero.",
}


# ---------------------------------------------------------------- Module: Machine Learning
def linear_regression_slope():
    toks = list(map(int, ints()))
    n = toks[0]
    xs = toks[1:1 + n * 2:2]
    ys = toks[2:1 + n * 2:2]
    if n < 1 or len(toks) != 1 + 2 * n:
        raise ValueError("Expected N >= 1 and N coordinate pairs.")
    # Integer totals avoid cancellation when large x values are very close.
    cov = n * sum(x * y for x, y in zip(xs, ys)) - sum(xs) * sum(ys)
    var = n * sum(x * x for x in xs) - sum(xs) ** 2
    print("%.2f" % (cov / var) if var else "Undefined")


def median_and_mode():
    vals = list(map(int, ints()))
    vals.sort()
    n = len(vals)
    if n % 2:
        med = vals[n // 2]
    else:
        med = (vals[n // 2 - 1] + vals[n // 2]) // 2
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    max_count = max(counts.values())
    mode = min(v for v, c in counts.items() if c == max_count)
    print(med, mode)


def nearest_centroid():
    toks = list(map(int, ints()))
    ptr = 0
    m = toks[ptr]; ptr += 1
    sums = {0: [0, 0, 0], 1: [0, 0, 0]}
    for _ in range(m):
        x, y, lab = toks[ptr], toks[ptr + 1], toks[ptr + 2]
        ptr += 3
        bucket = sums[lab]
        bucket[0] += x
        bucket[1] += y
        bucket[2] += 1
    cent = {}
    for lab, (sx, sy, cnt) in sums.items():
        if cnt:
            cent[lab] = (Fraction(sx, cnt), Fraction(sy, cnt))
    if not cent:
        raise ValueError("At least one training point is required.")
    q = toks[ptr]; ptr += 1
    out = []
    for _ in range(q):
        x, y = toks[ptr], toks[ptr + 1]
        ptr += 2
        label = min(cent, key=lambda lab: ((x - cent[lab][0]) ** 2 + (y - cent[lab][1]) ** 2, lab))
        out.append(str(label))
    print("\n".join(out))


def confusion_metrics():
    tp, tn, fp, fn = map(int, ints()[:4])
    total = tp + tn + fp + fn
    acc = (tp + tn) / total if total else 0
    prec = tp / (tp + fp) if tp + fp else 0
    print("%.2f %.2f" % (acc, prec))


def kmeans_one_step():
    toks = list(map(int, ints()))
    ptr = 0
    k, n = toks[ptr], toks[ptr + 1]
    if k < 1 or n < 0 or len(toks) != 2 + 2 * n + 2 * k:
        raise ValueError("Expected K >= 1, N >= 0, N points and K centroids.")
    ptr += 2
    pts = []
    for _ in range(n):
        pts.append((toks[ptr], toks[ptr + 1]))
        ptr += 2
    cents = []
    for _ in range(k):
        cents.append((toks[ptr], toks[ptr + 1]))
        ptr += 2
    sums = [(0, 0, 0) for _ in range(k)]
    for x, y in pts:
        best, bd = 0, None
        for i, (cx, cy) in enumerate(cents):
            d = (x - cx) ** 2 + (y - cy) ** 2
            if bd is None or d < bd:
                best, bd = i, d
        s, t, c = sums[best]
        sums[best] = (s + x, t + y, c + 1)
    for index, (s, t, c) in enumerate(sums):
        if c:
            print(s // c, t // c)
        else:
            print(*cents[index])


M26_questions = [
    ("Least Squares Slope", "medium", linear_regression_slope,
     ["4\n1 2\n2 2\n3 4\n4 4", "3\n0 1\n1 2\n2 3", "2\n7 1\n7 9", "3\n9007199254740992 1\n9007199254740993 4\n9007199254740994 7"], (["3\n1 2\n2 5\n3 8"], "3.00"),
     "Least Squares Slope"),
    ("Feature Median and Mode", "medium", median_and_mode,
     ["5 3 3 3 9", "1 2 3 4"], (["1 2 2 3"], "2 2"), "Feature Median and Mode"),
    ("Nearest Centroid Classifier", "medium", nearest_centroid,
     ["4\n0 0 0\n2 2 0\n10 10 1\n12 12 1\n2\n1 1\n11 11", "2\n0 0 0\n4 4 1\n1\n2 2", "1\n3 4 1\n2\n0 0\n3 4"],
     (["3\n0 0 0\n4 4 0\n10 10 1\n1\n1 1"], "0"), "Nearest Centroid Classifier"),
    ("Accuracy and Precision", "easy", confusion_metrics,
     ["8 2 2 8", "3 5 1 1", "0 0 0 0", "0 8 0 2"], (["9 0 1 0"], "0.90 0.90"), "Accuracy and Precision"),
    ("One K-Means Step", "hard", kmeans_one_step,
     ["2 4\n1 1\n2 2\n10 10\n11 11\n0 0\n9 9", "2 3\n1 1\n1 2\n2 2\n2 2\n1 1", "2 2\n1 1\n2 2\n0 0\n100 100", "2 0\n-1 -1\n9 9", "2 1\n1 0\n0 0\n2 0"],
     (["2 2\n3 3\n6 6\n0 0\n10 10"], "3 3\n6 6"), "One K-Means Step"),
]

M26_desc = {
    "Least Squares Slope": "**Task**\nFit the least-squares line to N points (x, y): slope = covariance(x, y) / variance(x).\nWhen every x is equal, the slope is undefined.\n\n**Input Format**\nFirst line: N >= 1. Then N integer pairs: line `x y`.\n\n**Output Format**\nThe slope with exactly 2 decimals, or `Undefined` when the variance of x is zero.",
    "Feature Median and Mode": "**Task**\nSummarise one feature column: print its median (integer; for an even count, the floored mean\nof the two central values) and its mode — the SMALLEST among the most frequent values.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\n`median mode`.",
    "Nearest Centroid Classifier": "**Task**\nCompute each non-empty class (labels 0 and 1) centroid as the mean of its labelled 2-D points, then\nclassify queries to the closer centroid (Euclidean; an exact tie picks 0). If only one class\nhas training points, assign every query to that class.\n\n**Input Format**\nFirst line: M >= 1 training points. Then M lines of integers `x y label`. Then a line with Q,\nfollowed by Q lines with a query `x y`.\n\n**Output Format**\nOne predicted label per query.",
    "Accuracy and Precision": "**Task**\nFrom a confusion matrix print accuracy = (TP + TN) / total and precision = TP / (TP + FP),\neach with exactly 2 decimals. Define either metric as 0.00 when its denominator is zero.\n\n**Input Format**\nFour non-negative integers: TP TN FP FN.\n\n**Output Format**\n`accuracy precision`.",
    "One K-Means Step": "**Task**\nPerform a single Lloyd iteration of k-means with integer coordinates: assign each point to\nthe nearest initial centroid (squared Euclidean; ties pick the lower index), then output each\ncentroid updated to the floored mean of its assigned points. Keep the initial coordinates\nunchanged for a cluster that receives no points.\n\n**Input Format**\nFirst line: K >= 1 and N >= 0. Then N lines of points `x y`. Then K lines of initial centroids `x y`.\n\n**Output Format**\nK lines, the updated centroids `x y` in the input centroid order.",
}

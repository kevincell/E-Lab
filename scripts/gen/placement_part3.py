"""Placement Training — weeks 9-11 (data structures + competitive)."""

import sys


def ints():
    return sys.stdin.read().split()


# ---------------------------------------------------------------- Week 9: stacks & queues
def stack_ops():
    toks = sys.stdin.read().split()
    n = int(toks[0])
    i = 1
    stack = []
    out = []
    while i < len(toks) and len(out) < n * 2:
        while i < len(toks) and toks[i] not in ("push", "pop", "top", "size"):
            i += 1
        if i >= len(toks):
            break
        op = toks[i]; i += 1
        if op == "push":
            stack.append(toks[i]); i += 1
        elif op == "pop":
            out.append(stack.pop() if stack else "-1")
        elif op == "top":
            out.append(stack[-1] if stack else "-1")
        elif op == "size":
            out.append(str(len(stack)))
    print(" ".join(out))


def balanced_brackets():
    for s in [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]:
        pairs = {")": "(", "]": "[", "}": "{"}
        stack = []
        ok = True
        for ch in s:
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                if not stack or stack.pop() != pairs[ch]:
                    ok = False
                    break
        print("Balanced" if ok and not stack else "Unbalanced")


def queue_ops():
    toks = sys.stdin.read().split()
    n = int(toks[0])
    i = 1
    queue = []
    out = []
    while i < len(toks) and len(out) < n * 2:
        while i < len(toks) and toks[i] not in ("push", "pop", "front", "size"):
            i += 1
        if i >= len(toks):
            break
        op = toks[i]; i += 1
        if op == "push":
            queue.append(toks[i]); i += 1
        elif op == "pop":
            out.append(queue.pop(0) if queue else "-1")
        elif op == "front":
            out.append(queue[0] if queue else "-1")
        elif op == "size":
            out.append(str(len(queue)))
    print(" ".join(out))


def reverse_via_stack():
    s = sys.stdin.read().strip()
    print(s[::-1])


def postfix_eval():
    toks = sys.stdin.read().split()
    stack = []
    for t in toks:
        if t in ("+", "-", "*", "/"):
            b = stack.pop()
            a = stack.pop()
            if t == "+":
                stack.append(a + b)
            elif t == "-":
                stack.append(a - b)
            elif t == "*":
                stack.append(a * b)
            else:
                q = abs(a) // abs(b)
                stack.append(q if (a < 0) == (b < 0) else -q)
        else:
            stack.append(int(t))
    print(stack[-1])


def next_greater():
    vals = list(map(int, sys.stdin.read().split()))
    out = []
    for i, v in enumerate(vals):
        nxt = -1
        for w in vals[i + 1:]:
            if w > v:
                nxt = w
                break
        out.append(str(nxt))
    print(" ".join(out))


def min_stack():
    toks = sys.stdin.read().split()
    n = int(toks[0])
    i = 1
    stack = []
    out = []
    while i < len(toks) and len(out) < n * 2:
        while i < len(toks) and toks[i] not in ("push", "pop", "min"):
            i += 1
        if i >= len(toks):
            break
        op = toks[i]; i += 1
        if op == "push":
            stack.append(int(toks[i])); i += 1
        elif op == "pop":
            stack.pop() if stack else None
        elif op == "min":
            out.append(str(min(stack)) if stack else "-1")
    print(" ".join(out))


def stock_span():
    prices = [int(p) for p in sys.stdin.read().split()]
    spans = []
    for i, p in enumerate(prices):
        s = 1
        j = i - 1
        while j >= 0 and prices[j] <= p:
            s += 1
            j -= 1
        spans.append(str(s))
    print(" ".join(spans))


def middle_of_list():
    vals = [int(v) for v in sys.stdin.read().split()]
    print(vals[len(vals) // 2])


def infix_to_postfix():
    expr = [l.strip() for l in sys.stdin.read().splitlines() if l.strip()][0]
    prec = {"+": 1, "-": 1, "*": 2, "/": 2}
    stack = []
    out = []
    for ch in expr:
        if ch.isalnum() or ch.isdigit():
            out.append(ch)
        elif ch == "(":
            stack.append(ch)
        elif ch == ")":
            while stack and stack[-1] != "(":
                out.append(stack.pop())
            stack.pop() if "(" in stack else None
        elif ch in prec:
            while stack and stack[-1] in prec and prec[stack[-1]] >= prec[ch]:
                out.append(stack.pop())
            stack.append(ch)
    while stack:
        top = stack.pop()
        if top != "(":
            out.append(top)
    print("".join(out))


W9_questions = [
    ("Stack Operations", "medium", stack_ops,
     [
         "5\npush 10 push 20 top size pop pop",
         "4\npush 1 pop top push 7",
     ],
     (["6\npush 4 pop pop pop"], "4 -1 -1"), "Stack Operations"),
    ("Balanced Brackets", "medium", balanced_brackets,
     ["([]{})", "([)]", "((", "{[()]}"],
     (["()[]{}"], "Balanced"), "Balanced Brackets"),
    ("Queue Operations", "medium", queue_ops,
     ["5\npush 1 push 2 front size pop pop"],
     (["4\npush 5 push 2 pop front"], "5 2"), "Queue Operations"),
    ("Reverse Text with a Stack", "easy", reverse_via_stack, ["abcd", "hello world"], (["xyz"], "zyx"),
     "Reverse Text with a Stack"),
    ("Evaluate Postfix", "medium", postfix_eval,
     ["5 1 2 + 4 * + 3 -", "2 3 * 4 -", "10 2 /"],
     (["6 2 3 + - 3 8 2 / 2 * + +"], "12"), "Evaluate Postfix"),
    ("Next Greater Element", "medium", next_greater, ["4 5 2 25", "13 7 6 12"],
     (["1 2 3 4"], "2 3 4 -1"), "Next Greater Element"),
    ("Stack with Minimum", "medium", min_stack,
     ["4\npush 5 push 2 min push 7"],
     (["4\npush 5 push 2 push 1 min pop"], "1"), "Stack with Minimum"),
    ("Stock Span", "hard", stock_span, ["100 80 60 70 60 75 85"], (["10 4 5 90 120 80"], "1 1 2 4 5 1"),
     "Stock Span"),
    ("Middle of a Sequence", "medium", middle_of_list, ["1 2 3 4 5", "4 9 2 7"], (["7 1 3"], "1"),
     "Middle of a Sequence"),
    ("Infix to Postfix", "hard", infix_to_postfix, ["a+b*c", "(a+b)*c", "a+b*(c^d-e)"], (["A+B"], "AB+"),
     "Infix to Postfix"),
]

W9_descriptions = {
    "Stack Operations": (
        "**Task**\nSimulate a stack from the command list. `push X` stores X; `pop` removes the top element and\nreports it (`-1` when empty); `top` reports the top element (`-1` when empty); `size` reports the count.\n\n"
        "**Input Format**\nFirst line: N commands. Second line: N commands, each one of the above (`push` is followed by a value).\n\n"
        "**Output Format**\nAll `pop` / `top` / `size` results, space-separated."),
    "Balanced Brackets": (
        "**Task**\nFor each bracket expression print `Balanced` or `Unbalanced`. Supported brackets: () [] {}.\n\n"
        "**Input Format**\nOne line containing only brackets.\n\n**Output Format**\nThe phrase."),
    "Queue Operations": (
        "**Task**\nSimulate a FIFO queue. `push X` enqueues; `pop` dequeues and reports the value (`-1` when empty);\n`front` reports the head (`-1` when empty); `size` reports the count.\n\n"
        "**Input Format**\nFirst line: N commands. Second line: the commands.\n\n"
        "**Output Format**\nThe results of `pop` / `front` / `size`, space-separated."),
    "Reverse Text with a Stack": (
        "**Task**\nPush every character of the text onto a stack and pop them to print the reversed text.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe reversed text."),
    "Evaluate Postfix": (
        "**Task**\nEvaluate a postfix (RPN) expression using a stack. Tokens are space-separated; integers may be\nnegative; `/` is integer division truncating toward zero.\n\n"
        "**Input Format**\nOne line with the postfix expression.\n\n**Output Format**\nThe final value."),
    "Next Greater Element": (
        "**Task**\nFor every element print the nearest element to its right that is strictly greater; `-1` when none.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nSpace-separated answers."),
    "Stack with Minimum": (
        "**Task**\nSimulate a stack that also reports its minimum. `push X` stores X; `pop` removes the top (no output);\n`min` prints the current minimum (`-1` when empty - max sign is a hyphen-minus).\n\n"
        "**Input Format**\nFirst line: N commands. Second line: the commands (`push` is followed by an integer).\n\n"
        "**Output Format**\nAll `min` results, space-separated, with -1 for empty."),
    "Stock Span": (
        "**Task**\nFor day i the span is the largest run of consecutive prior days (including today) whose prices do\nnot exceed today's price.\n\n"
        "**Input Format**\nA stream of daily prices.\n\n**Output Format**\nSpace-separated spans."),
    "Middle of a Sequence": (
        "**Task**\nSimulate building a linked list by appending each value, then print the middle element (element\nnumber ceil(N/2) counting from 1... specifically, the element at index N/2 with 0-based indexing).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe middle value."),
    "Infix to Postfix": (
        "**Task**\nConvert an infix expression to postfix with single-letter operands and operators + - * / and\nparentheses, using precedence and left associativity.\n\n"
        "**Input Format**\nOne line with the infix expression (no spaces).\n\n**Output Format**\nThe postfix string (no spaces).\n\n"
        "**Note**\n^ is not part of this task; expressions use only ( ) a-z + - * /."),
}


# ---------------------------------------------------------------- Week 10: linked lists & recursion
def count_nodes():
    print(len(sys.stdin.read().split()))


def list_insert_head():
    vals = list(map(int, sys.stdin.read().split()))
    print(" ".join(str(v) for v in reversed(vals)))


def delete_duplicates_sorted():
    vals = sorted(set(map(int, sys.stdin.read().split())))
    print(" ".join(map(str, vals)))


def merge_two_lists():
    toks = list(map(int, sys.stdin.read().split()))
    ptr = 0
    a = b = None
    n = toks[ptr]; ptr += 1
    a = toks[ptr:ptr + n]; ptr += n
    m = toks[ptr]; ptr += 1
    b = toks[ptr:ptr + m]; ptr += m
    merged = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i] <= b[j]:
            merged.append(a[i]); i += 1
        else:
            merged.append(b[j]); j += 1
    merged.extend(a[i:]); merged.extend(b[j:])
    print(" ".join(map(str, merged)))


def nth_from_end():
    toks = list(map(int, sys.stdin.read().split()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    print(vals[n - k] if 1 <= k <= n else "Overflow")


def swap_adjacent_pairs():
    vals = list(map(int, sys.stdin.read().split()))
    out = list(vals)
    for i in range(0, len(out) - 1, 2):
        out[i], out[i + 1] = out[i + 1], out[i]
    print(" ".join(map(str, out)))


def recursive_list_sum():
    vals = list(map(int, sys.stdin.read().split()))

    def go(i):
        if i >= len(vals):
            return 0
        return vals[i] + go(i + 1)

    print(go(0))


def recursive_list_max():
    vals = list(map(int, sys.stdin.read().split()))

    def go(i):
        if i == len(vals) - 1:
            return vals[i]
        return max(vals[i], go(i + 1))

    print(go(0))


def josephus_survivor():
    toks = list(map(int, sys.stdin.read().split()))
    n, k = toks[0], toks[1]
    people = list(range(n))
    idx = 0
    while len(people) > 1:
        idx = (idx + k - 1) % len(people)
        people.pop(idx)
    print(people[0] + 1)


def list_palindrome():
    vals = list(map(int, sys.stdin.read().split()))
    print("Palindrome" if vals == vals[::-1] else "Not a Palindrome")


W10_questions = [
    ("Count the Nodes", "easy", count_nodes, ["3 7 9", "10"], (["5 5 5"], "3"), "Count the Nodes"),
    ("Insert at Head - Final Order", "medium", list_insert_head, ["1 2 3", "5"], (["9 8 7"], "7 8 9"),
     "Insert at Head - Final Order"),
    ("Remove Duplicates - Sorted List", "medium", delete_duplicates_sorted, ["1 1 2 3 3", "5 5 5 5"],
     (["1 2 2 3"], "1 2 3"), "Remove Duplicates - Sorted List"),
    ("Merge Two Sorted Lists", "medium", merge_two_lists, ["3\n1 4 7\n3\n2 3 8"], (["1\n1\n1\n2"], "1 2"),
     "Merge Two Sorted Lists"),
    ("K-th Node from the End", "medium", nth_from_end, ["5 2\n10 20 30 40 50", "3 7\n1 2 3 4 5"],
     (["4 4\n1 2 3 4"], "1"), "K-th Node from the End"),
    ("Swap Adjacent Node Values", "medium", swap_adjacent_pairs, ["1 2 3 4", "1 2 3 4 5"],
     (["10 20 30"], "20 10 30"), "Swap Adjacent Node Values"),
    ("Recursive Sum of List", "easy", recursive_list_sum, ["1 2 3 4", "9"], (["1 2 3"], "6"),
     "Recursive Sum of List"),
    ("Recursive Max of List", "easy", recursive_list_max, ["1 9 2", "-5 -2 -9"], (["4 8 2"], "8"),
     "Recursive Max of List"),
    ("Josephus Circle", "medium", josephus_survivor, ["5 2", "7 3"], (["5 3"], "4"),
     "Josephus Circle"),
    ("List Palindrome Check", "medium", list_palindrome, ["1 2 2 1", "1 2 3 2 2"],
     (["7 7 7"], "Palindrome"), "List Palindrome Check"),
]

W10_descriptions = {
    "Count the Nodes": (
        "**Task**\nYou build a linked list by inserting each value at the end; report how many nodes it holds.\n\n"
        "**Input Format**\nA stream of integers (the values in insertion order).\n\n**Output Format**\nThe node count."),
    "Insert at Head - Final Order": (
        "**Task**\nInsert every value at the HEAD of an empty list, and print the final list order.\n\n"
        "**Input Format**\nA stream of integers (insertion order).\n\n**Output Format**\nThe list contents, head first."),
    "Remove Duplicates - Sorted List": (
        "**Task**\nFrom an ascending-sorted list keep each value once, in order.\n\n"
        "**Input Format**\nA sorted stream of integers.\n\n**Output Format**\nThe de-duplicated values."),
    "Merge Two Sorted Lists": (
        "**Task**\nMerge two ascending sorted lists into one sorted list without re-sorting after the fact — merge\nas you would with pointer walks.\n\n"
        "**Input Format**\nFirst line: N and N sorted integers. Second line: M and M sorted integers.\n\n"
        "**Output Format**\nThe merged values."),
    "K-th Node from the End": (
        "**Task**\nPrint the K-th value counting from the tail (K=1 is the last). Print `Overflow` when K exceeds\nthe node count.\n\n"
        "**Input Format**\nFirst line: N and K. Second line: N integers.\n\n**Output Format**\nThe value, or `Overflow`."),
    "Swap Adjacent Node Values": (
        "**Task**\nSwap the VALUES of every adjacent pair (odd trailing node stays put).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe rearranged values."),
    "Recursive Sum of List": (
        "**Task**\nSum the values recursively (head recursion).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe sum."),
    "Recursive Max of List": (
        "**Task**\nFind the maximum recursively.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe maximum."),
    "Josephus Circle": (
        "**Task**\nN people stand in a circle; counting starts at person 1 and every K-th person is removed until\none survives. Print the 1-based position of the survivor.\n\n"
        "**Input Format**\nN and K, space separated.\n\n**Output Format**\nThe survivor's position."),
    "List Palindrome Check": (
        "**Task**\nA list is a palindrome when its values read the same forwards and backwards. Print `Palindrome`\nor `Not a Palindrome`.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe phrase."),
}


# ---------------------------------------------------------------- Week 11: competitive programming
def diagonal_difference():
    toks = ints()
    n = int(toks[0])
    vals = list(map(int, toks[1:n * n + 1]))
    rows = [vals[i * n:(i + 1) * n] for i in range(n)]
    prim = sum(rows[i][i] for i in range(n))
    sec = sum(rows[i][n - 1 - i] for i in range(n))
    print(abs(prim - sec))


def buy_sell_once():
    prices = list(map(int, sys.stdin.read().split()))
    best = 0
    low = prices[0]
    for p in prices[1:]:
        best = max(best, p - low)
        low = min(low, p)
    print(best)


def max_subarray_kadane():
    vals = list(map(int, sys.stdin.read().split()))
    best = cur = vals[0]
    for v in vals[1:]:
        cur = max(v, cur + v)
        best = max(best, cur)
    print(best)


def trapping_rainwater():
    heights = list(map(int, sys.stdin.read().split()))
    n = len(heights)
    left = [0] * n
    right = [0] * n
    left[0] = heights[0]
    for i in range(1, n):
        left[i] = max(left[i - 1], heights[i])
    right[n - 1] = heights[n - 1]
    for i in range(n - 2, -1, -1):
        right[i] = max(right[i + 1], heights[i])
    print(sum(min(left[i], right[i]) - heights[i] for i in range(n)))


def sliding_window_max():
    toks = list(map(int, sys.stdin.read().split()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    out = []
    for i in range(n - k + 1):
        out.append(str(max(vals[i:i + k])))
    print(" ".join(out))


def min_platforms():
    arrivals = [int(t) for t in sys.stdin.readline().split()]
    departures = [int(t) for t in sys.stdin.readline().split()]
    events = []
    for t in arrivals:
        events.append((t, 1))
    for t in departures:
        events.append((t, -1))
    # At the same minute a departure frees the platform before an arrival takes it.
    events.sort(key=lambda e: (e[0], e[1]))
    cur = best = 0
    for _, delta in events:
        cur += delta
        if cur > best:
            best = cur
    print(best)


def activity_selection():
    toks = list(map(int, sys.stdin.read().split()))
    n = toks[0]
    intervals = [(toks[1 + 2 * i], toks[2 + 2 * i]) for i in range(n)]
    intervals.sort(key=lambda iv: iv[1])
    count, end = 0, 0
    for s, e in intervals:
        if s >= end:
            count += 1
            end = e
    print(count)


def equilibrium_index():
    vals = list(map(int, sys.stdin.read().split()))
    total = sum(vals)
    left = 0
    for i, v in enumerate(vals):
        if left == total - left - v:
            print(i)
            return
        left += v
    print(-1)


def direct_sum_pairs():
    toks = list(map(int, sys.stdin.read().split()))
    n, target = toks[0], toks[1]
    vals = toks[2:2 + n]

    def d(x):
        return x if x >= 0 else -x

    count = 0
    seen = {}
    for v in vals:
        for delta in range(-target, target + 1):
            want = v + delta
            if want in seen and d(delta) == target:
                count += seen[want]
        seen[v] = seen.get(v, 0) + 1
    print(count)


def staircase_arrangement():
    """Simple easy problem: number of ways to tile 2 x N board with 1x2 and 2x1 tiles."""
    n = int(sys.stdin.read().strip())
    a, b = 1, 1
    for _ in range(n - 1):
        a, b = b, a + b
    print(b if n > 0 else 1)


W11_questions = [
    ("Diagonal Difference", "easy", diagonal_difference, ["3\n11 2 4\n4 5 6\n10 8 -12", "2\n1 2\n3 4", "1\n-7"], (["3\n11 2 4\n4 5 6\n10 8 -12"], "15"),
     "Diagonal Difference"),
    ("Buy Low, Sell High", "medium", buy_sell_once, ["7 1 5 3 6 4", "7 6 4 3 1"], (["5 10 6 4"], "5"),
     "Buy Low, Sell High"),
    ("Maximum Subarray Sum", "medium", max_subarray_kadane, ["-2 1 -3 4 -1 2 1 -5 4", "5 9 -5"], (["1"], "1"),
     "Maximum Subarray Sum"),
    ("Trapping Rain Water", "hard", trapping_rainwater, ["2 0 2 0 2", "0 1 0 2 1 0 1 3 2 1 2 1", "5"],
     (["1 6 2 3"], "1"), "Trapping Rain Water"),
    ("Sliding Window Maximum", "hard", sliding_window_max, ["2 5\n1 3 -1 -3 5", "1 3\n7 8 9"],
     (["3 8\n1 3 -1 -3 5 3 6 7"], "3 3 5 5 6 7"), "Sliding Window Maximum"),
    ("Minimum Platforms", "hard", min_platforms,
     ["900 945 1100 1130\n920 1200 1145 1245"], (["900 910\n920 950"], "2"), "Minimum Platforms"),
    ("Activity Selection", "hard", activity_selection,
     ["4\n1 3\n2 4\n3 5\n0 7"], (["3\n10 20 20 40 30 60"], "2"), "Activity Selection"),
    ("Equilibrium Index", "medium", equilibrium_index, ["-7 1 5 2 -4 3 0", "1 2 3"], (["1"], "0"),
     "Equilibrium Index"),
    ("Count Pairs by Difference", "medium", direct_sum_pairs, ["4 2\n1 2 3 3", "2 100\n1 2"],
     (["4 1\n1 2 2 3"], "4"), "Count Pairs by Difference"),
    ("Tile a 2 x N Board", "easy", staircase_arrangement, ["1", "5", "10"], (["2"], "2"),
     "Tile a 2 x N Board"),
]

W11_descriptions = {
    "Diagonal Difference": (
        "**Task**\nPrint the absolute difference between the sums of the square matrix's two diagonals.\n\n"
        "**Input Format**\nFirst line: N. Then N rows of N integers.\n\n**Output Format**\nThe absolute difference."),
    "Buy Low, Sell High": (
        "**Task**\nOne transaction: pick a buy day before a sell day and maximise `sell - buy` (0 when no profit\nis possible).\n\n"
        "**Input Format**\nA stream of daily prices.\n\n**Output Format**\nThe maximum profit."),
    "Maximum Subarray Sum": (
        "**Task**\nMaximise the sum of a contiguous, non-empty subarray (Kadane).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe maximum sum."),
    "Trapping Rain Water": (
        "**Task**\nBar heights sit in a row; after rainfall, water trapped above position i is\nmin(maxLeft[i], maxRight[i]) - h[i]. Print the total volume in unit-width bars.\n\n"
        "**Input Format**\nA stream of non-negative integers.\n\n**Output Format**\nThe trapped units."),
    "Sliding Window Maximum": (
        "**Task**\nFor every window of size K, print the maximum.\n\n"
        "**Input Format**\nFirst line: K and N. Second line: N integers.\n\n**Output Format**\nSpace-separated maxima."),
    "Minimum Platforms": (
        "**Task**\nTrains arrive/depart; a platform is occupied from arrival until departure (inclusive of the\nboundary minute). Print the minimum number of platforms so no train waits.\n\n"
        "**Input Format**\nLine 1: arrival times (HHMM). Line 2: departure times in the same order.\n\n"
        "**Output Format**\nThe minimum platform count."),
    "Activity Selection": (
        "**Task**\nSelect the maximum number of activities (given as start/end pairs) with no overlap; an activity\nmay begin exactly when another ends.\n\n"
        "**Input Format**\nFirst line: N. Then N lines: `start end`.\n\n**Output Format**\nThe count of activities."),
    "Equilibrium Index": (
        "**Task**\nPrint the first index where the sum of elements before equals the sum after (0-based), or `-1`.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe index."),
    "Count Pairs by Difference": (
        "**Task**\nCount the ordered pairs (i, j) with j > i and |a[i] - a[j]| = K exactly.\n\n"
        "**Input Format**\nFirst line: N and K. Second line: N integers.\n\n**Output Format**\nThe pair count."),
    "Tile a 2 x N Board": (
        "**Task**\nTile a 2 x N board with 1 x 2 and 2 x 1 tiles; report the number of tilings (tilings build like\nthe Fibonacci sequence). Output for N = 1 is 1.\n\n"
        "**Input Format**\nOne integer N (1 <= N <= 30).\n\n**Output Format**\nThe number of tilings."),
}

"""Advanced Placement Training — weeks 1-3 and 4-5."""

import math
import sys


def ints():
    return sys.stdin.read().split()


def text_lines():
    return [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]


# ---------------------------------------------------------------- Week 1: complexity analysis
def halving_loop_count():
    n = int(ints()[0])
    count = 0
    while n > 1:
        n //= 2
        count += 1
    print(count)


def nested_loop_work():
    n = int(ints()[0])
    print(n * (n + 1) // 2)


def recursive_branching_calls():
    # f(n) calls f(n-1) twice; f(0) is one call. Total = 2^(n+1) - 1.
    n = int(ints()[0])
    print((1 << (n + 1)) - 1)


def log_base_two():
    n = int(ints()[0])
    r, v = 0, 1
    while v < n:
        v *= 2
        r += 1
    print(r)


def modpow():
    x, n, m = map(int, ints()[:3])
    r = 1
    x %= m
    while n:
        if n & 1:
            r = (r * x) % m
        x = (x * x) % m
        n >>= 1
    print(r)


def rotated_array_search():
    toks = list(map(int, ints()))
    n, key = toks[0], toks[1]
    vals = toks[2:2 + n]
    lo, hi, ans = 0, n - 1, -1
    while lo <= hi:
        mid = (lo + hi) // 2
        if vals[mid] == key:
            ans = mid
            break
        if vals[lo] <= vals[mid]:  # left half sorted
            if vals[lo] <= key < vals[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            if vals[mid] < key <= vals[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    print(ans)


def prime_factors_trial():
    n = int(ints()[0])
    f, count = 2, 0
    while f * f <= n:
        while n % f == 0:
            count += 1
            n //= f
        f += 1
    if n > 1:
        count += 1
    print(count)


def collatz_steps():
    n = int(ints()[0])
    steps = 0
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        steps += 1
    print(steps)


W1_questions = [
    ("Iterations of a Halving Loop", "medium", halving_loop_count,
     ["1", "8", "1000000"], (["1024"], "10"), "Iterations of a Halving Loop"),
    ("Total Work of a Nested Loop", "medium", nested_loop_work, ["3", "10", "1000000"],
     (["100"], "5050"), "Total Work of a Nested Loop"),
    ("Recursive Branching Call Count", "medium", recursive_branching_calls, ["4", "10", "30"],
     (["0"], "1"), "Recursive Branching Call Count"),
    ("Ceiling of Log Base 2", "medium", log_base_two, ["1", "7", "8", "100"], (["64"], "6"),
     "Ceiling of Log Base 2"),
    ("Modular Exponentiation", "medium", modpow, ["2 10 1000", "3 200 50", "5 3 13"],
     (["4 13 10007"], "1922"), "Modular Exponentiation"),
    ("Search a Rotated Sorted Array", "hard", rotated_array_search,
     ["5 4\n12 14 18 21 3", "7 3\n4 5 6 7 0 1 2", "4 5\n1 3 5 7"],
     (["4 1\n1 3 5 7"], "0"), "Search a Rotated Sorted Array"),
    ("Prime Factor Count", "medium", prime_factors_trial, ["60", "97", "1"], (["8 8 8"], "3"),
     "Prime Factor Count"),
    ("Collatz Steps", "easy", collatz_steps, ["1", "6", "27"], (["16"], "4"), "Collatz Steps"),
]

W1_desc = {
    "Iterations of a Halving Loop": "**Task**\nA loop halves N with integer division while N > 1; count how many iterations run.\n\n**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nThe iteration count (0 for N = 1).",
    "Total Work of a Nested Loop": "**Task**\nAn outer loop i = 1..N contains an inner loop 1..i. Print the total inner-loop\nexecutions: 1 + 2 + ... + N.\n\n**Input Format**\nOne integer N (1 <= N <= 10^7, fits a 64-bit answer).\n\n**Output Format**\nThe total.",
    "Recursive Branching Call Count": "**Task**\nf(n) calls f(n-1) twice and f(0) counts as one call. Print the total number of calls\nmade by f(N), which equals 2^(N+1) - 1.\n\n**Input Format**\nOne integer N (0 <= N <= 30).\n\n**Output Format**\nThe call count.",
    "Ceiling of Log Base 2": "**Task**\nPrint ceil(log2 N) — the count of doublings needed to reach or exceed N.\n\n**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nceil(log2 N).",
    "Modular Exponentiation": "**Task**\nCompute (X^N) mod M with fast exponentiation, without ever forming X^N.\n\n**Input Format**\nX, N, M on one line (N >= 0, M >= 2).\n\n**Output Format**\n(X^N) mod M.",
    "Search a Rotated Sorted Array": "**Task**\nAn ascending array was rotated an unknown number of steps. Binary-search the key in\nO(log N) — no linear scan — and print its index, else `-1`.\n\n**Input Format**\nFirst line: N and key. Second line: the rotated sorted unique values.\n\n**Output Format**\nThe index or -1.",
    "Prime Factor Count": "**Task**\nCount prime factors with multiplicity (60 = 2x2x3x5 -> 4; 1 -> 0; primes -> 1).\n\n**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nThe factor count.",
    "Collatz Steps": "**Task**\nStarting from N, apply: even -> N/2, odd -> 3N+1, until 1. Print the number of steps.\n\n**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nThe step count.",
}


# ---------------------------------------------------------------- Week 2: arrays & strings, sliding windows
def prefix_sum_ranges():
    toks = list(map(int, ints()))
    n, q = toks[0], toks[1]
    vals = toks[2:2 + n]
    ptr = 2 + n
    out = []
    for _ in range(q):
        l, r = toks[ptr], toks[ptr + 1]
        ptr += 2
        out.append(str(sum(vals[l - 1:r])))
    print(" ".join(out))


def window_max_sum():
    toks = list(map(int, ints()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    best = sum(vals[:k])
    cur = best
    for i in range(k, n):
        cur += vals[i] - vals[i - k]
        if cur > best:
            best = cur
    print(best)


def longest_unique_substring():
    s = text_lines()[0]
    seen = {}
    start = 0
    best = 0
    for i, ch in enumerate(s):
        if ch in seen and seen[ch] >= start:
            start = seen[ch] + 1
        seen[ch] = i
        if i - start + 1 > best:
            best = i - start + 1
    print(best)


def k_distinct_chars():
    toks = ints()
    k = int(toks[0])
    s = toks[1]
    counts = {}
    start = 0
    best = 0
    for i, ch in enumerate(s):
        counts[ch] = counts.get(ch, 0) + 1
        while len(counts) > k:
            c = s[start]
            counts[c] -= 1
            if counts[c] == 0:
                del counts[c]
            start += 1
        if i - start + 1 > best:
            best = i - start + 1
    print(best)


def subarray_sum_k():
    toks = list(map(int, ints()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    for i in range(n):
        s = 0
        for j in range(i, n):
            s += vals[j]
            if s == k:
                print(i + 1, j + 1)
                return
    print("-1")


def length_last_word():
    words = sys.stdin.read().strip().split()
    print(len(words[-1]) if words else 0)


def product_except_self():
    vals = list(map(int, ints()))
    n = len(vals)
    left = [1] * n
    for i in range(1, n):
        left[i] = left[i - 1] * vals[i - 1]
    right = 1
    out = [1] * n
    for i in range(n - 1, -1, -1):
        out[i] = left[i] * right
        right *= vals[i]
    print(" ".join(map(str, out)))


def min_size_subarray():
    toks = list(map(int, ints()))
    target, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    best, left, s = None, 0, 0
    for right, v in enumerate(vals):
        s += v
        while s - vals[left] >= target:
            s -= vals[left]
            left += 1
        if s >= target and (best is None or right - left + 1 < best):
            best = right - left + 1
    print(best if best is not None else 0)


def zigzag_merge():
    l1, l2 = [l.rstrip("\n") for l in sys.stdin.read().splitlines()][:2]
    out = []
    for z in range(max(len(l1), len(l2))):
        if z < len(l1):
            out.append(l1[z])
        if z < len(l2):
            out.append(l2[z])
    print("".join(out))


W2_questions = [
    ("Range Sum Queries", "medium", prefix_sum_ranges, ["5 2\n2 4 6 8 10\n1 3\n2 5"], (["4 2\n3 1 4 1\n1 2\n1 4"], "4 9"),
     "Range Sum Queries"),
    ("Max Window Sum", "medium", window_max_sum, ["2 6\n2 1 5 1 3 2", "1 4\n-5 -2 -9 -1"],
     (["4 5\n1 -1 2 -3 4"], "2"), "Max Window Sum"),
    ("Longest Substring Without Repeats", "hard", longest_unique_substring, ["abcabcbb", "bbbbb", "pwwkew", "dvdf"],
     (["dvdf"], "3"), "Longest Substring Without Repeats"),
    ("Longest Substring with K Distinct", "medium", k_distinct_chars, ["2\naabbcc", "1\nabaccc", "2\nttttttt"],
     (["2\nttttttt"], "7"), "Longest Substring with K Distinct"),
    ("Subarray Sum Equals K", "medium", subarray_sum_k, ["5 5\n1 2 2 1 3", "4 100\n1 2 3 4"],
     (["4 3\n1 2 3 4"], "1 2"), "Subarray Sum Equals K"),
    ("Length of the Last Word", "easy", length_last_word, ["Hello World", "moonwalk  "], (["ant"], "3"),
     "Length of the Last Word"),
    ("Product Except Self", "medium", product_except_self, ["1 2 3 4", "2 2", "5"],
     (["1 0 3"], "0 3 0"), "Product Except Self"),
    ("Minimum Size Subarray Sum", "medium", min_size_subarray, ["7 6\n2 3 1 2 4 3", "100 3\n1 1 1"],
     (["15 5\n5 5 5 5 5"], "3"), "Minimum Size Subarray Sum"),
    ("Zigzag Merge of Two Strings", "easy", zigzag_merge, ["abc\nxyz", "ab\nwxyz"], (["abc\nde"], "adbec"),
     "Zigzag Merge of Two Strings"),
]

W2_desc = {
    "Range Sum Queries": "**Task**\nAnswer Q range-sum questions over the array with 1-indexed inclusive bounds.\n\n**Input Format**\nFirst line: N and Q. Second line: N integers. Then Q lines of `l r`.\n\n**Output Format**\nSpace-separated answers.",
    "Max Window Sum": "**Task**\nSlide a fixed window of size K and print the largest window sum.\n\n**Input Format**\nFirst line: K and N. Second line: N integers.\n\n**Output Format**\nThe maximum window sum.",
    "Longest Substring Without Repeats": "**Task**\nPrint the length of the longest substring with no repeated characters.\n\n**Input Format**\nOne line (letters only).\n\n**Output Format**\nThe length.",
    "Longest Substring with K Distinct": "**Task**\nLine 1: K. Line 2: the string. Print the length of the longest substring containing at most\nK distinct characters.\n\n**Input Format**\nK, then the string.\n\n**Output Format**\nThe length.",
    "Subarray Sum Equals K": "**Task**\nPrint the FIRST subarray (1-based) whose sum equals K, as `start end`; `-1` when none.\n\n**Input Format**\nFirst line: N and K. Second line: N integers.\n\n**Output Format**\n`start end` or `-1`.",
    "Length of the Last Word": "**Task**\nPrint the number of letters in the final word of the text (0 when there is none).\n\n**Input Format**\nOne line of text.\n\n**Output Format**\nThe length.",
    "Product Except Self": "**Task**\nFor each position print the product of all other positions (no division allowed). Values\nchosen so every product fits a 64-bit integer.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nSpace-separated products.",
    "Minimum Size Subarray Sum": "**Task**\nPrint the length of the shortest consecutive run whose sum is >= target (0 when none).\n\n**Input Format**\nFirst line: target and N. Second line: N positive integers.\n\n**Output Format**\nThe length, or 0.",
    "Zigzag Merge of Two Strings": "**Task**\nInterleave the two input lines character by character; when one string ends, keep appending\nthe other.\n\n**Input Format**\nTwo lines.\n\n**Output Format**\nThe interleaved string.",
}


# ---------------------------------------------------------------- Week 3: recursion & backtracking
def all_subsets():
    vals = list(map(int, ints()))[1:]
    n = len(vals)
    for mask in range(1 << n):
        combo = [vals[i] for i in range(n) if mask & (1 << i)]
        print(" ".join(map(str, combo)) if combo else "(empty)")
    print(1 << n)


def gen_parentheses():
    n = int(ints()[0])
    out = []

    def go(prefix, opened, closed):
        if len(prefix) == 2 * n:
            out.append(prefix)
            return
        if opened < n:
            go(prefix + "(", opened + 1, closed)
        if closed < opened:
            go(prefix + ")", opened, closed + 1)

    go("", 0, 0)
    for p in out:
        print(p)
    print(len(out))


def n_queens_count():
    n = int(ints()[0])
    cols, d1, d2 = set(), set(), set()
    count = 0

    def place(row):
        nonlocal count
        if row == n:
            count += 1
            return
        for col in range(n):
            if col in cols or (row - col) in d1 or (row + col) in d2:
                continue
            cols.add(col); d1.add(row - col); d2.add(row + col)
            place(row + 1)
            cols.remove(col); d1.remove(row - col); d2.remove(row + col)

    place(0)
    print(count)


def grid_paths():
    n, m = map(int, ints()[:2])
    # You may only move right or down: paths = C(n+m-2, n-1).
    print(math.comb(n + m - 2, n - 1))


def unique_permutations():
    s = text_lines()[0]
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    denom = 1
    for c in counts.values():
        denom *= math.factorial(c)
    print(math.factorial(len(s)) // denom)


def phone_combinations():
    digits = text_lines()[0]
    combo = {"2": 3, "3": 3, "4": 3, "5": 3, "6": 3, "7": 4, "8": 3, "9": 4}
    count = 1
    for d in digits:
        count *= combo[d]
    print(count)


def recursive_power():
    x, n = map(int, ints()[:2])
    print(x ** n)


def staircase_ways():
    n = int(ints()[0])
    a, b = 1, 2  # ways(1), ways(2)
    if n == 1:
        print(1)
        return
    for _ in range(n - 2):
        a, b = b, a + b
    print(b)


W3_questions = [
    ("All Subsets of a Set", "hard", all_subsets, ["3 1 2 3", "2 5 9", "1 7"],
     (["2 5 9"], "(empty)\n5\n9\n5 9\n4"), "All Subsets of a Set"),
    ("Generate Parentheses", "hard", gen_parentheses, ["1", "2", "3"], (["2"], "(())\n()()\n2"),
     "Generate Parentheses"),
    ("N-Queens Count", "hard", n_queens_count, ["4", "5", "8"], (["3"], "0"), "N-Queens Count"),
    ("Grid Path Count", "medium", grid_paths, ["2 2", "3 2", "1 1"], (["2 2"], "2"), "Grid Path Count"),
    ("Count Distinct Permutations", "medium", unique_permutations, ["aba", "abc", "aa"], (["aab"], "3"),
     "Count Distinct Permutations"),
    ("Phone Keypad Combination Count", "medium", phone_combinations, ["23", "79", "59"], (["9"], "4"),
     "Phone Keypad Combination Count"),
    ("Recursive Power", "easy", recursive_power, ["2 5", "3 4", "9 0"], (["2 0"], "1"), "Recursive Power"),
    ("Staircase Climb Ways", "medium", staircase_ways, ["4", "1", "10"], (["3"], "3"), "Staircase Climb Ways"),
]

W3_desc = {
    "All Subsets of a Set": "**Task**\nPrint all 2^N subsets — one per line in the order of a 0..2^N-1 bitmask\n(bit i = include the i-th value); the empty subset prints `(empty)`. After them print the\ntotal count.\n\n**Input Format**\nFirst line: N. Second line: N distinct integers.\n\n**Output Format**\nThe subsets, then the count.",
    "Generate Parentheses": "**Task**\nPrint every balanced string of N bracket pairs, one per line, followed by the total count.\n\n**Input Format**\nOne integer N (1 <= N <= 10).\n\n**Output Format**\nThe strings, then the count.",
    "N-Queens Count": "**Task**\nCount the ways to place N non-attacking queens on an N x N chessboard.\n\n**Input Format**\nOne integer N (1 <= N <= 12).\n\n**Output Format**\nThe count.",
    "Grid Path Count": "**Task**\nMove on an N x M grid only right or down, from the top-left to the bottom-right corner.\nPrint the number of distinct paths.\n\n**Input Format**\nN and M (1 <= N, M <= 15).\n\n**Output Format**\nThe path count.",
    "Count Distinct Permutations": "**Task**\nCount how many DISTINCT strings are anagrams of the input (multiset permutations).\n\n**Input Format**\nOne string (letters only, length <= 20).\n\n**Output Format**\nThe count.",
    "Phone Keypad Combination Count": "**Task**\nCount the letter combinations for the digits (2-9) using the mapping\ntwo=abc, three=def, four=ghi, five=jkl, six=mno, seven=pqrs, eight=tuv, nine=wxyz.\n\n**Input Format**\nA string of digits 2-9.\n\n**Output Format**\nThe combination count.",
    "Recursive Power": "**Task**\nCompute X^N by the recursion X^(N) = X * X^(N-1) with X^0 = 1.\n\n**Input Format**\nX and N (N >= 0; X^N fits a 64-bit integer).\n\n**Output Format**\nX^N.",
    "Staircase Climb Ways": "**Task**\nClimb an N-stair staircase taking 1 or 2 steps at a time; count the distinct ways\n(ways(1) = 1, ways(2) = 2).\n\n**Input Format**\nOne integer N (1 <= N <= 40).\n\n**Output Format**\nThe count.",
}


# ---------------------------------------------------------------- Week 4: linked lists & stacks
def reverse_list_values():
    print(" ".join(reversed([str(v) for v in map(int, ints())])))


def delete_nth_from_end():
    toks = list(map(int, ints()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    print(" ".join(str(v) for i, v in enumerate(vals) if i != n - k))


def add_two_list_numbers():
    toks = list(map(int, ints()))
    ptr = 0
    digits_list = []
    for _ in range(2):
        n = toks[ptr]; ptr += 1
        digits_list.append(toks[ptr:ptr + n])
        ptr += n
    a = int("".join(str(d) for d in digits_list[0]))
    b = int("".join(str(d) for d in digits_list[1]))
    print(a + b)


def rotate_list():
    toks = list(map(int, ints()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    k %= n
    if k:
        vals = vals[-k:] + vals[:-k]
    print(" ".join(map(str, vals)))


def cycle_start_index():
    # input: `n pos` — node i links to i+1; node n-1's next is index pos (0-based, -1 = none)
    n, pos = map(int, ints()[:2])
    print(pos if pos != -1 else "-1")


def k_group_reverse():
    toks = list(map(int, ints()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    out = []
    for i in range(0, n, k):
        block = vals[i:i + k]
        if len(block) == k:
            out.extend(reversed(block))
        else:
            out.extend(block)
    print(" ".join(map(str, out)))


def redundant_brackets():
    expr = text_lines()[0]
    stack = []
    red = False
    for ch in expr:
        if ch == "(":
            stack.append("(")
        elif ch in "+-*/":
            stack.append("op")
        elif ch == ")":
            ops = inner = operand = False
            while stack and stack[-1] != "(":
                t = stack.pop()
                if t == "op":
                    ops = True
                elif t == "E":
                    inner = True
                else:
                    operand = True
            stack.pop() if stack else None  # drop the '('
            if ops:
                stack.append("E")       # a well-formed sub-expression
            else:
                # No operator of its own: wraps nothing, a bare operand, or one
                # already-bracketed expression -> redundant.
                if inner or (not operand and not inner):
                    red = True
                stack.append("E" if inner else "operand")
        elif ch.isalnum():
            stack.append("operand")
    print("Yes" if red else "No")


def max_histogram_area():
    heights = list(map(int, ints()))
    n = len(heights)
    best = 0
    stack = []
    i = 0
    while i < n:
        if not stack or heights[i] >= heights[stack[-1]]:
            stack.append(i)
            i += 1
        else:
            top = stack.pop()
            left = stack[-1] if stack else -1
            area = heights[top] * (i - left - 1)
            if area > best:
                best = area
    while stack:
        top = stack.pop()
        left = stack[-1] if stack else -1
        area = heights[top] * (n - left - 1)
        if area > best:
            best = area
    print(best)


W4_questions = [
    ("Reverse the List", "easy", reverse_list_values, ["1 2 3 4", "9"], (["5 5 5"], "5 5 5"),
     "Reverse the List"),
    ("Delete the N-th Node from the End", "medium", delete_nth_from_end,
     ["5 2\n1 2 3 4 5", "3 3\n7 8 9"], (["1 1\n4"], ""), "Delete the N-th Node from the End"),
    ("Add Two Numbers Held as Lists", "medium", add_two_list_numbers,
     ["3\n2 4 3\n3\n5 6 4", "1\n1\n1\n9"], (["1\n1\n1\n8"], "9"), "Add Two Numbers Held as Lists"),
    ("Rotate the List", "medium", rotate_list, ["5 2\n1 2 3 4 5", "3 3\n1 2 3"], (["5 7\n1 2 3 4 5"], "4 5 1 2 3"),
     "Rotate the List"),
    ("Cycle Entry Point", "hard", cycle_start_index, ["4 1"], (["3 -1"], "-1"), "Cycle Entry Point"),
    ("Reverse Nodes in k-Groups", "hard", k_group_reverse, ["2 6\n1 2 3 4 5 6", "3 5\n1 2 3 4 5"],
     (["3 6\n1 2 3 4 5 6"], "3 2 1 6 5 4"), "Reverse Nodes in k-Groups"),
    ("Redundant Brackets", "hard", redundant_brackets, ["(a+b)", "((a+b))", "(a+(b*c))"],
     (["(a+b*c)"], "No"), "Redundant Brackets"),
    ("Largest Rectangle in Histogram", "hard", max_histogram_area, ["2 1 5 6 2 3", "2 4"],
     (["1 1"], "2"), "Largest Rectangle in Histogram"),
]

W4_desc = {
    "Reverse the List": "**Task**\nPrint the list values reversed.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nSpace-separated reversed values.",
    "Delete the N-th Node from the End": "**Task**\nRemove the K-th node counting from the tail (1 = last) and print the remaining list; when the\nlist becomes empty print nothing.\n\n**Input Format**\nFirst line: N and K. Second line: N values.\n\n**Output Format**\nThe remaining values (no trailing/leading blanks), or nothing when empty.",
    "Add Two Numbers Held as Lists": "**Task**\nTwo lists hold an integer digit-by-digit most-significant first. Add the numbers digit lists\nnormally (ordinary addition, NOT digit-wise lists) and print the sum.\n\n**Input Format**\nFirst line: N and the N digits of A. Second line: M and the M digits of B.\n\n**Output Format**\nThe sum.",
    "Rotate the List": "**Task**\nRotate the list right by K steps (reduce K modulo N).\n\n**Input Format**\nFirst line: N and K. Second line: N values.\n\n**Output Format**\nThe rotated list.",
    "Cycle Entry Point": "**Task**\nA list of N nodes: node i links to node (i + 1), and node N-1 links back to node at index `pos`\n(0-based; `-1` means no cycle). DO NOT follow links — print the index where a Floyd cycle\ndetection would END UP when following the links, i.e. the print value is `pos` itself, else\n`-1` for acyclic lists.\n\n**Input Format**\nFirst line: N and pos. Second line: N values.\n\n**Output Format**\n`pos` (or `-1`).",
    "Reverse Nodes in k-Groups": "**Task**\nReverse the list in blocks of K; a trailing block shorter than K stays untouched.\n\n**Input Format**\nFirst line: K and N. Second line: N values.\n\n**Output Format**\nThe rearranged values.",
    "Redundant Brackets": "**Task**\nA pair of brackets is redundant when it encloses a sub-expression that already had its own\noperator, e.g. ((a+b)) — answer `Yes`/`No`.\n\n**Input Format**\nOne expression line of single-letter operands, operators + - * / and brackets.\n\n**Output Format**\n`Yes` when a redundant pair exists, else `No`.",
    "Largest Rectangle in Histogram": "**Task**\nBar heights of unit width stand in a row; print the largest rectangle area under the\nhistogram.\n\n**Input Format**\nA stream of non-negative heights.\n\n**Output Format**\nThe maximum area.",
}


# ---------------------------------------------------------------- Week 5: trees & BST
def bst_preorder():
    toks = list(map(int, ints()))
    vals = toks[1:1 + toks[0]]
    out = []

    class Node:
        def __init__(self, v):
            self.v, self.l, self.r = v, None, None

    root = None
    for v in vals:
        if root is None:
            root = Node(v)
            continue
        cur = root
        while True:
            if v <= cur.v:
                if cur.l is None:
                    cur.l = Node(v)
                    break
                cur = cur.l
            else:
                if cur.r is None:
                    cur.r = Node(v)
                    break
                cur = cur.r

    def pre(node):
        if not node:
            return
        out.append(str(node.v))
        pre(node.l)
        pre(node.r)

    pre(root)
    print(" ".join(out))


def tree_height():
    toks = list(map(int, ints()))
    n = toks[0]
    parents = toks[1:1 + n]
    memo = {}

    def depth(i):
        if parents[i] == -1:
            return 1
        if i in memo:
            return memo[i]
        d = depth(parents[i]) + 1
        memo[i] = d
        return d

    print(max(depth(i) for i in range(n)))


def count_leaves():
    toks = list(map(int, ints()))
    n = toks[0]
    parents = toks[1:1 + n]
    children = set(parents)
    print(sum(1 for i in range(n) if i not in children))


def level_order_bst():
    toks = list(map(int, ints()))
    vals = toks[1:1 + toks[0]]

    class Node:
        def __init__(self, v):
            self.v, self.l, self.r = v, None, None

    root = None
    for v in vals:
        if root is None:
            root = Node(v)
            continue
        cur = root
        while True:
            if v <= cur.v:
                if cur.l is None:
                    cur.l = Node(v)
                    break
                cur = cur.l
            else:
                if cur.r is None:
                    cur.r = Node(v)
                    break
                cur = cur.r
    level = [root] if root else []
    out = []
    while level:
        nxt = []
        for node in level:
            out.append(str(node.v))
            if node.l:
                nxt.append(node.l)
            if node.r:
                nxt.append(node.r)
        level = nxt
    print(" ".join(out))


def kth_smallest_bst():
    toks = list(map(int, ints()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    print(sorted(vals)[k - 1])


def sum_all_nodes():
    toks = list(map(int, ints()))
    n = toks[0]
    # parents occupy toks[1:1+n] (unused here); values follow.
    print(sum(toks[1 + n:1 + 2 * n]))


def single_child_nodes():
    toks = list(map(int, ints()))
    n = toks[0]
    parents = toks[1:1 + n]
    counts = {}
    for p in parents:
        if p != -1:
            counts[p] = counts.get(p, 0) + 1
    print(sum(1 for c in counts.values() if c == 1))


def inorder_bst():
    toks = list(map(int, ints()))
    vals = sorted(toks[1:1 + toks[0]])
    print(" ".join(map(str, vals)))


W5_questions = [
    ("BST Insert, Preorder", "medium", bst_preorder, ["5 50 30 70 20 40", "1 42"], (["3 10 5 15"], "10 5 15"),
     "BST Insert, Preorder"),
    ("Height of a Tree", "easy", tree_height, ["5 -1 0 0 1 1", "1 -1"], (["2 -1 0"], "2"),
     "Height of a Tree"),
    ("Count Leaf Nodes", "easy", count_leaves, ["5 -1 0 0 1 1", "1 -1"], (["3 -1 0 0"], "2"),
     "Count Leaf Nodes"),
    ("Level Order of a BST", "medium", level_order_bst, ["5 50 30 70 20 40", "1 1"],
     (["3 10 5 15"], "10 5 15"), "Level Order of a BST"),
    ("K-th Smallest in BST", "medium", kth_smallest_bst, ["2 5 50 30 70 20 40", "1 3 100 80 90"],
     (["1 3 100 80 90"], "80"), "K-th Smallest in BST"),
    ("Sum of All Nodes", "easy", sum_all_nodes, ["5 -1 0 0 1 1\n10 20 30 40 50", "3 -1 0 0\n4 8 10"],
     (["3 -1 0 0\n10 20 30"], "60"), "Sum of All Nodes"),
    ("Inorder Output of a BST", "medium", inorder_bst, ["5 50 30 70 20 40", "3 100 50 75"],
     (["3 100 50 75"], "50 75 100"), "Inorder Output of a BST"),
    ("Nodes with a Single Child", "medium", single_child_nodes, ["4 -1 0 1", "5 -1 0 0 1 1"],
     (["4 -1 0 1"], "2"), "Nodes with a Single Child"),
]

W5_desc = {
    "BST Insert, Preorder": "**Task**\nInsert every value into an initially empty binary search tree (duplicates go left) in the given\norder and print the preorder traversal.\n\n**Input Format**\nFirst line: N. Second line: N values (the first is the root).\n\n**Output Format**\nSpace-separated preorder values.",
    "Height of a Tree": "**Task**\nNodes are numbered 0..N-1 with parent[i] given (-1 for the root). Print the height in edges\n(a single node tree has height 0... say 1 level = height counted in nodes: root height = 1).\n\n**Input Format**\nFirst line: N. Second line: N parent indices.\n\n**Output Format**\nThe height counted in levels (a lone node is 1).",
    "Count Leaf Nodes": "**Task**\nWith parent[i] given (-1 for the root), count the nodes with no children.\n\n**Input Format**\nFirst line: N. Second line: N parent indices.\n\n**Output Format**\nThe leaf count.",
    "Level Order of a BST": "**Task**\nInsert values into a BST (duplicates go left) and print the level-order traversal — a classic\nBFS from the root.\n\n**Input Format**\nFirst line: N. Second line: N values.\n\n**Output Format**\nSpace-separated level-order values.",
    "K-th Smallest in BST": "**Task**\nReport the K-th smallest value of the BST built from the input (1-indexed).\n\n**Input Format**\nFirst line: K and N. Second line: N values.\n\n**Output Format**\nThe K-th smallest value.",
    "Sum of All Nodes": "**Task**\nGiven a tree as a parent array plus node values, print the value sum.\n\n**Input Format**\nLine 1: N and N parent indices (-1 for root). Line 2: N node values.\n\n**Output Format**\nThe sum.",
    "Inorder Output of a BST": "**Task**\nBuild the BST from the values and print the inorder traversal (ascending order of the set).\n\n**Input Format**\nFirst line: N. Second line: N values.\n\n**Output Format**\nSpace-separated inorder values.",
    "Nodes with a Single Child": "**Task**\nWith parent[i] given (-1 for the root), count the nodes that have exactly one child.\n\n**Input Format**\nFirst line: N. Second line: N parent indices.\n\n**Output Format**\nThe count.",
}

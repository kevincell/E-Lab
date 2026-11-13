"""Placement Training — weeks 5-8."""

import sys


def ints():
    return sys.stdin.read().split()


def first_word_line(lines):
    return lines[0].split() if lines else []


# ---------------------------------------------------------------- Week 5: strings
def str_length():
    s = sys.stdin.read().rstrip("\n")
    print(len(s))


def vowels_consonants():
    s = sys.stdin.read().strip()
    low = s.lower()
    v = sum(1 for ch in low if ch in "aeiou")
    c = sum(1 for ch in low if ch.isalpha()) - v
    print(v, c)


def palindrome_string():
    s = "".join(ch.lower() for ch in sys.stdin.read().strip() if ch.isalnum())
    print("Palindrome" if s == s[::-1] else "Not a Palindrome")


def count_words():
    print(len(sys.stdin.read().split()))


def toggle_case():
    s = sys.stdin.read().rstrip("\n")
    print("".join(ch.lower() if ch.isupper() else ch.upper() for ch in s))


def capitalize_words():
    words = sys.stdin.read().split()
    print(" ".join(w[:1].upper() + w[1:] for w in words))


def most_frequent_char():
    s = sys.stdin.read().lower()
    counts = {}
    for ch in s:
        if ch.isalnum():
            counts[ch] = counts.get(ch, 0) + 1
    best = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    print(best[0], best[1])


def longest_word():
    words = sys.stdin.read().split()
    best = ""
    for w in words:
        if len(w) > len(best):
            best = w
    print(best)


def reverse_word_order():
    print(" ".join(reversed(sys.stdin.read().split())))


def anagram_check():
    s1, s2 = [l.strip().lower() for l in sys.stdin.read().splitlines()][:2]
    print("Anagram" if sorted(s1) == sorted(s2) else "Not Anagram")


W5_questions = [
    ("Length of a String", "easy", str_length, ["hello", "hello world", "a"], (["world"], "5"),
     "Length of a String"),
    ("Vowels and Consonants", "easy", vowels_consonants, ["Hello World", "AEIOU", "Programming"], (["::"], "0 0"),
     "Vowels and Consonants"),
    ("Palindrome String", "medium", palindrome_string, ["Madam", "race a car", "12321"],
     (["Was it a car or a cat I saw"], "Palindrome"), "Palindrome String"),
    ("Count Words", "easy", count_words, ["the quick brown fox", "one", "  spaced   out  "], (["  spaced   out  "], "2"),
     "Count Words"),
    ("Toggle Case", "easy", toggle_case, ["Hello World", "PyThOn", "CASE Magic 12"], (["CASE Magic 12"], "case mAGIC 12"),
     "Toggle Case"),
    ("Capitalize Each Word", "medium", capitalize_words, ["the quick brown fox", "JAVA and python"],
     (["hello again"], "Hello Again"), "Capitalize Each Word"),
    ("Most Frequent Character", "medium", most_frequent_char, ["Mississippi", "aabbbcc", "data"], (["data"], "a 2"),
     "Most Frequent Character"),
    ("Longest Word", "medium", longest_word, ["the quick brown fox", "ab abc abcd"], (["tiny huge elephant"], "elephant"),
     "Longest Word"),
    ("Reverse the Word Order", "medium", reverse_word_order, ["the quick brown fox", "one two"],
     (["do re mi fa"], "fa mi re do"), "Reverse the Word Order"),
    ("Anagram Check", "medium", anagram_check, ["listen\nSilent", "cat\ncot"],
     (["Dormitory\nDirtyroom"], "Anagram"), "Anagram Check"),
]

W5_descriptions = {
    "Length of a String": (
        "**Task**\nPrint the length of the input text line (spaces count).\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe length."),
    "Vowels and Consonants": (
        "**Task**\nCount vowels and consonants, case-insensitive; ignore any non-letter.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\n`vowelCount consonantCount`."),
    "Palindrome String": (
        "**Task**\nA phrase is a palindrome when it reads the same backwards, ignoring case and every\nnon-alphanumeric character. Print `Palindrome` or `Not a Palindrome`.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe phrase."),
    "Count Words": (
        "**Task**\nPrint how many words the line contains (words are separated by whitespace runs).\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe word count."),
    "Toggle Case": (
        "**Task**\nSwap the case of every letter; digits, spaces and symbols stay unchanged.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe transformed line."),
    "Capitalize Each Word": (
        "**Task**\nUppercase the first letter of every word and leave the rest of the word untouched.\nWords are\n"
        "output separated by a single space.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe transformed line."),
    "Most Frequent Character": (
        "**Task**\nFind the most frequent alphanumeric character (case-insensitive). Ties go to the\nalphabetically smallest.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\n`char count`."),
    "Longest Word": (
        "**Task**\nPrint the longest word; the earliest word wins a tie.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe longest word."),
    "Reverse the Word Order": (
        "**Task**\nReverse the order of the words but keep every word intact; output with single spaces.\n\n"
        "**Input Format**\nOne line of text.\n\n**Output Format**\nThe reversed word sequence."),
    "Anagram Check": (
        "**Task**\nLine 1 and line 2: print `Anagram` when the second line is an anagram of the first\n(case-insensitive, letters and digits count; spaces are ignored), else `Not Anagram`.\n\n"
        "**Input Format**\nTwo lines of text.\n\n**Output Format**\nThe phrase."),
}


# ---------------------------------------------------------------- Week 6:Collections/STL
def unique_sorted():
    print(" ".join(str(v) for v in sorted(set(map(int, sys.stdin.read().split())))))


def union_arrays():
    toks = list(map(int, sys.stdin.read().split()))
    ptr = 0
    sets = []
    for _ in range(2):
        n = toks[ptr]; ptr += 1
        sets.append(set(toks[ptr:ptr + n])); ptr += n
    print(" ".join(map(str, sorted(sets[0] | sets[1]))))


def intersection_arrays():
    toks = list(map(int, sys.stdin.read().split()))
    ptr = 0
    sets = []
    for _ in range(2):
        n = toks[ptr]; ptr += 1
        sets.append(set(toks[ptr:ptr + n])); ptr += n
    print(" ".join(map(str, sorted(sets[0] & sets[1]))))


def sum_unique():
    vals = list(map(int, sys.stdin.read().split()))
    print(sum([v for v in set(vals) if vals.count(v) == 1]))


def pair_sum_count():
    toks = list(map(int, sys.stdin.read().split()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    count = 0
    for i in range(n):
        for j in range(i + 1, n):
            if vals[i] + vals[j] == k:
                count += 1
    print(count)


def two_sum_indices():
    toks = list(map(int, sys.stdin.read().split()))
    target = toks[1]
    vals = toks[2:]
    seen = {}
    for i, v in enumerate(vals):
        if target - v in seen:
            print(seen[target - v], i)
            return
        seen[v] = i


def majority_element():
    vals = list(map(int, sys.stdin.read().split()))
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    winner = max(counts.items(), key=lambda kv: (kv[1], -kv[0]))
    print(winner[0])


def first_missing_positive():
    vals = set(map(int, sys.stdin.read().split()))
    candidate = 1
    while candidate in vals:
        candidate += 1
    print(candidate)


def sorted_frequency_report():
    vals = list(map(int, sys.stdin.read().split()))
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    print(" ".join("%d:%d" % (v, counts[v]) for v in sorted(counts)))


def largest_distinct_gap():
    vals = sorted(set(map(int, sys.stdin.read().split())))
    print(max((vals[i + 1] - vals[i]) for i in range(len(vals) - 1)) if len(vals) > 1 else 0)


W6_questions = [
    ("Unique Sorted Elements", "medium", unique_sorted, ["4 2 4 1 2 7", "3 3 3 3 3", "9"],
     (["4 2 4 1 2 7"], "1 2 4 7"), "Unique Sorted Elements"),
    ("Union of Two Arrays", "medium", union_arrays, ["3\n1 2 3\n3\n2 3 4", "2\n10 20\n3\n20 30 40"],
     (["2\n10 20\n3\n20 30 40"], "10 20 30 40"), "Union of Two Arrays"),
    ("Intersection of Two Arrays", "medium", intersection_arrays, ["3\n1 2 3\n3\n2 3 5", "2\n4 6\n3\n1 6 4"],
     (["2\n4 6\n3\n1 6 4"], "4 6"), "Intersection of Two Arrays"),
    ("Sum of Unique Elements", "medium", sum_unique, ["1 2 2 3 3 4", "10 10", "7 8 9 5 5 5"],
     (["1 2 2 3 3 4"], "5"), "Sum of Unique Elements"),
    ("Pairs with a Given Sum", "medium", pair_sum_count, ["5 6\n1 5 2 4 3", "4 9\n5 5 4 4", "3 100\n1 2 3"],
     (["4 9\n5 5 4 4"], "4"), "Pairs with a Given Sum"),
    ("Two Sum - Indices", "medium", two_sum_indices, ["4 9\n2 7 11 15", "4 9\n1 8 3 9", "3 6\n3 3 3"],
     (["4 9\n2 7 11 15"], "0 1"), "Two Sum - Indices"),
    ("Majority Element", "medium", majority_element, ["5\n3 3 4 3 2", "2\n5 5", "9\n4 4 4 4 4 1 1 2 2"],
     (["5\n3 3 4 3 2"], "3"), "Majority Element"),
    ("First Missing Small Positive", "medium", first_missing_positive, ["5 3 1 4 2", "8 9 10", "-1 -3 1 2"],
     (["5 3 1 4 2"], "6"), "First Missing Small Positive"),
    ("Sorted Frequency Report", "medium", sorted_frequency_report, ["4 2 4 1 2 4", "5 5 5 5 5 5 5 5 9"],
     (["4 2 4 1 2 4"], "1:1 2:2 4:3"), "Sorted Frequency Report"),
    ("Largest Distinct Gap", "medium", largest_distinct_gap, ["9 3 7 1 5", "1 1", "4 10 7"],
     (["9 3 7 1 5"], "2"), "Largest Distinct Gap"),
]

W6_descriptions = {
    "Unique Sorted Elements": (
        "**Task**\nPrint the distinct values in ascending order.\n\n"
        "**Input Format**\nA stream of integers on one line.\n\n**Output Format**\nSpace-separated distinct sorted values."),
    "Union of Two Arrays": (
        "**Task**\nPrint the union of the two arrays — each distinct value that appears in at least one array,\nsorted ascending.\n\n"
        "**Input Format**\nFirst line: N and N integers. Second line: M and M integers.\n\n"
        "**Output Format**\nThe sorted union values."),
    "Intersection of Two Arrays": (
        "**Task**\nPrint the intersection — each distinct value present in BOTH arrays, sorted ascending.\n\n"
        "**Input Format**\nFirst line: N and N integers. Second line: M and M integers.\n\n"
        "**Output Format**\nThe sorted intersection values (no output when empty)."),
    "Sum of Unique Elements": (
        "**Task**\nSum the values that occur exactly once in the list.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe sum (0 when no unique values exist)."),
    "Pairs with a Given Sum": (
        "**Task**\nCount the index pairs (i < j) whose values add up to the target.\n\n"
        "**Input Format**\nFirst line: N and target. Second line: N integers.\n\n**Output Format**\nThe pair count."),
    "Two Sum - Indices": (
        "**Task**\nOn the first pair whose sum equals the target, print both 0-based indices in ascending order.\n\n"
        "**Input Format**\nFirst line: N and target. Second line: N integers.\n\n"
        "**Output Format**\n`i j`."),
    "Majority Element": (
        "**Task**\nPrint the value occupying more than half of the positions (exactly one exists in the data; when\ntwo values share the largest count, print the larger one).\n\n"
        "**Input Format**\nFirst line: N. Second line: N integers.\n\n**Output Format**\nThe majority value."),
    "First Missing Small Positive": (
        "**Task**\nPrint the smallest positive integer absent from the list (the list may include negatives and\nduplicates).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe missing positive integer."),
    "Sorted Frequency Report": (
        "**Task**\nFor every distinct value print an `integer:count` pair, sorted ascending by value.\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe pairs, space-separated."),
    "Largest Distinct Gap": (
        "**Task**\nSort the distinct values and print the largest difference between consecutive distinct values\n(0 when fewer than two distinct values exist).\n\n"
        "**Input Format**\nA stream of integers.\n\n**Output Format**\nThe gap."),
}


# ---------------------------------------------------------------- Week 7: structures & recursion
def rec_sum_n():
    n = int(sys.stdin.read().strip())
    print(n * (n + 1) // 2)


def rec_fib():
    n = int(sys.stdin.read().strip())
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    print(a)


def rec_gcd():
    a, b = map(int, sys.stdin.read().split())
    while b:
        a, b = b, a % b
    print(a)


def fast_power():
    x, n = map(int, sys.stdin.read().split())
    r = 1
    while n:
        if n & 1:
            r *= x
        x *= x
        n >>= 1
    print(r)


def hanoi_moves():
    n = int(sys.stdin.read().strip())
    print((1 << n) - 1)


def top_earner():
    lines = [l for l in sys.stdin.read().splitlines() if l.strip()]
    n = int(lines[0].split()[0])
    rows = [l.rsplit(None, 1) for l in lines[1:n + 1]]
    best = max(rows, key=lambda r: int(r[1]))
    print(best[0], best[1])


def total_marks_topper():
    lines = [l for l in sys.stdin.read().splitlines() if l.strip()]
    n = int(lines[0].split()[0])
    rows = [l.split() for l in lines[1:n + 1]]
    best = max(rows, key=lambda r: sum(map(int, r[1:])))
    print(best[0], sum(map(int, best[1:])))


def recursive_binary_search():
    toks = list(map(int, sys.stdin.read().split()))
    n, key = toks[0], toks[1]
    vals = toks[2:2 + n]

    def bs(lo, hi):
        if lo > hi:
            return -1
        mid = (lo + hi) // 2
        if vals[mid] == key:
            return mid
        return bs(mid + 1, hi) if vals[mid] < key else bs(lo, mid - 1)

    print(bs(0, n - 1))


def self_power_sum():
    n = int(sys.stdin.read().strip())

    def go(k):
        if k == 0:
            return 0
        return k ** k + go(k - 1)

    print(go(n))


def inventory_report():
    lines = [l for l in sys.stdin.read().splitlines() if l.strip()]
    n = int(lines[0].split()[0])
    rows = [l.rsplit(None, 2) for l in lines[1:n + 1]]
    total = sum(int(r[1]) for r in rows)
    costliest = max(rows, key=lambda r: int(r[2]))
    print(total, costliest[0])


W7_questions = [
    ("Recursive Sum of First N", "easy", rec_sum_n, ["5", "1", "100"], (["10"], "55"),
     "Recursive Sum of First N"),
    ("Recursive Fibonacci", "easy", rec_fib, ["0", "9", "15"], (["9"], "34"), "Recursive Fibonacci"),
    ("Recursive GCD", "easy", rec_gcd, ["48 36", "100 25", "13 7"], (["84 18"], "6"), "Recursive GCD"),
    ("Fast Exponentiation", "medium", fast_power, ["2 10", "3 5", "7 0"], (["5 3"], "125"), "Fast Exponentiation"),
    ("Tower of Hanoi - Move Count", "medium", hanoi_moves, ["3", "10", "1"], (["5"], "31"),
     "Tower of Hanoi - Move Count"),
    ("Highest Paid Employee", "medium", top_earner,
     ["4\nAnita 52000\nBala 61000\nChen 61000\nDivya 48000", "2\nX 100\nY 200"],
     (["3\nA 900\nB 100\nC 800"], "A 900"), "Highest Paid Employee"),
    ("Top Student by Total Marks", "medium", total_marks_topper,
     ["3\nAnu 80 90 70\nBil 85 70 95\nChi 60 60 60", "2\nRaj 10 20\nDev 15 15"],
     (["2\nSam 40 40\nKim 39 40"], "Sam 80"), "Top Student by Total Marks"),
    ("Recursive Binary Search", "medium", recursive_binary_search, ["6 14\n2 5 9 14 18 21", "5 9\n1 3 6 8 12"],
     (["4 20\n10 20 30 40"], "1"), "Recursive Binary Search"),
    ("Recursive Sum of Self Powers", "medium", self_power_sum, ["1", "4", "6"], (["5"], "3413"),
     "Recursive Sum of Self Powers"),
    ("Stock Inventory Report", "medium", inventory_report,
     ["3\nPen 120 5\nNotebook 45 40\nStapler 10 350", "2\nA 1 9\nB 2 3"],
     (["2\nA 5 10\nB 8 2"], "13 A"), "Stock Inventory Report"),
]

W7_descriptions = {
    "Recursive Sum of First N": ("**Task**\nSum 1..N recursively.\n\n**Input Format**\nOne integer N (N >= 1).\n\n**Output Format**\nThe sum."),
    "Recursive Fibonacci": ("**Task**\nReport fib(N) for fib(0)=0, fib(1)=1.\n\n**Input Format**\nOne integer N (0 <= N <= 30).\n\n**Output Format**\nfib(N)."),
    "Recursive GCD": ("**Task**\nGCD of two positive integers via Euclid's recursion.\n\n**Input Format**\nA B (both > 0).\n\n**Output Format**\nThe GCD."),
    "Fast Exponentiation": ("**Task**\nCompute X^N by repeated squaring (not N multiplications).\n\n**Input Format**\nX N (N >= 0; the result fits a 64-bit integer).\n\n**Output Format**\nX^N."),
    "Tower of Hanoi - Move Count": ("**Task**\nThe minimum number of moves for N discs follows T(n)=2T(n-1)+1.\n\n**Input Format**\nOne integer N (1 <= N <= 30).\n\n**Output Format**\nThe move count."),
    "Highest Paid Employee": ("**Task**\nGiven `name salary` records (distinct salaries), print the name and salary of the highest paid person.\n\n**Input Format**\nFirst line: N. Then N lines: `name salary`.\n\n**Output Format**\n`name salary`."),
    "Top Student by Total Marks": ("**Task**\nEach student has 3 marks; print the name and total of the topper (the data guarantees a unique topper).\n\n**Input Format**\nFirst line: N. Then N lines: `name m1 m2 m3`.\n\n**Output Format**\n`name total`."),
    "Recursive Binary Search": ("**Task**\nBinary search a sorted array recursively; print the 0-based index of the key or `-1`.\n\n**Input Format**\nFirst line: N and key. Second line: N sorted integers.\n\n**Output Format**\nThe index."),
    "Recursive Sum of Self Powers": ("**Task**\nCompute sum_{k=1..N} k^k recursively (define f(0) = 0).\n\n**Input Format**\nOne integer N (1 <= N <= 10).\n\n**Output Format**\nThe sum."),
    "Stock Inventory Report": ("**Task**\nFor `item quantity price` records print the aggregate quantity and the item with the highest price (unique in the data).\n\n**Input Format**\nFirst line: N. Then N lines: `item qty price`.\n\n**Output Format**\n`totalQty item`."),
}


# ---------------------------------------------------------------- Week 8: searching & sorting
def sort_ascending():
    print(" ".join(str(v) for v in sorted(map(int, sys.stdin.read().split()))))


def sort_descending():
    print(" ".join(str(v) for v in sorted(map(int, sys.stdin.read().split()), reverse=True)))


def count_key_occurrences():
    toks = sys.stdin.read().split()
    key = toks[-1]
    print(toks[:-1].count(key))


def binary_search_pos():
    toks = list(map(int, sys.stdin.read().split()))
    n, key = toks[0], toks[1]
    vals = toks[2:2 + n]
    lo, hi, ans = 0, n - 1, -1
    while lo <= hi:
        mid = (lo + hi) // 2
        if vals[mid] == key:
            ans = mid
            break
        if vals[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    print(ans)


def first_last_occurrence():
    toks = list(map(int, sys.stdin.read().split()))
    n, key = toks[0], toks[1]
    vals = toks[2:2 + n]
    first = last = -1
    for i, v in enumerate(vals):
        if v == key:
            if first == -1:
                first = i
            last = i
    print(first, last)


def merge_sorted_arrays():
    toks = list(map(int, sys.stdin.read().split()))
    ptr = 0
    a = []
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


def kth_smallest():
    toks = list(map(int, sys.stdin.read().split()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    print(sorted(vals)[k - 1])


def alphabetical_sort_strings():
    print(" ".join(sorted(sys.stdin.read().split(), key=str.lower)))


def peak_element():
    vals = list(map(int, sys.stdin.read().split()))
    n = len(vals)
    for i in range(n):
        if (i == 0 or vals[i] >= vals[i - 1]) and (i == n - 1 or vals[i] >= vals[i + 1]):
            print(i)
            return


W8_questions = [
    ("Sort Ascending", "easy", sort_ascending, ["5 3 9 1 3", "-2 10 0"], (["5 3 9 1 3"], "1 3 3 5 9"),
     "Sort Ascending"),
    ("Sort Descending", "easy", sort_descending, ["5 3 9 1", "0 0 1"], (["1 3 5 9"], "9 5 3 1"),
     "Sort Descending"),
    ("Count Occurrences of Key", "easy", count_key_occurrences, ["4 2 4 4 2\n4", "7 7 7\n7", "1 2 3\n9"],
     (["7 7 7\n7"], "3"), "Count Occurrences of Key"),
    ("Binary Search Position", "medium", binary_search_pos, ["6 14\n2 5 9 14 18 21", "4 99\n1 3 6 8"],
     (["4 1\n1 3 6 8"], "0"), "Binary Search Position"),
    ("First and Last Occurrence", "medium", first_last_occurrence, ["7 2\n1 2 2 2 5 6 2", "5 3\n1 2 3 4 5"],
     (["6 4\n1 2 5 7 8 4"], "5 5"), "First and Last Occurrence"),
    ("Merge Two Sorted Arrays", "medium", merge_sorted_arrays, ["3\n1 4 7\n3\n2 3 8", "1\n5\n2\n1 2"],
     (["1\n5\n2\n1 2"], "1 2 5"), "Merge Two Sorted Arrays"),
    ("K-th Smallest Element", "medium", kth_smallest, ["2 4\n9 1 7 3", "1 5\n20 10 20 30 40"],
     (["1 3\n5 10 15"], "5"), "K-th Smallest Element"),
    ("Alphabetical Sort Strings", "medium", alphabetical_sort_strings, ["banana Apple cherry", "zeta alpha"],
     (["banana Apple cherry"], "Apple banana cherry"), "Alphabetical Sort Strings"),
    ("Peak Element", "medium", peak_element, ["1 3 2 5 4", "10", "1 2 3"], (["10"], "0"),
     "Peak Element"),
]

W8_descriptions = {
    "Sort Ascending": ("**Task**\nSort the values ascending (duplicates repeat in the output).\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nSpace-separated sorted values."),
    "Sort Descending": ("**Task**\nSort the values descending.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nSpace-separated sorted values."),
    "Count Occurrences of Key": ("**Task**\nHow many times does the key occur in the list?\n\n**Input Format**\nFirst line: N integers. Second line: the key.\n\n**Output Format**\nThe count."),
    "Binary Search Position": ("**Task**\nBinary-search a sorted ascending array; print the key's 0-based index or `-1`.\n\n**Input Format**\nFirst line: N and key. Second line: N sorted integers.\n\n**Output Format**\nThe index."),
    "First and Last Occurrence": ("**Task**\nPrint the first and last index of the key (`first last`); print `-1 -1` when missing.\n\n**Input Format**\nFirst line: N and key. Second line: N integers.\n\n**Output Format**\n`first last`."),
    "Merge Two Sorted Arrays": ("**Task**\nMerge two ascending-sorted arrays into one ascending sequence.\n\n**Input Format**\nFirst line: N then N sorted integers. Second line: M then M sorted integers.\n\n**Output Format**\nSpace-separated merged values."),
    "K-th Smallest Element": ("**Task**\nPrint the K-th smallest value (1-indexed; duplicates count as separate elements).\n\n**Input Format**\nFirst line: K and N. Second line: N integers.\n\n**Output Format**\nThe value."),
    "Alphabetical Sort Strings": ("**Task**\nSort the words alphabetically (case-insensitive; output single-space separated; ties keep input order).\n\n**Input Format**\nOne line of words.\n\n**Output Format**\nThe sorted words."),
    "Peak Element": ("**Task**\nA peak is a value >= its neighbours (boundary positions only consider their existing side).\nPrint the index of the FIRST such peak; for a single element print 0.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nThe index."),
}

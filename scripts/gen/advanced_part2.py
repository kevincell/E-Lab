"""Advanced Placement Training — weeks 6-10."""

import sys
from collections import deque


def ints():
    return sys.stdin.read().split()


def text_lines():
    return [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]


def read_graph(n, m, toks, ptr=0):
    """Adjacency list from `m` edge pairs appended after n,m."""
    adj = {i: [] for i in range(n)}
    for _ in range(m):
        a, b = toks[ptr], toks[ptr + 1]
        ptr += 2
        adj[a].append(b)
        adj[b].append(a)
    return adj, ptr


# ---------------------------------------------------------------- Week 6: graphs & heaps
def bfs_traversal():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    adj, ptr = read_graph(n, m, toks, 2)
    for u in adj:
        adj[u] = sorted(adj[u])
    start = 0
    seen = {start}
    q = deque([start])
    order = []
    while q:
        u = q.popleft()
        order.append(str(u))
        for v in adj[u]:
            if v not in seen:
                seen.add(v)
                q.append(v)
    print(" ".join(order))


def dfs_traversal():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    adj, ptr = read_graph(n, m, toks, 2)
    for u in adj:
        adj[u] = sorted(adj[u])
    seen = set()
    order = []

    def go(u):
        seen.add(u)
        order.append(str(u))
        for v in adj[u]:
            if v not in seen:
                go(v)

    go(0)
    print(" ".join(order))


def connected_components():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    adj, ptr = read_graph(n, m, toks, 2)
    seen = set()
    count = 0
    for u in range(n):
        if u in seen:
            continue
        count += 1
        q = deque([u])
        seen.add(u)
        while q:
            x = q.popleft()
            for v in adj[x]:
                if v not in seen:
                    seen.add(v)
                    q.append(v)
    print(count)


def bipartite_check():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    adj, ptr = read_graph(n, m, toks, 2)
    color = {}
    ok = True
    for u in range(n):
        if u in color:
            continue
        color[u] = 0
        q = deque([u])
        while q:
            x = q.popleft()
            for v in adj[x]:
                if v not in color:
                    color[v] = 1 - color[x]
                    q.append(v)
                elif color[v] == color[x]:
                    ok = False
    print("Bipartite" if ok else "Not Bipartite")


def shortest_path_edges():
    toks = list(map(int, ints()))
    n, m, s, t = toks[0], toks[1], toks[2], toks[3]
    adj, ptr = read_graph(n, m, toks, 4)
    dist = {s: 0}
    q = deque([s])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    print(dist.get(t, -1))


def kth_largest_heap():
    toks = list(map(int, ints()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    print(sorted(vals, reverse=True)[k - 1])


def dijkstra_distances():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    ptr = 2
    adj = {i: [] for i in range(n)}
    for _ in range(m):
        a, b, w = toks[ptr], toks[ptr + 1], toks[ptr + 2]
        ptr += 3
        adj[a].append((b, w))
        adj[b].append((a, w))
    dist = {0: 0}
    done = set()
    while True:
        cand = [(dist[u], u) for u in dist if u not in done]
        if not cand:
            break
        d, u = min(cand)
        done.add(u)
        for v, w in adj[u]:
            if v not in dist or d + w < dist[v]:
                dist[v] = d + w
    out = [str(dist.get(i, -1)) for i in range(n)]
    print(" ".join(out))


def topological_order():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    ptr = 2
    edges = []
    for _ in range(m):
        a, b = toks[ptr], toks[ptr + 1]
        ptr += 2
        edges.append((a, b))
    indeg = {i: 0 for i in range(n)}
    adj = {i: [] for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        indeg[b] += 1
    import heapq
    heap = [v for v in range(n) if indeg[v] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        u = heapq.heappop(heap)
        order.append(str(u))
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                heapq.heappush(heap, v)
    print(" ".join(order) if len(order) == n else "Cycle")


W6_questions = [
    ("BFS Traversal", "medium", bfs_traversal, ["4 4\n0 1\n0 2\n1 3\n2 3", "3 1\n0 2"],
     (["2 1\n0 1"], "0 1"), "BFS Traversal"),
    ("DFS Traversal", "medium", dfs_traversal, ["4 4\n0 1\n0 2\n1 3\n2 3", "3 2\n0 2\n0 1"],
     (["2 1\n1 0"], "0 1"), "DFS Traversal"),
    ("Connected Components", "medium", connected_components, ["5 2\n0 1\n3 4", "4 4\n0 1\n1 2\n2 3\n3 0"],
     (["3 1\n0 2"], "2"), "Connected Components"),
    ("Bipartite Check", "medium", bipartite_check, ["4 4\n0 1\n0 2\n1 3\n2 3", "3 3\n0 1\n1 2\n2 0"],
     (["2 1\n0 1"], "Bipartite"), "Bipartite Check"),
    ("Shortest Path (Unweighted)", "medium", shortest_path_edges, ["5 4 0 4\n0 1\n1 2\n2 4\n3 4", "3 1 0 2\n0 1"],
     (["2 1 0 1\n0 1"], "1"), "Shortest Path (Unweighted)"),
    ("K-th Largest Element", "medium", kth_largest_heap, ["2 5\n3 9 1 3 7", "1 4\n8 2 5 1"],
     (["4 6\n1 2 3 4 5 6"], "3"), "K-th Largest Element"),
    ("Dijkstra Distances", "hard", dijkstra_distances, ["3 3\n0 1 4\n1 2 8\n0 2 13", "1 0"],
     (["2 1\n0 1 5"], "0 5"), "Dijkstra Distances"),
    ("Topological Order (Smallest First)", "hard", topological_order, ["4 3\n3 0\n3 1\n1 2", "3 2\n0 1\n1 2"],
     (["3 2\n1 0\n1 2"], "1 0 2"), "Topological Order (Smallest First)"),
]

W6_desc = {
    "BFS Traversal": "**Task**\nBFS an undirected graph from node 0 (visit neighbours in ascending index order) and print\nthe visit order.\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v`.\n\n**Output Format**\nThe BFS order.",
    "DFS Traversal": "**Task**\nPreorder DFS from node 0 (recursion into the smallest unvisited neighbour first) and print the\nvisit order.\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v`.\n\n**Output Format**\nThe DFS order.",
    "Connected Components": "**Task**\nCount the connected components of an undirected graph.\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v`.\n\n**Output Format**\nThe component count.",
    "Bipartite Check": "**Task**\n2-color the graph from any component start; print `Bipartite` when no odd cycle exists.\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v`.\n\n**Output Format**\nThe phrase.",
    "Shortest Path (Unweighted)": "**Task**\nPrint the minimum number of EDGES on a path from node s to node t (-1 when unreachable).\n\n**Input Format**\nFirst line: N M s t. Then M lines `u v` (undirected).\n\n**Output Format**\nThe distance, or -1.",
    "K-th Largest Element": "**Task**\nReport the K-th largest value (duplicates ranked separately).\n\n**Input Format**\nFirst line: K and N. Second line: N integers.\n\n**Output Format**\nThe value.",
    "Dijkstra Distances": "**Task**\nWeighted undirected graph, non-negative weights. From node 0 print the shortest distance to\nevery node (-1 when unreachable).\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v w`.\n\n**Output Format**\nN space-separated distances (distance 0 for node 0).",
    "Topological Order (Smallest First)": "**Task**\nKahn's algorithm with a heap: among ready nodes always pop the smallest. Print the ordering\n(space-separated), or `Cycle` when a topological order does not exist.\n\n**Input Format**\nFirst line: N nodes, M directed edges. Then M lines `u v` (u before v).\n\n**Output Format**\nThe order or the word `Cycle`.",
}


# ---------------------------------------------------------------- Week 7: hashing & searching
def longest_consecutive_run():
    vals = set(map(int, ints()))
    best = 0
    for v in vals:
        if v - 1 not in vals:
            length = 1
            while v + length in vals:
                length += 1
            if length > best:
                best = length
    print(best)


def balanced_binary_subarrays():
    s = [l.strip() for l in sys.stdin.read().splitlines() if l.strip()][0]
    count = 0
    for i in range(len(s)):
        z = o = 0
        for j in range(i, len(s)):
            if s[j] == "0":
                z += 1
            else:
                o += 1
            if z == o:
                count += 1
    print(count)


def first_repeating_value():
    vals = list(map(int, ints()))
    seen = set()
    found = -1
    for v in vals:
        if v in seen:
            found = v
            break
        seen.add(v)
    print(found)


def count_divisible_pairs():
    toks = list(map(int, ints()))
    n, k = toks[0], toks[1]
    vals = toks[2:2 + n]
    counts = {}
    count = 0
    for v in vals:
        r = v % k
        need = (k - r) % k
        count += counts.get(need, 0)
        counts[r] = counts.get(r, 0) + 1
    print(count)


def group_anagram_counts():
    lines = text_lines()
    n = int(lines[0].split()[0])
    words = lines[1:n + 1]
    groups = {}
    for w in words:
        key = "".join(sorted(w))
        groups[key] = groups.get(key, 0) + 1
    sizes = sorted(groups.values())
    print(" ".join(map(str, sizes)))


def happy_number():
    n = int(ints()[0])

    def nxt(x):
        return sum(int(d) ** 2 for d in str(x))

    seen = set()
    while n != 1 and n not in seen:
        seen.add(n)
        n = nxt(n)
    print("Happy" if n == 1 else "Not Happy")


def distinct_in_windows():
    toks = list(map(int, ints()))
    k, n = toks[0], toks[1]
    vals = toks[2:2 + n]
    out = [str(len(set(vals[i:i + k]))) for i in range(n - k + 1)]
    print(" ".join(out))


def two_sum_pairs_count():
    toks = list(map(int, ints()))
    n, target = toks[0], toks[1]
    vals = toks[2:2 + n]
    counts = {}
    count = 0
    for v in vals:
        count += counts.get(target - v, 0)
        counts[v] = counts.get(v, 0) + 1
    print(count)


def word_frequency_champion():
    lines = text_lines()
    n = int(lines[0].split()[0])
    words = lines[1:n + 1]
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    best = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    print(best[0], best[1])


def search_matrix_row():
    # each row is sorted ascending; the matrix's rows are also sorted by first element.
    toks = list(map(int, ints()))
    n, key = toks[0], toks[1]
    vals = toks[2:2 + n]
    lo, hi, found = 0, n - 1, False
    while lo <= hi:
        mid = (lo + hi) // 2
        if vals[mid] == key:
            found = True
            break
        if vals[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    print("Found" if found else "Not Found")


W7_questions = [
    ("Longest Consecutive Run of Values", "hard", longest_consecutive_run,
     ["100 4 200 1 3 2", ""], (["9"], "1"), "Longest Consecutive Run of Values"),
    ("Balanced Binary Subarrays", "medium", balanced_binary_subarrays, ["0011", "101"],
     (["01"], "1"), "Balanced Binary Subarrays"),
    ("First Repeating Value", "medium", first_repeating_value, ["1 5 3 4 3 5 6", "1 2 3 4"],
     (["7"], "-1"), "First Repeating Value"),
    ("Pairs with Sum Divisible by K", "medium", count_divisible_pairs, ["5 3\n1 2 3 4 5", "4 5\n-1 1 6 4"],
     (["4 3\n1 2 3 4"], "2"), "Pairs with Sum Divisible by K"),
    ("Anagram Group Sizes", "hard", group_anagram_counts, ["5\neat\ntea\ntan\nate\nnad", "3\nxyz\nzyx\nwzy"],
     (["3\nabc\nbca\nxyz"], "1 2"), "Anagram Group Sizes"),
    ("Happy Number", "medium", happy_number, ["19", "2", "7"], (["23"], "Happy"),
     "Happy Number"),
    ("Distinct Counts per Window", "medium", distinct_in_windows, ["2 5\n1 2 1 3 4", "3 4\n4 4 4 4"],
     (["3 6\n1 2 1 4 5 6"], "2 3 3 3"), "Distinct Counts per Window"),
    ("Two-Pair Sum Count", "medium", two_sum_pairs_count, ["5 5\n1 2 3 4 2", "3 100\n1 2 3"],
     (["3 5\n1 2 4"], "1"), "Two-Pair Sum Count"),
    ("Most Frequent Word", "medium", word_frequency_champion, ["4\nred\nblue\nred\ngreen", "3\nalpha\nbeta\nalpha"],
     (["2\none\ntwo"], "one 1"), "Most Frequent Word"),
    ("Sorted Search Verdict", "easy", search_matrix_row, ["6 14\n2 5 9 14 18 21", "4 99\n1 3 6 8"],
     (["4 6\n1 3 6 8"], "Found"), "Sorted Search Verdict"),
]

W7_desc = {
    "Longest Consecutive Run of Values": "**Task**\nUnordered values: find the length of the longest run of CONSECUTIVE integers present\n(e.g. 1,2,3,4).\n\n**Input Format**\nA stream of integers (possibly empty).\n\n**Output Format**\nThe run length (0 for empty input).",
    "Balanced Binary Subarrays": "**Task**\nCount subarrays with an equal number of 0s and 1s in a 0/1 string.\n\n**Input Format**\nA string of 0s and 1s.\n\n**Output Format**\nThe count.",
    "First Repeating Value": "**Task**\nThe value whose SECOND occurrence has the smallest index; `-1` when every value appears once.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nThe value, or -1.",
    "Pairs with Sum Divisible by K": "**Task**\nCount pairs (i < j) with (a[i] + a[j]) divisible by K.\n\n**Input Format**\nFirst line: N and K. Second line: N integers.\n\n**Output Format**\nThe pair count.",
    "Anagram Group Sizes": "**Task**\nGroup the words into anagram classes and print the group sizes ascending, space-separated.\n\n**Input Format**\nFirst line: N. Then N lines, one word each.\n\n**Output Format**\nSorted group sizes.",
    "Happy Number": "**Task**\nReplace N repeatedly by the sum of squared digits; reaching 1 makes it a happy number.\nPrint `Happy` or `Not Happy`.\n\n**Input Format**\nOne positive integer.\n\n**Output Format**\nThe phrase.",
    "Distinct Counts per Window": "**Task**\nFor every window of size K print the number of distinct values.\n\n**Input Format**\nFirst line: K and N. Second line: N integers.\n\n**Output Format**\nSpace-separated counts.",
    "Two-Pair Sum Count": "**Task**\nCount pairs (i < j) summing to the target.\n\n**Input Format**\nFirst line: N and target. Second line: N integers.\n\n**Output Format**\nThe pair count.",
    "Most Frequent Word": "**Task**\nPrint the most frequent word; ties go to the alphabetically smallest.\n\n**Input Format**\nFirst line: N. Then N lines, one word each.\n\n**Output Format**\n`word count`.",
    "Sorted Search Verdict": "**Task**\nBinary-search the sorted array; print `Found` or `Not Found`.\n\n**Input Format**\nFirst line: N and key. Second line: N sorted integers.\n\n**Output Format**\nThe phrase.",
}


# ---------------------------------------------------------------- Week 8: sorting, greedy, DP
def knapsack_01():
    toks = list(map(int, ints()))
    capacity, n = toks[0], toks[1]
    items = []
    ptr = 2
    for _ in range(n):
        items.append((toks[ptr], toks[ptr + 1]))  # weight, value
        ptr += 2
    dp = [0] * (capacity + 1)
    for w, v in items:
        for c in range(capacity, w - 1, -1):
            dp[c] = max(dp[c], dp[c - w] + v)
    print(dp[capacity])


def coin_change_min():
    toks = list(map(int, ints()))
    coins = toks[1:1 + toks[0]]
    amount = toks[1 + toks[0]]
    INF = 10 ** 9
    dp = [0] + [INF] * amount
    for c in coins:
        for a in range(c, amount + 1):
            if dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    print(dp[amount] if dp[amount] < INF else -1)


def climbing_ways():
    n = int(ints()[0])
    a, b = 1, 2
    if n == 1:
        print(1)
        return
    for _ in range(n - 2):
        a, b = b, a + b
    print(b)


def house_robber():
    vals = list(map(int, ints()))
    take, skip = 0, 0
    for v in vals:
        take, skip = max(skip + v, take), max(take, skip)
    print(max(take, skip))


def lis_length():
    vals = list(map(int, ints()))
    dp = []
    for v in vals:
        best = 0
        for j, d in enumerate(dp):
            if vals[j] < v and d > best:
                best = d
        dp.append(best + 1)
    print(max(dp) if dp else 0)


def gas_station_circuit():
    toks = list(map(int, sys.stdin.read().split()))
    n = toks[0]
    gas = toks[1:1 + n]
    cost = toks[1 + n:1 + 2 * n]
    total = sum(gas) - sum(cost)
    if total < 0:
        print(-1)
        return
    tank, start = 0, 0
    for i in range(n):
        tank += gas[i] - cost[i]
        if tank < 0:
            tank = 0
            start = i + 1
    print(start)


def lcs_length():
    l1, l2 = [l.strip() for l in sys.stdin.read().splitlines()][:2]
    a, b = l1, l2
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    print(dp[-1][-1])


def job_sequencing():
    toks = list(map(int, ints()))
    n = toks[0]
    jobs = []
    ptr = 1
    for _ in range(n):
        jobs.append((toks[ptr], toks[ptr + 1], toks[ptr + 2]))  # deadline, profit, id
        ptr += 3
    max_deadline = max(j[0] for j in jobs)
    slots = [False] * (max_deadline + 1)
    total = 0
    for deadline, profit, _ in sorted(jobs, key=lambda j: (-j[1], j[0])):
        for s in range(min(deadline, max_deadline), 0, -1):
            if not slots[s]:
                slots[s] = True
                total += profit
                break
    print(total)


W8_questions = [
    ("0/1 Knapsack Value", "hard", knapsack_01, ["5 3\n2 3\n3 4\n4 5", "10 2\n5 10\n6 12"],
     (["4 2\n1 10\n3 40"], "50"), "0/1 Knapsack Value"),
    ("Minimum Coin Change", "medium", coin_change_min, ["3 1 5 12\n30", "2 2 7\n3"],
     (["1 25\n25"], "1"), "Minimum Coin Change"),
    ("Climbing Stairs Ways", "easy", climbing_ways, ["1", "5", "15"], (["3"], "3"), "Climbing Stairs Ways"),
    ("House Robber", "medium", house_robber, ["2 7 9 3 1", "1 2 3"], (["0"], "0"), "House Robber"),
    ("Longest Increasing Subsequence", "medium", lis_length, ["10 9 2 5 3 7 101 18", "3 2 1"],
     (["1 2 3 4 5"], "5"), "Longest Increasing Subsequence"),
    ("Gas Station Circuit", "hard", gas_station_circuit, ["3\n1 2 3\n2 2 2", "2\n4 1\n3 3"],
     (["1 1\n1 1"], "0"), "Gas Station Circuit"),
    ("Longest Common Subsequence Length", "medium", lcs_length, ["abcde\nace", "abc\nabc", "abc\ndef"],
     (["AGGTAB\nGXTXAYB"], "4"), "Longest Common Subsequence Length"),
    ("Job Sequencing Profit", "hard", job_sequencing, ["4\n4 20 1\n1 10 2\n1 40 3\n1 30 4", "2\n1 5 1\n1 8 2"],
     (["3\n1 10 1\n2 20 2\n3 30 3"], "60"), "Job Sequencing Profit"),
]

W8_desc = {
    "0/1 Knapsack Value": "**Task**\nEach item is taken whole or not at all; print the maximum value within the capacity.\n\n**Input Format**\nFirst line: capacity W and item count N. Then N lines `weight value`.\n\n**Output Format**\nThe maximum value.",
    "Minimum Coin Change": "**Task**\nPrint the fewest coins summing to the amount (infinite supply per denomination), or `-1`.\n\n**Input Format**\nFirst line: M, then M denominations. Second line: the target amount.\n\n**Output Format**\nThe coin count, or -1.",
    "Climbing Stairs Ways": "**Task**\nCount the ways to climb N stairs in 1- or 2-steps (ways(1) = 1, ways(2) = 2).\n\n**Input Format**\nOne integer N (1 <= N <= 40).\n\n**Output Format**\nThe count.",
    "House Robber": "**Task**\nMaximise the loot from houses in a row without robbing two adjacent ones (0 when every value is 0\nor the list is empty).\n\n**Input Format**\nA stream of values.\n\n**Output Format**\nThe maximum loot.",
    "Longest Increasing Subsequence": "**Task**\nPrint the length of the longest strictly increasing subsequence.\n\n**Input Format**\nA stream of integers.\n\n**Output Format**\nThe length.",
    "Gas Station Circuit": "**Task**\nCircular route with petrol stations: gas[i] refuels, cost[i] burns travelling to the next\nstation. Print the 0-based index where a full circuit becomes possible, or `-1`.\n\n**Input Format**\nFirst line: N. Second line: N gas values. Third line: N cost values.\n\n**Output Format**\nThe index, or -1.",
    "Longest Common Subsequence Length": "**Task**\nTwo lines; print the longest common subsequence length.\n\n**Input Format**\nTwo lines of uppercase letters.\n\n**Output Format**\nThe length.",
    "Job Sequencing Profit": "**Task**\nA job takes one unit and must start-and-finish within its deadline; maximise the total profit.\n\n**Input Format**\nFirst line: N jobs. Each later line: `deadline profit jobid`.\n\n**Output Format**\nThe maximum total profit.",
}


# ---------------------------------------------------------------- Week 9: OOP & design (LLD practice, stdin-simulated)
def bank_account_ops():
    toks = sys.stdin.read().split()
    n = int(toks[0])
    balance = 0
    out = []
    i = 1
    ops = 0
    while i < len(toks) and ops < n:
        op = toks[i]
        ops += 1
        if op == "deposit":
            balance += int(toks[i + 1]); i += 2
        elif op == "withdraw":
            amt = int(toks[i + 1]); i += 2
            if amt <= balance:
                balance -= amt
            else:
                out.append("Declined")
        else:  # balance
            out.append(str(balance)); i += 1
    if out:
        print("\n".join(out))


def shape_area_mix():
    lines = text_lines()
    n = int(lines[0].split()[0])
    out = []
    for l in lines[1:n + 1]:
        parts = l.split()
        kind = parts[0]
        if kind == "circle":
            r = int(parts[1])
            approx = 314 * r * r // 100  # pi = 3.14
            out.append(str(approx))
        elif kind == "rectangle":
            w, h = int(parts[1]), int(parts[2])
            out.append(str(w * h))
        elif kind == "square":
            s = int(parts[1])
            out.append(str(s * s))
    print(" ".join(out))


def employee_payroll():
    lines = text_lines()
    n = int(lines[0].split()[0])
    out = []
    for l in lines[1:n + 1]:
        parts = l.split()
        name, role = parts[0], parts[1]
        base = int(parts[2])
        bonus = base * 2 if role == "manager" else base
        out.append("%s %d" % (name, base + bonus))
    for row in out:
        print(row)


def student_result_class():
    lines = text_lines()
    n = int(lines[0].split()[0])
    out = []
    for l in lines[1:n + 1]:
        parts = l.split()
        avg = sum(map(int, parts[1:])) // len(parts[1:])
        out.append("%s %s" % (parts[0], "Pass" if avg >= 50 else "Fail"))
    for row in out:
        print(row)


def library_issue_fine():
    toks = list(map(int, ints()))
    n, days, fee = toks[0], toks[1], toks[2]
    late = max(0, days - 15)
    tier1 = min(late, 15)        # days 16-30: base fee per day
    tier2 = max(0, late - 15)    # day 31 onwards: double fee per day
    fine = tier1 * fee + tier2 * (fee * 2)
    print(fine)


W9_questions = [
    ("Simulated Class - Bank Account", "medium", bank_account_ops,
     ["4\ndeposit 100 deposit 50 withdraw 30 balance", "3\ndeposit 100 withdraw 200 balance"],
     (["3\ndeposit 5 withdraw 5 balance"], "0"), "Simulated Class - Bank Account"),
    ("Polymorphic Shape Areas", "medium", shape_area_mix,
     ["3\ncircle 2\nrectangle 3 4\nsquare 5", "2\ncircle 1\nsquare 9"],
     (["1\nrectangle 2 7"], "14"), "Polymorphic Shape Areas"),
    ("Payroll by Employee Class", "medium", employee_payroll,
     ["3\nAmy manager 1000\nBob developer 1000\nCal developer 500", "1\nZoe manager 100"],
     (["2\nRaj developer 300\nLia manager 400"], "Raj 600\nLia 1200"), "Payroll by Employee Class"),
    ("Grades via Student Objects", "easy", student_result_class,
     ["2\nAnu 60 70 80\nBil 40 50 60", "1\nCai 49 49 49"],
     (["1\nDee 50 50 50"], "Dee Pass"), "Grades via Student Objects"),
    ("Library Fine (Tiered)", "medium", library_issue_fine, ["3 20 2", "3 15 2", "3 40 1"],
     (["1 31 1"], "17"), "Library Fine (Tiered)"),
]

W9_desc = {
    "Simulated Class - Bank Account": "**Task**\nWrite the class, then drive it from input. `deposit X` adds; `withdraw X` subtracts only when\naffordable, otherwise emits `Declined` and leaves the balance unchanged; `balance` reports.\n\n**Input Format**\nFirst line: N operations. Second line: the operations.\n\n**Output Format**\nEvery `balance` result and every `Declined` event, one per line (print nothing at all when\nthere are none).",
    "Polymorphic Shape Areas": "**Task**\nImplement a shape hierarchy (polymorphic area calculation) and print each shape's area, where\nPI = 3.14 and circle uses integer maths: floor(3.14 * r^2).\n\n**Input Format**\nFirst line: N shapes. Then N lines: `circle r` / `rectangle w h` / `square s`.\n\n**Output Format**\nSpace-separated areas.",
    "Payroll by Employee Class": "**Task**\nModel employees as objects: a developer earns base plus a bonus equal to the base (total\n2 x base); a manager earns base plus a bonus of twice the base (total 3 x base). Print each\nemployee's total pay.\n\n**Input Format**\nFirst line: N. Then N lines `name role base`.\n\n**Output Format**\nOne `name pay` per employee.",
    "Grades via Student Objects": "**Task**\nAverage the three marks (integer floor) and print `Pass` when the average >= 50, else `Fail`.\n\n**Input Format**\nFirst line: N. Then N lines `name m1 m2 m3`.\n\n**Output Format**\nOne `name verdict` line per student.",
    "Library Fine (Tiered)": "**Task**\nFree for the first 15 days; after that the base fee per day up to day 30 (15 extra days),\nthen DOUBLE the fee beyond that. Print the amount owed.\n\n**Input Format**\nThree integers: items returned N (unused, keep reading), days held, base fee.\n\n**Output Format**\nThe fine in rupees.",
}


# ---------------------------------------------------------------- Week 10: OS fundamentals
def fcfs_completion():
    toks = list(map(int, ints()))
    n = toks[0]
    burst = toks[1:1 + n]
    time = 0
    out = []
    for b in burst:
        time += b
        out.append(str(time))
    print(" ".join(out))


def sjf_waiting_time():
    toks = list(map(int, ints()))
    n = toks[0]
    burst = sorted(toks[1:1 + n])
    wait = 0
    total = 0
    for b in burst:
        total += wait
        wait += b
    print(total)


def round_robin_completion():
    toks = list(map(int, ints()))
    n, q = toks[0], toks[1]
    active = toks[2:2 + n]
    completions = [0] * n
    time = 0
    while any(t > 0 for t in active):
        progressed = False
        for i in range(n):
            if active[i] > 0:
                run = min(q, active[i])
                active[i] -= run
                time += run
                if active[i] == 0:
                    completions[i] = time
                progressed = True
        if not progressed:
            break
    print(" ".join(map(str, completions)))


def priority_scheduling_completion():
    toks = list(map(int, ints()))
    n = toks[0]
    jobs = []
    for i in range(n):
        jobs.append((-toks[1 + 2 * i], toks[2 + 2 * i], i))  # (priority desc, burst, index)
    jobs.sort()
    time = 0
    out = [None] * n
    for _, burst, idx in jobs:
        time += burst
        out[idx] = time
    print(" ".join(map(str, out)))


def fifo_page_faults():
    toks = list(map(int, ints()))
    frames, n = toks[0], toks[1]
    refs = toks[2:2 + n]
    held = []
    faults = 0
    for p in refs:
        if p not in held:
            faults += 1
            if len(held) == frames:
                held.pop(0)
            held.append(p)
    print(faults)


def lru_page_faults():
    toks = list(map(int, ints()))
    frames, n = toks[0], toks[1]
    refs = toks[2:2 + n]
    held = []
    faults = 0
    for p in refs:
        if p in held:
            held.remove(p)
            held.append(p)
        else:
            faults += 1
            if len(held) == frames:
                held.pop(0)
            held.append(p)
    print(faults)


def deadlock_cycle_check():
    toks = list(map(int, ints()))
    n, m = toks[0], toks[1]
    ptr = 2
    edges = []
    for _ in range(m):
        a, b = toks[ptr], toks[ptr + 1]
        ptr += 2
        edges.append((a, b))
    # cycle detection over `n` nodes
    adj = {i: [] for i in range(n)}
    indeg = {i: 0 for i in range(n)}
    for a, b in edges:
        adj[a].append(b)
        indeg[b] += 1
    q = deque([i for i in range(n) if indeg[i] == 0])
    seen = 0
    while q:
        u = q.popleft()
        seen += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    print("Deadlock" if seen != n else "Safe")


def producer_consumer_iterations():
    # textbook formula: with buffer B and P producers, iterations checked = ...
    toks = list(map(int, ints()))
    p, c, b = toks[0], toks[1], toks[2]
    # simple counting: consumers must wait until producers finish; simulated count of consumed items
    produced = p * b
    consumed = min(produced, c * b)
    print(consumed)


W10_questions = [
    ("FCFS Completion Times", "easy", fcfs_completion, ["3\n5 8 4", "1\n7"], (["2\n3 2"], "3 5"),
     "FCFS Completion Times"),
    ("SJF Average Waiting Time", "medium", sjf_waiting_time, ["3\n5 8 4", "4\n1 2 3 4"], (["1\n5"], "0"),
     "SJF Average Waiting Time"),
    ("Round Robin Completion", "hard", round_robin_completion, ["3 2\n5 8 4"], (["1 3\n5"], "5"),
     "Round Robin Completion"),
    ("Priority Scheduling Completion", "medium", priority_scheduling_completion,
     ["3\n2 5\n1 8\n3 4"], (["2\n1 4\n2 3"], "7 3"), "Priority Scheduling Completion"),
    ("FIFO Page Faults", "medium", fifo_page_faults, ["3 5\n1 2 1 3 1", "2 5\n1 2 3 1 2"],
     (["1 3\n1 2 3"], "3"), "FIFO Page Faults"),
    ("LRU Page Faults", "medium", lru_page_faults, ["2 5\n1 2 1 3 1", "3 7\n2 3 2 1 5 2 4"],
     (["2 4\n1 2 1 3"], "3"), "LRU Page Faults"),
    ("Resource Cycle Check", "hard", deadlock_cycle_check, ["3 3\n0 1\n1 2\n2 0", "3 2\n0 1\n1 2"],
     (["2 2\n0 1\n1 0"], "Deadlock"), "Resource Cycle Check"),
    ("Producer-Consumer Counts", "easy", producer_consumer_iterations, ["2 3 2", "1 1 5"], (["3 4 2"], "6"),
     "Producer-Consumer Counts"),
]

W10_desc = {
    "FCFS Completion Times": "**Task**\nFirst-come, first-served (all arrive at 0): print each burst's completion time in submission order.\n\n**Input Format**\nFirst line: N. Second line: N burst durations.\n\n**Output Format**\nSpace-separated completion times.",
    "SJF Average Waiting Time": "**Task**\nShortest-job-first (non-preemptive) has each process wait for all shorter ones; print the total\nof every final waiting time (sum, integer).\n\n**Input Format**\nFirst line: N. Second line: burst durations.\n\n**Output Format**\nThe summed waiting time.",
    "Round Robin Completion": "**Task**\nSimulate the round-robin schedule (quantum Q, all arrive at 0, cycle order 0..N-1) and print\nper-process completion times in the original index order.\n\n**Input Format**\nFirst line: N and Q. Second line: N burst durations.\n\n**Output Format**\nN space-separated completion times.",
    "Priority Scheduling Completion": "**Task**\nNon-preemptive priority (higher number = higher priority; index breaks ties at equal priority —\nearlier index first). Print completion times in the original input order.\n\n**Input Format**\nFirst line: N. Then N lines `priority burst`.\n\n**Output Format**\nN space-separated completion times.",
    "FIFO Page Faults": "**Task**\nCount FIFO page faults over the reference string with the given frame count.\n\n**Input Format**\nFirst line: frame count and reference length. Second line: the reference string.\n\n**Output Format**\nThe fault count.",
    "LRU Page Faults": "**Task**\nCount LRU page faults over the reference string with the given frame count (hits refresh recency).\n\n**Input Format**\nFirst line: frame count and reference length. Second line: the reference string.\n\n**Output Format**\nThe fault count.",
    "Resource Cycle Check": "**Task**\nNodes = processes, edges = `holds -> waits-for` relations; print `Deadlock` when the wait graph\ncontains a cycle, else `Safe`.\n\n**Input Format**\nFirst line: N nodes, M edges. Then M lines `u v`.\n\n**Output Format**\nThe verdict.",
    "Producer-Consumer Counts": "**Task**\nProducers each fill the B-slot buffer repeatedly on their own; consumers each consume B items.\nPrint the total consumed items, capped by what producers made.\n\n**Input Format**\nThree integers: producers, consumers, buffer size B.\n\n**Output Format**\nThe consumed count.",
}

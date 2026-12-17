PROBLEMS = [
    {
        "slug": "valid-parentheses",
        "title": "Valid Parentheses",
        "difficulty": "medium",
        "tags": ["Strings", "Stack"],
        "statement": "Given a string containing only (), [], and {}, determine whether every opening bracket is closed by the correct type in the correct order.",
        "input_format": "One line containing a bracket string.",
        "output_format": "Print YES if the brackets are balanced; otherwise print NO.",
        "constraints": "1 <= string length <= 100000",
        "time_limit_sec": 3,
        "solution": (
            "import sys\n"
            "text = sys.stdin.readline().strip()\n"
            "pairs = {')': '(', ']': '[', '}': '{'}\n"
            "stack = []\n"
            "valid = True\n"
            "for character in text:\n"
            "    if character in '([{':\n"
            "        stack.append(character)\n"
            "    elif not stack or stack.pop() != pairs[character]:\n"
            "        valid = False\n"
            "        break\n"
            "print('YES' if valid and not stack else 'NO')\n"
        ),
        "testcases": [
            {"input": "([]{})\n", "expected_output": "YES\n", "is_sample": True},
            {"input": "([)]\n", "expected_output": "NO\n", "is_sample": False},
            {"input": "((\n", "expected_output": "NO\n", "is_sample": False},
        ],
    },
    {
        "slug": "binary-search",
        "title": "Binary Search",
        "difficulty": "medium",
        "tags": ["Arrays", "Searching"],
        "statement": "Given a sorted array of distinct integers and a target, print the target's zero-based index or -1 if it is absent.",
        "input_format": "The first line contains n. The second line contains n sorted integers. The third line contains target.",
        "output_format": "Print one integer: the target index, or -1.",
        "constraints": "1 <= n <= 200000; array values and target are in [-10^9, 10^9].",
        "time_limit_sec": 3,
        "solution": (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n = data[0]\n"
            "values = data[1:1 + n]\n"
            "target = data[1 + n]\n"
            "left, right = 0, n - 1\n"
            "answer = -1\n"
            "while left <= right:\n"
            "    middle = (left + right) // 2\n"
            "    if values[middle] == target:\n"
            "        answer = middle\n"
            "        break\n"
            "    if values[middle] < target:\n"
            "        left = middle + 1\n"
            "    else:\n"
            "        right = middle - 1\n"
            "print(answer)\n"
        ),
        "testcases": [
            {
                "input": "5\n1 3 5 7 9\n7\n",
                "expected_output": "3\n",
                "is_sample": True,
            },
            {
                "input": "4\n2 4 6 8\n5\n",
                "expected_output": "-1\n",
                "is_sample": False,
            },
            {
                "input": "1\n-3\n-3\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "two-sum",
        "title": "Two Sum",
        "difficulty": "medium",
        "tags": ["Arrays", "Hashing"],
        "statement": "Given a list of integers and a target, find two distinct positions whose values sum to the target. If several pairs work, choose the lexicographically smallest pair of zero-based indices.",
        "input_format": "The first line contains n and the target. The second line contains n integers.",
        "output_format": "Print the chosen indices i and j, with i < j, separated by a space. Print -1 if no pair exists.",
        "constraints": "1 <= n <= 1000; values and target are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "solution": (
            "data = list(map(int, input().split()))\n"
            "n, target = data\n"
            "numbers = list(map(int, input().split()))\n"
            "answer = None\n"
            "for i in range(n):\n"
            "    for j in range(i + 1, n):\n"
            "        if numbers[i] + numbers[j] == target:\n"
            "            answer = (i, j)\n"
            "            break\n"
            "    if answer is not None:\n"
            "        break\n"
            "print(*answer if answer is not None else (-1,))\n"
        ),
        "testcases": [
            {
                "input": "5 9\n2 7 11 15 2\n",
                "expected_output": "0 1\n",
                "is_sample": True,
            },
            {
                "input": "4 5\n1 4 2 3\n",
                "expected_output": "0 1\n",
                "is_sample": True,
            },
            {
                "input": "3 8\n1 2 4\n",
                "expected_output": "-1\n",
                "is_sample": False,
            },
            {
                "input": "2 6\n3 3\n",
                "expected_output": "0 1\n",
                "is_sample": False,
            },
            {
                "input": "3 -1\n-3 2 0\n",
                "expected_output": "0 1\n",
                "is_sample": False,
            },
            {
                "input": "1 10\n10\n",
                "expected_output": "-1\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "anagram-check",
        "title": "Anagram Check",
        "difficulty": "medium",
        "tags": ["Strings", "Hashing"],
        "statement": "Determine whether two lowercase English strings contain exactly the same letters with the same frequencies.",
        "input_format": "Two lines, each containing one non-empty lowercase English string.",
        "output_format": "Print YES if the strings are anagrams; otherwise print NO.",
        "constraints": "1 <= length of each string <= 100000.",
        "time_limit_sec": 2,
        "solution": (
            "first = input()\n"
            "second = input()\n"
            "print('YES' if sorted(first) == sorted(second) else 'NO')\n"
        ),
        "testcases": [
            {"input": "listen\nsilent\n", "expected_output": "YES\n", "is_sample": True},
            {"input": "apple\npale\n", "expected_output": "NO\n", "is_sample": True},
            {"input": "ab\nba\n", "expected_output": "YES\n", "is_sample": False},
            {"input": "aab\nabb\n", "expected_output": "NO\n", "is_sample": False},
            {"input": "z\nz\n", "expected_output": "YES\n", "is_sample": False},
            {
                "input": "abc\ncba\n",
                "expected_output": "YES\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "merge-sorted-arrays",
        "title": "Merge Sorted Arrays",
        "difficulty": "medium",
        "tags": ["Arrays", "Sorting"],
        "statement": "Combine two arrays that are already sorted in non-decreasing order into one sorted array.",
        "input_format": "The first line contains n and m. The second and third lines contain the n and m sorted integers, respectively.",
        "output_format": "Print all n + m integers in non-decreasing order on one line, separated by spaces.",
        "constraints": "0 <= n, m <= 1000; n + m >= 1; values are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "solution": (
            "data = list(map(int, input().split()))\n"
            "n, m = data\n"
            "values = list(map(int, input().split()))\n"
            "other = list(map(int, input().split()))\n"
            "merged = []\n"
            "i = j = 0\n"
            "while i < n and j < m:\n"
            "    if values[i] <= other[j]:\n"
            "        merged.append(values[i])\n"
            "        i += 1\n"
            "    else:\n"
            "        merged.append(other[j])\n"
            "        j += 1\n"
            "merged.extend(values[i:])\n"
            "merged.extend(other[j:])\n"
            "print(*merged)\n"
        ),
        "testcases": [
            {
                "input": "3 3\n1 4 7\n2 3 8\n",
                "expected_output": "1 2 3 4 7 8\n",
                "is_sample": True,
            },
            {
                "input": "2 2\n1 2\n3 4\n",
                "expected_output": "1 2 3 4\n",
                "is_sample": True,
            },
            {
                "input": "1 1\n5\n5\n",
                "expected_output": "5 5\n",
                "is_sample": False,
            },
            {
                "input": "0 3\n\n2 2 6\n",
                "expected_output": "2 2 6\n",
                "is_sample": False,
            },
            {
                "input": "3 0\n-3 0 5\n\n",
                "expected_output": "-3 0 5\n",
                "is_sample": False,
            },
            {
                "input": "3 2\n-4 -1 0\n-3 2\n",
                "expected_output": "-4 -3 -1 0 2\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "maximum-subarray-sum",
        "title": "Maximum Subarray Sum",
        "difficulty": "medium",
        "tags": ["Arrays", "Dynamic Programming"],
        "statement": "Find the largest sum obtainable from any non-empty contiguous section of an integer array.",
        "input_format": "The first line contains n. The second line contains n integers.",
        "output_format": "Print the maximum non-empty contiguous subarray sum.",
        "constraints": "1 <= n <= 200000; values are in [-10^9, 10^9].",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "numbers = list(map(int, input().split()))\n"
            "current = best = numbers[0]\n"
            "for number in numbers[1:]:\n"
            "    current = max(number, current + number)\n"
            "    best = max(best, current)\n"
            "print(best)\n"
        ),
        "testcases": [
            {
                "input": "9\n-2 1 -3 4 -1 2 1 -5 4\n",
                "expected_output": "6\n",
                "is_sample": True,
            },
            {
                "input": "3\n-5 -2 -9\n",
                "expected_output": "-2\n",
                "is_sample": True,
            },
            {"input": "1\n5\n", "expected_output": "5\n", "is_sample": False},
            {
                "input": "2\n-2 -1\n",
                "expected_output": "-1\n",
                "is_sample": False,
            },
            {
                "input": "3\n1 2 3\n",
                "expected_output": "6\n",
                "is_sample": False,
            },
            {
                "input": "4\n4 -1 2 1\n",
                "expected_output": "6\n",
                "is_sample": False,
            },
            {
                "input": "2\n0 -1\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "next-greater-element",
        "title": "Next Greater Element",
        "difficulty": "medium",
        "tags": ["Arrays", "Stack"],
        "statement": "For each array value, find the first strictly greater value to its right. If none exists, use -1.",
        "input_format": "The first line contains n. The second line contains n integers.",
        "output_format": "Print the next-greater value for each position in order, separated by spaces.",
        "constraints": "1 <= n <= 200000; values are in [-10^9, 10^9].",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "numbers = list(map(int, input().split()))\n"
            "answer = [-1] * n\n"
            "stack = []\n"
            "for index, number in enumerate(numbers):\n"
            "    while stack and numbers[stack[-1]] < number:\n"
            "        answer[stack.pop()] = number\n"
            "    stack.append(index)\n"
            "print(*answer)\n"
        ),
        "testcases": [
            {
                "input": "4\n4 5 2 25\n",
                "expected_output": "5 25 25 -1\n",
                "is_sample": True,
            },
            {
                "input": "4\n13 7 6 12\n",
                "expected_output": "-1 12 12 -1\n",
                "is_sample": True,
            },
            {"input": "1\n1\n", "expected_output": "-1\n", "is_sample": False},
            {
                "input": "3\n3 3 3\n",
                "expected_output": "-1 -1 -1\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 2 3 4\n",
                "expected_output": "2 3 4 -1\n",
                "is_sample": False,
            },
            {
                "input": "4\n4 3 2 1\n",
                "expected_output": "-1 -1 -1 -1\n",
                "is_sample": False,
            },
            {
                "input": "5\n2 1 3 1 4\n",
                "expected_output": "3 3 4 4 -1\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "rotate-array",
        "title": "Rotate Array",
        "difficulty": "medium",
        "tags": ["Arrays", "Implementation"],
        "statement": "Rotate an array to the right by k positions. Rotations wrap around, so k may be larger than the array length.",
        "input_format": "The first line contains n and k. The second line contains n integers.",
        "output_format": "Print the rotated array on one line, separated by spaces.",
        "constraints": "1 <= n <= 100000; 0 <= k <= 10^9; values are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "solution": (
            "data = list(map(int, input().split()))\n"
            "n, k = data\n"
            "numbers = list(map(int, input().split()))\n"
            "k %= n\n"
            "rotated = numbers[n - k:] + numbers[:n - k]\n"
            "print(*rotated)\n"
        ),
        "testcases": [
            {
                "input": "5 2\n1 2 3 4 5\n",
                "expected_output": "4 5 1 2 3\n",
                "is_sample": True,
            },
            {
                "input": "4 1\n1 2 3 4\n",
                "expected_output": "4 1 2 3\n",
                "is_sample": True,
            },
            {
                "input": "3 0\n1 2 3\n",
                "expected_output": "1 2 3\n",
                "is_sample": False,
            },
            {
                "input": "3 8\n1 2 3\n",
                "expected_output": "2 3 1\n",
                "is_sample": False,
            },
            {"input": "1 99\n7\n", "expected_output": "7\n", "is_sample": False},
            {
                "input": "4 2\n-1 -2 -3 -4\n",
                "expected_output": "-3 -4 -1 -2\n",
                "is_sample": False,
            },
            {
                "input": "3 4\n2 2 1\n",
                "expected_output": "1 2 2\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "prime-numbers-up-to-n",
        "title": "Prime Numbers Up to N",
        "difficulty": "medium",
        "tags": ["Math"],
        "statement": "List every prime number that is less than or equal to n.",
        "input_format": "One line containing an integer n.",
        "output_format": "Print the primes in increasing order on one line, separated by spaces.",
        "constraints": "2 <= n <= 100000.",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "is_prime = [True] * (n + 1)\n"
            "is_prime[0] = is_prime[1] = False\n"
            "for number in range(2, int(n ** 0.5) + 1):\n"
            "    if is_prime[number]:\n"
            "        for multiple in range(number * number, n + 1, number):\n"
            "            is_prime[multiple] = False\n"
            "primes = [str(number) for number in range(2, n + 1) if is_prime[number]]\n"
            "print(' '.join(primes))\n"
        ),
        "testcases": [
            {
                "input": "10\n",
                "expected_output": "2 3 5 7\n",
                "is_sample": True,
            },
            {"input": "2\n", "expected_output": "2\n", "is_sample": True},
            {"input": "3\n", "expected_output": "2 3\n", "is_sample": False},
            {"input": "4\n", "expected_output": "2 3\n", "is_sample": False},
            {
                "input": "20\n",
                "expected_output": "2 3 5 7 11 13 17 19\n",
                "is_sample": False,
            },
            {
                "input": "29\n",
                "expected_output": "2 3 5 7 11 13 17 19 23 29\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "merge-intervals",
        "title": "Merge Intervals",
        "difficulty": "medium",
        "tags": ["Arrays", "Sorting"],
        "statement": "Combine all overlapping closed intervals. Intervals that share an endpoint count as overlapping.",
        "input_format": "The first line contains n. Each of the next n lines contains an interval start and end.",
        "output_format": "Print the merged intervals in increasing start order, one start-end pair per line.",
        "constraints": "1 <= n <= 100000; each interval has start <= end.",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "intervals = [tuple(map(int, input().split())) for _ in range(n)]\n"
            "intervals.sort()\n"
            "merged = []\n"
            "for start, end in intervals:\n"
            "    if not merged or start > merged[-1][1]:\n"
            "        merged.append([start, end])\n"
            "    else:\n"
            "        merged[-1][1] = max(merged[-1][1], end)\n"
            "for start, end in merged:\n"
            "    print(start, end)\n"
        ),
        "testcases": [
            {
                "input": "5\n1 3\n2 6\n8 10\n15 18\n17 20\n",
                "expected_output": "1 6\n8 10\n15 20\n",
                "is_sample": True,
            },
            {
                "input": "4\n1 4\n4 5\n2 3\n8 8\n",
                "expected_output": "1 5\n8 8\n",
                "is_sample": True,
            },
            {
                "input": "1\n5 7\n",
                "expected_output": "5 7\n",
                "is_sample": False,
            },
            {
                "input": "3\n1 2\n5 6\n9 10\n",
                "expected_output": "1 2\n5 6\n9 10\n",
                "is_sample": False,
            },
            {
                "input": "4\n6 8\n1 3\n2 4\n10 12\n",
                "expected_output": "1 4\n6 8\n10 12\n",
                "is_sample": False,
            },
            {
                "input": "3\n1 10\n2 3\n4 8\n",
                "expected_output": "1 10\n",
                "is_sample": False,
            },
            {
                "input": "2\n1 1\n1 1\n",
                "expected_output": "1 1\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "minimum-meeting-rooms",
        "title": "Minimum Meeting Rooms",
        "difficulty": "medium",
        "tags": ["Greedy", "Sorting"],
        "statement": "Find the minimum number of rooms needed to hold all meetings. Meetings use half-open time ranges [start, end), so a room can be reused when one meeting ends as another begins.",
        "input_format": "The first line contains n. Each of the next n lines contains a meeting start and end time.",
        "output_format": "Print one integer: the minimum number of rooms required.",
        "constraints": "1 <= n <= 100000; 0 <= start < end <= 10^9.",
        "time_limit_sec": 3,
        "solution": (
            "import heapq\n"
            "n = int(input())\n"
            "meetings = [tuple(map(int, input().split())) for _ in range(n)]\n"
            "meetings.sort()\n"
            "ends = []\n"
            "maximum_rooms = 0\n"
            "for start, end in meetings:\n"
            "    while ends and ends[0] <= start:\n"
            "        heapq.heappop(ends)\n"
            "    heapq.heappush(ends, end)\n"
            "    maximum_rooms = max(maximum_rooms, len(ends))\n"
            "print(maximum_rooms)\n"
        ),
        "testcases": [
            {
                "input": "3\n0 30\n5 10\n15 20\n",
                "expected_output": "2\n",
                "is_sample": True,
            },
            {
                "input": "3\n7 10\n2 4\n5 8\n",
                "expected_output": "2\n",
                "is_sample": True,
            },
            {"input": "1\n4 9\n", "expected_output": "1\n", "is_sample": False},
            {
                "input": "3\n1 2\n2 3\n3 4\n",
                "expected_output": "1\n",
                "is_sample": False,
            },
            {
                "input": "3\n0 5\n0 5\n0 5\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 4\n2 5\n7 9\n3 6\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
            {
                "input": "5\n1 10\n2 3\n3 4\n4 5\n5 6\n",
                "expected_output": "2\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "longest-common-prefix",
        "title": "Longest Common Prefix",
        "difficulty": "medium",
        "tags": ["Strings"],
        "statement": "Find the longest string that is a prefix of every word in the given list.",
        "input_format": "The first line contains n. The second line contains n non-empty lowercase English words.",
        "output_format": "Print the longest common prefix. Print - if the words have no common starting letter.",
        "constraints": "1 <= n <= 1000; each word has length from 1 to 1000.",
        "time_limit_sec": 2,
        "solution": (
            "n = int(input())\n"
            "words = input().split()[:n]\n"
            "prefix = words[0]\n"
            "for word in words[1:]:\n"
            "    while not word.startswith(prefix):\n"
            "        prefix = prefix[:-1]\n"
            "        if not prefix:\n"
            "            break\n"
            "    if not prefix:\n"
            "        break\n"
            "print(prefix if prefix else '-')\n"
        ),
        "testcases": [
            {
                "input": "3\nflower flow flight\n",
                "expected_output": "fl\n",
                "is_sample": True,
            },
            {
                "input": "3\ndog racecar car\n",
                "expected_output": "-\n",
                "is_sample": True,
            },
            {"input": "1\nalone\n", "expected_output": "alone\n", "is_sample": False},
            {
                "input": "3\nsame same same\n",
                "expected_output": "same\n",
                "is_sample": False,
            },
            {
                "input": "3\ninterview internet internal\n",
                "expected_output": "inter\n",
                "is_sample": False,
            },
            {
                "input": "3\na ab abc\n",
                "expected_output": "a\n",
                "is_sample": False,
            },
            {
                "input": "2\nprefix pre\n",
                "expected_output": "pre\n",
                "is_sample": False,
            },
        ],
    },
]

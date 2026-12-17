PROBLEMS = [
    {
        "slug": "longest-unique-substring",
        "title": "Longest Unique Substring",
        "difficulty": "hard",
        "tags": ["Strings", "Sliding Window"],
        "statement": "Find the length of the longest contiguous substring that contains no repeated character.",
        "input_format": "One line containing a string.",
        "output_format": "Print one integer: the maximum substring length.",
        "constraints": "1 <= string length <= 200000; characters are visible ASCII.",
        "time_limit_sec": 5,
        "solution": (
            "import sys\n"
            "text = sys.stdin.readline().rstrip('\\n')\n"
            "last_seen = {}\n"
            "left = 0\n"
            "best = 0\n"
            "for right, character in enumerate(text):\n"
            "    if character in last_seen and last_seen[character] >= left:\n"
            "        left = last_seen[character] + 1\n"
            "    last_seen[character] = right\n"
            "    best = max(best, right - left + 1)\n"
            "print(best)\n"
        ),
        "testcases": [
            {"input": "abcabcbb\n", "expected_output": "3\n", "is_sample": True},
            {"input": "bbbbb\n", "expected_output": "1\n", "is_sample": False},
            {"input": "pwwkew\n", "expected_output": "3\n", "is_sample": False},
        ],
    },
    {
        "slug": "minimum-coins",
        "title": "Minimum Coins",
        "difficulty": "hard",
        "tags": ["Dynamic Programming"],
        "statement": "Given coin denominations and a target amount, find the minimum number of coins needed to make that amount. Each denomination can be used any number of times.",
        "input_format": "The first line contains n and amount. The second line contains n positive coin denominations.",
        "output_format": "Print the minimum number of coins, or -1 if the amount cannot be made.",
        "constraints": "1 <= n <= 100; 1 <= amount <= 10000; 1 <= denomination <= 10000.",
        "time_limit_sec": 5,
        "solution": (
            "import sys\n"
            "data = list(map(int, sys.stdin.read().split()))\n"
            "n, amount = data[0], data[1]\n"
            "coins = data[2:2 + n]\n"
            "unreachable = amount + 1\n"
            "best = [unreachable] * (amount + 1)\n"
            "best[0] = 0\n"
            "for value in range(1, amount + 1):\n"
            "    for coin in coins:\n"
            "        if coin <= value:\n"
            "            best[value] = min(best[value], best[value - coin] + 1)\n"
            "print(best[amount] if best[amount] != unreachable else -1)\n"
        ),
        "testcases": [
            {
                "input": "3 11\n1 5 7\n",
                "expected_output": "3\n",
                "is_sample": True,
            },
            {
                "input": "2 3\n2 4\n",
                "expected_output": "-1\n",
                "is_sample": False,
            },
            {
                "input": "1 8\n2\n",
                "expected_output": "4\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "trapping-rain-water",
        "title": "Trapping Rain Water",
        "difficulty": "hard",
        "tags": ["Arrays", "Stack"],
        "statement": "Given the heights of adjacent unit-width bars, calculate how many units of water remain trapped between them after rain.",
        "input_format": "The first line contains n. The second line contains n non-negative bar heights.",
        "output_format": "Print one integer: the total trapped water.",
        "constraints": "1 <= n <= 200000; 0 <= height <= 10^9.",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "heights = list(map(int, input().split()))\n"
            "left, right = 0, n - 1\n"
            "left_max = right_max = 0\n"
            "water = 0\n"
            "while left < right:\n"
            "    if heights[left] <= heights[right]:\n"
            "        left_max = max(left_max, heights[left])\n"
            "        water += left_max - heights[left]\n"
            "        left += 1\n"
            "    else:\n"
            "        right_max = max(right_max, heights[right])\n"
            "        water += right_max - heights[right]\n"
            "        right -= 1\n"
            "print(water)\n"
        ),
        "testcases": [
            {
                "input": "12\n0 1 0 2 1 0 1 3 2 1 2 1\n",
                "expected_output": "6\n",
                "is_sample": True,
            },
            {
                "input": "6\n4 2 0 3 2 5\n",
                "expected_output": "9\n",
                "is_sample": True,
            },
            {"input": "1\n5\n", "expected_output": "0\n", "is_sample": False},
            {
                "input": "5\n3 0 2 0 4\n",
                "expected_output": "7\n",
                "is_sample": False,
            },
            {
                "input": "3\n5 4 3\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
            {
                "input": "3\n2 0 2\n",
                "expected_output": "2\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 2 3 4\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "longest-increasing-subsequence",
        "title": "Longest Increasing Subsequence",
        "difficulty": "hard",
        "tags": ["Arrays", "Dynamic Programming"],
        "statement": "Find the length of the longest strictly increasing subsequence of an integer array. The chosen values must keep their original order but do not need to be adjacent.",
        "input_format": "The first line contains n. The second line contains n integers.",
        "output_format": "Print one integer: the maximum subsequence length.",
        "constraints": "1 <= n <= 200000; values are in [-10^9, 10^9].",
        "time_limit_sec": 3,
        "solution": (
            "from bisect import bisect_left\n"
            "n = int(input())\n"
            "numbers = list(map(int, input().split()))\n"
            "tails = []\n"
            "for number in numbers:\n"
            "    position = bisect_left(tails, number)\n"
            "    if position == len(tails):\n"
            "        tails.append(number)\n"
            "    else:\n"
            "        tails[position] = number\n"
            "print(len(tails))\n"
        ),
        "testcases": [
            {
                "input": "8\n10 9 2 5 3 7 101 18\n",
                "expected_output": "4\n",
                "is_sample": True,
            },
            {
                "input": "6\n0 1 0 3 2 3\n",
                "expected_output": "4\n",
                "is_sample": True,
            },
            {"input": "1\n7\n", "expected_output": "1\n", "is_sample": False},
            {
                "input": "4\n5 4 3 2\n",
                "expected_output": "1\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 2 3 4\n",
                "expected_output": "4\n",
                "is_sample": False,
            },
            {
                "input": "3\n2 2 2\n",
                "expected_output": "1\n",
                "is_sample": False,
            },
            {
                "input": "5\n3 10 2 1 20\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "edit-distance",
        "title": "Edit Distance",
        "difficulty": "hard",
        "tags": ["Strings", "Dynamic Programming"],
        "statement": "Find the minimum number of single-character insertions, deletions, or substitutions needed to change one string into another.",
        "input_format": "Two lines, each containing a lowercase English string; either line may be empty.",
        "output_format": "Print one integer: the minimum edit count.",
        "constraints": "Each string has length from 0 to 1000.",
        "time_limit_sec": 3,
        "solution": (
            "first = input().rstrip('\\n')\n"
            "second = input().rstrip('\\n')\n"
            "if len(second) > len(first):\n"
            "    first, second = second, first\n"
            "previous = list(range(len(second) + 1))\n"
            "for i, first_character in enumerate(first, 1):\n"
            "    current = [i] + [0] * len(second)\n"
            "    for j, second_character in enumerate(second, 1):\n"
            "        if first_character == second_character:\n"
            "            current[j] = previous[j - 1]\n"
            "        else:\n"
            "            current[j] = 1 + min(\n"
            "                previous[j], current[j - 1], previous[j - 1]\n"
            "            )\n"
            "    previous = current\n"
            "print(previous[-1])\n"
        ),
        "testcases": [
            {
                "input": "kitten\nsitting\n",
                "expected_output": "3\n",
                "is_sample": True,
            },
            {
                "input": "flaw\nlawn\n",
                "expected_output": "2\n",
                "is_sample": True,
            },
            {
                "input": "\nabc\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
            {
                "input": "abc\n\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
            {"input": "a\nb\n", "expected_output": "1\n", "is_sample": False},
            {
                "input": "intention\nexecution\n",
                "expected_output": "5\n",
                "is_sample": False,
            },
            {
                "input": "same\nsame\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
            {
                "input": "ab\nba\n",
                "expected_output": "2\n",
                "is_sample": False,
            },
        ],
    },
    {
        "slug": "largest-rectangle-histogram",
        "title": "Largest Rectangle in a Histogram",
        "difficulty": "hard",
        "tags": ["Arrays", "Stack"],
        "statement": "Given adjacent unit-width histogram bars, find the largest rectangular area that can fit entirely under the bars.",
        "input_format": "The first line contains n. The second line contains n non-negative bar heights.",
        "output_format": "Print one integer: the maximum rectangle area.",
        "constraints": "1 <= n <= 200000; 0 <= height <= 10^9.",
        "time_limit_sec": 3,
        "solution": (
            "n = int(input())\n"
            "heights = list(map(int, input().split()))\n"
            "stack = []\n"
            "maximum_area = 0\n"
            "for index in range(n + 1):\n"
            "    height = heights[index] if index < n else 0\n"
            "    start = index\n"
            "    while stack and stack[-1][1] > height:\n"
            "        start, previous_height = stack.pop()\n"
            "        maximum_area = max(maximum_area, previous_height * (index - start))\n"
            "    if not stack or stack[-1][1] < height:\n"
            "        stack.append((start, height))\n"
            "print(maximum_area)\n"
        ),
        "testcases": [
            {
                "input": "6\n2 1 5 6 2 3\n",
                "expected_output": "10\n",
                "is_sample": True,
            },
            {
                "input": "2\n2 4\n",
                "expected_output": "4\n",
                "is_sample": True,
            },
            {"input": "1\n1\n", "expected_output": "1\n", "is_sample": False},
            {
                "input": "4\n5 5 5 5\n",
                "expected_output": "20\n",
                "is_sample": False,
            },
            {
                "input": "5\n1 2 3 4 5\n",
                "expected_output": "9\n",
                "is_sample": False,
            },
            {
                "input": "5\n5 4 3 2 1\n",
                "expected_output": "9\n",
                "is_sample": False,
            },
            {
                "input": "3\n0 0 0\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
            {
                "input": "3\n2 1 2\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
        ],
    },
]

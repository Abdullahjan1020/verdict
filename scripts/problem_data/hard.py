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
]

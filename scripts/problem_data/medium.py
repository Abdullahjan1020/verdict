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
]

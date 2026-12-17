PROBLEMS = [
    {
        "slug": "sum-two-numbers",
        "title": "Sum of Two Numbers",
        "difficulty": "easy",
        "tags": ["Math", "Implementation"],
        "statement": "Read two integers and print their sum.",
        "input_format": "One line containing two space-separated integers a and b.",
        "output_format": "Print one integer: a + b.",
        "constraints": "-10^9 <= a, b <= 10^9",
        "time_limit_sec": 2,
        "solution": (
            "import sys\n"
            "a, b = map(int, sys.stdin.read().split())\n"
            "print(a + b)\n"
        ),
        "testcases": [
            {"input": "2 3\n", "expected_output": "5\n", "is_sample": True},
            {"input": "-7 4\n", "expected_output": "-3\n", "is_sample": False},
            {"input": "0 0\n", "expected_output": "0\n", "is_sample": False},
        ],
    },
    {
        "slug": "count-vowels",
        "title": "Count Vowels",
        "difficulty": "easy",
        "tags": ["Strings"],
        "statement": "Given a line of text, count its English vowels (a, e, i, o, u), ignoring letter case.",
        "input_format": "One line of text.",
        "output_format": "Print the number of vowels in the line.",
        "constraints": "The line contains at most 1000 visible ASCII characters.",
        "time_limit_sec": 2,
        "solution": (
            "import sys\n"
            "text = sys.stdin.read().lower()\n"
            "print(sum(1 for character in text if character in 'aeiou'))\n"
        ),
        "testcases": [
            {"input": "Verdict\n", "expected_output": "2\n", "is_sample": True},
            {"input": "AEIOU\n", "expected_output": "5\n", "is_sample": False},
            {"input": "rhythm\n", "expected_output": "0\n", "is_sample": False},
        ],
    },
    {
        "slug": "even-or-odd",
        "title": "Even or Odd",
        "difficulty": "easy",
        "tags": ["Math"],
        "statement": "Given an integer, decide whether it is even or odd.",
        "input_format": "One line containing an integer n.",
        "output_format": "Print EVEN or ODD.",
        "constraints": "-10^9 <= n <= 10^9",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "4\n", "expected_output": "EVEN\n", "is_sample": True},
            {"input": "7\n", "expected_output": "ODD\n", "is_sample": True},
            {"input": "0\n", "expected_output": "EVEN\n", "is_sample": False},
            {"input": "-3\n", "expected_output": "ODD\n", "is_sample": False},
            {"input": "-8\n", "expected_output": "EVEN\n", "is_sample": False},
            {
                "input": "1000000000\n",
                "expected_output": "EVEN\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "n = int(input())\n"
            "if n % 2 == 0:\n"
            "    print(\"EVEN\")\n"
            "else:\n"
            "    print(\"ODD\")\n"
        ),
    },
    {
        "slug": "largest-element",
        "title": "Largest Element",
        "difficulty": "easy",
        "tags": ["Arrays"],
        "statement": "Find the largest value in a list of integers.",
        "input_format": "The first line contains n. The second line contains n space-separated integers.",
        "output_format": "Print the largest integer.",
        "constraints": "1 <= n <= 1000; values are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "testcases": [
            {
                "input": "5\n3 9 2 7 1\n",
                "expected_output": "9\n",
                "is_sample": True,
            },
            {
                "input": "3\n-5 -2 -9\n",
                "expected_output": "-2\n",
                "is_sample": True,
            },
            {"input": "1\n42\n", "expected_output": "42\n", "is_sample": False},
            {"input": "4\n6 6 6 6\n", "expected_output": "6\n", "is_sample": False},
            {
                "input": "4\n100 3 2 1\n",
                "expected_output": "100\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 2 3 100\n",
                "expected_output": "100\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "input()\n"
            "numbers = list(map(int, input().split()))\n"
            "print(max(numbers))\n"
        ),
    },
    {
        "slug": "reverse-string",
        "title": "Reverse a String",
        "difficulty": "easy",
        "tags": ["Strings"],
        "statement": "Print the given line of text backwards.",
        "input_format": "One line of text with no leading or trailing spaces.",
        "output_format": "Print the reversed line.",
        "constraints": "1 <= length <= 1000",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "hello\n", "expected_output": "olleh\n", "is_sample": True},
            {
                "input": "web engineering\n",
                "expected_output": "gnireenigne bew\n",
                "is_sample": True,
            },
            {"input": "a\n", "expected_output": "a\n", "is_sample": False},
            {"input": "abba\n", "expected_output": "abba\n", "is_sample": False},
            {"input": "12345\n", "expected_output": "54321\n", "is_sample": False},
            {
                "input": "Verdict!\n",
                "expected_output": "!tcidreV\n",
                "is_sample": False,
            },
        ],
        "solution": "print(input()[::-1])\n",
    },
    {
        "slug": "palindrome-check",
        "title": "Palindrome Check",
        "difficulty": "easy",
        "tags": ["Strings"],
        "statement": "Decide whether a word reads the same forwards and backwards. Ignore letter case.",
        "input_format": "One word made of English letters.",
        "output_format": "Print YES or NO.",
        "constraints": "1 <= length <= 1000",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "level\n", "expected_output": "YES\n", "is_sample": True},
            {"input": "python\n", "expected_output": "NO\n", "is_sample": True},
            {"input": "Madam\n", "expected_output": "YES\n", "is_sample": False},
            {"input": "a\n", "expected_output": "YES\n", "is_sample": False},
            {"input": "ab\n", "expected_output": "NO\n", "is_sample": False},
            {"input": "abca\n", "expected_output": "NO\n", "is_sample": False},
            {"input": "NooN\n", "expected_output": "YES\n", "is_sample": False},
        ],
        "solution": (
            "word = input().lower()\n"
            "if word == word[::-1]:\n"
            "    print(\"YES\")\n"
            "else:\n"
            "    print(\"NO\")\n"
        ),
    },
    {
        "slug": "sum-of-digits",
        "title": "Sum of Digits",
        "difficulty": "easy",
        "tags": ["Math"],
        "statement": "Add up all the digits of a non-negative integer.",
        "input_format": "One line containing an integer n.",
        "output_format": "Print the sum of its digits.",
        "constraints": "0 <= n <= 10^18",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "1234\n", "expected_output": "10\n", "is_sample": True},
            {"input": "900\n", "expected_output": "9\n", "is_sample": True},
            {"input": "0\n", "expected_output": "0\n", "is_sample": False},
            {"input": "7\n", "expected_output": "7\n", "is_sample": False},
            {
                "input": "999999999\n",
                "expected_output": "81\n",
                "is_sample": False,
            },
            {
                "input": "1000000000000000000\n",
                "expected_output": "1\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "total = 0\n"
            "for digit in input():\n"
            "    total += int(digit)\n"
            "print(total)\n"
        ),
    },
    {
        "slug": "factorial",
        "title": "Factorial",
        "difficulty": "easy",
        "tags": ["Math", "Implementation"],
        "statement": "Compute n factorial, the product of all integers from 1 to n. The factorial of 0 is 1.",
        "input_format": "One line containing an integer n.",
        "output_format": "Print n factorial.",
        "constraints": "0 <= n <= 20",
        "time_limit_sec": 2,
        "testcases": [
            {"input": "5\n", "expected_output": "120\n", "is_sample": True},
            {"input": "0\n", "expected_output": "1\n", "is_sample": True},
            {"input": "1\n", "expected_output": "1\n", "is_sample": False},
            {"input": "3\n", "expected_output": "6\n", "is_sample": False},
            {
                "input": "10\n",
                "expected_output": "3628800\n",
                "is_sample": False,
            },
            {
                "input": "20\n",
                "expected_output": "2432902008176640000\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "n = int(input())\n"
            "result = 1\n"
            "for i in range(2, n + 1):\n"
            "    result *= i\n"
            "print(result)\n"
        ),
    },
    {
        "slug": "fizzbuzz",
        "title": "FizzBuzz",
        "difficulty": "easy",
        "tags": ["Implementation"],
        "statement": "For every number from 1 to n print Fizz if it is divisible by 3, Buzz if divisible by 5, FizzBuzz if divisible by both, and the number itself otherwise.",
        "input_format": "One line containing an integer n.",
        "output_format": "Print n lines.",
        "constraints": "1 <= n <= 1000",
        "time_limit_sec": 2,
        "testcases": [
            {
                "input": "5\n",
                "expected_output": "1\n2\nFizz\n4\nBuzz\n",
                "is_sample": True,
            },
            {"input": "1\n", "expected_output": "1\n", "is_sample": True},
            {
                "input": "3\n",
                "expected_output": "1\n2\nFizz\n",
                "is_sample": False,
            },
            {
                "input": "2\n",
                "expected_output": "1\n2\n",
                "is_sample": False,
            },
            {
                "input": "15\n",
                "expected_output": (
                    "1\n"
                    "2\n"
                    "Fizz\n"
                    "4\n"
                    "Buzz\n"
                    "Fizz\n"
                    "7\n"
                    "8\n"
                    "Fizz\n"
                    "Buzz\n"
                    "11\n"
                    "Fizz\n"
                    "13\n"
                    "14\n"
                    "FizzBuzz\n"
                ),
                "is_sample": False,
            },
            {
                "input": "6\n",
                "expected_output": "1\n2\nFizz\n4\nBuzz\nFizz\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "n = int(input())\n"
            "for i in range(1, n + 1):\n"
            "    if i % 15 == 0:\n"
            "        print(\"FizzBuzz\")\n"
            "    elif i % 3 == 0:\n"
            "        print(\"Fizz\")\n"
            "    elif i % 5 == 0:\n"
            "        print(\"Buzz\")\n"
            "    else:\n"
            "        print(i)\n"
        ),
    },
    {
        "slug": "second-largest",
        "title": "Second Largest",
        "difficulty": "easy",
        "tags": ["Arrays", "Sorting"],
        "statement": "Find the second largest distinct value in a list. If there is no such value, print -1.",
        "input_format": "The first line contains n. The second line contains n space-separated integers.",
        "output_format": "Print the second largest distinct value, or -1.",
        "constraints": "1 <= n <= 1000; 0 <= values <= 10^9",
        "time_limit_sec": 2,
        "testcases": [
            {
                "input": "5\n3 9 2 7 1\n",
                "expected_output": "7\n",
                "is_sample": True,
            },
            {
                "input": "4\n5 5 5 5\n",
                "expected_output": "-1\n",
                "is_sample": True,
            },
            {"input": "1\n8\n", "expected_output": "-1\n", "is_sample": False},
            {
                "input": "4\n10 10 9 8\n",
                "expected_output": "9\n",
                "is_sample": False,
            },
            {"input": "2\n1 2\n", "expected_output": "1\n", "is_sample": False},
            {
                "input": "3\n0 1 0\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "input()\n"
            "values = sorted(set(map(int, input().split())))\n"
            "if len(values) < 2:\n"
            "    print(-1)\n"
            "else:\n"
            "    print(values[-2])\n"
        ),
    },
    {
        "slug": "first-occurrence",
        "title": "First Occurrence",
        "difficulty": "easy",
        "tags": ["Arrays", "Searching"],
        "statement": "Find the position of the first occurrence of a target value in a list. Positions start at 0.",
        "input_format": "The first line contains n. The second line contains n integers. The third line contains the target.",
        "output_format": "Print the position, or -1 if the target is absent.",
        "constraints": "1 <= n <= 1000; values are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "testcases": [
            {
                "input": "5\n4 8 1 8 2\n8\n",
                "expected_output": "1\n",
                "is_sample": True,
            },
            {
                "input": "3\n1 2 3\n7\n",
                "expected_output": "-1\n",
                "is_sample": True,
            },
            {"input": "1\n5\n5\n", "expected_output": "0\n", "is_sample": False},
            {
                "input": "4\n9 9 9 9\n9\n",
                "expected_output": "0\n",
                "is_sample": False,
            },
            {
                "input": "4\n1 2 3 4\n4\n",
                "expected_output": "3\n",
                "is_sample": False,
            },
            {
                "input": "3\n-1 -2 -3\n-3\n",
                "expected_output": "2\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "input()\n"
            "numbers = list(map(int, input().split()))\n"
            "target = int(input())\n"
            "if target in numbers:\n"
            "    print(numbers.index(target))\n"
            "else:\n"
            "    print(-1)\n"
        ),
    },
    {
        "slug": "most-frequent-number",
        "title": "Most Frequent Number",
        "difficulty": "easy",
        "tags": ["Arrays", "Hashing"],
        "statement": "Find the value that appears most often. If several values tie, print the smallest of them.",
        "input_format": "The first line contains n. The second line contains n space-separated integers.",
        "output_format": "Print one integer.",
        "constraints": "1 <= n <= 1000; values are in [-10^9, 10^9].",
        "time_limit_sec": 2,
        "testcases": [
            {
                "input": "6\n1 3 3 2 3 1\n",
                "expected_output": "3\n",
                "is_sample": True,
            },
            {
                "input": "4\n5 2 5 2\n",
                "expected_output": "2\n",
                "is_sample": True,
            },
            {"input": "1\n-7\n", "expected_output": "-7\n", "is_sample": False},
            {
                "input": "5\n1 2 3 4 5\n",
                "expected_output": "1\n",
                "is_sample": False,
            },
            {
                "input": "5\n9 9 4 4 4\n",
                "expected_output": "4\n",
                "is_sample": False,
            },
            {
                "input": "4\n-2 -2 0 0\n",
                "expected_output": "-2\n",
                "is_sample": False,
            },
        ],
        "solution": (
            "input()\n"
            "counts = {}\n"
            "for number in map(int, input().split()):\n"
            "    counts[number] = counts.get(number, 0) + 1\n"
            "best = None\n"
            "for number in sorted(counts):\n"
            "    if best is None or counts[number] > counts[best]:\n"
            "        best = number\n"
            "print(best)\n"
        ),
    },
]

import re
from pathlib import Path

from scripts.problem_data import ALLOWED_TAGS, PROBLEMS
from services.judge_runner import judge_testcases


ROOT = Path(__file__).resolve().parents[1]


def _judge(problem, testcases=None):
    cases = testcases if testcases is not None else problem["testcases"]
    judge_cases = [
        {
            "input": testcase["input"],
            "expected": testcase["expected_output"],
        }
        for testcase in cases
    ]
    return judge_testcases(
        problem["solution"],
        judge_cases,
        time_limit_sec=problem["time_limit_sec"],
    )


def test_problem_metadata_and_testcases_are_valid():
    slugs = []
    for problem in PROBLEMS:
        slug = problem["slug"]
        slugs.append(slug)
        assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
        assert problem["difficulty"] in {"easy", "medium", "hard"}
        for field in (
            "slug",
            "title",
            "difficulty",
            "statement",
            "input_format",
            "output_format",
            "constraints",
            "solution",
        ):
            assert isinstance(problem[field], str) and problem[field].strip(), (
                f"{slug} has an empty {field}"
            )
        assert 1 <= problem["time_limit_sec"] <= 5
        assert problem["tags"]
        assert all(tag in ALLOWED_TAGS for tag in problem["tags"])

        testcases = problem["testcases"]
        assert 3 <= len(testcases) <= 10
        assert any(testcase["is_sample"] for testcase in testcases)
        assert sum(not testcase["is_sample"] for testcase in testcases) >= 2
        assert len({testcase["input"] for testcase in testcases}) == len(testcases)
        for index, testcase in enumerate(testcases):
            assert testcase["input"].strip(), f"{slug} has empty test input at index {index}"
            assert testcase["expected_output"].strip(), (
                f"{slug} has empty expected output at test index {index}"
            )
            assert testcase["input"].endswith("\n"), f"{slug} test index {index} input"
            assert testcase["expected_output"].endswith("\n"), (
                f"{slug} test index {index} expected_output"
            )

    assert len(slugs) == len(set(slugs))


def test_every_solution_is_accepted_on_all_its_testcases():
    for problem in PROBLEMS:
        result = _judge(problem)
        assert result["verdict"] == "Accepted", (
            f"{problem['slug']} failed at test index {result['failed_index']}: {result}"
        )


def test_judge_rejects_a_problem_with_a_wrong_expected_output():
    for problem in PROBLEMS:
        wrong_testcases = [dict(testcase) for testcase in problem["testcases"]]
        wrong_testcases[0]["expected_output"] += "wrong\n"

        result = _judge(problem, wrong_testcases)

        assert result["verdict"] != "Accepted", (
            f"{problem['slug']} unexpectedly accepted wrong output "
            f"at test index {result['failed_index']}"
        )
        assert result["failed_index"] == 0, (
            f"{problem['slug']} rejected wrong output at test index "
            f"{result['failed_index']}, expected index 0"
        )


def test_every_allowed_tag_has_a_filter_chip():
    template = (ROOT / "templates" / "problems.html").read_text(encoding="utf-8")

    for tag in ALLOWED_TAGS:
        assert f'data-tag="{tag}"' in template, f"Missing tag chip for {tag}"

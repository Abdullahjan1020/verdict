import pytest

from services import judge_runner


def test_accepted_solution():
    result = judge_runner.judge_testcases(
        "print(int(input()) * 2)",
        [{"input": "4\n", "expected": "8\n"}],
    )

    assert result["verdict"] == "Accepted"
    assert result["passed"] == 1
    assert result["failed_index"] is None


def test_wrong_answer():
    result = judge_runner.judge_testcases(
        "print('wrong')",
        [{"input": "", "expected": "right"}],
    )

    assert result["verdict"] == "Wrong Answer"
    assert result["failed_index"] == 0


def test_runtime_error_keeps_trimmed_stderr_without_temp_path():
    result = judge_runner.run_code("raise RuntimeError('failed')", "")

    assert result["status"] == "runtime_error"
    assert result["exit_code"] != 0
    assert "RuntimeError: failed" in result["stderr"]
    assert "<tmp>" in result["stderr"]
    assert len(result["stderr"]) <= 2000


def test_timeout():
    result = judge_runner.run_code(
        "while True: pass",
        "",
        time_limit_sec=1,
    )

    assert result["status"] == "timeout"
    assert result["exit_code"] is None


def test_non_ascii_output_is_capped_by_utf8_bytes():
    result = judge_runner.run_code("print('€' * 30000)", "")

    assert result["status"] == "output_limit"
    assert len(result["stdout"].encode("utf-8")) <= judge_runner.MAX_OUTPUT_BYTES


def test_output_limit_hides_temp_path_and_trims_stderr():
    code = "import sys\nsys.stderr.write(__file__ + '\\n' + 'x' * 70000)"
    result = judge_runner.run_code(code, "")

    assert result["status"] == "output_limit"
    assert "<tmp>" in result["stderr"]
    assert len(result["stderr"]) <= 2000


def test_shell_metacharacters_in_stdin_are_plain_input(monkeypatch):
    original_run = judge_runner.subprocess.run
    observed = {}

    def checked_run(*args, **kwargs):
        observed["shell"] = kwargs.get("shell", False)
        return original_run(*args, **kwargs)

    monkeypatch.setattr(judge_runner.subprocess, "run", checked_run)
    payload = "; echo injected > marker"
    result = judge_runner.run_code("print(input())", payload)

    assert result["stdout"].strip() == payload
    assert observed["shell"] is False


def test_minimal_environment_hides_parent_secrets(monkeypatch):
    monkeypatch.setenv("MONGO_URI", "private-mongo-value")
    monkeypatch.setenv("JWT_SECRET_KEY", "private-jwt-value")

    result = judge_runner.run_code(
        "import os\n"
        "print(os.environ.get('MONGO_URI'))\n"
        "print(os.environ.get('JWT_SECRET_KEY'))",
        "",
    )

    assert result["stdout"] == "None\nNone\n"
    env = judge_runner.build_minimal_env()
    assert "MONGO_URI" not in env
    assert "JWT_SECRET_KEY" not in env


def test_compare_output_trims_trailing_whitespace_and_blank_lines():
    assert judge_runner.compare_output("one  \ntwo\t\n\n", "one\ntwo")
    assert not judge_runner.compare_output("one\n two", "one\ntwo")


def test_judge_stops_at_first_failure(monkeypatch):
    calls = []

    def fake_run_code(code, stdin_text, language, time_limit_sec):
        calls.append(stdin_text)
        return {
            "status": "ok",
            "stdout": "wrong",
            "stderr": "",
            "exit_code": 0,
            "time_ms": 3,
        }

    monkeypatch.setattr(judge_runner, "run_code", fake_run_code)
    cases = [
        {"input": "first-secret-input", "expected": "first-secret-output"},
        {"input": "second-secret-input", "expected": "second-secret-output"},
    ]

    result = judge_runner.judge_testcases("code", cases)

    assert result["verdict"] == "Wrong Answer"
    assert result["passed"] == 0
    assert result["total"] == 2
    assert result["failed_index"] == 0
    assert result["time_ms"] == 3
    assert calls == ["first-secret-input"]


def test_unknown_language_raises_value_error():
    with pytest.raises(ValueError):
        judge_runner.run_code("print('x')", "", language="unknown")


def test_judge_result_never_contains_testcase_data(monkeypatch):
    def fake_run_code(code, stdin_text, language, time_limit_sec):
        return {
            "status": "ok",
            "stdout": "unexpected",
            "stderr": "",
            "exit_code": 0,
            "time_ms": 1,
        }

    monkeypatch.setattr(judge_runner, "run_code", fake_run_code)
    testcase = {
        "input": "hidden-input-value",
        "expected": "hidden-expected-value",
    }

    result = judge_runner.judge_testcases("code", [testcase])

    assert set(result) == {"verdict", "passed", "total", "time_ms", "failed_index"}
    assert "hidden-input-value" not in repr(result)
    assert "hidden-expected-value" not in repr(result)

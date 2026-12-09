import os
import subprocess
import sys
import tempfile
import time


LANGUAGES = {
    "python": {
        "file_name": "main.py",
        "compile_cmd": None,
        "run_cmd": [sys.executable, "-I", "main.py"],
        # Render's free tier is slow, so this multiplier may need raising there.
        "time_multiplier": 1,
    }
}

MAX_OUTPUT_BYTES = 64 * 1024
DEFAULT_TIME_LIMIT_SEC = 2


def build_minimal_env():
    env = {}
    allowed_keys = ("SYSTEMROOT", "PATH") if os.name == "nt" else ("PATH",)
    for key in allowed_keys:
        if key in os.environ:
            env[key] = os.environ[key]
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Not inheriting the parent environment keeps MONGO_URI and JWT_SECRET_KEY invisible.
    return env


def _output_text(output):
    if output is None:
        return ""
    if isinstance(output, bytes):
        return output.decode("utf-8", errors="replace")
    return output


def _limit_output(output):
    encoded = output.encode("utf-8", errors="replace")
    if len(encoded) <= MAX_OUTPUT_BYTES:
        return output, False
    truncated = encoded[:MAX_OUTPUT_BYTES].decode("utf-8", errors="replace")
    while len(truncated.encode("utf-8")) > MAX_OUTPUT_BYTES:
        truncated = truncated[:-1]
    return truncated, True


def _make_result(status, stdout, stderr, exit_code, started_at):
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "time_ms": int((time.perf_counter() - started_at) * 1000),
    }


def run_code(code, stdin_text, language="python", time_limit_sec=DEFAULT_TIME_LIMIT_SEC):
    if language not in LANGUAGES:
        raise ValueError("Unknown language: " + language)

    language_config = LANGUAGES[language]
    started_at = time.perf_counter()
    with tempfile.TemporaryDirectory() as temp_dir:
        source_path = os.path.join(temp_dir, language_config["file_name"])
        with open(source_path, "w", encoding="utf-8") as source_file:
            source_file.write(code)

        try:
            result = subprocess.run(
                language_config["run_cmd"],
                input=stdin_text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=time_limit_sec * language_config["time_multiplier"],
                cwd=temp_dir,
                env=build_minimal_env(),
            )
        except subprocess.TimeoutExpired as error:
            stdout = _limit_output(_output_text(error.stdout))[0]
            stderr = _limit_output(_output_text(error.stderr))[0]
            return _make_result("timeout", stdout, stderr, None, started_at)

        # This post-run cap does not stop a process printing gigabytes before timeout;
        # that limitation is accepted because this runner is not a full sandbox.
        stdout, stdout_too_long = _limit_output(result.stdout)
        stderr, stderr_too_long = _limit_output(result.stderr)
        if stdout_too_long or stderr_too_long:
            status = "output_limit"
            stderr = stderr.replace(temp_dir, "<tmp>")[:2000]
        elif result.returncode != 0:
            status = "runtime_error"
            stderr = stderr.replace(temp_dir, "<tmp>")[:2000]
        else:
            status = "ok"

        return _make_result(status, stdout, stderr, result.returncode, started_at)


def compare_output(actual, expected):
    actual_lines = [line.rstrip() for line in actual.splitlines()]
    expected_lines = [line.rstrip() for line in expected.splitlines()]
    while actual_lines and not actual_lines[-1]:
        actual_lines.pop()
    while expected_lines and not expected_lines[-1]:
        expected_lines.pop()
    return actual_lines == expected_lines


def judge_testcases(
    code,
    testcases,
    language="python",
    time_limit_sec=DEFAULT_TIME_LIMIT_SEC,
):
    passed = 0
    total = len(testcases)
    time_ms = 0

    for index, testcase in enumerate(testcases):
        result = run_code(
            code,
            testcase["input"],
            language=language,
            time_limit_sec=time_limit_sec,
        )
        time_ms += result["time_ms"]

        if result["status"] == "timeout":
            verdict = "Time Limit Exceeded"
        elif result["status"] != "ok":
            verdict = "Runtime Error"
        elif not compare_output(result["stdout"], testcase["expected"]):
            verdict = "Wrong Answer"
        else:
            passed += 1
            continue

        return {
            "verdict": verdict,
            "passed": passed,
            "total": total,
            "time_ms": time_ms,
            "failed_index": index,
        }

    return {
        "verdict": "Accepted",
        "passed": passed,
        "total": total,
        "time_ms": time_ms,
        "failed_index": None,
    }

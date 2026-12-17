import importlib
import threading
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone

import pytest
from pymongo import ReturnDocument

from services import judge_runner, worker


class FakeCursor:
    def __init__(self, documents):
        self.documents = list(documents)

    def sort(self, field, direction):
        self.documents.sort(
            key=lambda document: document.get(field),
            reverse=direction < 0,
        )
        return self

    def __iter__(self):
        return iter(self.documents)


class FakeCollection:
    def __init__(self, documents=None):
        self.documents = list(documents or [])

    def _matches(self, document, query):
        for field, expected in query.items():
            if field == "$or":
                if not any(self._matches(document, clause) for clause in expected):
                    return False
                continue
            actual = document.get(field)
            if isinstance(expected, dict):
                if "$lt" in expected and (
                    actual is None or not actual < expected["$lt"]
                ):
                    return False
                if "$gte" in expected and (
                    actual is None or not actual >= expected["$gte"]
                ):
                    return False
                if "$exists" in expected and (field in document) != expected["$exists"]:
                    return False
            elif actual != expected:
                return False
        return True

    def find_one_and_update(self, query, update, sort, return_document):
        matching = []
        for document in self.documents:
            if self._matches(document, query):
                matching.append(document)
        for field, direction in reversed(sort):
            matching.sort(
                key=lambda document: document.get(field),
                reverse=direction < 0,
            )
        if not matching:
            return None

        document = matching[0]
        before_update = dict(document)
        document.update(update["$set"])
        if return_document == ReturnDocument.AFTER:
            return dict(document)
        return before_update

    def find(self, query, projection=None):
        matching = []
        for document in self.documents:
            if self._matches(document, query):
                matching.append(document)
        return FakeCursor(matching)

    def find_one(self, query):
        for document in self.documents:
            if self._matches(document, query):
                return dict(document)
        return None

    def update_one(self, query, update):
        for document in self.documents:
            if self._matches(document, query):
                document.update(update["$set"])
                return

    def update_many(self, query, update):
        for document in self.documents:
            if self._matches(document, query):
                for field, value in update.get("$set", {}).items():
                    document[field] = value
                for field, amount in update.get("$inc", {}).items():
                    document[field] = document.get(field, 0) + amount


class FakeDatabase:
    def __init__(self, submissions=None):
        self.collections = {
            "submissions": FakeCollection(submissions),
            "problems": FakeCollection(
                [{"_id": "problem-1", "time_limit_sec": 3}]
            ),
            "testcases": FakeCollection(
                [
                    {
                        "_id": 2,
                        "problem_id": "problem-1",
                        "input": "hidden input",
                        "expected_output": "hidden expected",
                        "is_sample": False,
                    },
                    {
                        "_id": 1,
                        "problem_id": "problem-1",
                        "input": "sample input",
                        "expected_output": "sample expected",
                        "is_sample": True,
                    },
                    {
                        "_id": 3,
                        "problem_id": "problem-1",
                        "input": "second sample input",
                        "expected_output": "second sample expected",
                        "is_sample": True,
                    },
                ]
            ),
        }

    def __getitem__(self, name):
        return self.collections[name]


def make_submission(submission_id, created_at, mode="submit"):
    return {
        "_id": submission_id,
        "problem_id": "problem-1",
        "problem_slug": "sample-problem",
        "user_id": "user-1",
        "code": "print('answer')",
        "language": "python",
        "mode": mode,
        "status": "pending",
        "created_at": created_at,
    }


def test_claim_sets_running_and_returns_oldest_pending():
    now = datetime.now(timezone.utc)
    completed = make_submission("done", now - timedelta(seconds=2))
    completed["status"] = "done"
    db = FakeDatabase(
        [
            make_submission("newer", now),
            make_submission("older", now - timedelta(seconds=1)),
            completed,
        ]
    )

    claimed = worker.claim_next_submission(db)

    assert claimed["_id"] == "older"
    assert claimed["status"] == "running"
    assert isinstance(claimed["started_at"], datetime)


def test_second_claim_returns_none_for_single_pending_submission():
    db = FakeDatabase([make_submission("only", datetime.now(timezone.utc))])

    assert worker.claim_next_submission(db) is not None
    assert worker.claim_next_submission(db) is None


def test_run_loads_only_sample_testcases_in_stable_order():
    db = FakeDatabase()
    submission = make_submission("run", datetime.now(timezone.utc), mode="run")

    testcases = worker.load_testcases(db, submission)

    assert testcases == [
        {"input": "sample input", "expected": "sample expected"},
        {"input": "second sample input", "expected": "second sample expected"},
    ]


def test_submit_loads_all_testcases_in_stable_order():
    db = FakeDatabase()
    submission = make_submission("submit", datetime.now(timezone.utc))

    testcases = worker.load_testcases(db, submission)

    assert testcases == [
        {"input": "sample input", "expected": "sample expected"},
        {"input": "hidden input", "expected": "hidden expected"},
        {"input": "second sample input", "expected": "second sample expected"},
    ]


@pytest.mark.parametrize(
    ("verdict", "passed", "total", "failed_index"),
    [
        ("Accepted", 2, 2, None),
        ("Wrong Answer", 1, 2, 1),
        ("Runtime Error", 0, 1, 0),
    ],
)
def test_process_stores_judge_result_without_testcase_data(
    monkeypatch,
    verdict,
    passed,
    total,
    failed_index,
):
    db = FakeDatabase()
    submission = make_submission("submission", datetime.now(timezone.utc))
    db["submissions"].documents.append(submission)
    result = {
        "verdict": verdict,
        "passed": passed,
        "total": total,
        "time_ms": 17,
        "failed_index": failed_index,
    }
    calls = []

    def fake_judge(code, testcases, language, time_limit_sec):
        calls.append((code, testcases, language, time_limit_sec))
        return result

    monkeypatch.setattr(judge_runner, "judge_testcases", fake_judge)
    worker.process_submission(db, submission)

    stored = db["submissions"].documents[0]
    assert stored["status"] == "done"
    assert stored["verdict"] == verdict
    assert stored["passed"] == passed
    assert stored["total"] == total
    assert stored["time_ms"] == 17
    assert stored["failed_index"] == failed_index
    assert isinstance(stored["finished_at"], datetime)
    assert calls[0][3] == 3
    assert "hidden input" not in repr(stored)
    assert "hidden expected" not in repr(stored)


@pytest.mark.parametrize("mode", ["run", "submit"])
def test_process_calls_progress_handler_only_for_submit(monkeypatch, mode):
    db = FakeDatabase()
    submission = make_submission("submission", datetime.now(timezone.utc), mode=mode)
    db["submissions"].documents.append(submission)
    calls = []

    monkeypatch.setattr(
        judge_runner,
        "judge_testcases",
        lambda *args, **kwargs: {
            "verdict": "Accepted",
            "passed": 1,
            "total": 1,
            "time_ms": 2,
            "failed_index": None,
        },
    )

    def record_result(database, recorded_submission, verdict_data):
        stored = database["submissions"].documents[0]
        calls.append(
            (stored["status"], stored["verdict"], recorded_submission, verdict_data)
        )

    monkeypatch.setattr(worker, "record_submit_result", record_result)

    worker.process_submission(db, submission)

    if mode == "submit":
        assert len(calls) == 1
        assert calls[0][0:2] == ("done", "Accepted")
        assert calls[0][3]["verdict"] == "Accepted"
    else:
        assert calls == []


def test_progress_handler_error_does_not_replace_stored_verdict(caplog, monkeypatch):
    db = FakeDatabase()
    submission = make_submission("submission", datetime.now(timezone.utc))
    db["submissions"].documents.append(submission)
    monkeypatch.setattr(
        judge_runner,
        "judge_testcases",
        lambda *args, **kwargs: {
            "verdict": "Accepted",
            "passed": 1,
            "total": 1,
            "time_ms": 2,
            "failed_index": None,
        },
    )

    def fail_progress(*args, **kwargs):
        raise RuntimeError("sensitive connection detail")

    monkeypatch.setattr(worker, "record_submit_result", fail_progress)

    worker.process_submission(db, submission)

    stored = db["submissions"].documents[0]
    assert stored["status"] == "done"
    assert stored["verdict"] == "Accepted"
    assert "Could not record submit progress (RuntimeError)." in caplog.text
    assert "sensitive connection detail" not in caplog.text


def test_judging_exception_marks_internal_error_and_next_cycle_continues(monkeypatch):
    now = datetime.now(timezone.utc)
    first = make_submission("first", now - timedelta(seconds=1))
    second = make_submission("second", now)
    db = FakeDatabase([first, second])
    call_count = 0

    def fake_judge(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise ValueError("test failure")
        return {
            "verdict": "Accepted",
            "passed": 1,
            "total": 1,
            "time_ms": 2,
            "failed_index": None,
        }

    monkeypatch.setattr(judge_runner, "judge_testcases", fake_judge)

    assert worker.run_one_cycle(db) is True
    assert worker.run_one_cycle(db) is True
    assert db["submissions"].documents[0]["verdict"] == "Internal Error"
    assert db["submissions"].documents[0]["passed"] == 0
    assert db["submissions"].documents[0]["total"] == 0
    assert db["submissions"].documents[1]["verdict"] == "Accepted"


def test_stale_running_submissions_are_recovered_only_after_age_limit():
    now = datetime.now(timezone.utc)
    stale = make_submission("stale", now - timedelta(seconds=61))
    stale.update({"status": "running", "started_at": now - timedelta(seconds=61)})
    fresh = make_submission("fresh", now - timedelta(seconds=30))
    fresh.update({"status": "running", "started_at": now - timedelta(seconds=30)})
    db = FakeDatabase([stale, fresh])

    worker.recover_stale_submissions(db)

    assert db["submissions"].documents[0]["status"] == "pending"
    assert db["submissions"].documents[0]["recovery_count"] == 1
    assert db["submissions"].documents[1]["status"] == "running"
    assert "recovery_count" not in db["submissions"].documents[1]


@pytest.mark.parametrize(
    ("recovery_count", "expected_status", "expected_count", "expected_verdict"),
    [
        (0, "pending", 1, None),
        (1, "pending", 2, None),
        (2, "pending", 3, None),
        (3, "done", 4, "Internal Error"),
    ],
)
def test_stale_recovery_requeues_three_times_then_stops(
    recovery_count,
    expected_status,
    expected_count,
    expected_verdict,
):
    now = datetime.now(timezone.utc)
    stale = make_submission("stale", now - timedelta(seconds=61))
    stale.update(
        {
            "status": "running",
            "started_at": now - timedelta(seconds=61),
            "recovery_count": recovery_count,
        }
    )
    db = FakeDatabase([stale])

    worker.recover_stale_submissions(db)

    stored = db["submissions"].documents[0]
    assert stored["status"] == expected_status
    assert stored["recovery_count"] == expected_count
    if expected_verdict:
        assert stored["verdict"] == expected_verdict
        assert stored["passed"] == 0
        assert stored["total"] == 0
        assert isinstance(stored["finished_at"], datetime)
    else:
        assert "verdict" not in stored


def test_stale_recovery_defaults_missing_count_to_one():
    now = datetime.now(timezone.utc)
    stale = make_submission("stale", now - timedelta(seconds=61))
    stale.update({"status": "running", "started_at": now - timedelta(seconds=61)})
    db = FakeDatabase([stale])

    worker.recover_stale_submissions(db)

    assert db["submissions"].documents[0]["status"] == "pending"
    assert db["submissions"].documents[0]["recovery_count"] == 1


def test_worker_recovers_at_startup_and_periodically(monkeypatch):
    class FakeApp:
        def app_context(self):
            return nullcontext()

    db = FakeDatabase()
    clock = [0]
    stop_event = threading.Event()
    recovery_calls = []
    cycle_calls = []

    monkeypatch.setattr(worker, "get_db", lambda: db)
    monkeypatch.setattr(worker.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(
        worker,
        "recover_stale_submissions",
        lambda database: recovery_calls.append(database),
    )

    def run_cycle(database):
        cycle_calls.append(database)
        if len(cycle_calls) == 1:
            clock[0] = worker.RECOVERY_INTERVAL_SEC
        else:
            stop_event.set()
        return True

    monkeypatch.setattr(worker, "run_one_cycle", run_cycle)

    worker.worker_loop(FakeApp(), stop_event)

    assert recovery_calls == [db, db]


def test_run_one_cycle_returns_false_when_nothing_is_pending():
    db = FakeDatabase()

    assert worker.run_one_cycle(db) is False


def test_testing_app_does_not_start_worker(monkeypatch):
    import config
    import db as db_module
    from services import worker as worker_module

    monkeypatch.setattr(config.Config, "TESTING", True, raising=False)
    monkeypatch.setattr(
        config.Config,
        "MONGO_URI",
        "mongodb://localhost/test",
        raising=False,
    )
    monkeypatch.setattr(config.Config, "MONGO_DB_NAME", "test", raising=False)
    monkeypatch.setattr(
        config.Config,
        "JWT_SECRET_KEY",
        "test-secret",
        raising=False,
    )
    monkeypatch.setattr(db_module, "init_app", lambda app: None)
    starts = []
    monkeypatch.setattr(worker_module, "start_worker", lambda app: starts.append(app))

    app_module = importlib.import_module("app")
    monkeypatch.setattr(app_module, "start_worker", lambda app: starts.append(app))
    test_app = app_module.create_app()

    assert test_app.testing is True
    assert starts == []

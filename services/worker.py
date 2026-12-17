import logging
import threading
import time
from datetime import datetime, timedelta, timezone

from db import get_db
from pymongo import ReturnDocument
from services.gamification import record_submit_result
from services import judge_runner

logger = logging.getLogger(__name__)

RECOVERY_INTERVAL_SEC = 60
MAX_STALE_RECOVERIES = 3


def claim_next_submission(db):
    # Finding and updating atomically prevents two workers claiming the same submission.
    return db["submissions"].find_one_and_update(
        {"status": "pending"},
        {"$set": {"status": "running", "started_at": datetime.now(timezone.utc)}},
        sort=[("created_at", 1)],
        return_document=ReturnDocument.AFTER,
    )


def load_testcases(db, submission):
    query = {"problem_id": submission["problem_id"]}
    if submission["mode"] == "run":
        query["is_sample"] = True

    cursor = db["testcases"].find(
        query,
        {"_id": 1, "input": 1, "expected_output": 1},
    ).sort("_id", 1)
    testcases = []
    for testcase in cursor:
        testcases.append(
            {
                "input": testcase["input"],
                "expected": testcase["expected_output"],
            }
        )
    return testcases


def _log_worker_error(error):
    logger.error("Judge worker error (%s): %s", type(error).__name__, error)


def _log_progress_error(error):
    # Do not log submission data or exception details from progress processing.
    logger.error("Could not record submit progress (%s).", type(error).__name__)


def process_submission(db, submission):
    result = None
    try:
        problem = db["problems"].find_one({"_id": submission["problem_id"]})
        if problem is None:
            raise ValueError("Problem not found for submission.")
        testcases = load_testcases(db, submission)
        time_limit_sec = problem.get("time_limit_sec")
        if time_limit_sec is None:
            time_limit_sec = judge_runner.DEFAULT_TIME_LIMIT_SEC
        result = judge_runner.judge_testcases(
            submission["code"], testcases, submission["language"],
            time_limit_sec=time_limit_sec,
        )
        result["status"] = "done"
        result["finished_at"] = datetime.now(timezone.utc)
        db["submissions"].update_one({"_id": submission["_id"]}, {"$set": result})
    except Exception as error:
        _log_worker_error(error)
        result = {"verdict": "Internal Error"}
        db["submissions"].update_one(
            {"_id": submission["_id"]},
            {
                "$set": {
                    "status": "done", "verdict": "Internal Error", "passed": 0,
                    "total": 0, "time_ms": 0, "failed_index": None,
                    "finished_at": datetime.now(timezone.utc),
                }
            },
        )

    if submission["mode"] == "submit":
        try:
            record_submit_result(db, submission, result)
        except Exception as error:
            _log_progress_error(error)


def recover_stale_submissions(db, max_age_sec=60):
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=max_age_sec)
    submissions = db["submissions"]
    stale_query = {"status": "running", "started_at": {"$lt": cutoff}}
    submissions.update_many(
        {
            **stale_query,
            "$or": [
                {"recovery_count": {"$lt": MAX_STALE_RECOVERIES - 1}},
                {"recovery_count": {"$exists": False}},
            ],
        },
        {
            "$inc": {"recovery_count": 1},
            "$set": {"status": "pending"},
        },
    )
    submissions.update_many(
        {
            **stale_query,
            "recovery_count": {"$gte": MAX_STALE_RECOVERIES - 1},
        },
        {
            "$inc": {"recovery_count": 1},
            "$set": {
                "status": "done",
                "verdict": "Internal Error",
                "passed": 0,
                "total": 0,
                "time_ms": 0,
                "failed_index": None,
                "finished_at": datetime.now(timezone.utc),
            },
        },
    )


def run_one_cycle(db):
    submission = claim_next_submission(db)
    if submission is None:
        return False
    process_submission(db, submission)
    return True


def worker_loop(app, stop_event):
    with app.app_context():
        db = get_db()
        try:
            recover_stale_submissions(db)
        except Exception as error:
            _log_worker_error(error)
            stop_event.wait(1)
        last_recovery_at = time.monotonic()

        while not stop_event.is_set():
            try:
                if time.monotonic() - last_recovery_at >= RECOVERY_INTERVAL_SEC:
                    try:
                        recover_stale_submissions(db)
                    except Exception as error:
                        _log_worker_error(error)
                    last_recovery_at = time.monotonic()
                if not run_one_cycle(db):
                    stop_event.wait(1)
            except Exception as error:
                _log_worker_error(error)
                stop_event.wait(1)


def start_worker(app):
    stop_event = threading.Event()
    thread = threading.Thread(
        target=worker_loop,
        args=(app, stop_event),
        daemon=True,
    )
    thread.start()
    return thread, stop_event

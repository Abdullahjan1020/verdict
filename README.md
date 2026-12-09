# Verdict

Verdict is a mobile-first online judge for students to solve coding problems and
track progress.

## Progress

- [x] Day 1 — Application setup, MongoDB helper, and registration/login/logout auth.
  Auth routes and cookie behavior were checked with a mocked MongoDB collection;
  real MongoDB and Render deployment have not yet been verified.
- [x] Day 2 — Problems API, six seeded problems, and mobile-first UI shell.
- [x] Day 3 — Python submissions API, judge runner, and background worker.
- [ ] Day 4 — Progress, scoring, leaderboard, streaks, locks, and medals.
- [ ] Day 5 — Groups, mobile polish, and optional PWA basics.
- [ ] Day 6 — Tests, problem content, and bug fixes.
- [ ] Day 7 — Report and buffer.

Update this checklist as each day's scope is completed. Build only the current
day's scope, as described in `AGENTS.md`.

## Local setup

Requires Python 3.12 and a reachable MongoDB instance.

In PowerShell, from the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `MONGO_URI`, `MONGO_DB_NAME`, and `JWT_SECRET_KEY` in `.env`, then start the
development server:

```powershell
python app.py
```

The home page is at `http://127.0.0.1:5000/`; the health endpoint is
`http://127.0.0.1:5000/health`.

Seed the six Day 2 problems and their sample/hidden test cases with:

```powershell
python scripts/seed_problems.py
```

After signing in, browse the problem list at `http://127.0.0.1:5000/problems`.

## Day 3 Python judge

The authenticated judge endpoints accept JSON with a non-empty `code` field and
an optional `language` field (currently only `python`):

- `POST /api/problems/<slug>/run` queues a Run submission.
- `POST /api/problems/<slug>/submit` queues a Submit submission.

Both endpoints return HTTP 202 with a submission ID and `pending` status. They
enforce a five-second per-user cooldown across both modes. The worker claims
pending submissions atomically, runs sample cases for Run and all cases for
Submit, then stores the verdict and counts. A crashed worker's stale running
submissions are returned to the queue at startup. There is not yet a submission
status/polling endpoint or results UI.

The judge executes Python in a temporary directory, with a timeout and minimal
environment. Output is capped after the subprocess finishes; this is not a full
security sandbox. The background worker starts with the Flask app outside test
mode. For local debug reloading, only the serving process starts a worker. Run
Gunicorn with one worker process and a few threads so the app has one worker
thread.

## Day 2 problem browsing

The problem list supports difficulty (`easy`, `medium`, or `hard`), tag, and
case-insensitive title search filters, plus page-based pagination. Problem detail
pages show the statement and sample cases; hidden test cases are not included in
the problem detail API response.

Both problem pages require login. If a browser visits one while logged out, it is
redirected to the login page and returned to the requested path after a successful
login. Problem API endpoints remain protected and return JSON 401 responses when
the request is unauthenticated.

Seed data is upserted by problem slug. Rerunning the seed command updates each
problem and replaces its test cases.

Run the test suite from the project directory:

```powershell
python -m pytest -q
```

# Verdict

Verdict is a mobile-first online judge for students to solve coding problems and
track progress.

## Progress

- [x] Day 1 — Application setup, MongoDB helper, and registration/login/logout auth.
  Auth routes and cookie behavior were checked with a mocked MongoDB collection;
  real MongoDB and Render deployment have not yet been verified.
- [x] Day 2 — Problems API, six seeded problems, and mobile-first UI shell.
- [ ] Day 3 — Python judge and background worker.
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

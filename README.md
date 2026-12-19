# Verdict

A mobile-first online judge where students solve coding problems, get instant
verdicts, and compete on global and private-group leaderboards.

**Live demo:** https://verdict-h78u.onrender.com/
(Render free tier, so the first load after idle time can take about 30-60 seconds.)

Built solo as the end-of-semester project for Web Engineering,
NUST Balochistan Campus.

## Features

- **Auth:** register, login, logout. Passwords are hashed with `werkzeug.security`.
  JWT is stored in an HttpOnly cookie with CSRF protection. Login lasts 7 days.
- **Problems:** 30 problems (12 Easy, 12 Medium, 6 Hard) with difficulty, tag, and
  title-search filters, plus pagination. The schema is built to scale to 300+.
- **Python judge:** Run (sample tests only) and Submit (all tests). Verdicts:
  Accepted, Wrong Answer, Runtime Error, Time Limit Exceeded. Hidden test cases
  are never sent to the client.
- **Background worker:** submissions go through `pending` -> `running` -> `done`.
  A worker thread claims jobs atomically, and stale jobs are re-queued (max 3
  times, then Internal Error). Old Run submissions are removed by a TTL index.
- **Scoring:** points only on a user's first Accepted (Easy 10, Medium 20, Hard 40),
  enforced atomically with a unique index on `progress`.
- **Levels and medals:** Level 1 = Easy, Level 2 = + Medium, Level 3 = all.
  Locks are enforced server-side. Gold and Bronze medals come from clean solves
  and total solves per difficulty.
- **Streaks:** daily streak based on the UTC+5 date.
- **Leaderboards:** global leaderboard and private groups (create or join with an
  invite code, each group has its own leaderboard).
- **Profile:** score, level, medals, and streak.
- **Mobile-first UI:** designed for 360px first. Bottom navigation, Problem | Code |
  Results tabs on phones, split view on `lg` and up, and a code editor with a
  symbol bar (Tab ( ) { } [ ] : ; # < >).
- **PWA:** web manifest, service worker (static files only, never `/api/`), and
  an offline fallback page.

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3.12, Flask, PyMongo, Flask-JWT-Extended, python-dotenv, gunicorn |
| Database | MongoDB Atlas (free tier) |
| Frontend | Jinja templates, Bootstrap 5, vanilla JavaScript |
| Tests | pytest (211 tests) |
| Deployment | GitHub -> Render (one web service for pages and `/api`) |

## Project structure

```
verdict/
  app.py                 # create_app(), starts the worker
  config.py              # environment variables
  db.py                  # Mongo client, collections, indexes
  routes/                # auth, problems, judge, leaderboard, groups, pages
  services/
    judge_runner.py      # runs code against test cases (subprocess)
    worker.py            # background thread that claims pending submissions
    gamification.py      # LEVEL_RULES, streak, medals, level-up check
  templates/             # base.html + page templates
  static/                # css, js (api.js fetch helper), icons, manifest
  scripts/seed_problems.py
  tests/
```

## How the judge works

1. `POST /api/problems/<slug>/run` or `/submit` validates the request, checks the
   level lock and the 5-second per-user cooldown, then stores a `pending`
   submission and returns HTTP 202.
2. The worker thread claims it atomically (`find_one_and_update`), runs the code
   with `subprocess.run` (no `shell=True`, a timeout, a temporary directory, stdin
   input, an output size cap, and a minimal environment so secrets are not
   visible), and compares output after trimming trailing whitespace per line.
3. The client polls for the result, which is saved as the verdict with `passed`
   and `total` counts.

**Limitation:** this is not a full sandbox. A Docker or `resource`-limit sandbox
would be needed before running untrusted code at scale.

## Local setup

Requires Python 3.12 and a reachable MongoDB instance (Atlas or local).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set these in `.env` (never commit this file):

| Variable | Purpose |
|---|---|
| `MONGO_URI` | MongoDB connection string |
| `MONGO_DB_NAME` | Database name (use a separate one for tests) |
| `JWT_SECRET_KEY` | Secret used to sign JWTs |

Seed the problems and test cases (safe to re-run, it upserts by slug), then start
the server:

```powershell
python scripts/seed_problems.py
python app.py
```

Open http://127.0.0.1:5000/. The health check is at `/health`.

## Running tests

Tests use a separate database name, never the production one.

```powershell
python -m pytest -q
```

## Deployment (Render)

- Build command: `pip install -r requirements.txt`
- Start command: gunicorn with **1 worker** and a few threads (one process means
  one judge worker thread).
- Set the environment variables above in the Render dashboard.
- Atlas network access must allow Render's outbound IPs (the free tier has no
  fixed IP).
- Render auto-deploys from `main`.

## Known limitations

- Python only (C++ was left out of scope).
- The judge is not a full sandbox.
- Usernames are case-sensitive.
- The editor is a plain `<textarea>` with no auto-indent.
- No custom-input playground.

## Future work

C++ support, Docker-based sandbox, instructor UI for adding problems, a custom
input playground, and editor helpers such as auto-indent.

## Project notes

`AGENTS.md` documents the project scope, data model, judge rules, and mobile-first
rules used while building.

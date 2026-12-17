# AGENTS.md — Verdict

Verdict is a mobile-first online judge: students solve coding problems, get instant
verdicts, and compete on global and private-group leaderboards. It is a solo
end-of-semester Web Engineering project. The owner must be able to explain every line
in a viva, so keep code simple, readable, and commented where logic is non-obvious.

## CURRENT SCOPE (1-week build, ends ~13 Dec 2026)
Build ONLY what the current day's task asks. Do not build ahead, add files, or add
features outside this scope.
- MUST: auth, problems (filters, tabs), Python judge (Run/Submit, worker thread),
  progress + first-Accepted scoring, global leaderboard, streak, level locks + medals,
  mobile-first UI, Render deploy.
- SHOULD: private groups (create/join by invite code, group leaderboard).
- COULD: PWA basics (manifest + small service worker), C++ (only if g++ exists on Render).
- CUT: instructor add-problem UI (use the seed script), admin stats, dark mode, offline
  caching, Docker sandbox, Bronze -> Gold medal upgrade.
- Content: about 30 problems (12 Easy / 12 Medium / 6 Hard); the schema must still
  scale to 300+.
- Build order: Day 1 setup + auth -> Day 2 problems + seed + UI shell -> Day 3 judge ->
  Day 4 progress, leaderboard, streak, locks, medals -> Day 5 groups, mobile polish,
  PWA -> Day 6 tests, content, bug fixes -> Day 7 report and buffer.
- Deploy to Render after every day's work.

## Stack (fixed: do not swap or add without asking)
- Backend: Python, Flask, PyMongo, Flask-JWT-Extended, python-dotenv, gunicorn
- Database: MongoDB Atlas free tier (512 MB)
- Frontend: Jinja templates, Bootstrap 5, vanilla JavaScript (no React/Vue/jQuery)
- Deployment: GitHub -> Render (one web service serving pages and /api)
- Tests: pytest

## Project structure
```
verdict/
  app.py                 # exposes app = create_app() for gunicorn; starts the worker
  config.py              # reads environment variables
  db.py                  # Mongo client + collection helpers + index creation
  routes/                # one blueprint per area
    auth.py  problems.py  judge.py  leaderboard.py  groups.py  pages.py
  services/
    judge_runner.py      # runs code against test cases (subprocess)
    worker.py            # background thread that claims pending submissions
    gamification.py      # LEVEL_RULES, streak, medals, level-up check
  templates/             # base.html (mobile-first layout) + page templates
  static/
    css/  js/  icons/    # js/api.js = fetch helper; manifest.json; icons 192/512
  scripts/
    problem_data/       # easy.py, medium.py, hard.py; __init__.py exports PROBLEMS
    seed_problems.py
  tests/
  requirements.txt
  .env.example
```
`sw.js` is served by a Flask route at the site root (`/sw.js`) so it controls the whole
site. `manifest.json` is served at `/manifest.json`.

## Data model
Collections: `users`, `problems`, `testcases` (3-10 per problem), `submissions`,
`progress`, `groups`.
Indexes: unique `users.username` and `users.email`; unique `problems.slug`; unique
`(user_id, problem_id)` on `progress`; `users.score` descending; `problems.difficulty`
+ `tags`; unique `groups.invite_code`; `groups.members` (multikey); TTL on
`submissions.created_at` after 86400 seconds, partial to `mode: "run"` only. Submit
documents must never expire.
Roles: `student` (default), `instructor`, `admin`.
Extra `users` fields: `score`, `level` (1-3), `stats` (per difficulty: `solved`,
`clean`), `medals` (per difficulty: `gold` | `bronze` | none), `streak_current`,
`streak_best`, `last_active_date` (UTC+5 date string).
Extra `progress` fields: `difficulty` (denormalized), `started_at`, `attempts`,
`first_solved_at`, `time_taken_sec`, `clean` (bool).
Extra `submissions` fields: `language`, `status` (`pending` | `running` | `done`),
`verdict`, `passed`, `total`.

## Groups (Day 5)
- Group documents contain `_id`, `name`, `invite_code`, `owner_id`, `members`, and
  `created_at`. `members` contains user ObjectIds only, with the owner at index 0.
- Names are trimmed strings of 3-30 characters and are not unique.
- Invite codes are six characters selected from
  `ABCDEFGHJKLMNPQRSTUVWXYZ23456789`; retry duplicate-key collisions up to five times.
- A group has at most 30 members. A user may own at most three groups; the owned-group
  count check can race slightly.
- Only members may view a group's details. Non-members and malformed group IDs receive
  404 responses. Owners cannot leave; they must delete their group instead.
- API responses never expose the `members` array, user IDs, or password hashes.

## Auth
- Hash passwords with `werkzeug.security`. Never store or log plain passwords.
- JWT in an HttpOnly, SameSite=Lax cookie (Secure on Render). Do not store tokens in
  localStorage. Use CSRF protection and send the CSRF header from `static/js/api.js`.
- API routes use `@jwt_required`; role checks live in one small decorator.
- Validation: username 3-20 chars (letters, digits, underscore), basic email check,
  password at least 8 chars. Return JSON errors with proper HTTP status codes.

## Judge rules (security-critical)
- Run user code with `subprocess.run`: never `shell=True`, always a timeout, inside a
  temporary directory, with stdin input, captured stdout/stderr, and an output size cap.
- Pass a MINIMAL environment (do not inherit the parent env), so user code cannot read
  secrets such as the Atlas URI. On a Windows dev machine, keep only the keys Python
  needs; Linux/Render is the real target.
- Compare output after trimming trailing whitespace on each line.
- `Run` uses sample tests only. `Submit` uses all tests.
- NEVER return hidden test inputs or expected outputs to the client.
- Verdicts: `Accepted`, `Wrong Answer`, `Runtime Error`, `Time Limit Exceeded`,
  `Compilation Error` (C++ only, if enabled), `Internal Error` (server-side failure,
  not counted as an attempt).
- Submission lifecycle: `pending` -> `running` -> `done`. The worker thread claims jobs
  atomically (`find_one_and_update`). Run gunicorn with 1 worker and a few threads.
- Recover `running` submissions older than 60 seconds at worker startup and every 60
  seconds. Increment `recovery_count` and requeue three times; on the next stale
  recovery, mark the submission `done` with `Internal Error` without counting an attempt.
- Add a per-user cooldown between submissions (check the last submission time).
- Scoring: points only on a user's first Accepted for a problem (Easy 10, Medium 20,
  Hard 40). Make the check atomic using the unique index on `progress`.

## Languages
Default: Python. Keep one config dict in `services/judge_runner.py` (file name, compile
command, run command, time multiplier) so a language is data, not a new code path.
If C++ is enabled later (only after confirming `g++` exists on Render): compile with
`g++ -O2 -std=c++17` in the temp dir with a compile timeout, return `Compilation Error`
with the first lines of compiler output (strip server paths), and apply `resource`
limits (CPU, memory, process count) through `preexec_fn` on Linux. This is still not a
full sandbox. Test cases are plain stdin/stdout and must work for any language.

## Gamification (streaks, medals, level locks)
All thresholds live in one `LEVEL_RULES` dict in `services/gamification.py`. Never
hard-code them anywhere else.
- Levels: 1 = Easy, 2 = Easy + Medium, 3 = all. New users start at level 1.
- Locks are enforced SERVER-SIDE: problem detail, run, and submit return 403 when a
  problem's level is above `user.level` (instructor/admin bypass). The list endpoint
  returns a `locked` flag but never the statement of a locked problem.
- Attempts = Submit actions up to and including the first Accepted. Time = first
  Accepted minus `progress.started_at` (set when the problem page is first opened).
- Clean solve = attempts <= A and time <= T (Easy 2 / 15 min, Medium 3 / 30 min,
  Hard 4 / 60 min). Count it only on a user's first Accepted for that problem.
- Gates (sized for about 30 problems): Easy Gold = 3 clean solves, Bronze = 6 total;
  Medium Gold = 5 clean, Bronze = 10 total; Hard Gold = 3 clean, Bronze = 5 total (Hard
  has no next level, so it only awards the medal). Reaching either track unlocks the
  next level. A medal is set once per level, with no upgrades.
- Increment the `stats` counters on the first Accepted only, then run the level-up check
  right after.
- Streak: the day is the UTC+5 date. On any Accepted: same day -> no change; yesterday
  -> +1; otherwise reset to 1; update `streak_best`. When reading, show 0 if
  `last_active_date` is older than yesterday.
- UI: level progress card at the top of the problem list, lock icons on locked problems,
  medals and streak on the profile, and a short "Medal earned / Level unlocked" message
  on the Results tab.
- A seeded demo account at level 3 must exist for demos and viva.

## Mobile-first UI rules
- Design for 360x800 first, then scale up. Phones in portrait and tablets use tabs
  (Problem | Code | Results); the split view appears at the Bootstrap `lg` breakpoint.
- Bottom navigation, touch targets of at least 48px, use `100dvh`, never `100vh`.
- Code editor is a plain `<textarea>` with `autocapitalize="off" autocorrect="off"
  spellcheck="false" autocomplete="off"`, monospace, 16px+, plus a symbol bar
  (Tab ( ) { } [ ] : ; # < >) that inserts at the cursor.
- Keep pages light: no heavy libraries, paginate lists, poll sparingly (2-3 s).
- Leaderboard tables collapse to rank, name, score on small screens.
- Every feature must be checked at 360px width before it is considered done.

## PWA rules (Day 5, optional)
- `manifest.json`: name, short_name, icons (192 and 512, maskable), `display: standalone`,
  theme color.
- The public `/offline` route serves the offline fallback page.
- Service worker uses a versioned cache name (e.g. `verdict-static-v2`). Static files
  use network-first with cached fallback; pages use network-first with `/offline` on
  network failure. Cache static files only. NEVER cache `/api/` requests.

## Secrets and config
- Never commit `.env`. Keep `.env.example` updated with variable names only.
- Atlas: Render's free tier has no fixed IP, so the network allowlist will need to be
  open (or use Render's published outbound ranges). Use a strong DB password.
- Tests must use a separate database name (e.g. `verdict_test`), never production.

## Git workflow
- `main` is always deployable (Render auto-deploys from it). Work on a branch per feature
  or day, with small commits and clear messages.
- Do not commit datasets or large files (Atlas has a 512 MB cap).

## Working rules for AI agents
- Read this file first. Implement ONE slice at a time, exactly as asked.
- After the code: list every file created or changed, explain the key parts briefly, and
  say how to run and test it.
- Do not change decisions in this file silently; ask first.
- Ask before adding any dependency.

## Do and don't
- Do: validate all input on the server, return JSON errors with proper HTTP codes, keep
  functions short.
- Don't: over-engineer, or use advanced Python shortcuts (heavy comprehensions,
  metaprogramming) when plain loops are clearer.
- Don't: expose stack traces to users, or log secrets.

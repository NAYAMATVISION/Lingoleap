# LingoLeap

A Duolingo-style language app: a winding learning path, a full-screen lesson player with seven exercise types, hearts, XP, streaks,
daily quests, weekly leagues, achievements, a shop, practice rounds, dark mode and a time machine for demos. Spanish for English speakers.
Next.js 15 frontend, FastAPI backend, SQLite. Real accounts (username, email, password) when `AUTH_REQUIRED=1`; in local dev it opens as the seeded learner **maya** with no login.

## Run it

Prerequisites: Python 3.12+, Node 20+.

```bash
# 1. backend (http://localhost:8000, API docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head && python -m app.seed.run        # idempotent: safe to repeat
DEV_TOOLS=1 uvicorn app.main:app --port 8000          # DEV_TOOLS=1 turns on the dev panel and /dev/*

# 2. frontend (http://localhost:3000), in another terminal
cd frontend && npm install && npm run dev
```

Docker: `docker compose up --build`, then open http://localhost:3000. SQLite lives in the `lingoleap-data` volume
(mounted at `/data`), so progress survives restarts. Without a volume, a restart wipes it. Docker was not run while writing this README.

| Variable | Where | Default | Meaning |
|---|---|---|---|
| `DATABASE_URL` | backend | `sqlite:///./lingoleap.db` | Use `sqlite:////data/app.db` on a volume |
| `SESSION_SECRET` | backend | `dev-secret-change-me` | Signs the `ll_session` cookie. Set it in production |
| `AUTH_REQUIRED` | backend | `0` | `1` = every API call needs a logged-in account (use on a public site). The backend refuses to start if `SESSION_SECRET` is weak. Turns off `/session/*` |
| `COOKIE_SECURE` | backend | `0` | `1` when served over https: the session cookie is then never sent over plain http |
| `SESSION_DAYS` | backend | `30` | How long a login lasts |
| `DEV_TOOLS` | backend | `0` | `1` enables `/dev/*` and the in-app panel; otherwise they answer 404 |
| `HEART_REGEN_SECONDS` | backend | `14400` | One heart per this many seconds (demo: 300) |
| `CORS_ORIGINS` | backend | `http://localhost:3000` | Comma separated |
| `API_URL` | frontend (build time) | `http://localhost:8000` | Next forwards `/api/*` here, so the cookie is first-party |

Use exactly one uvicorn worker (SQLite has a single writer).

## Demo: time machine and profile switcher
With `DEV_TOOLS=1` a tools button (bottom right) opens a panel on every page with the tab bar or sidebar:
- **+1 day / +3 days** move this learner's clock forward. Finish a lesson after +1 day and the streak goes up by one; after +3 days
  with no freeze it is lost. Hearts regenerate and the daily goal resets on the new day. There is no way back except Reset.
- **Learner** switches between maya (6-day streak), new_user (empty), arjun (1 heart), sofia (30-day streak, 400 gems) and dev (everything done, 9999 gems).
- **Reset learner** makes the current learner brand new: no progress, 5 hearts, 0 gems, real clock, default settings.

Also: **Practice > Timed challenge** is a 60-second practice round.

## Beyond the brief
Besides the required path, lesson loop, hearts, XP, streak, goal, profile and settings, the app also has: spaced-repetition practice (SM-2), a timed challenge,
an adaptive placement test, weekly leagues with promotion and demotion, daily quests and a gem shop (streak freeze, streak repair, double XP),
an AI "Explain my mistake" tutor, speaking and listening exercises with recorded word audio, dark mode, keyboard play, and:
- **Insights** (`/insights`): XP for the last 14 days against your goal, accuracy per skill, your weakest words and a forecast to the next 1000 XP.
- **Tap-to-translate**: Spanish words in a fill-in-the-blank sentence, and in the solution shown after a wrong answer, open a translation popover. Hints are never shown on text that would give the answer away.
- **Mascot moods**: Pip reacts to the situation with a small rule table (`frontend/src/lib/encourage.ts`): streak milestones, level-ups, flawless lessons, a lost or at-risk streak. When a streak was lost recently, the Learn page offers a repair.
- **Installable app (PWA)**: manifest, icons, a service worker that caches static files and shows an offline page, and an "Install" button in Settings. Answers are graded on the server, so lessons need a connection; the app says so when offline.

## Architecture
Browser (Next.js) → `/api/*` rewrite → FastAPI routers (`api/v1`) → services (game rules) → SQLAlchemy models → SQLite.
- Rules (grading, hearts, XP, streak, path, leagues) live in `backend/app/services`, on the server, so the client cannot set scores.
- Finishing a lesson emits `LessonCompleted`; handlers update quests, achievements and leagues in the same transaction.
- The lesson player is a reducer-based state machine (`frontend/src/stores/lessonReducer.ts`) with one component per exercise type.

## Database schema
`*` marks a primary key and `→` a foreign key. Exercise content is validated JSON; everything queried or joined is relational.

| Table | Columns |
|---|---|
| `achievements` | id*, code, title, description, icon, metric, tiers |
| `courses` | id*, slug, from_lang, to_lang, title, cefr_start |
| `league_seasons` | id*, starts_at, ends_at, status |
| `league_tiers` | id*, rank, name |
| `quest_definitions` | id*, code, title, metric, target, reward_gems, period |
| `tutor_cache` | key*, text |
| `concepts` | id*, course_id → courses.id, lemma, translation, pos, example_sentence, audio_text |
| `league_cohorts` | id*, season_id → league_seasons.id, tier_id → league_tiers.id |
| `units` | id*, course_id → courses.id, position, title, description, theme_color, guidebook_md |
| `users` | id*, username, display_name, avatar_seed, timezone, time_offset_s, daily_goal_xp, active_course_id → courses.id, is_bot, created_at |
| `gem_transactions` | id*, user_id → users.id, delta, reason, ref, occurred_at |
| `heart_events` | id*, user_id → users.id, delta, reason, occurred_at |
| `league_memberships` | id*, cohort_id → league_cohorts.id, user_id → users.id, weekly_xp, final_rank, result |
| `skills` | id*, unit_id → units.id, position, slug, title, icon, max_level, lessons_per_level |
| `streak_days` | user_id* → users.id, local_date*, xp, lessons, frozen |
| `user_achievements` | user_id* → users.id, achievement_id* → achievements.id, tier, progress, unlocked_at |
| `user_concept_memory` | user_id* → users.id, concept_id* → concepts.id, ease, interval_days, repetitions, lapses, due_at, last_result, last_seen_at |
| `user_quests` | id*, user_id → users.id, definition_id → quest_definitions.id, local_date, progress, claimed |
| `user_settings` | user_id* → users.id, sound_on, haptics_on, theme, reduce_motion, speaking_on |
| `user_stats` | user_id* → users.id, total_xp, gems, hearts, hearts_anchor_at, streak_count, longest_streak, last_active_date, streak_freezes, xp_boost_until |
| `xp_events` | id*, user_id → users.id, amount, source, ref_id, occurred_at, local_date |
| `lessons` | id*, skill_id → skills.id, level_index, position, kind |
| `skill_prerequisites` | skill_id* → skills.id, requires_skill_id* → skills.id |
| `user_skill_progress` | user_id* → users.id, skill_id* → skills.id, level, lessons_done, xp_earned, unlocked_at, last_practiced_at |
| `exercises` | id*, lesson_id → lessons.id, position, type, difficulty, payload, explanation |
| `lesson_attempts` | id*, user_id → users.id, lesson_id → lessons.id, status, queue, base_len, started_at, finished_at, xp_earned, hearts_lost, correct_count, wrong_count, max_combo, combo, requeued_ids, kind, duration_ms |
| `attempt_answers` | id*, attempt_id → lesson_attempts.id, exercise_id → exercises.id, seq, answer, is_correct, flag, time_ms, created_at |
| `exercise_concepts` | exercise_id* → exercises.id, concept_id* → concepts.id |

## Tests
```bash
cd backend && ruff check . && pytest -q       # 110 tests, in-memory SQLite
cd frontend && npm run typecheck && npm run lint && npm test && npm run build   # lint, 17 vitest tests (lesson reducer, tap-to-translate tokenizer, mascot rules)
cd frontend && npx playwright install chromium && npm run e2e   # 7 browser tests on a throwaway DB (backend/e2e.db)
```
The e2e tests complete a lesson through the real UI, check that a lesson after +1 day raises the streak, check that dark mode survives a reload, and lose the last heart to reach the out-of-hearts screen, and check the shop (streak repair) and the profile weekly chart.
They read answers from `GET /dev/attempts/{id}/next-solution`, which exists only with `DEV_TOOLS=1`.

## API (all under `/api/v1`, errors are `{"error": {"code", "message", "details"}}`)
| Method and path | Purpose |
|---|---|
| `POST /auth/register`, `/auth/login` (username or email), `/auth/logout`, `/auth/password` | Accounts. Register and login set the `ll_session` cookie |
| `POST /auth/forgot`, `POST /auth/reset` | Emailed one-hour reset link; choose a new password |
| `PATCH /me/account`, `POST /me/restart`, `DELETE /me` | Edit profile (email change needs the password); wipe progress; delete the account (the last two need the password) |
| `POST /session/bootstrap`, `GET /session/learners` | Pick a seeded learner (sets the cookie); list learners. 404 unless `DEV_TOOLS=1` and `AUTH_REQUIRED=0` |
| `GET /me`, `GET /me/stats`, `PATCH /me/settings` | Identity and settings; top-bar numbers; daily goal, sound, theme, motion |
| `GET /courses/{id}/path`, `GET /skills/{id}` | Learning path with status per skill |
| `POST /lessons/{id}/start`, `/attempts/{id}/answer`, `/complete`, `/abandon` | The lesson loop. `complete` is idempotent |
| `POST /practice/start` | Practice round (`hearts`, `review`, `mistakes`) |
| `POST /hearts/refill`, `GET /shop`, `POST /shop/purchase` | Spend gems (350 for hearts, 200 freeze, 100 double XP, 300 streak repair) |
| `GET /insights`, `GET /courses/{id}/hints` | Learner insights (14-day XP, accuracy per skill, weakest words, forecast); course vocabulary for tap-to-translate |
| `GET /leaderboard`, `GET /quests`, `POST /quests/{id}/claim`, `GET /achievements`, `GET /profile/{username}` | Social and progress pages |
| `GET /dev/status`, `POST /dev/time-travel`, `POST /dev/reset`, `GET /dev/attempts/{id}/next-solution` | Demo tools, 404 unless `DEV_TOOLS=1` |
| `GET /health` | Database ping and git sha (`GIT_SHA`) |

## Game rules
- **Hearts:** 5 max. A wrong answer costs 1 (a match-pairs round costs 1 per 3 mistakes). One heart regenerates every 4 hours.
  At 0 a lesson cannot start (409 `OUT_OF_HEARTS`) until you wait, refill with 350 gems, or finish a practice round (+1 heart).
  A wrong answer is asked again once at the end.
- **XP:** lesson 10 (practice 6), + up to 5 for accuracy (0 at 70% or below), + 2 or 3 for a combo of 5 or 8, + 2 if flawless. Double XP doubles the total.
- **Streak:** counts local days with any XP. Missing one day breaks it unless a streak freeze (max 2) covers it. A streak lost within the last 3 days can be repaired in the shop for 300 gems (missed days are filled in as frozen). Days use the learner's time zone.
- **Leagues:** 30 per cohort; top 10 with XP above 0 move up, bottom 5 move down, every Monday. Bots fill the table and catch up deterministically.
- **Quests:** three daily quests (XP, lessons, flawless lesson) that pay gems when claimed.

## Assumptions and trade-offs
- **Accounts:** passwords are hashed with scrypt (salted, standard library). The session is an HMAC-signed `HttpOnly`, `SameSite=Lax` cookie that expires after `SESSION_DAYS` and stops working when the password changes. Login is limited to 8 failed tries per username per 10 minutes (in memory, one worker). Wrong username and wrong password give the same answer and take the same time.
- Email is only verified by use: there is no confirmation link at sign-up. Password reset needs working `SMTP_*` settings (otherwise the link is only in the backend log). The reset and login throttles are in memory (single worker).
- **With `AUTH_REQUIRED=0` (local dev) there is no login:** the default learner is maya and anyone can switch learners. Never expose that mode publicly.
- Seeded demo learners (maya, arjun, ...) have no password, so they cannot be logged into when `AUTH_REQUIRED=1`.
- Match-pairs sends its pairs to the client (it is vocabulary the learner sees anyway) and the client reports the mistake count.
- SQLite with one writer; gems and purchases are mocked. Three units, 12 skills and 240 lessons are seeded.
- The AI tutor (`/ai/explain`) and placement test (`/placement/*`): the tutor has an "Explain my mistake" button; the placement test is at `/placement`.
  Speaking with a real microphone is untested.
- Docker Compose turns `DEV_TOOLS` on by default. Set `DEV_TOOLS=0` for a public site, where anyone could otherwise reset learners or read answers.

## Accounts
On the public demo (`DEMO_ACCOUNT=1`) a shared login `demo` / `demo1234` is offered on the login screen and locked against edits (see "Demo data").
Register with username, email, optional country (time zone is taken from the browser). Log in with username or email. Settings > Account: edit display name, username,
email (needs your password), country and time zone; change password; **Restart my progress**; **Delete my account** (both need the password; deletion removes every row of the user).
Forgot password: `/forgot` emails a one-hour, one-use link to `/reset`. Only the hash of the token is stored; the answer is the same whether or not the email exists.
Set `APP_URL` and `SMTP_*` (see `.env.example`) to send real emails. With no `SMTP_HOST` the link is printed in the backend log instead, which is enough for local testing.

## Originality
Written from scratch: own mascot (SVG), Nunito font, synthesized sounds, own content. No third-party Duolingo code or assets.

## Demo data (read this before evaluating the hosted demo)
The hosted demo runs on Render's **free plan, which has no disk**. SQLite lives on temporary storage, so:
- The server sleeps after about 15 minutes idle. The first request afterwards can take up to a minute.
- **Whenever it restarts or redeploys, the database is wiped and re-seeded.** Accounts you create, and all their progress, are lost. This is a hosting limit, not a bug.
- A shared **test account is re-created on every boot**, so it always works: username `demo`, password `demo1234` (shown on the login screen). Its name, email and password are locked so one visitor cannot break it for the next; it can restart its own progress.
- You can also create your own account (username, email, optional country) and try everything: profile edit, password change, restart progress, delete account. If you cannot find it after a while, it was wiped: register again.
- Password reset sends an email only if the server has `SMTP_*` set; otherwise the reset link is only written to the server log.
- To keep data permanently, use a paid plan with a disk mounted at `/data` and `DATABASE_URL=sqlite:////data/app.db` (see Deploy).

## Deploy
1. Push this folder to a public GitHub repository.
2. Render: New → Blueprint → pick the repo (`render.yaml`). Enter `LLM_API_KEY` (tutor) and, for password-reset emails, `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`. Set `REPO_URL` to this README's address so the login screen can link to it.
3. Vercel: import the repo, set the root directory to `frontend`, set `API_URL` to the Render URL **before the first build**.
4. Back on Render, set `CORS_ORIGINS` and `APP_URL` to your Vercel address (both say `CHANGE-ME`) and redeploy the backend.
5. Smoke test: `/health`, log in with `demo` / `demo1234`, finish a lesson, register a second account, check the leaderboard, quests, shop and profile.

Free plan: sleeps when idle and the database resets on restart (see "Demo data"). Paid plan with a disk at `/data` keeps progress.

## Audio
The 96 Spanish word clips are already in `frontend/public/audio/` (Microsoft Edge neural voices via `edge-tts`, no API key). To regenerate:
`cd backend && pip install edge-tts && python scripts/make_audio.py` (skips words already listed in `manifest.json`).
Without clips the browser voice is used. Speaking and listening questions can be skipped without losing a heart.

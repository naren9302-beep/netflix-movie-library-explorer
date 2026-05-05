# Netflix Movie Library Explorer

Take-home scaffold for **NTSE SWE Technical Assessment**. **Quick run guide:** [How-to-run-this-project.md](How-to-run-this-project.md). It ingests heterogeneous JSON cinema metadata scattered across nested Google Drive folders, normalizes titles into memory, exposes a cohesive FastAPI backend + polished React UX, and never touches an external database (all queries run off an in-memory catalogue).

---

## How I approached this

I treated the assessment as both a product problem and a systems problem: non-technical users need a simple way to explore movie data, while technical users need predictable APIs and clear integration points.

My first step was to turn the prompt into explicit product and engineering requirements:

- data must come from nested Google Drive JSON files
- all operations must stay in memory
- users need search, metadata, metrics, year grouping, top-rated movies, and manual adds
- technical users need filterable API access
- the project must be easy for an interviewer to run locally
- secrets and OAuth tokens must stay out of the public repository

From there, I designed the backend around small, explainable boundaries: Drive loading, domain normalization, in-memory repository behavior, API schemas, and route wiring. The frontend is intentionally focused on the evaluator workflow: authenticate, reload Drive data, inspect runtime status, search, filter, and explore metrics without needing to understand the backend first.

### AI collaboration process

The panel guide explicitly encourages AI fluency, so I used AI as a design and review partner rather than as a blind code generator. I started with a "grill me" style planning loop: the AI interviewer challenged the assumptions, OAuth flow, data boundaries, run instructions, failure modes, and delivery plan until the design was clear enough to implement.

That collaboration helped in four ways:

- It forced the requirements into a concrete checklist before coding.
- It exposed ambiguous areas early, especially OAuth, Drive API setup, and local run expectations.
- It helped compare design branches, such as sample-data fallback vs. real Drive ingestion, and in-memory repository behavior vs. any database-like shortcut.
- It gave me a reviewer mindset while writing the README, troubleshooting notes, and run guide.

Every AI-assisted change was still reviewed against the assessment requirements, local behavior, and security constraints before being kept.

### Why this solution stands out

1. **It is runnable in two modes.** Reviewers can run sample data immediately, then switch to real Google Drive OAuth when credentials are available.
2. **It protects secrets by design.** `.env`, OAuth tokens, local zips, virtualenvs, and dependency folders are intentionally excluded from GitHub.
3. **It keeps the domain isolated.** Messy JSON and Drive traversal are kept away from the API contract and UI.
4. **It supports both user groups.** Non-technical users get a polished explorer; technical users get documented endpoints and `/docs`.
5. **It makes runtime state visible.** The UI shows OAuth health and last ingestion status so debugging is not hidden in terminal logs.
6. **It is interview-friendly.** The README includes evaluator quick start, specs, troubleshooting, AI-agent context, and a live demo checklist.

### Principles used

- **Keep interfaces simple:** the API exposes clear movie, stats, sync, and auth endpoints.
- **Separate concerns:** Drive access, normalization, storage, schemas, and UI calls live in distinct files.
- **Prefer explicit tradeoffs:** in-memory state is not a shortcut; it directly follows the assessment constraint.
- **Design for change:** if Drive is replaced later, the loader can change without rewriting the UI.
- **Make failure understandable:** sync status and warnings are exposed through `/api/sync/last` and the runtime panel.
- **Avoid accidental complexity:** no database, background worker, or heavy framework was added where the prompt did not require one.

---

## Evaluator quick start

If you are reviewing this repo, there are two supported ways to run it locally:

1. **Fastest path: bundled sample data**
   - No Google account or OAuth setup required.
   - Uses `backend/sample_data/google_drive_mirror`, which mirrors the nested Drive-style JSON layout.
   - Good for validating the UI, APIs, and in-memory behavior immediately.

2. **Full path: real Google Drive ingestion**
   - Requires a GCP OAuth client and a Gmail account added as a test user.
   - Uses the folder id from the assessment: `1Z-Bqt69UgrGkwo0ArjHaNrA7uUmUm2r6`.
   - After OAuth, the backend stores a local `token.json` and imports JSON files from Drive.

The public repository intentionally does **not** include private OAuth credentials or tokens. See [What is intentionally not committed](#what-is-intentionally-not-committed).

---

## Prerequisites

| Tool                    | Purpose                                |
|-------------------------|----------------------------------------|
| Python 3.11+            | Backend virtualenv + uvicorn runner    |
| Node 20+                | Frontend build chain (Vite + React TS) |
| Google Cloud OAuth app  | Generates Web client credentials       |
| Personal Gmail (“Test”) | Enables Drive scope during consent      |

Install Python deps:

**macOS often has `python3` but not `python`.** Use `python3` to create the venv; after `activate`, the venv’s `python` and `pip` work.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

If `pip` is still missing, use:

```bash
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

Install frontend deps:

```bash
cd frontend
npm install
```

Copy env templates:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env   # optional; defaults baked to 127.0.0.1:8000
```

For a no-OAuth first run, set `USE_SAMPLE_DATA_ONLY=true` when starting the backend. For real Drive ingestion, keep `USE_SAMPLE_DATA_ONLY=false` and fill in `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`.

---

## GCP + OAuth cheat sheet

1. Create/select a GCP project on your Gmail.
2. **APIs & Services → Credentials → Create OAuth Client → Web**.
3. Authorized redirect URIs must include **`http://localhost:8000/api/auth/callback`** (FastAPI exchanges the code server-side).
4. Consent screen: add Gmail as a **test user**.
5. Enable **Google Drive API** for the project.
6. Populate `backend/.env` with `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`.

`token.json` is written beside `backend/` the first successful login (gitignored).

### What is intentionally not committed

These files are excluded from GitHub on purpose:

| File / folder | Why it is not committed |
|---------------|--------------------------|
| `backend/.env` | Contains OAuth client id/secret for a specific GCP project. |
| `backend/token.json` | Local OAuth refresh/access token created after Google sign-in. |
| `backend/token.previous-client.json` | Local backup token from credential rotation/debugging. |
| `.venv/`, `backend/.venv/` | Machine-specific Python environments. |
| `frontend/node_modules/`, `frontend/dist/` | Recreated by `npm install` / build commands. |
| `*.zip` | Local delivery bundles, not source of truth. |

This keeps the public repo safe while still making the project runnable: reviewers can use sample data immediately or create their own `.env` for Drive OAuth.

---

## Run locally (recommended dev loop)

```bash
# Terminal A
cd backend
source .venv/bin/activate           # Windows: .venv\Scripts\activate
USE_SAMPLE_DATA_ONLY=true python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Terminal B
cd frontend
npm run dev                         # listens on http://localhost:5173
```

Bundled fixtures under `backend/sample_data/google_drive_mirror` mimic nested Drive JSON so reviewers can browse the UX without GCP.

### Switching to Google Drive ingestion

```bash
cd backend && source .venv/bin/activate
unset USE_SAMPLE_DATA_ONLY          # ensure false/absent in .env
python -m uvicorn app.main:app --reload --port 8000
```

1. Visit `http://localhost:5173`
2. Click **Authenticate Drive (OAuth)** (opens Google + stores `token.json`)
3. After redirect, optionally hit **Reload from Drive API** (`POST /api/sync/drive`) to normalize fresh files while keeping manual edits.

Manual movies stay in-memory and survive Drive reimports (Drive rows clear + repopulated, manuals preserved).

### Expected healthy Drive state

After a successful OAuth flow and Drive reload, the runtime status panel should show:

```text
OAuth token: Healthy
Last ingestion: google_drive
N artifacts · N titles normalized
```

You can also verify from the terminal:

```bash
curl -s http://127.0.0.1:8000/api/sync/last
curl -s http://127.0.0.1:8000/api/dashboard/stats
```

---

## Feature ↔ requirement matrix

| Need | UX / Endpoint |
|------|---------------|
| Search by substring | Dashboard search → `GET /api/movies/search?title=` |
| View metadata drawer | Buttons open modal → `GET /api/movies/{id}` |
| Top genres / averages / totals | KPI cards backed by `/api/dashboard/stats` |
| Movies grouped/list by release year | Accordion hydrate via batched IDs → `/api/movies?ids=` |
| Top-rated list with progressive reveal | `GET /api/movies/top-rated?limit=&offset=` + button |
| Manual add movies (never writes Drive) | Form → `POST /api/movies` |
| Tech filters (genre, min rating, year) | Form → `GET /api/movies/filter`, plus aggregator `GET /api/movies` |

OpenAPI lives at **`http://localhost:8000/docs`** while the dev server proxies `/docs` via Vite.

---

## Project layout

```
backend/
├── app/
│   ├── domain.py        # tolerant JSON normalizers + enums
│   ├── repository.py    # threaded in-memory store + analytics
│   ├── drive_loader.py  # Drive v3 crawler + downloader
│   ├── sample_loader.py
│   ├── schemas.py       # pydantic DTO contracts
│   └── main.py          # routers + lifespan bootstrap
├── sample_data/...      # nested JSON mirror for demos
├── requirements.txt
└── .env.example

frontend/
├── src/App.tsx          # reviewer-friendly dashboard
├── src/api.ts           # typed fetch helpers
├── vite.config.ts       # proxies /api to FastAPI
└── ...
```

---

## Design notes

The codebase is intentionally split around simple boundaries:

- `drive_loader.py` handles Google Drive traversal and file download.
- `domain.py` handles tolerant JSON normalization into movie objects.
- `repository.py` owns the in-memory catalogue and query behavior.
- `schemas.py` defines the API contract.
- `main.py` wires the HTTP routes and app lifecycle.
- `frontend/src/api.ts` centralizes typed frontend calls into the backend.

This keeps unstable input details, such as inconsistent JSON shapes from nested Drive folders, away from the UI and API contract. The result is easier to explain, easier to test manually, and easier to extend if the source later changes from Drive to another file system.

---

## Specs

This section is a compact working spec for reviewers, maintainers, and AI coding assistants. The goal is to make the expected behavior easy to understand before reading every file.

### Product behavior

- The app manages a movie catalogue loaded from nested JSON files.
- Google Drive is the real ingestion source; bundled sample JSON is available for offline review.
- All movie data lives in memory while the backend process is running.
- Manual movie additions are allowed through the UI/API, but they do **not** write back to Google Drive.
- Re-importing from Drive refreshes Drive-sourced rows while keeping manually added rows.

### Backend contract

- Backend framework: FastAPI.
- Runtime data store: in-memory repository only; no MySQL, Postgres, SQLite, Redis, or external DB.
- API docs: `http://localhost:8000/docs`.
- Health check: `GET /health`.
- Auth status: `GET /api/auth/status`.
- Start OAuth: `GET /api/auth/start`.
- Drive reload: `POST /api/sync/drive`.
- Last import status: `GET /api/sync/last`.
- Dashboard stats: `GET /api/dashboard/stats`.
- Movie search/filter/detail/top-rated endpoints live under `/api/movies`.

### Frontend contract

- Frontend framework: React + TypeScript + Vite.
- Local URL: `http://localhost:5173`.
- The UI should support both non-technical and technical workflows:
  - search by title
  - view movie metadata
  - see top genres, average rating, total movie count, and movies by year
  - reveal top-rated movies progressively
  - add a manual movie
  - filter by genre, year, and minimum rating

### Data and normalization rules

- Input JSON can be nested and inconsistent.
- `domain.py` is responsible for tolerating different field names and normalizing them into one movie shape.
- A movie should have a stable internal id, title, optional release year, optional genre list, optional rating, and metadata payload for details.
- Invalid or incomplete JSON should produce warnings where possible instead of crashing the whole import.

### Security and local config

- `backend/.env` is local-only and must not be committed.
- `backend/token.json` is created by OAuth and must not be committed.
- `backend/.env.example` documents the required environment variables without real secrets.
- Public GitHub users can run sample data immediately, then configure their own OAuth credentials for real Drive ingestion.

### Change guidelines

- Put Drive-specific logic in `backend/app/drive_loader.py`.
- Put JSON normalization and domain interpretation in `backend/app/domain.py`.
- Put catalogue queries and in-memory state in `backend/app/repository.py`.
- Put request/response DTOs in `backend/app/schemas.py`.
- Put HTTP wiring in `backend/app/main.py`.
- Put frontend API calls in `frontend/src/api.ts`.
- Keep changes small, readable, and easy to explain in an interview.

---

## Interview demo checklist

This is the path I would use in a live walkthrough:

1. Start the backend and frontend in two terminals.
2. Show the runtime panel so the reviewer can see OAuth status and the last ingestion mode.
3. Click **Reload from Drive API** to show Drive ingestion on demand.
4. Open `/docs` to show the API surface for technical users.
5. Search for a movie title and open its metadata.
6. Show dashboard metrics: total count, average rating, top genres, and movies grouped by year.
7. Use the top-rated reveal flow.
8. Add a manual movie and refresh metrics to show in-memory updates.
9. Use the technical filters for genre, year, and minimum rating.
10. Walk through the backend boundaries: Drive loader, domain normalization, in-memory repository, schemas, routes.

The main tradeoff to call out: the app intentionally uses in-memory state because the assessment disallows external databases. That keeps the service simple and fast for this use case, while making the lifecycle clear: restart the backend to reset runtime state, reload Drive to rebuild the Drive-sourced catalogue.

---

## What I tested

I verified the project end-to-end locally before delivery:

- Started the FastAPI backend on `http://127.0.0.1:8000`.
- Started the Vite frontend on `http://localhost:5173`.
- Confirmed `/health` returns `{"ok": true}`.
- Confirmed OAuth status reports a valid stored token.
- Confirmed real Google Drive ingestion reports `mode: google_drive`, `titles_imported: 32`, and no warnings.
- Confirmed dashboard stats show 32 indexed movies, 32 rated titles, and a 7.45 average rating.
- Confirmed the UI loads top genres, search results, top-rated movies, and technical filters.
- Confirmed `/docs` exposes the backend OpenAPI contract for technical users.
- Confirmed secrets and local runtime files are not included in the public repo.

Useful verification commands:

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/api/auth/status
curl -s http://127.0.0.1:8000/api/sync/last
curl -s http://127.0.0.1:8000/api/dashboard/stats
```

---

## Future improvements

Given more time, I would improve the project in these directions:

- **Automated tests:** add focused unit tests for JSON normalization and repository queries, plus API integration tests for search, filters, stats, and sync status.
- **Better observability:** add structured logs around Drive traversal, skipped files, import duration, and warning counts.
- **Import progress UI:** show a more detailed progress state while Drive ingestion is running, especially for larger folders.
- **Pagination everywhere:** top-rated already supports offsets; year groups and filtered results could use the same pattern at larger scale.
- **Caching and retries:** add retry/backoff around transient Google Drive API failures and cache folder traversal metadata when appropriate.
- **Production deployment path:** containerize backend/frontend and document environment variables, health checks, and rollback steps.
- **Role-aware operations:** keep Drive read-only for normal users and make manual additions clearly runtime-local unless a future persistence layer is approved.

These are intentionally left out of the current version to keep the assessment focused: in-memory behavior, Google Drive ingestion, clear APIs, and a simple local run experience.

---

## System architecture notes

The current project is intentionally small enough to run locally, but it can be discussed as a larger system.

### Current component model

```text
Browser UI
  -> React/Vite frontend
  -> FastAPI backend
  -> Google OAuth
  -> Google Drive API
  -> In-memory movie catalogue
```

Data flow:

1. A user authenticates with Google through the backend OAuth flow.
2. The backend stores a local OAuth token.
3. A Drive sync walks the configured root folder recursively.
4. JSON files are downloaded and normalized into movie domain objects.
5. The in-memory repository replaces Drive-sourced rows and preserves manual rows.
6. The frontend queries the backend for stats, search, filters, top-rated movies, and details.

### Synchronous vs. asynchronous choices

For this assessment, Drive sync is exposed as a direct API action because the data set is small and the reviewer benefits from seeing immediate behavior. At larger scale, I would move ingestion to an asynchronous worker:

- API receives a sync request and creates an import job.
- Worker pulls from Drive, retries transient failures, and records progress.
- UI polls job status or receives progress through WebSocket/server-sent events.
- Queries continue serving the last successful catalogue until the new import is ready.

That keeps the user experience responsive and makes long-running imports easier to observe and retry.

### Scaling to 10x or more

If the folder grows significantly, I would consider:

- paginated Drive traversal with retry/backoff
- import job ids and resumable sync
- caching Drive file metadata such as file id, modified time, and checksum
- incremental imports for changed files only
- pagination for large result sets
- indexing normalized movies by title, genre, year, and rating
- separating read traffic from ingestion work

The first scaling step would still preserve the current API contract where possible.

For an AI-assisted engineering workflow at larger scale, I would also consider MCP-based tooling around the service. An MCP server could expose safe local actions such as reading `/docs`, checking `/health`, inspecting `/api/sync/last`, and summarizing import warnings for developers. I would keep those tools read-only by default and require human approval for credential changes, destructive commands, or production operations.

### Reliability and failure handling

Important failure cases:

- OAuth token expired or revoked
- Google Drive API disabled or quota-limited
- folder permission missing
- malformed JSON file
- partial import failure
- backend restart clearing in-memory state

Current handling exposes import warnings through `/api/sync/last` and the runtime panel. In a production version, I would add structured logs, retry policies, import job state, last-successful import snapshots, and alerts on repeated sync failures.

### Deployment and operations

For production deployment, I would containerize the backend and frontend and deploy with:

- environment-based config for OAuth and allowed origins
- health checks on `/health`
- blue/green or rolling deploys for safe releases
- rollback to the previous container image if health checks fail
- metrics for request latency, sync duration, imported file count, warning count, and auth failures
- logs around Drive traversal and normalization decisions

Because this version has no database migrations, rollback is simpler. If persistence were added later, schema changes would need backward-compatible migrations and a clear rollback plan.

### Main tradeoffs

| Choice | Why it fits this assessment | What I would revisit at scale |
|--------|-----------------------------|-------------------------------|
| In-memory repository | Required by prompt; fast and simple to reason about. | Add persistence or snapshots only if product requirements change. |
| Direct Drive sync endpoint | Easy to demo and debug locally. | Move to async jobs for large folders. |
| Read-only Drive integration | Avoids accidental writes to source data. | Add explicit write flows only with product approval. |
| Sample-data mode | Lets reviewers run without OAuth first. | Keep as a test fixture even in production-like environments. |
| Simple frontend polling/actions | Clear for local assessment flow. | Add progress streams for long-running imports. |

---

## AI-agent helper prompt

If you use an AI coding assistant while running or reviewing this repo, this prompt gives it the right local context:

```text
You are working in a FastAPI + React/Vite project called Netflix Movie Library Explorer.
The backend lives in backend/ and must keep all movie data in memory. Do not add a database.
Google Drive OAuth credentials belong in backend/.env and must not be committed.
Use backend/.env.example as the template. token.json is generated locally after OAuth and must not be committed.
For a quick run without Google credentials, start the backend with USE_SAMPLE_DATA_ONLY=true.
For real Drive ingestion, enable Google Drive API, set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET,
run the backend on port 8000, run the frontend on port 5173, then click Authenticate Drive (OAuth).
Keep changes small, readable, and aligned with the existing files:
domain.py for normalization, drive_loader.py for Drive access, repository.py for in-memory queries,
schemas.py for API DTOs, main.py for routes, and frontend/src/api.ts for frontend API calls.
```

---

## Submission checklist

1. ✅ Public GitHub repository with source code and run documentation.
2. ✅ Secrets, OAuth tokens, local zips, virtualenvs, and dependencies excluded from GitHub.
3. ✅ README link ready to share with the review/interview team.
4. ✅ Interview readiness: be able to start both terminals, show Drive ingestion, open `/docs`, and walk through the codebase.

Suggested git hygiene:

```
git rm --cached backend/token.json
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `zsh: command not found: python` / `pip` | Create venv with **`python3 -m venv .venv`**, then `source .venv/bin/activate` and use **`python -m pip`** / **`python -m uvicorn`** (or `python3 -m …` if activate did not add `python`) |
| `TypeError: 'type' object is not subscriptable` on backend start | You are likely using Python 3.8 or an old global `uvicorn`. Activate the venv and run with Python 3.11+: `python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`. |
| `Address already in use` on port 8000 or 5173 | Another backend/frontend process is already running. Either use the existing server or stop it with `lsof -tiTCP:8000 -sTCP:LISTEN` / `lsof -tiTCP:5173 -sTCP:LISTEN`, then kill the shown PID. |
| Vite rejects the local Node version | Use Node 20+ LTS. If multiple Node versions are installed, switch with `nvm use 20` before `npm run dev`. |
| Swagger 404 inside Vite | Ensure FastAPI reachable on `:8000` (proxy forwards `/docs`) |
| UI stuck on OAuth loop | Align `GOOGLE_REDIRECT_URI` with the Google Cloud authorized redirect URI: `http://localhost:8000/api/auth/callback`. Also confirm the Gmail account is added as a test user. |
| `Google Drive API has not been used... or it is disabled` | Enable **Google Drive API** in the same GCP project that owns the OAuth client id, wait a minute, then click **Reload from Drive API**. |
| OAuth is healthy but import is blank | Inspect `/api/sync/last` warnings; confirm the Drive folder id is correct and that the signed-in Gmail has access to the folder. |
| Blank Drive import with no warnings | JSON blobs must expose a recognizable title-like field; try bundled samples to confirm the app itself is healthy. |

Happy shipping!

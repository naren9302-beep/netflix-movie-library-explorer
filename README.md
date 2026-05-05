# Netflix Movie Library Explorer

Take-home scaffold for **NTSE SWE Technical Assessment**. **Quick run guide:** [How-to-run-this-project.md](How-to-run-this-project.md). It ingests heterogeneous JSON cinema metadata scattered across nested Google Drive folders, normalizes titles into memory, exposes a cohesive FastAPI backend + polished React UX, and never touches an external database (all queries run off an in-memory catalogue).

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

---

## GCP + OAuth cheat sheet

1. Create/select a GCP project on your Gmail.
2. **APIs & Services → Credentials → Create OAuth Client → Web**.
3. Authorized redirect URIs must include **`http://localhost:8000/api/auth/callback`** (FastAPI exchanges the code server-side).
4. Consent screen: add Gmail as a **test user**.
5. Enable **Google Drive API** for the project.
6. Populate `backend/.env` with `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`.

`token.json` is written beside `backend/` the first successful login (gitignored).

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

Bundled fixtures under `backend/sample_data/google_drive_mirror` mimic nested Drive JSON so recruiters can browse the UX without GCP.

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
│   ├── repository.py  # threaded in-memory store + analytics
│   ├── drive_loader.py# Drive v3 crawler + downloader
│   ├── sample_loader.py
│   ├── schemas.py       # pydantic DTO contracts
│   └── main.py          # routers + lifespan bootstrap
├── sample_data/...      # nested JSON mirror for demos
├── requirements.txt
└── .env.example

frontend/
├── src/App.tsx          # recruiter-friendly dashboard
├── src/api.ts           # typed fetch helpers
├── vite.config.ts       # proxies /api to FastAPI
└── ...
```

---

## Delivery checklist (per Netflix brief)

1. ✅ Public GitHub repository (remember to purge secrets!)
2. ✅ Email `traceyk@netflix.com` with README link
3. ✅ Interview readiness: be able to start both terminals + walk through ingestion + UX live

Suggested git hygiene:

```
git rm --cached backend/token.json
```

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `zsh: command not found: python` / `pip` | Create venv with **`python3 -m venv .venv`**, then `source .venv/bin/activate` and use **`python -m pip`** / **`python -m uvicorn`** (or `python3 -m …` if activate did not add `python`) |
| Swagger 404 inside Vite | Ensure FastAPI reachable on `:8000` (proxy forwards `/docs`) |
| UI stuck on OAuth loop | Align `GOOGLE_REDIRECT_URI` + GCP console redirects |
| Blank Drive import | Inspect `/api/sync/last` warnings; JSON blobs must expose a recognizable `title`-like field |

Happy shipping!

# How to run this project

Movie Library Explorer is a **Python (FastAPI) backend** plus a **React (Vite) frontend**. Run both at the same time for the full UI. For OAuth, GCP setup, and feature details, see [README.md](README.md).

---

## Prerequisites

- **Python 3.11+** (on macOS you usually use **`python3`**, not `python`)
- **Node.js 20+** and **npm**

---

## 1. Backend (Terminal A)

From the **repository root** (the folder that contains `backend/` and `frontend/`):

```bash
cd backend

# Create virtual environment (use python3 on macOS)
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

# Install dependencies (inside the venv)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `python` still fails after `activate`, use `python3` instead:

```bash
python3 -m pip install -r requirements.txt
```

### Run with bundled sample JSON (no Google account needed)

Starts the API on **http://127.0.0.1:8000** using files under `backend/sample_data/`:

```bash
cd backend
source .venv/bin/activate
USE_SAMPLE_DATA_ONLY=true python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Run against real Google Drive (optional)

1. Copy `backend/.env.example` to `backend/.env` and add your GCP OAuth client id/secret.
2. Omit `USE_SAMPLE_DATA_ONLY` (or set it to `false` in `.env`).
3. Start the server the same way, then use the UI button **Authenticate Drive (OAuth)**.

```bash
cd backend
source .venv/bin/activate
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**API docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
**Health check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

---

## 2. Frontend (Terminal B)

```bash
cd frontend
npm install
npm run dev
```

Opens the app at **http://localhost:5173** (Vite proxies `/api` to port `8000`).

Optional: copy `frontend/.env.example` to `frontend/.env` if you need to change `VITE_BACKEND_ORIGIN` (OAuth redirect uses this for the backend URL).

---

## 3. Quick checks

With both servers running:

1. Browse **http://localhost:5173** — dashboards and search should load.
2. Open **http://127.0.0.1:8000/docs** — interactive OpenAPI UI.

Production build for the SPA (optional):

```bash
cd frontend
npm run build
```

---

## Troubleshooting

| Issue | What to try |
|--------|-------------|
| `command not found: python` / `pip` | Use **`python3 -m venv .venv`**, then **`python -m pip`** or **`python3 -m pip`** inside the project. Use **`python -m uvicorn`** so you don’t rely on a global `uvicorn` command. |
| Frontend can’t reach API | Ensure the backend is on port **8000** and Terminal A stayed running with no errors. |
| OAuth fails | Redirect URI in Google Cloud Console must match `http://localhost:8000/api/auth/callback` (see README). |

---

## Project layout reminder

```
backend/     → FastAPI app, sample_data, requirements.txt  
frontend/    → React + Vite UI  
README.md    → Full assessment notes, GCP steps, troubleshooting  
```

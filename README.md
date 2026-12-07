# SportFlow AI

AI-Powered Sports Facility Disruption & BPM Recovery Orchestration Engine for Sri Lankan sports venues.

## Project Structure

- `api/` — FastAPI backend (`index.py`, `database.py`, `models.py`, `schemas.py`, `bpm_engine.py`, `recommender.py`, `seed.py`)
- `frontend/` — React + Vite + Tailwind CSS command center UI
- `requirements.txt` — Python dependencies
- `vercel.json` — Vercel deployment configuration (Vite static build + `/api/*` serverless rewrite)

## Local Development

### 1. Backend (FastAPI + SQLite)

```bash
pip install -r requirements.txt
uvicorn api.index:app --reload --port 8000
```

When `DATABASE_URL` is unset, SQLAlchemy defaults to local SQLite (`sqlite:///./sportflow.db`) and automatically seeds 3 Sri Lankan facilities, 14 courts, 8 customers, and 12 upcoming bookings.

### 2. Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Vite runs on `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000`.

## Vercel Deployment

1. Connect the repository to Vercel.
2. Set `DATABASE_URL` (PostgreSQL connection string) in Vercel Environment Variables.
3. Deploy — `vercel.json` builds `frontend/dist` and routes `/api/*` to `api/index.py`.

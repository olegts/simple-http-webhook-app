# Webhook Inspector

Instantly capture and inspect HTTP webhook requests. Create a session, point any HTTP client at the generated URL, and watch requests appear in real-time.

---

## Running in Development

### Prerequisites

- Python 3.12+ with [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Node.js 22+

### Backend

```bash
cd backend
uv sync                              # install dependencies
uvicorn app.main:app --reload        # starts on http://localhost:8000
```

API docs available at http://localhost:8000/docs

### Frontend

```bash
cd frontend
npm install                          # install dependencies
npm run dev                          # starts on http://localhost:5173
```

Open http://localhost:5173 in your browser.

> The frontend proxies all `/api` requests to the backend at `localhost:8000`, so no CORS issues during development.

### Useful dev commands

| Command | What it does |
|---------|-------------|
| `cd backend && pytest` | Run backend tests with coverage |
| `cd backend && ruff check .` | Lint Python code |
| `cd backend && ruff format .` | Format Python code |
| `cd frontend && npm run typecheck` | TypeScript type check |
| `cd frontend && npm run lint` | Lint frontend code |
| `cd frontend && npm run build` | Production build (outputs to `frontend/dist/`) |

---

## Running in Production (Docker)

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) with Compose plugin

### Start everything

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend (nginx) | http://localhost:80 |
| Backend (uvicorn) | http://localhost:8000 |

### Stop

```bash
docker compose down
```

### How it works in Docker

```
Browser → nginx (:80)
              ├── /api/* → proxied to backend:8000
              └── /*     → serves React SPA from dist/
```

The frontend is compiled once at image build time into static files (`dist/`). Vite is a build tool only — it does not run in production. The final frontend image is nginx + ~200 KB of static files.

---

## Project Structure

```
http-webhook-app/
├── backend/
│   ├── app/
│   │   ├── api/v1/         # FastAPI route handlers
│   │   ├── core/           # Config, logging, exceptions, DI
│   │   ├── models/         # Pydantic request/response models
│   │   ├── services/       # Business logic
│   │   └── storage/        # Repository pattern + in-memory impl
│   ├── tests/              # pytest test suite (100% coverage)
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── api/            # Typed fetch-based API client
│   │   ├── components/     # Reusable React components
│   │   ├── pages/          # Route-level pages
│   │   └── types/          # TypeScript interfaces (mirror backend models)
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml
└── README.md
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| Frontend | React 19, TypeScript, Vite, React Router v7 |
| Storage | In-memory (swap to Redis/PostgreSQL via repository pattern) |
| Container | Docker + nginx (frontend), Docker + Uvicorn (backend) |

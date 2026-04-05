# CLAUDE.md

**Purpose**: AI-optimized execution guide for Claude Code agents working with http-webhook-app

---

## 🚨 CRITICAL RULES (Check Every Task)

| Rule | Trigger | Action |
|------|---------|--------|
| **Check Guides First** | ANY task/prompt | ALWAYS check relevant guides BEFORE searching codebase |
| **Testing** | User says "test", "write tests", "run tests" | ONLY then work on tests |
| **Git Ops** | User says "commit", "push", "PR", "branch" | ONLY then do git operations |
| **Shell** | ANY shell command | ONLY bash/Linux syntax |
| **100% Coverage** | ANY code change | Every new function/branch needs a test |
| **Comments** | ANY new non-obvious code | Add comment explaining WHY, not what |
| **KISS/YAGNI** | ANY feature request | Implement minimum needed, no speculative additions |

**Recovery**: If stuck → Check [Troubleshooting](#-troubleshooting)

---

## 📚 GUIDE IMPORTS

| Category | Guide Path | Purpose |
|----------|------------|---------|
| Architecture | .codemie/guides/architecture/architecture.md | System layers, repository pattern, extensibility |
| API Development | .codemie/guides/api/api-patterns.md | FastAPI patterns, endpoints, OpenAPI conventions |
| Testing | .codemie/guides/testing/testing-patterns.md | pytest, async tests, 100% coverage, TestClient |
| Development | .codemie/guides/development/development-practices.md | KISS/YAGNI, Python conventions, error handling |
| Frontend | .codemie/guides/development/frontend-patterns.md | React/TS patterns, API client, session UI |

---

## ⚡ TASK CLASSIFIER

**Analyze request intent → Match category → Load appropriate guides**

| Category | User Intent / Purpose | Example Requests | P0 Guide | P1 Guide |
|----------|----------------------|------------------|----------|----------|
| **Architecture** | System design, where things go, storage swap | "Where should X go?", "Add Redis storage", "Explain layers" | .codemie/guides/architecture/architecture.md | - |
| **API Development** | Endpoints, request handling, OpenAPI, webhook recording | "Add endpoint", "Webhook not recording headers", "API response format" | .codemie/guides/api/api-patterns.md | .codemie/guides/architecture/architecture.md |
| **Testing** | Write tests, fix coverage, test a feature | "Write tests for", "Coverage failing", "Test the API" | .codemie/guides/testing/testing-patterns.md | .codemie/guides/api/api-patterns.md |
| **Development** | Clean code, error handling, logging, Python style | "Add logging", "Error handling", "Code review", "Naming" | .codemie/guides/development/development-practices.md | - |
| **Frontend** | React components, session UI, webhook display | "Add component", "Session page", "Request grid", "Frontend bug" | .codemie/guides/development/frontend-patterns.md | .codemie/guides/api/api-patterns.md |

### Intent Detection

```
USER REQUEST
    ├─> What is the PRIMARY deliverable? → Primary Category (load P0)
    ├─> What standards must be followed? → Secondary Categories (load P0s)
    └─> How many files affected? → Complexity (1-2: Simple, 3-5: Medium, 6+: High)
```

### Complexity Guide

| Level | Indicators | Action |
|-------|------------|--------|
| **Simple** | 1-2 files, clear pattern | P0 guide if unsure |
| **Medium** | 3-5 files, standard scope | Load P0 guides |
| **High** | 6+ files, architectural impact | All P0+P1 guides, consider planning mode |

---

## 🔄 EXECUTION WORKFLOW

```
START
  ├─> STEP 1: Parse Request
  │   └─ Match intent to Category → Assess complexity
  │
  ├─> STEP 2: Load Guides
  │   └─ Load P0 guides → Confidence < 80%? → Load P1 or ask user
  │
  ├─> STEP 3: Execute
  │   └─ Apply patterns from guides → Follow Critical Rules
  │
  └─> STEP 4: Validate & Deliver
      └─ Run checklist → All pass? → Deliver
```

### Pre-Delivery Checklist

- [ ] Meets user's request requirements?
- [ ] Follows patterns from loaded guides?
- [ ] Critical Rules followed? (testing/git/comments/KISS)
- [ ] New code has tests?
- [ ] No hardcoded secrets, URLs, or ports?

---

## 🛠️ COMMANDS

| Task | Command | Notes |
|------|---------|-------|
| **Setup backend** | `cd backend && uv sync` | Install Python deps via uv |
| **Setup frontend** | `cd frontend && npm install` | Install Node deps |
| **Run backend** | `cd backend && uvicorn app.main:app --reload` | Dev server on :8000 |
| **Run frontend** | `cd frontend && npm run dev` | Vite dev server on :5173 |
| **Run all (Docker)** | `docker compose up` | Backend + frontend together |
| **Test** ⚠️ | `cd backend && pytest` | ONLY when user requests |
| **Test + coverage** | `cd backend && pytest --cov=app --cov-report=term-missing` | Verify 100% |
| **Lint backend** | `cd backend && ruff check .` | Python linting |
| **Format backend** | `cd backend && ruff format .` | Auto-format |
| **Lint frontend** | `cd frontend && npm run lint` | ESLint + TypeScript |
| **Build frontend** | `cd frontend && npm run build` | Production build |
| **API docs** | Open `http://localhost:8000/docs` | Swagger UI (auto-generated) |

---

## 🏗️ PROJECT CONTEXT

### Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Backend Language | Python | 3.12+ |
| Backend Framework | FastAPI | latest |
| Data Validation | Pydantic v2 | latest |
| ASGI Server | Uvicorn | latest |
| Frontend Language | TypeScript | 5+ |
| Frontend Framework | React | 18 |
| Frontend Bundler | Vite | latest |
| Testing (backend) | pytest + pytest-asyncio + httpx | latest |
| Testing (frontend) | Vitest + React Testing Library | latest |
| Linting | Ruff (backend), ESLint (frontend) | latest |
| Container | Docker + docker-compose | latest |
| Storage (current) | In-memory (dict + asyncio.Lock) | - |
| Storage (future) | Redis or PostgreSQL via Repository swap | - |

### Project Structure

```
http-webhook-app/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # FastAPI route handlers
│   │   ├── models/           # Pydantic request/response models
│   │   ├── services/         # Business logic
│   │   ├── storage/          # Repository pattern + in-memory impl
│   │   └── core/             # Config, logging, exceptions
│   ├── tests/                # pytest test suite
│   └── pyproject.toml        # Python deps + tool config
├── frontend/
│   ├── src/
│   │   ├── api/              # Typed fetch-based API client
│   │   ├── components/       # Reusable React components
│   │   ├── pages/            # Route-level pages
│   │   └── types/            # TypeScript types (mirrors backend models)
│   └── package.json
├── docker-compose.yml
└── .codemie/guides/          # Architecture and pattern guides
```

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Repository pattern for storage | Swap in-memory → Redis/DB with zero API changes |
| Accept any Content-Type in webhook endpoint | Webhooks come in all formats — never reject |
| Always return 200 OK from webhook receive | Prevents webhook senders from retrying deliveries |
| Polling (not WebSockets) for UI updates | Simpler implementation — sufficient for MVP |
| Public/anonymous API | No auth required — anyone can create and use sessions |

---

## 🔧 TROUBLESHOOTING

| Symptom | Cause | Solution |
|---------|-------|----------|
| `ImportError: cannot import name X` | Missing dep or wrong venv | `cd backend && uv sync` |
| Coverage below 100% | New branch/function not tested | `pytest --cov-report=term-missing` to find gaps |
| `RuntimeError: no running event loop` | Async test missing decorator | Add `@pytest.mark.asyncio` or set `asyncio_mode = "auto"` |
| CORS error in frontend | Backend missing CORS middleware | Add `CORSMiddleware` in `backend/app/core/app_factory.py` |
| Webhook not recording body | Content read error | Use `await request.body()` not `await request.json()` |
| Docker build fails | Missing deps or wrong paths | Check `Dockerfile` `COPY` paths and `pyproject.toml` |
| Frontend API call fails | Wrong `VITE_API_URL` | Check `frontend/.env.local` — must match backend port |

---

## 🎯 REMEMBER

### Workflow
1. **Parse** → Match intent to Category (Task Classifier)
2. **Load** → Read P0 guides for matched categories
3. **Check** → Confidence ≥ 80%? No → load more or ask user
4. **Execute** → Apply patterns from guides
5. **Validate** → Checklist must pass
6. **Deliver**

### When to Ask User
- Ambiguous requirements
- Low confidence after reading guides
- Unsure about storage or architectural decisions
- Feature request that seems to violate YAGNI

# AI School Teacher Agent

An AI-powered School Teacher Agent providing personalized K-12 educational assistance: AI tutoring, RAG over approved
curriculum materials, quiz generation/evaluation, learning progress tracking, and teacher oversight.

The system has three parts:

- **Java main application** (repo root) — Spring Boot 3 / Java 21. Owns the public REST API, teacher
  authentication (JWT), PostgreSQL persistence (teachers, quizzes, progress, audit), and orchestrates calls to the
  AI engine.
- **Python AI engine** (`python/`) — FastAPI. Owns LLM orchestration (LangGraph agents: Teacher, RAG, Quiz,
  Evaluation, Recommendation, Intent Classifier), RAG (ChromaDB document ingestion, embeddings, retrieval,
  grounded generation), MCP tool servers (`python/mcp_servers/`), and AI safety guardrails/evaluations. Called by
  the Java app over REST.
- **React frontend** (`frontend/`) — Vite + React + TypeScript + Tailwind. Lets a teacher register/log in and
  create, view, and delete multiple-choice quizzes for a given subject and grade level (Grade 1–12), either by
  hand or by asking the AI to draft a given number of questions on a topic first (still fully editable before
  saving); export any quiz as a student-facing worksheet with no answer key; and upload approved curriculum
  material for the AI tutor to retrieve and cite.

See [`ARCHITECTURE_DECISIONS.md`](ARCHITECTURE_DECISIONS.md) for why the stack is split this way, and
[`DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) for what's implemented so far.

## Prerequisites

- Java 21 (this project was built/tested against Homebrew's `openjdk@21`)
- Maven (a wrapper, `./mvnw`, is included — no local Maven install required)
- Python 3.12
- Node.js 20+ (for the frontend)
- Docker + Docker Compose
- PostgreSQL (only needed if not using Docker Compose)
- ChromaDB (only needed if not using Docker Compose — see "Running the Python AI engine")

## Running the Java application

```bash
JAVA_HOME=/opt/homebrew/opt/openjdk@21 ./mvnw spring-boot:run
```

This reads configuration from environment variables (see `.env.example`) with sensible local defaults baked into
`application.yml`. It expects PostgreSQL reachable at `DB_URL` and the AI engine reachable at `AI_ENGINE_BASE_URL`.

Health endpoints:
- `GET /api/v1/health` — liveness
- `GET /api/v1/health/ai-engine` — calls the Python AI engine's `/health` to prove the REST integration is wired up
- `GET /actuator/health` — Spring Boot Actuator health, including DB connectivity

Teacher auth and quiz endpoints:
- `POST /api/v1/auth/register` / `POST /api/v1/auth/login` — returns a JWT (`Authorization: Bearer <token>` on
  every subsequent request)
- `POST /api/v1/quizzes` — create a quiz (title, subject, grade level, multiple-choice questions)
- `GET /api/v1/quizzes` / `GET /api/v1/quizzes/{id}` — list/view quizzes, scoped to the authenticated teacher
- `PUT /api/v1/quizzes/{id}` / `DELETE /api/v1/quizzes/{id}` — update/delete, also scoped to the owning teacher

AI-calling endpoints (require auth; proxy to the Python AI engine):
- `POST /api/v1/teacher/explain` — `{"question": "...", "gradeLevel": "Grade 5", "subject": "Math"}` → a
  grade-appropriate explanation with key points and an optional follow-up question
- `POST /api/v1/quizzes/generate-questions` — `{"topic": "...", "gradeLevel": "Grade 5", "subject": "Math",
  "questionCount": 5}` → AI-drafted multiple-choice questions, in the same shape the quiz builder's manual
  question editor already uses (nothing is persisted — the teacher still has to review/edit and click "Save Quiz")
- `POST /api/v1/knowledge/upload` — multipart (`file` + form fields `subject`, `gradeLevel`, and optional
  `chapter`/`topic`/`curriculum`/`source`) upload of a `.txt` or `.pdf` curriculum document, proxied through to
  the Python ingestion pipeline. Used by the Dashboard's "+ Upload Material" page

Internal, service-to-service endpoint (not auth-gated by JWT; requires the `X-Internal-Api-Key` header instead —
see "Guardrails, rate limiting, and auditing" below):
- `POST /internal/v1/audit-events` — called by the Python AI engine to persist audit metadata for guarded requests

### Running Java tests

```bash
JAVA_HOME=/opt/homebrew/opt/openjdk@21 ./mvnw test
```

The DB connectivity test (`DatabaseConnectivityTest`) uses Testcontainers to spin up an ephemeral PostgreSQL
container — it needs Docker running, but not `docker compose up` beforehand.

**Note for Rancher Desktop users:** Testcontainers' Docker client auto-detection doesn't always negotiate correctly
against Rancher Desktop's socket/API version, and Ryuk (the container cleanup sidecar) can fail to mount the socket.
If `./mvnw test` fails with a Docker client/API version error or a Ryuk container-launch error, run instead:

```bash
DOCKER_HOST="unix://$HOME/.rd/docker.sock" TESTCONTAINERS_RYUK_DISABLED=true \
  JAVA_HOME=/opt/homebrew/opt/openjdk@21 ./mvnw -DargLine="-Dapi.version=1.41" test
```

(Disabling Ryuk means test containers won't be auto-pruned after the JVM exits — fine for local dev, not needed on
standard Docker Desktop or most CI runners, where plain `./mvnw test` should just work.)

## Running the Python AI engine

```bash
cd python
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health endpoints: `GET /health` and `GET /api/v1/health`.

AI endpoints:
- `POST /api/v1/teacher/explain` — `{"question": "...", "grade_level": "Grade 5", "subject": "Math"}`. Runs a
  LangGraph workflow that first retrieves any matching approved curriculum content (grade/subject-filtered) from
  ChromaDB, then asks the LLM to explain the concept — citing sources when grounded, answering normally when
  nothing relevant has been ingested yet.
- `POST /api/v1/knowledge/upload` — multipart upload (`file` + form fields `subject`, `grade_level`, and optional
  `chapter`/`topic`/`curriculum`/`source`) of a `.txt` or `.pdf` document. Runs the ingestion pipeline (extract →
  clean → chunk → embed → persist to ChromaDB) and returns `{document_id, chunk_count, ...}`.
- `POST /api/v1/assistant/ask` — `{"message": "...", "grade_level": "Grade 5", "subject": "Math",
  "conversation_id": "..."}`. Classifies intent (explain a concept / generate a quiz / unsupported) and routes to
  the matching agent. Omit `conversation_id` to start a new conversation; the response echoes it back — pass it
  on the next call to continue the same conversation with memory of earlier turns (persisted via a LangGraph
  SQLite checkpointer, so it survives an engine restart).
- `POST /api/v1/quiz/generate` — `{"topic": "...", "grade_level": "...", "subject": "...", "question_count": 5}`.
  Generates a multiple-choice quiz via the Quiz Management **MCP server** (`python/mcp_servers/quiz_management_server.py`)
  — the Quiz Agent is called over the Model Context Protocol, not a direct Python import.
- `POST /api/v1/quiz/evaluate` — `{"questions": [...], "submitted_answers": [...], "grade_level": "..."}`. Scores
  the answers deterministically (also via the MCP server), generates feedback for wrong answers, and recommends
  related curriculum content to review (reusing the RAG Agent).

All four require a real provider API key for the AI-dependent step (LLM for `/teacher/explain`, `/assistant/ask`,
`/quiz/generate`; embeddings for `/knowledge/upload` and any RAG-grounded step) — without one, they fail cleanly
with a `500`/`503` (no leaked internals) rather than silently returning fake data. `/quiz/evaluate` is the
exception: if every answer is correct, no LLM call happens at all and it succeeds with no key configured.

### LLM provider configuration

The Teacher Agent's LLM is entirely env-driven via `LLM_PROVIDER`/`LLM_MODEL` (and optionally
`LLM_FALLBACK_PROVIDER`/`LLM_FALLBACK_MODEL`) — switching between Anthropic, OpenAI, and Gemini never requires a
code change. Set the matching API key:

| `LLM_PROVIDER` | Required env var |
|---|---|
| `anthropic` (default) | `ANTHROPIC_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `google_genai` | `GOOGLE_API_KEY` |

Defaults to `anthropic` / `claude-sonnet-5`. See `.env.example` for all LLM-related variables.

### RAG / ChromaDB configuration

Embeddings use a **separate** provider setting from the chat LLM, because Anthropic has no embeddings API:

| `EMBEDDING_PROVIDER` | Required env var |
|---|---|
| `openai` (default) | `OPENAI_API_KEY` |
| `google_genai` | `GOOGLE_API_KEY` |

So the default configuration (Claude for generation, OpenAI for embeddings) needs **both** `ANTHROPIC_API_KEY` and
`OPENAI_API_KEY` set to fully exercise `/teacher/explain` with real grounding.

ChromaDB: set `CHROMA_HOST`/`CHROMA_PORT` to point at a running Chroma server (the `chromadb` Docker Compose
service does this automatically). If `CHROMA_HOST` is unset, the engine falls back to an embedded, disk-persisted
Chroma instance at `CHROMA_PERSIST_DIRECTORY` (default `./chroma_data`) — fine for simple local dev without Docker,
but keep in mind it's a different store than the one Docker Compose uses.

### Agentic workflows / MCP configuration

- `CHECKPOINT_DB_PATH` (default `./checkpoints.db`) — where the LangGraph SQLite checkpointer persists conversation
  state for `/assistant/ask`. Opened once at app startup and kept open for the process lifetime.
- `QUIZ_DEFAULT_QUESTION_COUNT` (default `5`) — used when `/assistant/ask` routes to quiz generation (which has no
  `question_count` field, unlike the direct `/quiz/generate` endpoint).
- The Quiz Management MCP server is spawned as a subprocess per tool call (`python -m
  mcp_servers.quiz_management_server`, stdio transport) using the same Python interpreter running the main engine
  process (`sys.executable`) — no separate install or container needed, but each call pays Python startup/import
  cost. Acceptable for this phase; revisit (persistent server process, or streamable-HTTP transport) if latency
  matters in production.

### Guardrails, rate limiting, and auditing (Phase 5)

Every request to `/teacher`, `/assistant`, `/quiz`, and `/knowledge` passes through deterministic, regex/keyword-
based guardrails before and after the LLM call — no guardrail in this phase makes its own LLM call (see
`ARCHITECTURE_DECISIONS.md` AD-28):

- **Input guardrails** (`app/quality/guardrails/input_guardrails.py`) block empty/overly-long input, prompt
  injection attempts, and inappropriate content; they *warn* (don't block) on detected PII, since a student typing
  their own contact info is ordinary, harmless input.
- **Output guardrails** (`app/quality/guardrails/output_guardrails.py`) block harmful content and PII appearing in
  a *generated* response, verify that every citation the model attaches actually corresponds to a retrieved
  document, and warn when the estimated reading level drifts far from the requested grade.
- A blocked request short-circuits the LangGraph workflow before any LLM/embeddings call happens — `teacher_graph`
  and `assistant_graph` both route `input_guardrail → {blocked → safe response, continue → ... → output_guardrail}`.

**Rate limiting**: one shared sliding-window budget per client IP across all four guarded route groups combined
(not per-route). Configure via:
- `RATE_LIMIT_MAX_REQUESTS` (default `20`)
- `RATE_LIMIT_WINDOW_SECONDS` (default `60`)

**Audit persistence**: the Python engine POSTs a metadata-only `AuditEvent` (agent/workflow name, model, prompt
version, tool invocations, retrieved document IDs, guardrail decisions, response status, duration — never raw
request/response text) to the Java app's `POST /internal/v1/audit-events` after every guarded request. The call is
fire-and-forget (logged as a warning on failure, never blocks the user-facing response) and authenticated with a
shared secret:
- `JAVA_BACKEND_BASE_URL` (default `http://localhost:8080`)
- `INTERNAL_API_KEY` — must match the Java side's `internal-api.key` (`application.yml`) exactly
- `AUDIT_ENABLED` (default `true`)

Currently wired into `/teacher/explain` only — see `DEVELOPMENT_STATUS.md` for why the remaining three endpoints
aren't yet instrumented (mechanical repetition of the same pattern, cut from this phase's scope).

### Evaluation framework (Phase 5)

Deterministic evaluators run against version-controlled JSON datasets in `python/evaluation_datasets/`:

```bash
cd python
source .venv/bin/activate
python scripts/run_evaluations.py
```

This runs the guardrail evaluator (`guardrail_eval_v1.json` — prompt injection, inappropriate content, benign
academic edge cases like "biological sex," PII warn-not-block, empty input) and the retrieval evaluator
(`retrieval_eval_v1.json` — context precision/recall and grade-level isolation against a small self-contained
corpus), prints a pass/fail report per case, and exits non-zero on any failure — suitable for gating CI (Phase 7).

A third evaluator, agent routing accuracy (`intent_routing_eval_v1.json`), genuinely needs a real LLM call and is
**not** run by the script above — it's a `live_llm`-marked pytest test instead:

```bash
ANTHROPIC_API_KEY=... pytest -m live_llm tests/integration/test_routing_evaluation_live.py -v
```

RAGAS-style LLM-judge metrics (faithfulness, answer relevance) are deliberately **not** integrated — see
`ARCHITECTURE_DECISIONS.md` AD-28 and `DEVELOPMENT_STATUS.md` for why.

### Running Python tests

```bash
cd python
source .venv/bin/activate
pytest tests/ -v
```

All unit/integration tests use mocked/fake LLM objects and never make a real API call, so they run without any
API key configured. A separate live smoke test (`tests/integration/test_teacher_live.py`, marked `live_llm`) hits
the real provider and is **skipped automatically** unless the matching API key is set — run it explicitly with:

```bash
ANTHROPIC_API_KEY=... pytest -m live_llm tests/integration/test_teacher_live.py -v
```

A few tests (`test_mcp_client.py`, `test_quiz_management_client.py`) spawn the real Quiz Management MCP server as
a subprocess over stdio — not a mock — but only exercise the LLM-free `evaluate_assignment` path (deterministic
scoring with no wrong answers), so they still run without any API key.

## Running the frontend

```bash
cd frontend
cp .env.example .env   # VITE_API_BASE_URL, defaults to http://localhost:8080/api/v1
npm install
npm run dev
```

Open http://localhost:5173 — register a teacher account, log in, and create a quiz (title, subject, grade level
1–12, and one or more multiple-choice questions). The JWT is stored in `localStorage`; all quiz requests are scoped
to the signed-in teacher by the backend (one teacher can never see another's quizzes).

## Running everything with Docker Compose

```bash
cp .env.example .env   # adjust values if needed
docker compose up -d --build
```

This starts `postgres`, `chromadb`, `jaeger`, `prometheus`, `grafana`, `ai-engine`, `java-app`, and `frontend`
(roughly that dependency order, gated on health checks where defined — the observability services have no
`depends_on` relationship with the app services in either direction; see "Observability" below). Once everything
is healthy:

```bash
curl http://localhost:8080/api/v1/health
curl http://localhost:8080/api/v1/health/ai-engine   # Java -> Python over REST
curl http://localhost:8080/actuator/health           # includes DB status
curl http://localhost:8000/health                    # Python directly
open http://localhost:5173                           # frontend (nginx-served production build)

# upload a textbook excerpt, then ask about it (needs OPENAI_API_KEY + ANTHROPIC_API_KEY set first)
curl -F "file=@fractions.txt" -F subject=Math -F "grade_level=Grade 5" http://localhost:8000/api/v1/knowledge/upload

# score a quiz — works even with no API key configured, since all-correct scoring needs no LLM call
curl -X POST http://localhost:8000/api/v1/quiz/evaluate -H "Content-Type: application/json" -d '{
  "questions": [{"question_text": "2+2?", "options": ["3","4"], "correct_option_index": 1}],
  "submitted_answers": [1], "grade_level": "Grade 3"}'
```

To exercise the AI endpoints, set real API keys before starting the stack (`ANTHROPIC_API_KEY` for generation,
`OPENAI_API_KEY` for embeddings — see "RAG / ChromaDB configuration" above) — otherwise `/teacher/explain`,
`/knowledge/upload`, `/assistant/ask`, and `/quiz/generate` will correctly fail with a `503`/`500` rather than
returning fake data.

Tear down with `docker compose down` (add `-v` to also drop the Postgres/Chroma/uploaded-document/checkpoint/
Prometheus/Grafana volumes).

### Observability (Phase 6)

Three services get added to the Compose stack purely for observability — neither `ai-engine` nor `java-app`
depends on them to boot or serve requests (tracing/metrics export is fire-and-forget, same rule as audit
persistence — see `ARCHITECTURE_DECISIONS.md` AD-37):

- **Jaeger** — trace UI at http://localhost:16686. Both services export OpenTelemetry traces directly to it (no
  separate collector — AD-35). Pick a service in the UI (`ai-school-teacher-agent` for Java,
  `ai-school-teacher-ai-engine` for Python) and look at recent traces; a request to `/teacher/explain` shows up as
  a single trace spanning both services (Java's server span → its RestClient call to Python → Python's server
  span → its manual `teacher_graph.invoke` span → its httpx call to Java's audit endpoint → Java's audit server
  span), even without any LLM call ever happening.
- **Prometheus** — http://localhost:9090. Check **Status → Targets** to confirm both `java-app` (scraping
  `/actuator/prometheus`) and `ai-engine` (scraping `/metrics`) show as `UP`.
- **Grafana** — http://localhost:3001 (anonymous viewer access enabled by default for local dev — see
  `GF_AUTH_ANONYMOUS_ENABLED` in `docker-compose.yml`; sign in as `admin`/`GF_SECURITY_ADMIN_PASSWORD` to edit).
  Prometheus and Jaeger are pre-provisioned as datasources, and a starter dashboard ("AI School Teacher Agent -
  Overview") is pre-provisioned with request rate, latency, guardrail blocks, rate-limit rejections, and audit
  event delivery, for both services.

Log/trace correlation: every log line tied to a request now carries `traceId`/`spanId` (Java: logback JSON output;
Python: structlog JSON output) — `docker compose logs ai-engine java-app | grep <traceId>` finds every log line
across both services for one request, even without a log aggregation backend (not built this phase — see
`DEVELOPMENT_STATUS.md`).

## Project status

Phase 1 (Foundation), Phase 2 (AI Foundation), Phase 3 (RAG), Phase 4 (Agentic Workflows — Quiz/Evaluation/
Recommendation/Intent-Classifier agents, conditional LangGraph routing, conversation memory via checkpointing, and
an MCP server for quiz tools), Phase 5 (Safety and Quality — deterministic input/output guardrails, rate limiting,
cross-service audit persistence, and a deterministic evaluation framework), and Phase 6 (Observability —
distributed tracing via OpenTelemetry/Jaeger, Prometheus metrics, log/trace correlation, and a provisioned Grafana
dashboard) are complete. See [`DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) for the full breakdown of what's
implemented vs. what's intentionally stubbed out for later phases (CI/CD, production hardening) and what's
deliberately scoped down within each phase (e.g. RAGAS is not integrated, audit persistence is only wired into
`/teacher/explain`, there's no centralized log aggregation, and trace sampling is at 100% — fine for this
project's traffic volume, not a production setting).

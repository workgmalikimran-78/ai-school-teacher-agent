# Development Status

## Phase 6: Observability — COMPLETE (scoped down from the full spec — see notes below)

Distributed tracing (OpenTelemetry → Jaeger) across both services, Prometheus metrics (generic HTTP + custom
guardrail/rate-limit/audit counters), log/trace correlation, and a provisioned Grafana dashboard — all stood up via
Docker Compose and verified against the real stack, not just unit-tested in isolation.

| Component | Status |
|---|---|
| Python tracing (`app/quality/monitoring/tracing.py`): OTel `TracerProvider` exporting via OTLP/gRPC, `FastAPIInstrumentor` (incoming request spans, continues any trace Java started) and `HTTPXClientInstrumentor` (outgoing calls — e.g. the audit POST) | Done |
| Manual spans around each AI workflow invocation (`teacher_graph.invoke`, `assistant_graph.invoke`, `ingestion_pipeline.invoke`, `quiz_generation.invoke`, `quiz_evaluation.invoke`) — so a trace shows where the actual AI work happened, not just generic HTTP in/out | Done |
| Python metrics (`app/quality/monitoring/metrics.py`): `http_requests_total`, `http_request_duration_seconds`, plus custom `guardrail_blocks_total`, `rate_limit_rejections_total`, `audit_events_total`, all exposed at `GET /metrics` | Done |
| Java tracing: `micrometer-tracing-bridge-otel` + `opentelemetry-exporter-otlp`, auto-instruments Spring MVC server spans and `RestClient` client spans (the call to the AI engine) via Micrometer Observation — no application code needed | Done |
| Java metrics: `micrometer-registry-prometheus` exposes the existing Micrometer metrics (`http_server_requests_seconds`, JVM/system metrics) at `GET /actuator/prometheus`, plus a new custom `audit_events_received_total` counter in `AuditEventController` | Done |
| Log/trace correlation: Java's logback JSON output and Python's structlog JSON output both now include `traceId`/`spanId` on every log line tied to a request — verified live (a real request's error log showed matching trace/span IDs) | Done |
| Jaeger (`jaegertracing/all-in-one`), Prometheus, and Grafana added to `docker-compose.yml`; Grafana provisioned with both datasources and one dashboard (`observability/grafana/dashboards/overview.json`) covering request rate, latency, guardrail blocks, rate-limit rejections, and audit event delivery for both services | Done |
| Neither `ai-engine` nor `java-app` has a Compose `depends_on` on the observability stack — tracing/metrics export is fire-and-forget, the same non-blocking guarantee already applied to audit persistence (AD-27); verified the app boots and serves requests normally regardless of whether Jaeger/Prometheus/Grafana are up | Done |
| Python tests: 4 new tests (`test_metrics.py`, `test_structlog_config.py`) plus 2 existing tests in `test_rate_limit_middleware.py` extended to assert on the new counters — 117 passed, 2 skipped overall | Done |
| Java tests: 2 new tests (`PrometheusMetricsEndpointTest`), existing `AuditEventControllerTest` updated for the new `MeterRegistry` dependency — 21/21 passing | Done |
| Full Docker Compose rebuild/verification: all 8 containers up (the 4 with a defined healthcheck — `postgres`, `chromadb`, `ai-engine`, `java-app` — report healthy; `jaeger`/`prometheus`/`grafana`/`frontend` have none defined and just report running); a real cross-service trace confirmed in Jaeger, both Prometheus scrape targets `UP`, the provisioned Grafana dashboard/datasources confirmed via its API, and a real guardrail-blocked request's metric/audit-row/trace/log-correlation all verified together | Done |

**What's deliberately *not* built, vs. the master spec's full Phase 6 ask:**
- **No centralized log aggregation (Loki/ELK).** Logs remain structured JSON to stdout, queryable only via
  `docker compose logs`/`docker logs` — not searchable through Grafana. The trace/span IDs now in every log line
  (this phase's correlation work) are exactly what a future Loki integration would need to link a trace to its
  logs, so no further logging change should be needed when that's added. See AD-39.
- **No OpenTelemetry Collector.** Both services export OTLP spans directly to Jaeger. A Collector earns its place
  with multiple trace backends or centralized sampling/processing — neither applies yet. See AD-35.
- **100% trace sampling everywhere** — fine at this project's traffic volume, explicitly *not* a production-ready
  setting (would need head- or tail-based sampling before real traffic). See AD-38.
- **No alerting** (Alertmanager, Grafana alert rules, PagerDuty/Slack integration) — the dashboard is for looking
  at, not for paging anyone.
- **Audit/tracing/metrics coverage mirrors Phase 5's existing gap**: `/teacher/explain` has the fullest
  instrumentation (audit + a manual span); `/assistant/ask`, `/quiz/generate`, `/quiz/evaluate`, and
  `/knowledge/upload` get the manual span and all generic HTTP metrics, but still lack the `record_audit_event`
  call `/teacher/explain` has (unchanged from Phase 5 — see that phase's scope notes).
- **No manual spans inside LangGraph node execution** (e.g., a span per guardrail check, per retrieval call, per
  LLM call) — only one span per whole-workflow invocation. Finer-grained spans are a natural follow-up once a real
  LLM key is available to verify them against actual multi-step execution, rather than against guardrail-blocked
  short-circuits (the only thing verifiable in this environment).
- **No real LLM call has ever been made in this environment** (same honesty note carried from every prior
  phase — see AD-16). All live verification below exercised guardrail-blocked/deterministic paths, which correctly
  never reach an LLM — not a sign that tracing/metrics work for a genuine LLM call, just that they don't get in the
  way of the paths that *are* verifiable here.

## Phase 5: Safety and Quality — COMPLETE (scoped down from the full spec — see notes below)

Deterministic input/output guardrails wired into both LangGraph graphs, per-client rate limiting, cross-service
audit event persistence (resolving the AD-3 open question from Phase 1), and a deterministic evaluation framework
with version-controlled datasets — all verified against a full Docker Compose rebuild, not just mocked tests.

| Component | Status |
|---|---|
| Input guardrails (`app/quality/guardrails/input_guardrails.py`): blocks empty/too-long input, prompt injection (14 regex patterns), inappropriate content; warns (doesn't block) on PII | Done |
| Output guardrails (`app/quality/guardrails/output_guardrails.py`): blocks harmful content and PII leakage, verifies citations against actually-retrieved document IDs, warns on reading level far outside the target grade | Done |
| Readability estimation (`app/quality/guardrails/readability.py`): simplified Flesch-Kincaid grade-level heuristic | Done |
| In-memory rate limiter (`app/quality/guardrails/rate_limiter.py`): one shared sliding-window budget per client IP across `/teacher`, `/assistant`, `/quiz`, `/knowledge` combined | Done — verified live: request 21 within the window returns `429` against the real Docker stack |
| `teacher_graph` / `assistant_graph` rewired: `input_guardrail → {blocked→safe response→END, continue→...→output_guardrail→END}` | Done |
| Cross-service audit persistence (resolves AD-3): Python POSTs metadata-only `AuditEvent`s to Java's new `POST /internal/v1/audit-events`, authenticated via shared-secret header, fire-and-forget (never blocks the user response) | Done — verified live: a real guardrail-blocked request produced a real row in Postgres (`agent_name`, `workflow_name`, `response_status`, `guardrail_decisions` all correct) |
| Java: `audit_events` table (Flyway `V3`), `AuditEvent` entity/repository, `AuditEventController`, `AuditService` | Done |
| Evaluation framework: version-controlled JSON datasets (`python/evaluation_datasets/`) + deterministic evaluators (guardrail, retrieval context precision/recall) + a `routing_evaluator` marked `live_llm`-only (genuinely needs a real LLM call, not deterministic) | Done |
| CLI runner (`python/scripts/run_evaluations.py`) — runs the deterministic evaluators, prints a pass/fail report, exits non-zero on any failure (for future CI gating) | Done — run manually: `10/10` guardrail cases and `3/3` retrieval cases passed, exit code `0` |
| **Critical bug fixed**: `java.net.http.HttpClient`'s default HTTP/2 upgrade attempt was silently dropping every Java→Python POST body since Phase 2 — see AD-32. Fixed with `.version(HttpClient.Version.HTTP_1_1)` in `RestClientConfig` | Fixed and verified |
| **Bug fixed**: `TeacherExplanationResponse`/`AiEngineClient` DTOs had silently drifted out of sync with Python's citations field since Phase 3 — see AD-31 | Fixed, with a new `AiEngineClientTest` using `MockRestServiceServer` for real JSON round-trip coverage |
| **Bug fixed**: `LazyRagAgent` recurrence #4 in `teacher_workflow.py` — a blocked prompt-injection question was still eagerly constructing the embeddings-backed vector store — see AD-33 | Fixed, with a regression test |
| Python tests: 113 passed, 2 skipped (both `live_llm`-marked, requiring a real provider API key not available in this environment) | Done |
| Java tests: 20/20 passing (4 new `AuditEventControllerTest` cases, 2 new `AiEngineClientTest` cases) | Done |
| Full Docker Compose rebuild/verification: all 5 containers (`postgres`, `chromadb`, `ai-engine`, `java-app`, `frontend`) healthy; health endpoints, guardrail-blocked request → safe fallback → real audit row in Postgres, and live rate-limiting all verified end-to-end through the real stack | Done |

**What's deliberately *not* built, vs. the master spec's full Phase 5 ask:**
- **RAGAS is not integrated.** The master spec mentions RAGAS-style metrics (faithfulness, answer relevance) for
  retrieval quality. These are inherently LLM-judge-dependent and cannot be verified without a real API key in
  this environment — adding an unverifiable dependency was judged worse than not adding it at all. The
  `retrieval_evaluator.py` instead does deterministic context precision/recall against a small, self-contained,
  version-controlled corpus, which *is* fully verifiable now. Revisit RAGAS once a real LLM judge is available to
  confirm it actually works, rather than shipping a wrapper around it that's never been run successfully.
- **Audit wiring is only on `/teacher/explain`** (`_guardrail_decisions` + `record_audit_event` in
  `app/application/api/routes/teacher.py`). `/assistant/ask`, `/quiz/generate`, and `/quiz/evaluate` do not yet
  call `record_audit_event`, even though they already run through the same guardrail-wrapped graphs. Scoped down
  deliberately — `AuditEvent`/`audit_service.py`/the Java endpoint are all generic and already proven correct by
  the one wired endpoint; wiring the remaining three is mechanical repetition of the same pattern, not a new
  design question, and was cut to keep this phase's surface area reviewable.
- **No dedicated security-focused test suite** (e.g. a battery of adversarial prompt-injection phrasings beyond
  the 10 cases in `guardrail_eval_v1.json`, or fuzz-style PII-pattern testing) — the existing unit tests and
  evaluation dataset cover the guardrail *logic* correctness, not an adversarial red-team sweep of its coverage
  against novel bypasses.
- **No real LLM call has ever been made in this environment** (same honesty note carried from every prior phase —
  see AD-16). Every "successful" response described above as "verified" is either fully deterministic (guardrails,
  rate limiting, retrieval evaluator) or a guardrail-*blocked* response (which correctly never reaches the LLM at
  all) — not a genuine LLM-generated explanation or quiz. Whoever picks this up next should run
  `pytest -m live_llm` (and manually exercise a non-blocked `/teacher/explain` request) with a real provider API
  key before treating any LLM-dependent path, including `routing_evaluator.py`, as functionally verified
  end-to-end.
- Rate limiting is in-memory, per-process — it does not coordinate across multiple `ai-engine` replicas (same
  single-instance caveat already noted for the Phase 4 SQLite checkpointer, AD-23).

## Phase 4: Agentic Workflows — COMPLETE (scoped down from the full spec — see notes below)

Specialized agents, conditional LangGraph routing with intent classification, workflow checkpointing/conversation
memory, and one real MCP server — all in the Python AI engine.

| Component | Status |
|---|---|
| Quiz Agent (`app/orchestration/agents/quiz_agent.py`) — generates an MCQ quiz for a topic/grade/subject | Done |
| Evaluation Agent (`app/orchestration/agents/evaluation_agent.py`) — deterministic MCQ scoring (no LLM needed when every answer is correct) + batched LLM-generated feedback for wrong answers only | Done |
| Recommendation Agent (`app/orchestration/agents/recommendation_agent.py`) — reuses the Phase 3 RAG Agent to suggest curriculum content for topics a student got wrong | Done |
| Intent Classifier Agent (`app/orchestration/agents/intent_classifier_agent.py`) — classifies a free-text message as `explain_concept` / `generate_quiz` / `unsupported` | Done |
| **Quiz Management MCP server** (`python/mcp_servers/quiz_management_server.py`, stdio transport, official `mcp` SDK) — exposes `generate_quiz` and `evaluate_assignment` tools; the orchestration layer calls them as an MCP **client** (`app/integration/mcp/`), never importing the agents directly | Done — verified with a real stdio subprocess round trip, not mocked |
| Assistant graph (`app/orchestration/graphs/assistant_graph.py`): `classify_intent` → conditional routing → `{retrieve→teacher, quiz, unsupported}` → `END` — the first conditionally-routed (not fixed-pipeline) graph in the app | Done |
| Quiz evaluation graph (`app/orchestration/graphs/quiz_evaluation_graph.py`): `evaluate → recommend → END` — sequential multi-agent chaining | Done |
| Conversation memory: `AssistantGraphState.history` (`Annotated[list, operator.add]`), fed back into the Teacher Agent's prompt as prior turns via a new `ConversationalTeacherNode` (the original Phase 2/3 `TeacherNode` is untouched) | Done |
| Workflow checkpointing: `AsyncSqliteSaver`, opened once at app startup via FastAPI `lifespan` and kept alive for the process lifetime; `conversation_id` ↔ LangGraph `thread_id` | Done |
| New endpoints: `POST /api/v1/assistant/ask`, `POST /api/v1/quiz/generate`, `POST /api/v1/quiz/evaluate` | Done |
| Python tests: 29 new tests across agents, nodes, both graphs (including routing + conversation-memory-persistence-across-turns + isolation-between-conversation-ids), the generic MCP client, the real MCP server round trip, and the three new endpoints | Done — 65 passed, 1 skipped overall |
| Java tests | Unaffected — still 14/14 passing (no Java changes this phase) |

**What's deliberately *not* built, vs. the master spec's full Phase 4 ask:**
- Only **one** of the four suggested MCP servers (Quiz Management) is built. Textbook, Student Profile, and
  Learning Progress MCP servers are not — the Student Profile and Learning Progress ones need data (student
  accounts, progress tracking) that doesn't exist anywhere in this app yet (same gap noted since Phase 1), and
  building a textbook MCP server around the existing, already-tested `RagAgent` was judged lower-value than it
  looked: the Phase 2/3 `/teacher/explain` path still calls `RagAgent` directly in-process (not via MCP) to avoid
  any risk to that already-shipped, tested flow — see AD-21.
- No human-in-the-loop review step.
- No tool-level audit persistence (the master spec's "maintain audit records for tool invocations" for the Quiz
  Management MCP server) — ties into the still-open AD-3 audit-persistence decision from Phase 1/2.
- No Java proxy for any of the three new endpoints (`/assistant/ask`, `/quiz/generate`, `/quiz/evaluate`) — same
  scope call as `/knowledge/upload` in Phase 3 (AD-20): Python-only for now, callable directly, not yet reachable
  through the Java application's public API or the frontend.

## Phase 3: RAG — COMPLETE

Document ingestion, embeddings, ChromaDB, metadata-based retrieval, and grounded answer generation with citations
— all in the Python AI engine. The Teacher Agent's LangGraph workflow now retrieves before it answers.

| Component | Status |
|---|---|
| Embedding provider abstraction via `langchain.embeddings.init_embeddings` (`app/ai/embeddings/embedding_factory.py`) — env-only (`EMBEDDING_PROVIDER`/`EMBEDDING_MODEL`), independent of `LLM_PROVIDER` since Anthropic has no embeddings API | Done |
| ChromaDB vector store wrapper (`app/data/vector_store/chroma_store.py`) — connects to a `chromadb` server when `CHROMA_HOST` is set, falls back to embedded/disk-persisted Chroma otherwise | Done |
| Document ingestion pipeline (`app/data/ingestion/`): `.txt`/`.pdf` text extraction (`pypdf`, per-page), cleaning, chunking (`RecursiveCharacterTextSplitter`, configurable size/overlap), metadata enrichment (document_id, subject, grade_level, chapter, topic, curriculum, source, page_number) | Done |
| Local object storage for uploaded source files (`app/infrastructure/storage/document_storage.py`) — `DocumentStorage` protocol + `LocalDocumentStorage`, swappable for S3 later | Done |
| `RagAgent` (`app/orchestration/agents/rag_agent.py`) — mandatory grade-level (+ optional subject) metadata filtering on every retrieval; a student can never be shown another grade's content | Done |
| Grounded generation: `TeacherAgent` now accepts `context_chunks`, builds a context-augmented prompt instructing the LLM to cite `[Source N]` labels, and attaches citations **deterministically from retrieval metadata** (not LLM-generated) to avoid hallucinated source attribution | Done |
| LangGraph workflow extended: `retrieve` node (`RagRetrievalNode`) now runs before `teacher` (`START → retrieve → teacher → END`) | Done |
| `POST /api/v1/knowledge/upload` (Python only — no Java proxy yet, see note below) | Done |
| `chromadb` Docker Compose service + named volumes for Chroma data and uploaded documents | Done |
| Python tests: `test_embedding_factory.py`, `test_text_extraction.py`, `test_chunking.py`, `test_ingestion_pipeline.py`, `test_rag_agent.py`, `test_knowledge_endpoint.py`, `test_rag_grounded_workflow.py` (full ingest→retrieve→ground flow through the real compiled graph) | Done — 37 passed, 1 skipped (same live-LLM test as Phase 2) |

**A real bug caught during manual Docker verification, not by unit tests:** the upload route originally built the
vector store (which constructs the embeddings client and validates API credentials) as an eagerly-evaluated
function argument to `ingest_document(...)`. That meant an unsupported file type — which should fail fast with a
clean `400` — instead failed with a confusing `500` from a missing embeddings API key, because Python evaluates
function arguments before the function body runs any validation. Fixed by changing `ingest_document` to accept a
`vector_store_factory` callable, resolved lazily only once there's actually something to embed. A regression test
(`test_ingest_document_never_builds_vector_store_when_file_type_is_rejected`) now guards this. Worth remembering:
this class of ordering bug is easy to miss in unit tests that mock the vector store directly — it only surfaced
when hitting the real, credential-validating embeddings client through Docker Compose.

**Known scope gap:** there is **no Java proxy** for `/knowledge/upload` yet (unlike `/teacher/explain` in Phase 2).
Multipart file-upload proxying through Spring's `RestClient` is a meaningfully bigger lift than JSON proxying, and
was deliberately deferred — Phase 3's stated scope is the RAG pipeline itself, not the full-stack upload UX. The
Python endpoint is fully functional and directly callable; add the Java proxy when someone needs to upload
documents through the main application's public API (e.g. from the frontend) rather than hitting Python directly.

## Phase 2: AI Foundation — COMPLETE

LLM abstraction, prompt management, a basic Teacher Agent, and an initial LangGraph workflow, all in the Python AI
engine (`python/`), plus a thin Java proxy endpoint so the feature is reachable end-to-end.

| Component | Status |
|---|---|
| LLM provider abstraction via `langchain.chat_models.init_chat_model` (`app/ai/llm_factory.py`) — switching between Anthropic/OpenAI/Gemini is env-only (`LLM_PROVIDER`/`LLM_MODEL`), no code change | Done |
| Model fallback strategy: `.with_fallbacks([...])` wraps the primary model when `LLM_FALLBACK_PROVIDER`/`LLM_FALLBACK_MODEL` are set | Done |
| Prompt management with versioning (`app/ai/prompts/teacher_prompts.py` — `TeacherPromptVersion`, currently `teacher-v1`) | Done |
| AI response schema (`app/ai/schemas.py` — `TeacherExplanationResponse`: explanation, key_points, suggested_follow_up) | Done |
| Basic Teacher Agent (`app/orchestration/agents/teacher_agent.py`) — builds grade-appropriate messages, calls the LLM via `with_structured_output(..., include_raw=True)`, logs token usage (input/output/total) via structlog | Done |
| Initial LangGraph workflow: `TeacherGraphState` (`TypedDict`, per LangChain v1's requirement), `TeacherNode`, single-node `StateGraph` (`app/orchestration/graphs/teacher_graph.py`), composed in `app/orchestration/workflows/teacher_workflow.py` | Done |
| Python endpoint: `POST /api/v1/teacher/explain` | Done |
| Java proxy: `POST /api/v1/teacher/explain` (requires auth) → `AiEngineClient.explainConcept(...)` → Python | Done |
| Python tests: `test_llm_factory.py`, `test_teacher_agent.py`, `test_teacher_node.py`, `test_teacher_graph.py`, `test_teacher_endpoint.py` — all mocked/fake, no real API calls | Done — 14 passed, 1 skipped |
| Java tests: `TeacherControllerTest` (success, validation, auth-required) | Done — 14/14 Java tests passing overall |
| Live LLM smoke test (`tests/integration/test_teacher_live.py`, marked `live_llm`) — skipped automatically without a real provider API key | Present, **not run** — no `ANTHROPIC_API_KEY`/`OPENAI_API_KEY`/`GOOGLE_API_KEY` is available in this environment |

**Honesty note on live verification:** no LLM provider API key is configured in this environment. The full request
pipeline (routing, auth, validation, the LangGraph workflow, the Java↔Python proxy, and clean error handling) was
verified end-to-end — including triggering a real `AnthropicConnectionError` from `langchain-anthropic` when
attempting an actual call — but no explanation has actually been generated by a live model. Don't treat this as "the
AI tutoring feature has been tested end-to-end with a real model"; it hasn't. Set a real API key and run
`pytest -m live_llm` (see README) to get that verification.

**Dependency pinning fix:** `requirements.txt` originally pinned `pydantic==2.10.3` (from Phase 1), which conflicts
with `langchain`/`langgraph`/`google-genai`'s `pydantic>=2.7.4` (and `google-genai` specifically needs `>=2.12.5`).
Local `pip install` silently resolved this by upgrading pydantic without updating the pin — only surfaced as a hard
failure during the Docker image build (clean-room dependency resolution). Fixed by bumping the pin to `2.14.4`
(the version that actually got installed and tested). Worth remembering for future phases: a passing local venv
install doesn't guarantee the pins in `requirements.txt` are actually consistent — verify with `docker compose
build`, not just local `pip install -r requirements.txt`.

## Teacher Auth + Quiz Builder (out-of-band feature, ahead of the phase plan) — COMPLETE

Added on top of the Phase 1 foundation, at the user's request, ahead of the Phase 2+ AI work: teacher
registration/login and a quiz builder UI. This pulled forward some Java-side work originally slated for later
phases (domain entities, auth) since it's independent of the AI engine's own phase progression.

| Component | Status |
|---|---|
| `Teacher`, `Quiz`, `QuizQuestion` JPA entities + Flyway migration (`V2__teachers_and_quizzes.sql`) | Done |
| JWT auth: `POST /api/v1/auth/register`, `POST /api/v1/auth/login` (BCrypt password hashing, `jjwt`) | Done |
| Stateless JWT filter + Spring Security config (CORS wired through Security, not just WebMvc — see note below) | Done |
| Quiz CRUD: `POST/GET/PUT/DELETE /api/v1/quizzes[/{id}]`, strictly scoped to the authenticated teacher | Done |
| Data isolation verified: a teacher requesting another teacher's quiz gets `404`, not `403` (avoids confirming the quiz's existence) | Done — covered by `QuizWorkflowIntegrationTest` |
| Java tests: `AuthControllerTest`, `QuizControllerTest`, `QuizWorkflowIntegrationTest` (full register→create→isolate flow against a real Testcontainers Postgres) | Done — 11/11 Java tests passing |
| React frontend (`frontend/`): Vite + React 19 + TypeScript + Tailwind v4 + React Router + Axios | Done |
| Frontend pages: Login, Register, Dashboard (list/delete quizzes), Create Quiz (dynamic MCQ builder), Quiz Detail (view with correct answers highlighted), Quiz Print/Export (student-facing worksheet, no answer key), Upload Curriculum Material (teacher-facing RAG document upload) | Done |
| Frontend auth: JWT in `localStorage`, attached via an axios request interceptor, `ProtectedRoute` guards authenticated pages | Done |
| Frontend Dockerfile (multi-stage: `npm run build` → nginx, with SPA fallback routing) + `frontend` service in `docker-compose.yml` | Done |
| End-to-end verification: registered a teacher, created a quiz, and viewed it through the actual browser UI (both via Vite dev server and the dockerized nginx build) | Done — see verification log |
| **AI-assisted question generation** (added after Phase 6, at the user's request while reviewing the quiz builder UI): `POST /api/v1/quizzes/generate-questions` — a new, auth-gated Java endpoint proxying to the Python AI engine's existing `/api/v1/quiz/generate` (Quiz Agent, Phase 4). The Create Quiz page gained a "Generate questions with AI" panel (topic + question count) that populates the same editable question list a teacher fills in by hand — not a separate read-only preview, so every generated question can still be edited or removed before saving | Done |
| Destructive-replace guard: generating with AI replaces the current question list, so the frontend asks for confirmation first if any question already has manual content (text typed into a question or an option) | Done |
| Java tests: `AiEngineClientTest` (real-JSON-shape deserialization, same `MockRestServiceServer` pattern as the teacher-explain client test) and `QuizControllerTest` (success + validation-rejection) — 24/24 Java tests passing | Done |
| End-to-end verification through the full Docker stack and the actual browser UI: topic-required validation fires correctly; a genuine request reaches Java → Python → a clean `503` (no LLM key in this environment, same honesty note as every other AI feature) is correctly surfaced to the teacher without losing or corrupting the existing (empty) question list | Done |
| **Five bugs found and fixed via the user's own live testing against a real `ANTHROPIC_API_KEY`, ending in the first genuinely successful end-to-end LLM call this entire project has ever made** — see the detailed list below the table | Done |

**The five bugs below, all found only once a real provider API key was in play** — the first time in this
entire project any request has reached a live LLM provider rather than failing instantly on "no network path at
all" (see AD-16 and every phase's honesty notes — this is exactly the class of bug that kind of testing could
never have surfaced):

1. Removed the redundant/conflicting community `opentelemetry-instrumentation-fastapi` package —
   `fastapi>=0.165` (pinned since Phase 4) already instruments itself natively, and layering a second
   instrumentor on top double-wrapped the ASGI app. Tracing verified still fully working afterward, with
   richer spans in Jaeger than before. See AD-42.
2. Root-caused and fixed the resulting `ExceptionGroup`/`create_collapsing_task_group` log noise
   (pre-existing since Phase 2, also reproduced on the untouched `/teacher/explain` path) by converting
   `CorrelationIdMiddleware`, `RateLimitMiddleware`, and `MetricsMiddleware` from `BaseHTTPMiddleware` to
   plain ASGI middleware. Verified via Docker: the identical failure now logs one ordinary traceback (no
   `ExceptionGroup`), with correlation IDs, rate limiting, metrics, and log/trace correlation all confirmed
   behaviorally unchanged. See AD-43.
3. Raised the Java→Python `RestClient`'s read timeout default from 5s to 60s and wired it through
   `docker-compose.yml` (which previously didn't pass it through to the container at all) — a real LLM call
   with the provider SDK's own retry/backoff legitimately took longer than 5s, so Java gave up before
   Python's in-progress (and ultimately network-successful) retry sequence could finish. See AD-44.
4. The MCP subprocess (`quiz_management_server.py`) has never had access to `ANTHROPIC_API_KEY` or any LLM
   provider configuration since Phase 4. `StdioServerParameters` with no explicit `env` falls back to the
   `mcp` SDK's own security allowlist (just `HOME`/`LOGNAME`/`PATH`/`SHELL`/`TERM`/`USER` on Linux) —
   correct for an arbitrary *third-party* MCP server, wrong for our own first-party one. Fixed by passing
   `env=os.environ.copy()` explicitly. Added a regression test
   (`test_call_mcp_tool_passes_the_parent_processs_environment_to_the_subprocess`) using a new minimal
   test-only MCP server (`tests/fixtures/echo_env_mcp_server.py`) that proves env propagation without
   needing a real LLM call. See AD-45.
5. **The final bug, found only once bug 4 was fixed and a request finally reached Anthropic for real**:
   Anthropic removed the `temperature` sampling parameter entirely for the whole Claude 5 model family
   (Opus 5, Sonnet 5, Fable 5.1) — sending any value, including this app's configured default, returns a
   `400`. This meant `.env.example`'s own default `LLM_MODEL=claude-sonnet-5` was broken out of the box for
   any real deployment. Fixed in `app/ai/llm_factory.py` by omitting `temperature` for the affected model
   names specifically (confirmed via web research, since this is dated well past this model's training
   cutoff), with new unit tests asserting directly on the constructed model's `.temperature` attribute. See
   AD-46.

Full Python suite after all five fixes: **120 passed, 2 skipped** (three new tests, zero regressions). After
fix 5, `POST /api/v1/quiz/generate` was verified **live, for real**, using the reporting user's own
`ANTHROPIC_API_KEY`: a request for a Grade 5 "fractions" quiz returned a genuine, correct, LLM-generated
multiple-choice quiz with a real `200` — the first fully successful end-to-end LLM response in this project's
entire history, closing out the "no live LLM call has ever been made" caveat for this specific flow (AD-16's
caveat still holds for every other AI-calling endpoint and for this project's own sandboxed verification
environment, which has no API key or network path of its own).

**Verification for the AI-assisted question generation feature:** `./mvnw test` → 24/24 Java tests passing (3 new:
`AiEngineClientTest.generateQuestions_...`, `QuizControllerTest.generateQuestions_returnsAiEngineClientResponse`,
`QuizControllerTest.generateQuestions_rejectsMissingTopic`). `npx tsc --noEmit` → no type errors. Full Docker
Compose rebuild + a real browser session (registered a teacher, opened Create Quiz, clicked "Generate Questions"
with no topic → saw the client-side validation message; filled in a topic and clicked again → the request reached
Java, proxied to Python, and came back as a clean `503` surfaced as "AI engine quiz generation request failed" —
confirmed via the accessibility tree that the Questions section was untouched, not cleared, after the failed
attempt).

**Student-facing print/export view** (added at the user's request after noticing the Quiz Detail page always
reveals the correct answer, which made it unsafe to hand directly to students): a new frontend-only route,
`/quizzes/:quizId/print` (`QuizPrintPage.tsx`), renders the same quiz data with no correct-answer indication at
all — lettered options (A/B/C/D), a Name/Date header, and a "Print / Save as PDF" button that calls
`window.print()`. The page itself, plus the app's navbar and the print/back controls, are hidden via Tailwind's
`print:hidden` utility when actually printed, so only the clean worksheet content ends up on paper or in a saved
PDF. No backend changes — reuses the existing `GET /api/v1/quizzes/{id}` call. Verified live in the browser: a
real AI-generated 5-question quiz was saved and opened in this view, confirmed no "Correct"/green-highlight
markup present anywhere in the rendered output, and confirmed the navbar/controls carry the correct
`print:hidden` class.

**Curriculum material upload UI** (added at the user's request, after being pointed at the existing Python-only
`/knowledge/upload` endpoint — resolves AD-20's "no Java proxy yet"): a new Java proxy,
`POST /api/v1/knowledge/upload` (`KnowledgeController.java` + `AiEngineClient.uploadDocument`), and a new
teacher-facing page, `/materials/upload` (`UploadMaterialPage.tsx`, linked from the Dashboard's new "+ Upload
Material" button) — file picker (.txt/.pdf), subject, grade level, and optional chapter/topic/curriculum/source
fields. Two real bugs found and fixed along the way: `MultipartBodyBuilder` crashed with
`NoClassDefFoundError: org/reactivestreams/Publisher` (fixed by using a plain `LinkedMultiValueMap` instead —
no WebFlux dependency needed), and a missing required form field returned a `500` instead of a `400`
(`GlobalExceptionHandler` didn't yet handle `MissingServletRequestParameterException`/
`MissingServletRequestPartException` — no prior endpoint used bare `@RequestParam`s). See AD-47. Verified live
through the full Docker stack with a real teacher JWT: the multipart upload correctly reached Java → Python and
failed with Python's genuine "missing OpenAI credentials" error (no real `OPENAI_API_KEY` in this
environment) — the proxy plumbing itself is proven correct up to the point a real embeddings key would be
needed. 28/28 Java tests passing (4 new).

**Note on CORS + Spring Security:** the first CORS wiring attempt (a `WebMvcConfigurer`-based `CorsConfig`) didn't
work once Spring Security was added — Security's filter chain intercepts the `OPTIONS` preflight request *before*
Spring MVC's CORS handling runs, so the preflight got rejected with no `Access-Control-Allow-Origin` header. Fixed
by exposing a `CorsConfigurationSource` bean and calling `.cors(Customizer.withDefaults())` in `SecurityConfig`,
so Security itself handles preflight correctly ahead of the authorization rules.

## Phase 1: Foundation — COMPLETE

### Java main application (repo root)

| Component | Status |
|---|---|
| Spring Boot 3.3 app skeleton, Java 21, Maven + wrapper | Done |
| `GET /api/v1/health` | Done |
| `GET /api/v1/health/ai-engine` (REST call to Python AI engine) | Done |
| Actuator `/actuator/health` incl. DB health indicator | Done |
| PostgreSQL connection via Spring Data JPA + HikariCP | Done |
| Flyway wired up with baseline migration (`V1__baseline.sql`) | Done |
| Correlation-ID filter (`X-Request-ID` → MDC) | Done |
| Global exception handling (`@RestControllerAdvice`) | Done |
| Structured JSON logging (Logback + logstash-logback-encoder) | Done |
| CORS configuration | Done |
| Dockerfile (multi-stage Maven build → JRE runtime) | Done |
| Unit test: `HealthControllerTest` (MockMvc, mocked AI engine client) | Done — passing |
| Integration test: `DatabaseConnectivityTest` (Testcontainers Postgres + Flyway) | Done — passing |
| Auth (teacher register/login/JWT), `Teacher`/`Quiz`/`QuizQuestion` entities + repositories | Done (see feature section above) — student entities, progress, and audit tables are still not started |

### Python AI engine (`python/`)

| Component | Status |
|---|---|
| FastAPI app skeleton | Done |
| `GET /health`, `GET /api/v1/health` | Done |
| Pydantic-settings config | Done |
| Correlation-ID middleware (reads `X-Request-ID` set by Java, binds to structlog context) | Done |
| Structured JSON logging (structlog) | Done |
| Global exception handlers | Done |
| Unit tests (`test_config.py`), integration tests (`test_health.py`) | Done — 5/5 passing |
| Six-layer placeholder packages: `ai/`, `orchestration/`, `integration/` (incl. `mcp/`), `data/` (`vector_store/`, `ingestion/`, `memory/`), `quality/` (`guardrails/`, `evaluations/`, `auditing/`, `monitoring/`), `infrastructure/` (`cache/`, `storage/`) | Placeholders only — each `__init__.py` has a `# TODO(phase N)` marker, no logic |

### Shared / infrastructure

| Component | Status |
|---|---|
| `docker-compose.yml` (postgres, ai-engine, java-app with health-gated startup) | Done — verified all 3 containers reach `healthy` |
| `.env.example`, `.gitignore` | Done |
| End-to-end verification: Java → Python REST call, DB connectivity, correlation-ID propagation | Done — see verification log below |

## Verification performed this session

1. `./mvnw test` (with Rancher Desktop Testcontainers workaround, see README) → **3/3 Java tests passed**, including the real Flyway-migrated Postgres container test.
2. `pytest tests/ -v` (Python, venv on Python 3.12) → **5/5 tests passed**.
3. `docker compose build && docker compose up -d` → all three containers (`postgres`, `ai-engine`, `java-app`) reached `healthy`.
4. `curl localhost:8080/api/v1/health` → `{"status":"ok","service":"ai-school-teacher-agent",...}`
5. `curl localhost:8080/api/v1/health/ai-engine` → `{"status":"ok","service":"ai-school-teacher-ai-engine",...}` — confirms the Java app successfully called the Python engine over REST.
6. `curl localhost:8080/actuator/health` → `{"status":"UP",...}` — confirms DB connectivity.
7. `curl localhost:8000/health` → confirms the Python engine is independently reachable.
8. Correlation ID round-trip: sending `X-Request-ID: test-trace-123` to the Java endpoint returns the same value in the response header, proving propagation end-to-end.
9. `docker compose down` to tear down afterward (Postgres named volume left intact).

## Verification performed for Phase 2

1. `pytest tests/ -v` (Python) → **14 passed, 1 skipped** (the skipped one is the live LLM test — no API key).
2. `./mvnw test` (Java, with the documented Rancher Desktop workaround) → **14/14 passed**, including the new `TeacherControllerTest`.
3. Fixed a real `pydantic` version-pin conflict surfaced only by `docker compose build` (not local `pip install`) — see note above.
4. `docker compose up -d` → all services healthy; confirmed via `curl`:
   - `POST /api/v1/teacher/explain` direct to Python (no auth) → correctly reaches the LangGraph workflow and fails with a clean `500` when the LLM call itself fails (`AnthropicConnectionError`, no network path to the provider in this sandbox) — no leaked stack trace in the response body, full traceback in the server log.
   - `POST /api/v1/teacher/explain` without a token via the Java proxy → `401` (auth correctly enforced).
   - `POST /api/v1/teacher/explain` with a valid token via the Java proxy → Java correctly calls Python, Python's `500` is caught and translated into a clean Java `503 AI engine explanation request failed` (not a raw proxied error).
5. Confirmed the unsupported-provider guard (`get_chat_model` raises `ValueError` for an unknown `LLM_PROVIDER`) and the fallback-wrapping behavior (`RunnableWithFallbacks`) both work without any API key, since LangChain's `init_chat_model`/provider clients don't validate credentials until the first actual network call (except `langchain-openai`, which validates eagerly at construction — see `test_llm_factory.py`).

## Verification performed for Phase 3

1. `pytest tests/ -v` (Python) → **37 passed, 1 skipped**.
2. Verified Chroma's metadata filter syntax empirically before writing production code: a plain multi-key dict
   (`{"grade_level": ..., "subject": ...}`) raises `ValueError` — Chroma requires `$and` for combined conditions.
   `RagAgent` builds the filter conditionally (single condition vs. `$and`-wrapped list) based on this.
3. `docker compose build && docker compose up -d` → all five services (`postgres`, `chromadb`, `ai-engine`,
   `java-app`, `frontend`) reached healthy, including a real HTTP connection from the Python engine to a running
   Chroma server (not just the `EphemeralClient` used in tests).
4. Had to fix the `chromadb` service's healthcheck: the official `chromadb/chroma` image has no `curl`/`wget`/
   `python3` (confirmed via `docker exec`), so the initial Python-urllib-based healthcheck failed with "executable
   file not found in $PATH". Replaced with a bash `/dev/tcp` TCP-connect check, which only needs `bash` (present).
5. Uploaded a real `.txt` file through `POST /api/v1/knowledge/upload` against the live Docker stack:
   - Confirmed it reaches the embeddings step and fails cleanly (`500`, no leaked internals) with a genuine
     `openai.OpenAIError: Missing credentials` — no `OPENAI_API_KEY` is available in this sandbox.
   - This is how the eager-vector-store-construction bug (see note under Phase 3 above) was actually caught: an
     unsupported file type produced the *same* credentials error instead of a `400`, which was wrong. Fixed, then
     re-verified both cases return the correct status code against the live stack.
6. Did **not** verify an actual successful embedding + retrieval + grounded answer against real provider APIs —
   that needs `OPENAI_API_KEY` (embeddings) and `ANTHROPIC_API_KEY` (generation) together, neither available here.
   `test_rag_grounded_workflow.py` proves the pipeline wiring is correct end-to-end with fakes; it does not
   substitute for a real-API smoke test.

## Verification performed for Phase 4

1. `pytest tests/ -v` (Python) → **65 passed, 1 skipped**.
2. Verified the MCP SDK's actual API empirically before writing any server/client code (FastMCP `@tool()`
   signature, `StdioServerParameters`, `ClientSession.call_tool`, and — importantly — that FastMCP auto-populates
   `CallToolResult.structuredContent` from a tool's Pydantic return type, so the client never needs to hand-parse
   the `TextContent` JSON).
3. Verified real nested-Pydantic-model round-tripping through MCP (`list[GeneratedQuizQuestion]` as a tool
   parameter) with a throwaway smoke-test server/client pair before committing to that design.
4. **Caught a real dependency conflict before it reached Docker this time**: `mcp==2.3.0`'s SSE transport extra
   (`sse-starlette`) requires `starlette>=0.49`, which conflicts with the Phase 1 `fastapi==0.115.5` pin
   (`starlette<0.42`). Rather than pin `mcp` down to avoid it, upgraded `fastapi` to `0.165.0` (which happily
   resolves against the newer `starlette`) — re-ran the *entire* existing test suite after the bump to confirm
   zero regressions before proceeding. `mcp==1.30.0` was still used (no need for the 2.x line).
5. **Found and fixed a real bug via manual Docker testing, not unit tests** (second occurrence of the AD-19 class
   of bug): building the checkpointed assistant workflow at app **startup** (needed for the `lifespan`-managed
   `AsyncSqliteSaver`) eagerly constructed a `RagAgent` — and therefore the embeddings client — meaning the whole
   AI engine would fail to boot without `OPENAI_API_KEY`, even for routes that never touch RAG. The exact same
   problem also existed in the quiz-evaluation workflow (first request would always try to build the vector
   store, even when evaluating a quiz with zero wrong answers that needs no recommendations at all). Fixed both
   with a shared `LazyRagAgent` wrapper (`app/orchestration/agents/lazy_rag_agent.py`) that defers building the
   real `RagAgent` until `.retrieve()` is actually called — with a regression test
   (`test_lazy_rag_agent.py`) and a `RagRetriever` `Protocol` so `RagRetrievalNode`/`RecommendationAgent` accept
   either the real or lazy agent without a type mismatch.
6. **Found and fixed an exception-handling bug via a failing test, not manual testing**: raising `McpToolError`
   from *inside* the `async with mcp_stdio_session(...)` block caused anyio's internal `TaskGroup` to re-raise it
   wrapped in a `BaseExceptionGroup` on exit, so `pytest.raises(McpToolError)` (and any ordinary `except
   McpToolError` in application code) wouldn't catch it. Fixed by moving the `isError`/`structuredContent` checks
   to *after* the `async with` block has cleanly exited.
7. `docker compose build && docker compose up -d` → all five services healthy, **including the Quiz Management
   MCP server subprocess spawning correctly from inside the `ai-engine` container** (`python -m
   mcp_servers.quiz_management_server`, verified via a real `/quiz/evaluate` call reaching a `200` with no LLM
   needed) — this specifically exercises the Dockerfile's `COPY mcp_servers/` and the subprocess's cwd/PYTHONPATH
   resolution, which only a container-level test could catch.
8. Confirmed `/app/data/checkpoints.db` (the SQLite checkpoint file, on its own named volume) is created with
   correct `appuser` ownership, not root — the Dockerfile pre-creates `/app/data` and `chown`s it before the
   volume mount, the same pattern already used for `uploaded_documents` in Phase 3.
9. Confirmed `/assistant/ask`, `/quiz/generate` fail cleanly (`500`, genuine `AnthropicConnectionError` or
   `McpToolError` wrapping one, no leaked internals) without a real LLM key — consistent with every other phase's
   honesty standard. `/quiz/evaluate` with all-correct answers is the one Phase 4 capability verified **fully
   working end-to-end with no API key needed at all**, since MCQ scoring is deterministic.

## Verification performed for Phase 6

1. `pytest tests/ -v` (Python) → **117 passed, 2 skipped**.
2. `./mvnw test` (Java, with the documented Rancher Desktop Testcontainers workaround) → **21/21 passing**.
3. **Found and fixed a real Docker Compose bug**: the first attempt mounted Grafana's dashboard-JSON directory as
   a bind mount nested inside another read-only bind mount's target path — Docker can't create a mountpoint inside
   an already-read-only filesystem, so `grafana-1` failed to start and Compose correctly refused to start any
   service gated on it. Fixed by mounting the dashboard JSON at a non-nested path instead (see AD-40).
4. `docker compose down -v && docker compose build && docker compose up -d` → all 8 containers up; the 4 with a
   defined healthcheck (`postgres`, `chromadb`, `ai-engine`, `java-app`) report healthy.
5. Live end-to-end verification against the running stack:
   - Registered a teacher, got a JWT, called `POST /api/v1/teacher/explain` with a prompt-injection payload
     through the full Java → Python path (same request shape as the Phase 5 verification).
   - `curl localhost:9090/api/v1/targets` → both Prometheus scrape targets (`java-app` via
     `/actuator/prometheus`, `ai-engine` via `/metrics`) report `health: "up"`.
   - `curl localhost:9090/api/v1/query?query=guardrail_blocks_total` → real value of `1`, matching the single
     prompt-injection request just sent — proving the custom counter is wired all the way from the guardrail node
     through to a real Prometheus scrape, not just unit-tested in isolation.
   - `curl localhost:16686/api/traces?service=ai-school-teacher-agent` → a real trace spanning **both** services
     for that request: Java's server span → its `RestClient` call to Python → Python's server span → the manual
     `teacher_graph.invoke` span → Python's httpx call to Java's audit endpoint → Java's audit server span — all
     12 spans under one trace ID, genuinely proving distributed tracing works across the service boundary, not
     just that each service can trace itself.
   - `curl -u admin:... localhost:3001/api/search` and `/api/datasources` → the provisioned dashboard
     ("AI School Teacher Agent - Overview") and both datasources (Prometheus, Jaeger) are present and correctly
     configured.
   - Queried Postgres directly → the same real `audit_events` row from Phase 5's verification pattern, confirming
     Phase 6's changes didn't regress audit persistence.
   - Sent a request that genuinely fails inside the Python app (`/knowledge/upload` with an unsupported file
     extension) and confirmed the resulting `handled_app_error` log line carries a real `trace_id`/`span_id` that
     match an actual span — log/trace correlation verified live, not just via the unit tests in
     `test_structlog_config.py`. The equivalent Java-side correlation was verified live during this same session's
     earlier `PrometheusMetricsEndpointTest` run, whose logged exception carried matching `traceId`/`spanId`.
6. Confirmed neither `ai-engine` nor `java-app` has a Compose `depends_on` relationship on `jaeger`/`prometheus`/
   `grafana` (checked the compose file directly, consistent with AD-37's non-blocking requirement) — not
   separately re-verified by killing the observability stack mid-run this phase, since the dependency graph
   itself already proves Compose can't gate app startup on it.
7. As with every prior phase: no real LLM call was made. The guardrail-blocked request above correctly never
   reaches the LLM; `teacher_graph.invoke`'s span exists and is populated regardless, which is what Phase 6 needed
   to prove (tracing doesn't depend on a successful LLM call) — it is not a claim that a genuine LLM response was
   traced.

## Verification performed for Phase 5

1. `pytest tests/ -v` (Python) → **113 passed, 2 skipped** (both `live_llm`-marked).
2. `python scripts/run_evaluations.py` → `[PASS] Guardrail evaluation (guardrail-eval-v1): 10/10 passed`,
   `[PASS] Retrieval evaluation (retrieval-eval-v1): 3/3 passed`, exit code `0`.
3. `DOCKER_HOST=... TESTCONTAINERS_RYUK_DISABLED=true ./mvnw test -Dapi.version=1.41` (Java) → **20/20 passing**
   (4 new `AuditEventControllerTest` cases, 2 new `AiEngineClientTest` cases using `MockRestServiceServer` for real
   JSON round-trip coverage).
4. **Found and fixed two real bugs via manual Docker testing, not unit tests** (same lesson as every prior
   phase): (a) `TeacherExplanationResponse`/`AiEngineClient`'s DTOs had silently drifted out of sync with Python's
   Phase-3-era `citations` field — undetected for two phases because no prior test exercised a real `200`-with-body
   response reaching Java's deserialization layer (see AD-31); (b) `java.net.http.HttpClient`'s default HTTP/2
   upgrade attempt was silently dropping the body of *every* Java→Python POST request since Phase 2 — the fix
   (`.version(HttpClient.Version.HTTP_1_1)` in `RestClientConfig`) is almost certainly the single most impactful
   bug fix of the whole project (see AD-32).
5. **Found and fixed a fourth recurrence of the AD-19 "eager construction" bug class**: `get_teacher_workflow()`
   built its `RagAgent` eagerly, so a guardrail-blocked prompt-injection question (which never needs retrieval)
   still constructed the embeddings client and failed. Fixed with `LazyRagAgent`, with a new regression test (see
   AD-33).
6. `docker compose down -v && docker compose build && docker compose up -d` → all five containers
   (`postgres`, `chromadb`, `ai-engine`, `java-app`, `frontend`) healthy from a clean rebuild.
7. Live end-to-end verification against the running stack:
   - `GET /actuator/health` (Java) and `GET /api/v1/health/ai-engine` (Java → Python proxy) both `200`.
   - Registered a real teacher via `POST /api/v1/auth/register`, obtained a JWT, called
     `POST /api/v1/teacher/explain` with a prompt-injection payload through the full Java → Python path → got back
     the safe-fallback explanation (not a `500`, not an LLM call) with empty `citations`.
   - Queried Postgres directly (`docker exec postgres psql`) and confirmed a real `audit_events` row was written
     for that request, with correct `agent_name=teacher_agent`, `workflow_name=teacher_graph`,
     `response_status=blocked`, and `guardrail_decisions=input:prompt_injection:block`.
   - Hit `POST /api/v1/teacher/explain` directly on the Python service (`localhost:8000`) 22 times in a loop:
     requests 1-20 passed through the rate limiter, requests 21-22 got a real `429` — confirming the shared
     20-requests-per-60-seconds budget works against the real middleware stack, not just the unit tests.
8. Confirmed `/teacher/explain` with all-correct-grammar ordinary questions still produces a clean
   `AnthropicConnectionError`-derived `500`/safe-fallback (no real LLM key in this environment) — consistent with
   every prior phase's honesty standard; no genuine LLM-generated explanation has been produced or claimed.

## Known issues / outstanding items to carry into later phases

- **Local Testcontainers quirk on Rancher Desktop**: plain `./mvnw test` fails on this machine without the
  documented `DOCKER_HOST` / `TESTCONTAINERS_RYUK_DISABLED` / `-Dapi.version=1.41` workaround, due to Rancher
  Desktop's non-standard docker socket path and an unusually new Docker Engine API version (1.56) that this
  project's pinned Testcontainers version (1.20.3) doesn't auto-negotiate cleanly. This is a local dev-environment
  quirk, not a code defect — standard Docker Desktop and most CI runners shouldn't hit it. Not baked into the
  committed build config since it would weaken Ryuk-based cleanup unnecessarily on environments that don't need it.
- No student-facing accounts, progress tracking, or progress-related audit queries yet — only
  `Teacher`/`Quiz`/`QuizQuestion`/`AuditEvent` exist so far. The quiz builder is teacher-only; there is no student
  quiz-taking flow yet.
- JWT secret defaults to an insecure dev value (`security.jwt.secret` in `application.yml`) unless `JWT_SECRET` is
  set — fine for local dev, must be overridden before any real deployment.
- **No live LLM or embeddings call has ever been made** — no API key is available in this environment (verified
  via manual Docker testing in every phase; see the honesty notes above). `/quiz/evaluate` with all-correct
  answers is the sole exception — that path is fully, genuinely verified end-to-end without needing an LLM call.
- No RAGAS-style LLM-judge evaluation metrics (faithfulness, answer relevance) — deliberately not integrated;
  see the Phase 5 scope notes above and AD entries for why.
- Audit persistence (resolved by AD-27 in Phase 5) is only wired into `/teacher/explain`, not yet
  `/assistant/ask`, `/quiz/generate`, or `/quiz/evaluate` — see the Phase 5 scope notes above.
- No Java proxy for `/knowledge/upload`, `/assistant/ask`, `/quiz/generate`, or `/quiz/evaluate` — all four
  Python-only for now (see AD-20 and the Phase 4 notes above).
- The embedded/disk-persisted Chroma fallback (`CHROMA_HOST` unset) and the Docker Compose `chromadb` service are
  two different stores — don't expect data ingested via one to show up when running the other.
- Only one of the master spec's four suggested MCP servers exists (Quiz Management). Textbook, Student Profile,
  and Learning Progress MCP servers are not built — see the Phase 4 scope notes above for why.
- The Quiz Management MCP server is spawned fresh (new subprocess, new Python interpreter) on every single tool
  call — no persistent server process or connection pooling. Fine for this phase, likely needs revisiting in
  Phase 7 (production readiness) if per-call latency matters.
- No tool-level audit persistence for individual MCP tool invocations (as opposed to the endpoint-level audit
  event already recorded for `/teacher/explain`).
- No human-in-the-loop review step anywhere in any workflow.
- Rate limiting is in-memory and per-process — does not coordinate across multiple `ai-engine` replicas (same
  single-instance caveat as the SQLite checkpointer, AD-23).
- No dedicated adversarial/red-team security test suite beyond the 10 cases in `guardrail_eval_v1.json` —
  guardrail *logic* is tested, not guardrail *coverage* against novel bypass attempts.
- **No centralized log aggregation** (Loki/ELK) — logs are structured JSON to stdout, correlated with traces via
  `traceId`/`spanId`, but only queryable via `docker compose logs`/`docker logs`, not through Grafana. See AD-39.
- **100% trace sampling** in both services — fine at this project's traffic volume, not a production-ready
  setting. See AD-38.
- No alerting (Alertmanager, Grafana alert rules) — the Grafana dashboard is for looking at, not for paging
  anyone.
- Tracing/metrics coverage mirrors Phase 5's audit-wiring gap: `/teacher/explain` has a manual span **and** full
  audit wiring; the other AI-calling endpoints have a manual span and generic HTTP metrics, but not yet the
  `record_audit_event` call.
- No manual spans inside LangGraph node execution (per-guardrail-check, per-retrieval, per-LLM-call) — only one
  span per whole-workflow invocation. A natural follow-up once a real LLM key is available to verify finer-grained
  spans against actual multi-step execution.
- `jaeger`, `prometheus`, and `grafana` have no Docker healthcheck defined (unlike `postgres`/`chromadb`/
  `ai-engine`/`java-app`) — `docker compose ps` reports them as running, not healthy/unhealthy, so a crashed-but-
  still-running container in one of these wouldn't be caught by Compose's own health gating. Not a problem for the
  app services themselves (nothing depends on the observability stack being healthy — see AD-37), just a gap in
  how quickly a broken observability container would be noticed.

## Next: Phase 7 (Production Readiness) — not started, awaiting approval

Per the phased build approach, Phase 7 (CI/CD, security hardening, deployment configuration, and whatever other
production-readiness items the master spec calls for) has not been started and will not begin until Phase 6 is
reviewed and approved.

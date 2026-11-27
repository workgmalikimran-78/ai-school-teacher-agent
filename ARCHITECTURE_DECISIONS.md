# Architecture Decisions

Decisions are recorded as they're made, most recent first within each topic. This is a living document — update it
whenever a decision changes, don't just append contradictions.

## AD-1: Split the platform into a Java main application and a Python AI engine

**Decision:** The system is two services, not one. The Java application (Spring Boot, repo root) owns the public
API, authentication/authorization, and all relational persistence (students, teachers, quizzes, assignments,
progress, audit). The Python application (FastAPI, `python/`) owns everything AI-specific: LLM orchestration
(LangGraph agents), RAG (ChromaDB + ingestion pipeline), MCP tool servers, and AI safety (guardrails, evaluations).

**Why:** Explicit user requirement — "main application should be in Java and AI engine in python." This overrides
the original all-Python spec's assumption of a single FastAPI monolith; the six-layer architecture from that spec
(Application / AI / Orchestration / Integration / Data / Quality) is preserved, just distributed across two
runtimes instead of one.

**Consequence:** Nothing in the AI layer can directly touch the Postgres tables the Java app owns. Any AI-side
feature that needs to read or write relational data (audit logs, student profiles, quiz results) has to go through
Java's API rather than hitting the database directly. See AD-3.

## AD-2: Communication between services is REST over HTTP/JSON

**Decision:** Java calls Python (and vice versa, once Python needs to call back) using plain REST, not gRPC or a
message queue.

**Why:** User's explicit choice among the three options presented (REST / gRPC / async messaging). REST keeps
Phase 1 simple, debuggable with `curl`, and doesn't require proto schema management or broker infrastructure before
there's any real AI logic to justify it.

**Consequence:** Streaming AI responses (Phase 2+) will need to use HTTP chunked/SSE responses rather than a native
streaming RPC. Revisit if/when agent workflows need bidirectional streaming that REST handles awkwardly — not a
blocker now.

**Implementation:** `AiEngineClient` (`src/main/java/com/aischoolteacher/app/client/AiEngineClient.java`) wraps a
Spring `RestClient` bean (`RestClientConfig`), configured via `AiEngineProperties` (`ai-engine.base-url`, timeouts).
It propagates the correlation ID from MDC as the `X-Request-ID` header so a single logical request is traceable
across both services' logs.

## AD-3: Open question — where do AI-engine-generated audit events get persisted?

**Status:** Not decided. Flagging explicitly rather than silently picking an approach.

**Context:** The original spec requires all audit events (tool invocations, guardrail decisions, model usage,
retrieved document IDs) to be persisted in PostgreSQL. Under AD-1, Postgres is owned by Java, but most of these
events originate in the Python AI engine once agents, guardrails, and evaluations exist (Phase 4-5).

**Options on the table for Phase 5:**
1. Python POSTs audit events to an internal Java endpoint (e.g. `POST /internal/v1/audit-events`), keeping the "one
   writer per database" rule clean but adding a synchronous (or queued) network hop to every audited action.
2. Python gets its own narrow, audit-only Postgres credential/table, accepting two services writing to the same
   database (breaks the clean ownership split from AD-1, but avoids coupling audit writes to Java's uptime).

**Why not decide now:** No AI logic exists yet in Phase 1 — there's nothing to audit. Deciding prematurely risks
designing the wrong shape before the actual guardrail/evaluation data model exists.

## AD-4: Repo layout — Java at root, Python nested under `python/`

**Decision:** Single monorepo. Java's standard Maven layout (`pom.xml`, `src/main/java`, `src/test/java`) lives at
the repo root; the Python AI engine is fully contained under `python/` (its own `app/`, `tests/`,
`requirements.txt`, `pyproject.toml`, `Dockerfile`).

**Why:** User's explicit choice among monorepo-two-top-level-dirs / Java-at-root-plus-python-subfolder / two
separate repos. "Java at root" matches the framing that Java is the *main* application, with Python as a
subordinate service it depends on.

**Consequence:** Root-level files that need to describe both services (`README.md`, `docker-compose.yml`,
`.env.example`, `.gitignore`) must stay generic/shared rather than assuming a single-language project.

## AD-5: Java 21 (LTS), not the host's default-registered JDK

**Decision:** Target Java 21 for the Spring Boot app.

**Why:** User's explicit instruction, after an initial default of Java 17 (the only JDK `/usr/libexec/java_home`
had registered). Homebrew's `openjdk@21` (21.0.13.1) was already installed but not registered with `java_home`.

**Consequence:** Build/run commands must point `JAVA_HOME` at `/opt/homebrew/opt/openjdk@21` explicitly rather than
relying on the system default — documented in `README.md`. CI configuration (Phase 7) will need to pin the same
version (e.g. `actions/setup-java@v4` with `java-version: '21'`), not rely on a runner's default.

## AD-6: Maven over Gradle

**Decision:** Build the Java app with Maven (via `mvnw` wrapper), not Gradle.

**Why:** Gradle wasn't installed on the host; Maven was (3.9.16), and is the more common default for Spring Boot
projects. Not an explicit user requirement — a reasonable default given the environment, revisit if the user
prefers Gradle.

## AD-7: Flyway baseline migration instead of real domain tables in Phase 1

**Decision:** The only Phase 1 migration (`V1__baseline.sql`) creates a trivial singleton `schema_baseline` table,
not the real student/teacher/quiz/progress/audit schema.

**Why:** Phase 1's scope is proving the connection/migration plumbing works, not designing the final relational
schema — that belongs to the phases that actually implement those features, once the real requirements
(relationships, constraints driven by actual query patterns) are known. Inventing tables now would be exactly the
kind of "placeholder implementation in a completed module" the engineering spec says to avoid.

## AD-8: Testcontainers for the Java DB integration test, not a dependency on `docker-compose up`

**Decision:** `DatabaseConnectivityTest` spins up its own ephemeral Postgres container via Testcontainers rather
than assuming `docker compose up postgres` has already been run.

**Why:** Makes `./mvnw test` self-contained and CI-friendly (no manual pre-step, no risk of tests passing/failing
based on whatever stale state is in a long-running local Postgres container).

**Consequence:** Requires a working Docker daemon to run Java tests at all. On this dev machine (Rancher Desktop),
that required a documented workaround (non-standard socket path, Docker API version pinning, Ryuk disabled) — see
`DEVELOPMENT_STATUS.md` "Known issues". Standard Docker Desktop or CI Docker-in-Docker should not need it.

## AD-9: React (Vite + TypeScript + Tailwind) for the teacher frontend

**Decision:** The teacher-facing UI is a Vite-built React 19 + TypeScript SPA styled with Tailwind v4, using React
Router for client-side routing and Axios for API calls. Lives in `frontend/`.

**Why:** The user asked for "a frontend app" without naming a stack. React + Vite + TypeScript + Tailwind is the
current default, well-supported choice for a new SPA talking to a REST API — fast dev server, large ecosystem,
easy to hand off to another engineer. Not an explicit user requirement; revisit if the user wants Next.js, Vue, or
server-rendered pages instead.

**Consequence:** `VITE_API_BASE_URL` is baked into the production bundle at **build time** (Vite's env var model),
not read at container runtime. The Docker image accepts it as a build `ARG` (see `frontend/Dockerfile` and the
`frontend` service's `args:` in `docker-compose.yml`) — changing the API URL for an already-built image means
rebuilding the image, not just restarting the container with a different env var.

## AD-10: JWT in `localStorage`, not an httpOnly cookie

**Decision:** The Java backend issues a JWT on register/login; the frontend stores it in `localStorage` and
attaches it as `Authorization: Bearer <token>` via an Axios request interceptor.

**Why:** Simplicity for this stage — no cookie/CSRF-token plumbing needed, and the Java API is intentionally
stateless (AD-2/AD-4 already assume plain REST, no shared session store). This is a known weaker posture against
XSS (a cookie with `httpOnly` can't be read by injected JS; `localStorage` can) — acceptable for now since there's
no user-generated content rendered unsanitized anywhere in the app yet.

**Consequence:** If/when the app starts rendering any content a student or third party could influence (e.g. quiz
descriptions shown back verbatim), revisit this — either move to an httpOnly cookie + CSRF token, or add strict
output encoding everywhere user-supplied text is rendered.

## AD-11: Spring Security's CORS integration, not WebMvc's `CorsRegistry`

**Decision:** CORS configuration is exposed as a `CorsConfigurationSource` bean and wired into `SecurityConfig` via
`.cors(Customizer.withDefaults())`, not via a `WebMvcConfigurer.addCorsMappings(...)` override.

**Why:** Discovered the hard way — Spring Security's filter chain sits in front of Spring MVC's dispatcher, so it
intercepts the browser's `OPTIONS` preflight request before WebMvc's CORS handling ever runs. With only a
`WebMvcConfigurer`-based CORS config, `anyRequest().authenticated()` rejected the (necessarily unauthenticated)
preflight request before any `Access-Control-Allow-Origin` header could be added, breaking every cross-origin
request from the frontend. Routing CORS through Security itself fixes this because Security's own CORS filter runs
early enough to answer the preflight before the authorization rules are evaluated.

**How to apply:** Any time authorization rules change in `SecurityConfig`, re-verify CORS preflight still works
(`curl -X OPTIONS ... -H "Origin: ..." -H "Access-Control-Request-Method: ..."` should return
`Access-Control-Allow-Origin`) rather than assuming the `WebMvcConfigurer` approach is sufficient once Security is
in the classpath.

## AD-12: Quizzes return 404, not 403, when a teacher accesses another teacher's quiz

**Decision:** `QuizRepository.findByIdAndTeacherId` scopes every lookup to the authenticated teacher; a quiz that
exists but belongs to someone else returns the same `404 Quiz not found` as a quiz that doesn't exist at all.

**Why:** Matches the master spec's privacy requirement ("never allow one student to retrieve another student's
private data") — a `403 Forbidden` would still leak the fact that a quiz with that ID exists, which a `404` does
not. Verified by `QuizWorkflowIntegrationTest`.

## AD-13: LangChain v1 / LangGraph v1, not the 0.x APIs

**Decision:** Pinned `langchain==1.5.2`, `langchain-core==1.8.5`, `langgraph==1.2.24` (plus
`langchain-anthropic`/`langchain-openai`/`langchain-google-genai` 1.x/4.x) and wrote the AI layer against the v1
APIs specifically: `langchain.chat_models.init_chat_model` for the model factory, `langgraph.graph.StateGraph` with
a plain `TypedDict` state (LangGraph v1 dropped support for `BaseModel`/dataclass state), and
`chat_model.with_structured_output(Schema, include_raw=True)` for structured output + token usage together.

**Why:** The master spec explicitly warns against using deprecated LangChain/LangGraph APIs. Verified current
versions and breaking changes via the official docs before writing any code (not from training-data memory, which
would likely have reflected the older 0.x chain/agent patterns). Confirmed empirically in this repo, not just from
docs: `from langchain.messages import BaseMessage` does **not** work (only `SystemMessage`/`HumanMessage`/
`AIMessage` are re-exported there) — `BaseMessage` has to come from `langchain_core.messages`. All message imports
in this codebase use `langchain_core.messages` for that reason, not the newer `langchain.messages` path.

**Consequence:** `create_agent`/`langchain.agents` (the new v1 prebuilt tool-calling agent) was deliberately **not**
used for the Teacher Agent — Phase 2 has no tools yet (RAG/MCP tools arrive in Phase 3/4), and the master spec
calls for hand-rolled, independently-testable `StateGraph` nodes per agent rather than one generic prebuilt loop.
Revisit `create_agent` once the Teacher Agent actually needs tool-calling.

## AD-14: `TeacherAgent` depends on a `Runnable`, not a concrete chat model

**Decision:** `TeacherAgent.__init__` takes `structured_model: Runnable` — the *result* of calling
`chat_model.with_structured_output(Schema, include_raw=True)` on some chat model, not the chat model itself or a
specific provider's class.

**Why:** Discovered empirically that LangChain's `FakeMessagesListChatModel` (the obvious choice for a fake in
tests) raises `NotImplementedError` for `with_structured_output` — it doesn't implement tool-calling emulation. By
injecting the already-structured `Runnable`, unit tests substitute a trivial fake object with just an `ainvoke()`
method returning a canned `{"raw": ..., "parsed": ...}` dict, with no dependency on LangChain's fake-model
internals at all. This also means `TeacherAgent` has zero import-time or runtime dependency on which provider is
configured — satisfies the "business logic must not depend on a specific LLM provider" rule from the master spec
more strictly than most LangChain example code does.

## AD-15: Token usage tracking via `include_raw=True`, not a separate raw call

**Decision:** The structured model is built with `with_structured_output(Schema, include_raw=True)`, which returns
`{"raw": AIMessage, "parsed": Schema}` instead of just the parsed object. `TeacherAgent.explain` logs
`raw.usage_metadata` (input/output/total tokens) via structlog before returning `parsed`.

**Why:** Without `include_raw=True`, `with_structured_output` returns only the parsed Pydantic object — the
`AIMessage` (and its token usage) is discarded internally. The master spec requires token usage tracking at the AI
layer; `include_raw=True` is the only way to get both structured output and usage metadata from a single LLM call.

**Consequence:** Token usage is currently only logged (structlog), not persisted — full audit persistence is still
the open AD-3 decision (Phase 5). This is the concrete seam where that future work will hook in.

## AD-16: No live LLM call has been made or tested in this environment

**Decision/fact:** Phase 2 is built and verified entirely against mocks/fakes. A `live_llm`-marked pytest test
(`tests/integration/test_teacher_live.py`) exists and is skipped automatically without a real provider API key —
none is available in this sandboxed environment (`ANTHROPIC_API_KEY`/`OPENAI_API_KEY`/`GOOGLE_API_KEY` all unset).

**Why documented explicitly:** The master spec says "never pretend a live integration has been tested." An actual
attempt to invoke the configured Anthropic model during manual verification failed with a genuine
`AnthropicConnectionError` (no network path to the provider from this sandbox) — which the system handled
correctly (clean `500`/`503`, no leaked internals, full traceback server-side) but does **not** constitute a
successful live LLM call. Whoever picks this up next should run `pytest -m live_llm` with a real key before
treating the Teacher Agent as functionally verified end-to-end.

## AD-17: Embedding provider is independent of the chat LLM provider

**Decision:** `EMBEDDING_PROVIDER`/`EMBEDDING_MODEL` are separate settings from `LLM_PROVIDER`/`LLM_MODEL`, with
their own factory (`app/ai/embeddings/embedding_factory.py`) and their own supported-provider list
(`SUPPORTED_EMBEDDING_PROVIDERS = {"openai", "google_genai"}` — no `"anthropic"`).

**Why:** Anthropic has no embeddings API. The default configuration (Claude for chat generation, OpenAI for
embeddings) is itself evidence of why these can't share one "provider" setting — a real-world deployment
legitimately mixes vendors for generation vs. embeddings. Keeping them as separate settings/factories means someone
configuring this doesn't hit a confusing failure from assuming one `LLM_PROVIDER` value controls both.

## AD-18: Citations are attached deterministically from retrieval metadata, never generated by the LLM

**Decision:** The schema bound to `with_structured_output` (`TeacherLLMOutput`) has no `citations` field. The
LLM only produces `explanation`/`key_points`/`suggested_follow_up`. `TeacherAgent.explain` builds the final
`citations` list itself, directly from the `RetrievedChunk` metadata that was actually sent to the model — not
from anything the model generates.

**Why:** The LLM has no reliable way to know a chunk's real `document_id` or `page_number` — those are retrieval
infrastructure facts, not something inferable from reading the chunk's text. Asking the model to also produce
structured citation metadata risks confidently wrong citations (a fabricated page number looks exactly like a
correct one in the response JSON). Deriving citations from what was actually retrieved makes them provably
accurate — they can only ever reference real, matching content, by construction. Full hallucination/citation
*verification* (checking the model's prose actually reflects the cited content) is still Phase 5 guardrails scope;
this decision only guarantees citation *metadata* accuracy.

## AD-19: Vector store construction is lazy in the ingestion pipeline, not eager

**Decision:** `ingest_document(...)` takes `vector_store_factory: Callable[[], VectorStore]`, not an
already-constructed `VectorStore`, and only calls it once chunking has actually produced documents to embed.

**Why:** Found as a real bug during manual Docker verification (not caught by unit tests, since they mock the
vector store directly and never exercise the real credential-validating embeddings client). The route originally
passed `get_shared_vector_store()` — a function *call* — as an argument to `ingest_document(...)`. Python evaluates
function arguments before the function body runs, so building the vector store (which constructs the embeddings
client and validates API credentials) happened *before* `ingest_document`'s internal file-type validation ever
ran. An upload with an unsupported file extension therefore failed with a confusing `500` "missing OpenAI
credentials" error instead of the intended, cheap `400` "unsupported file type." Fixed by deferring construction
until after extraction/validation succeeds, with a regression test
(`test_ingest_document_never_builds_vector_store_when_file_type_is_rejected`) asserting the factory is never
invoked for a rejected file type.

**How to apply:** Any function that takes an expensive-or-fallible-to-construct dependency (something that opens a
connection, validates credentials, or does I/O at construction time) as a parameter should be suspicious of
accepting it pre-constructed from a caller that might not actually need it yet — prefer a factory/callable and
resolve it lazily, past the point where cheap validation could short-circuit the need for it entirely.

## AD-20: No Java proxy for `/knowledge/upload` (yet)

**Decision/status:** Unlike `/teacher/explain` (AD at Phase 2), `/knowledge/upload` is only exposed directly on
the Python AI engine — there is no corresponding Java endpoint proxying multipart uploads through to Python.

**Why:** Multipart file-upload proxying through Spring's `RestClient` (building a `MultipartBodyBuilder`,
streaming the file content through rather than just forwarding a JSON body) is a meaningfully bigger lift than the
JSON-only proxy used for `/teacher/explain`, and the master spec's Phase 3 scope is specifically the RAG pipeline
itself (ingestion, embeddings, retrieval, grounded generation), not the full-stack upload UX. Deliberately scoped
out rather than silently skipped. Add the Java proxy (plus whatever auth/authorization rules should apply to who
can upload curriculum content) when something actually needs to call it through the main application's public API
— e.g. a teacher-facing "upload a textbook" UI in the frontend.

## AD-21: MCP is used only for genuinely new Phase 4 capabilities, not retrofitted onto the Phase 2/3 Teacher flow

**Decision:** The Quiz Management MCP server exposes `generate_quiz`/`evaluate_assignment`, and the new
`QuizGenerationNode`/`EvaluationNode` call them as an MCP **client**. The existing `/teacher/explain` path's
`RagRetrievalNode` still calls `RagAgent` directly, in-process — it was **not** rewired to go through an MCP
"Textbook server," even though building one would have been low effort given `RagAgent` already exists.

**Why:** `/teacher/explain` is already shipped, documented, and covered by its own test suite from Phase 2/3.
Routing it through a new protocol layer for architectural purity alone would add a real regression surface (new
subprocess-spawn failure modes, new latency, new serialization edge cases) for zero behavioral benefit to an
already-working feature. MCP earns its place here specifically because Quiz generation/evaluation are *brand new*
capabilities this phase — there's no "already-working direct-call version" to risk breaking by going through MCP
instead.

**Consequence:** The codebase now has two patterns for how a LangGraph node reaches an agent's capability: direct
in-process call (`RagRetrievalNode` → `RagAgent`, `RecommendationNode` → `RecommendationAgent`) and MCP tool call
(`QuizGenerationNode`/`EvaluationNode` → `quiz_management_server.py`). This is deliberate, not inconsistent — it
reflects which capabilities are new enough that MCP's indirection was worth adopting. A Textbook/Student
Profile/Learning Progress MCP server remains buildable later without touching this decision.

## AD-22: `TeacherAgent` conversation memory lives in a new node, not a change to the existing one

**Decision:** `ConversationalTeacherNode` (new, used only by `assistant_graph`) wraps `TeacherAgent.explain(...,
history=...)`. The original `TeacherNode` (used by the Phase 2/3 `teacher_graph` behind `/teacher/explain`) is
completely unchanged — it still never reads or writes conversation history.

**Why:** `TeacherAgent.explain` gained an optional `history` parameter (backward compatible — existing callers
unaffected), but LangGraph validates that a node's returned keys match the graph's declared state schema.
`TeacherGraphState` (Phase 2/3) has no `history` channel, so having the shared `TeacherNode` unconditionally return
a `history` key would break the existing, already-tested `/teacher/explain` graph. Writing a second, small node
class is cheaper and safer than changing a shared one's output contract to accommodate a feature only one of its
two call sites needs.

## AD-23: Workflow checkpointing is a SQLite file, not Redis

**Decision:** Conversation memory for `/assistant/ask` is checkpointed via `langgraph-checkpoint-sqlite`'s
`AsyncSqliteSaver`, opened once in FastAPI's `lifespan` and persisted to a named Docker volume
(`/app/data/checkpoints.db`), not the Redis the master spec's Data Layer section mentions for "temporary workflow
state."

**Why:** No Redis service exists in this stack yet (it was never added in Phases 1-3, since nothing needed it).
Adding a new infrastructure service *and* a new checkpointer integration in the same phase that's already
introducing MCP, conditional routing, and three new agents was judged too much at once. SQLite-on-a-volume gives
genuinely durable, genuinely working checkpointing (verified: conversation history survives across separate
`ainvoke` calls with the same `thread_id`, and is correctly isolated between different `thread_id`s) without that
extra infrastructure surface.

**Consequence:** If Redis is added later for caching (as the spec's Data Layer section intends), revisit whether
checkpointing should move there too (`langgraph-checkpoint-redis`, if/when it exists as a maintained package) for
multi-instance deployments — SQLite-on-a-local-volume doesn't support multiple `ai-engine` replicas sharing
checkpoint state, only a single instance.

## AD-24: `LazyRagAgent` — the AD-19 bug recurred at the workflow-construction level, not just per-request

**Decision:** Added `app/orchestration/agents/lazy_rag_agent.py` (`LazyRagAgent`, implementing the same
`RagRetriever` protocol as `RagAgent`) and use it everywhere a `RagAgent` would otherwise be constructed as part of
building a *cached or startup-resident* workflow graph: `build_assistant_workflow` (built once, at app startup, for
the checkpointer) and `build_quiz_evaluation_workflow` (built once, on first request, via `lru_cache`).

**Why:** AD-19 (Phase 3) fixed one instance of "constructing the embeddings-backed vector store eagerly makes an
unrelated code path fail without an embeddings API key" — but that fix was local to the ingestion pipeline.
Phase 4 reintroduced the *same class of bug* twice: (1) building the assistant workflow at app startup would have
made the **entire AI engine fail to boot** without `OPENAI_API_KEY`, even to serve routes that never touch RAG;
(2) building the quiz evaluation workflow would construct a `RagAgent` even for a quiz where every answer was
correct and no recommendation lookup would ever run. Both were caught by actually starting the Docker stack and
hitting the real endpoints — not by unit tests, which mock the vector store away entirely and never exercise real
construction-time credential validation.

**How to apply:** Any time a `RagAgent` (or similar expensive/credential-validating dependency) is wired into a
graph that gets built once and reused/cached — rather than rebuilt fresh per call — use `LazyRagAgent` (or the
same pattern: defer the real construction into the first method call, not the constructor) instead of constructing
it directly. `RagRetrievalNode` and `RecommendationAgent` both take the `RagRetriever` protocol specifically so
either the real or lazy version satisfies their type.

## AD-25: Upgraded FastAPI (and transitively `starlette`) to accommodate the official MCP SDK

**Decision:** Bumped `fastapi` from `0.115.5` (Phase 1's pin) to `0.165.0`.

**Why:** The official `mcp` package's SSE transport extra depends on `sse-starlette>=0.49.1`, which conflicts with
`fastapi==0.115.5`'s `starlette<0.42` requirement. Rather than pin `mcp` down to some version old enough to avoid
pulling in a newer `sse-starlette` (fragile, fights the ecosystem's direction, and the stdio transport this project
actually uses doesn't even need `sse-starlette`), upgraded FastAPI to a version that resolves cleanly against
modern `starlette`. Verified safe by re-running the *entire* existing test suite (not just the new Phase 4 tests)
immediately after the bump, before writing any new code — zero regressions.

**Pattern to repeat:** This is now the second time a Phase 1 dependency pin has needed bumping to accommodate a
later phase's new dependency (the first was `pydantic` in Phase 2). Treat version pins as living, not fixed —
verify compatibility with `pip check` and the full test suite whenever a new library is added, and don't assume
the original Phase 1 pins will hold for the life of the project.

## AD-26: Check MCP tool errors after the `async with` session block exits, not inside it

**Decision:** `call_mcp_tool` calls `session.call_tool(...)` inside the `async with mcp_stdio_session(...)` block,
but only inspects `result.isError`/`result.structuredContent` and raises `McpToolError` **after** that block has
exited.

**Why:** Found via a failing test, not manual testing. `mcp_stdio_session` wraps `stdio_client` + `ClientSession`,
both of which manage an `anyio.TaskGroup` internally for the subprocess's stdio streams. Raising an exception from
*inside* the `async with` block (i.e., while the task group is still active) causes anyio to re-raise it wrapped in
a `BaseExceptionGroup` when the task group's `__aexit__` runs — so `except McpToolError` (including
`pytest.raises(McpToolError)`) in calling code silently fails to match. Moving the error check to after the block
exits avoids the exception ever having to propagate through the task group's teardown at all.

**How to apply:** Any code using `anyio`/MCP's stdio transport (or anything else built on `anyio.TaskGroup`) should
be suspicious of raising custom exceptions from inside an `async with` block that manages concurrent I/O — prefer
capturing the result inside the block and validating/raising on it afterward, outside the block.

## AD-27: Resolving AD-3 — Python POSTs audit events to a Java internal endpoint, fire-and-forget

**Decision:** Python calls `POST /internal/v1/audit-events` on the Java app after every guardrail-relevant
request (`record_audit_event` in `app/quality/auditing/audit_service.py`), authenticated with a shared-secret
header (`X-Internal-Api-Key`), rather than writing to Postgres directly. The Java endpoint is `permitAll()` in
Spring Security (bypassing JWT) but still rejects any request with a missing/incorrect internal key with `401`.
The HTTP call never blocks or fails the user-facing response — `post_audit_event` catches `httpx.HTTPError` and
only logs a warning.

**Why:** Of the two options left open in AD-3, option 1 (Python POSTs to Java) keeps the "one writer per database"
rule from AD-1 intact, at the cost of a network hop per audited action. That cost is acceptable because the hop is
fire-and-forget — a Java outage degrades audit completeness, never the teacher/student-facing AI response.

**Consequence:** Audit events are best-effort, not guaranteed-delivery. There is no retry queue or outbox pattern;
a dropped POST (Java down, network blip) means that one audit event is silently lost, logged only as a warning in
the Python service's own logs. Acceptable for Phase 5 given audit's current purpose (debugging/observability, not
compliance-grade record-keeping) — revisit with a durable queue if a future requirement needs guaranteed audit
delivery.

## AD-28: Guardrails are deterministic (regex/keyword), not an LLM-as-judge, for Phase 5

**Decision:** Prompt-injection detection, inappropriate-content filtering, and PII detection
(`app/quality/guardrails/patterns.py`) are all regex/keyword-based. No guardrail in this phase makes an LLM call to
classify a request as safe/unsafe.

**Why:** A deterministic guardrail is fully unit-testable without any API key (directly satisfying the "never
pretend a live integration is tested" rule that's constrained this entire project — see AD-16), has zero added
latency or cost per request, and has fully predictable, auditable behavior (the exact regex that fired is loggable
and debuggable). An LLM-as-judge guardrail would be strictly more capable at catching novel phrasing, but cannot be
verified in this sandboxed environment at all, and would add a second LLM call (cost + latency) to every guarded
request.

**Consequence:** These guardrails will miss novel prompt-injection phrasings and subtle policy violations that
don't match any of the 14 known patterns in `PROMPT_INJECTION_PATTERNS` — they are a floor, not a complete defense.
Revisit with an LLM-based secondary check once a real API key is available to verify it actually works, rather than
shipping an unverifiable one now.

## AD-29: Word-boundary tuning in `INAPPROPRIATE_KEYWORDS` — left-boundary-only for unambiguous profanity, whole-word removed for ambiguous terms

**Decision:** The handful of keywords with no legitimate academic use (`fuck`, `shit`, `bitch`, `asshole`, `porn`,
`nude`) match with a left-boundary-only regex (`\b{keyword}`, not `\b{keyword}\b`), so "fucking" is caught even
though "fuck" isn't a whole-word match against it. Ambiguous terms that have unambiguous legitimate academic
meanings — notably bare `sex` (as in "biological sex," a K-12 biology term) — were removed from the keyword list
entirely rather than tuned, since no boundary rule distinguishes the academic usage from the one that should block.

**Why:** Found both directions while writing tests, not after a false positive/negative shipped. Whole-word-only
matching (`\bfuck\b`) failed to catch "fucking" (no word boundary between "k" and "i"); conversely, a bare `sex`
keyword matched "biological sex" and would have blocked a completely ordinary 5th-grade science question.

**How to apply:** Any new keyword added to `INAPPROPRIATE_KEYWORDS` should be checked against the question "does
this ever appear inside a legitimate K-12 academic sentence?" If yes, don't add it (or add a longer, unambiguous
phrase instead, e.g. not "sex" but a specific slur/phrase that's never academic). If no, prefer the left-boundary
pattern so inflected forms are still caught.

## AD-30: Input PII is a warning, not a block; output PII is a block

**Decision:** `check_input` (`app/quality/guardrails/input_guardrails.py`) flags detected PII (email, phone, SSN,
credit card patterns) as a `"warn"` severity violation — the request still proceeds. `check_output`
(`app/quality/guardrails/output_guardrails.py`) treats PII found in a generated response as `"block"` severity —
the response is replaced with the safe fallback message.

**Why:** A student or teacher typing their own email/phone number into a question (e.g. "my teacher's email is
...") is ordinary, harmless input — blocking it would be a false-positive UX failure for something that poses no
risk. An LLM *generating* text that contains PII (even if sourced from the user's own prior message) is a
different, genuinely risky failure mode worth blocking outright, since the output is what could be screenshotted,
logged elsewhere, or shown to someone other than the original author.

## AD-31: `TeacherExplanationResponse` / `AiEngineClient` DTOs had silently drifted out of sync with Python since Phase 3

**Decision/bug:** Java's public `TeacherExplanationResponse` and `AiEngineClient`'s internal
`AiEngineTeacherExplanationResponse` both lacked a `citations` field — added to Python's response schema back in
Phase 3 (AD-18) and never mirrored on the Java side. Fixed by adding `RagCitation.java` and a `citations` field to
both records, with `@JsonProperty` snake_case mappings for the four citation fields Python sends
(`document_id`, `source`, `chapter`, `topic`, `page_number`).

**Why this went undetected for two phases:** Every prior test and manual verification of this request path failed
*before* reaching JSON deserialization — either a connection error to the (absent) LLM provider, or later, the
HTTP/2-upgrade bug (AD-32) that dropped the request body entirely. This phase was the first time a genuine
`200`-with-real-JSON-body response from Python ever reached Java's Jackson deserialization layer, so it was also
the first opportunity for a field-drift bug to surface at all.

**How to apply:** Added `AiEngineClientTest.java` using `MockRestServiceServer.bindTo(RestClient.Builder)` with a
realistic, hand-written Python-shaped JSON response body (snake_case fields, nested citations with a real
`page_number`) — the first Java test in this project that exercises real JSON round-tripping against the
Python-shaped contract, rather than mocking `AiEngineClient` itself away. Any new field added to a Python response
schema that a Java DTO mirrors should get a corresponding assertion in this test, not just a Python-side schema
change.

## AD-32: `java.net.http.HttpClient` must be pinned to HTTP/1.1 — the HTTP/2 upgrade attempt silently dropped every POST body sent to Python since Phase 2

**Decision:** `RestClientConfig`'s `HttpClient.newBuilder()` now explicitly sets `.version(HttpClient.Version.HTTP_1_1)`.

**Why — this is the most significant bug found in the whole project:** `java.net.http.HttpClient` defaults to
attempting an HTTP/2 (h2c, cleartext) upgrade on every request. Uvicorn's h11 ASGI server doesn't support this
upgrade and silently fails it — resulting in uvicorn receiving a POST request with **no body at all**, which
Python's FastAPI then correctly rejected as `422 Unprocessable Entity: Field required` for `"body"`. This had been
silently breaking *every* Java→Python POST request since Phase 2 (`/teacher/explain`'s proxy), and the resulting
"Unsupported upgrade request" / "Invalid HTTP request received" warnings had appeared in Python's logs for the
entire session — previously misattributed to Docker healthcheck noise rather than investigated as the actual cause
of every downstream 503.

**How it was finally found:** `GlobalExceptionHandler` previously didn't log the exception's cause chain at all —
only the top-level message. Adding `ex.getCause()` as the trailing SLF4J argument surfaced the real `422` from
Python for the first time. From there: confirmed via `docker exec java-app wget --post-data=...` that a body-bearing
POST worked fine issued from inside the same container network (ruling out firewall/network causes), isolating the
bug to something specific about how `RestClient`'s underlying `HttpClient` constructs its POST.

**How to apply:** Any Java service using `java.net.http.HttpClient` (directly, or via Spring's `RestClient`/
`JdkClientHttpRequestFactory`) to talk to a plaintext HTTP/1.1-only backend (uvicorn/h11, or most non-h2c-aware
servers) must explicitly pin `.version(HttpClient.Version.HTTP_1_1)` — do not rely on the default negotiation
behavior. Keep `GlobalExceptionHandler` logging the full cause chain permanently; it is the only reason this was
ever found.

## AD-33: `LazyRagAgent` recurrence #4 — `get_teacher_workflow()`

**Decision:** `teacher_workflow.py`'s `get_teacher_workflow()` now uses `LazyRagAgent` instead of eagerly
constructing `RagAgent(get_shared_vector_store(), ...)`.

**Why:** The same bug class as AD-19/AD-24, surfacing a fourth time for a new reason: Phase 5's input guardrail can
now short-circuit the teacher graph *before retrieval ever runs* (a blocked prompt-injection question never needs
RAG at all), but the vector store/embeddings client was still being constructed regardless, since
`get_teacher_workflow()` built the `RagAgent` eagerly at workflow-construction time. Caught via manual Docker
testing — a prompt-injection question returned `500` instead of the expected clean blocked-response `200`. Fixed
with the same `LazyRagAgent` pattern already established, and a new regression test,
`test_teacher_workflow.py::test_blocked_input_never_builds_the_vector_store`, asserting the vector-store factory is
never invoked when input is blocked.

**How to apply:** Same rule as AD-19/AD-24, now confirmed to recur specifically whenever a new short-circuit path
is added to a graph that already has an eagerly-built, credential-validating dependency — re-audit every
`RagAgent`/similar construction site whenever a new conditional-exit edge is added to a graph, not just at the
original construction site.

## AD-34: Rate limiter is a shared, process-lifetime singleton — tests must reset it explicitly

**Decision:** `InMemoryRateLimiter` gained a `.reset()` method, exposed via `app.state.rate_limiter`, and
`tests/conftest.py` has an autouse fixture that calls it before every test.

**Why:** `app` (the FastAPI instance) is a module-level singleton reused across the entire pytest session, and
`RateLimitMiddleware` carries real hit-count state on it across tests. Without a reset, enough tests hitting a
guarded route (`/teacher`, `/assistant`, `/quiz`, `/knowledge`) in one pytest run could accumulate real request
counts and produce a spurious `429` in an unrelated, later test — a flaky-test risk rather than a production bug,
but one that would have been confusing to debug once it happened.

**Consequence:** `test_rate_limit_middleware.py` deliberately drives the limiter with a guardrail-blocked question
(fast, no network/LLM call) rather than a real question, both to keep the test fast and to avoid the limiter test's
own repeated requests triggering slow LLM-connection-retry behavior.

## AD-35: Jaeger receives OTLP traces directly — no separate OpenTelemetry Collector

**Decision:** Both services export spans via OTLP straight to Jaeger (`jaegertracing/all-in-one`, which has native
OTLP ingestion on `4317`/gRPC and `4318`/HTTP) — there is no intermediate OTel Collector container.

**Why:** An OTel Collector earns its place when you need to fan traces out to multiple backends, do sampling/
filtering/batching centrally, or decouple instrumented services from a specific backend's wire protocol. None of
that applies yet — there's exactly one trace backend (Jaeger) and exactly two instrumented services. Adding a
Collector now would be a new container, a new config file, and a new failure mode for zero present benefit —
exactly the kind of premature infrastructure the engineering spec warns against. Revisit if a second trace backend
or any central sampling/processing requirement shows up.

## AD-36: Metrics are deterministic/first-party (`prometheus_client` + Micrometer), no third-party FastAPI
instrumentator

**Decision:** Python's HTTP request metrics (`http_requests_total`, `http_request_duration_seconds`) are recorded
by a small hand-written `MetricsMiddleware` using `prometheus_client` directly (`app/quality/monitoring/
metrics.py`), not a package like `prometheus-fastapi-instrumentator`. Java's metrics come from Micrometer/Spring
Boot Actuator's own auto-configuration (already on the classpath since Phase 1), just with `micrometer-registry-
prometheus` added to expose them in Prometheus's text format.

**Why:** The app also needs several custom counters that only it knows about — `guardrail_blocks_total`,
`rate_limit_rejections_total`, `audit_events_total` (and Java's `audit_events_received_total`) — which would need
`prometheus_client`/`MeterRegistry` directly regardless of what generates the generic HTTP metrics. Given that,
pulling in a third-party instrumentator just for the generic request-count/duration metrics adds an abstraction
layer with no net reduction in code, and one more dependency to track for version compatibility (a repeated theme
this project tries to avoid — see AD-25's note on treating every new dependency as a thing that can break).

## AD-37: Tracing and metrics export must never block or fail a user-facing request — same rule as audit (AD-27)

**Decision:** `BatchSpanProcessor` (both services) and Prometheus's pull-based `/metrics`/`/actuator/prometheus`
scraping are both inherently non-blocking with respect to normal request handling: span export happens
asynchronously on a background thread/task, and metrics are scraped *from* the app rather than pushed, so a
Prometheus outage can't affect request handling at all. Neither `ai-engine` nor `java-app` has a Docker Compose
`depends_on` relationship on `jaeger`, `prometheus`, or `grafana` — the observability stack can be down, slow, or
never started, and the application services still boot and serve requests normally (tracing/metrics are simply
dropped/unavailable in that case, logged as export failures, never raised to the caller).

**Why:** Verified by design, not just asserted — this mirrors the same non-negotiable property already established
for audit persistence (AD-27): observability is something the application *does*, not something it *depends on*.
An observability stack that can take down the product it's observing is worse than no observability at all.

## AD-38: 100% trace sampling — an explicitly dev/demo-scale setting, not a production default

**Decision:** Both services sample every request (`management.tracing.sampling.probability: 1.0` in Java; the
Python OTel SDK's default `ALWAYS_ON` sampler, left unconfigured).

**Why:** At this project's traffic volume (a handful of manual/test requests), 100% sampling costs nothing and
guarantees every request of interest actually has a trace — valuable for a demo/dev environment where "did my last
request get traced?" should always be yes. Documented explicitly as a setting that does **not** scale to real
production traffic, where blanket 100% sampling would be expensive (storage, bandwidth) for little additional
insight over a well-chosen sampling rate or tail-based sampling strategy.

**How to apply:** Before any real production traffic, revisit both the sampling probability (Java) and configuring
an explicit sampler (Python, currently relying on the SDK default) — likely a low head-sampling rate (e.g. 5-10%)
plus always-sample-on-error, or a tail-based sampling collector if the traffic volume ever justifies adding one
(see AD-35).

## AD-39: No centralized log aggregation (Loki/ELK) — logs stay as structured JSON to stdout

**Decision:** Phase 6 adds trace/metric correlation to the existing JSON logs (AD-11's correlation-ID filter, now
joined by `traceId`/`spanId` in Java's logback output and Python's structlog output) but does not add a log
shipping/aggregation backend. Logs remain queryable only via `docker compose logs`/`docker logs`, not through
Grafana or any searchable index.

**Why:** A full "three pillars" observability stack (metrics + traces + logs, all correlated and queryable in one
place) is the eventual destination, but adding Loki (or an ELK stack) is a meaningfully sized addition on its own —
a new storage backend, a new Promtail/log-shipping agent per container, and new Grafana datasource/dashboard work.
Tracing and metrics were judged the higher-value half of observability to ship first (they answer "is it working"
and "how fast," which nothing in Phases 1-5 could answer at all; logs were already structured and correlatable by
request ID since Phase 1). Explicitly scoped out rather than silently skipped — see `DEVELOPMENT_STATUS.md`.

**How to apply:** If/when log aggregation is added, the trace/span IDs already present in every log line (AD-37's
correlation work) are exactly what makes "click a trace in Grafana, jump to its logs" possible — no further
logging changes should be needed on that day, only the aggregation backend itself.

## AD-40: A bind mount's target can't be a subdirectory of another read-only bind mount's target

**Decision/bug:** Grafana's dashboard-JSON directory is mounted at `/var/lib/grafana/dashboards-json` (a path
under the writable `grafana_data` named-volume mount), not nested inside
`/etc/grafana/provisioning/dashboards` (the read-only mount carrying `dashboards.yml`, which points `path:` at
the former).

**Why:** Found via a real Docker Compose failure, not caught by any dry review of the compose file. The first
attempt mounted the dashboard JSON directory at `/etc/grafana/provisioning/dashboards/json` — a path *inside* the
`dashboards:ro` mount. Docker's container init has to create that subdirectory as a new mountpoint before it can
bind-mount anything there, and it cannot create a directory inside a filesystem that's already mounted read-only
— `grafana-1` failed outright with `mkdirat ... read-only file system`, and Compose correctly refused to start any
other service once that happened (`depends_on` fan-out treats a sibling's failure as fatal for anything gated on
it).

**How to apply:** Never nest a second bind mount's target path inside a first bind mount's target path when the
first is `:ro`. Either mount both at non-overlapping top-level paths, or make the outer mount writable, or (as
here) point the config file's own path reference at a sibling location instead of a child one.

## AD-41: AI-generated questions populate the same editable list a teacher fills in by hand, not a separate preview

**Decision:** `POST /api/v1/quizzes/generate-questions` (new Java endpoint, proxying to the existing Phase 4 Quiz
Agent via Python's `/api/v1/quiz/generate`) returns plain, unpersisted question data in exactly the shape the
Create Quiz page's question list already uses. The frontend drops the result straight into the same `questions`
state the manual "+ Add question" flow edits — there is no separate "AI draft" view the teacher has to accept
before it becomes editable.

**Why:** The user's request was specifically that the app "ask number of questions and then generate questions
itself" while looking at the manual quiz builder — the natural reading is that AI generation should be a
faster way to *start* the same editable list, not a parallel feature with its own review/accept step. Reusing the
exact `QuizQuestion` shape end-to-end (Python's `GeneratedQuizQuestion` → Java's `GeneratedQuestion` →
`QuizQuestion` in the frontend) means zero new UI for displaying/editing generated questions was needed — the
existing question-editing UI (add/remove options, change the correct answer, edit text) already works on them.

**Consequence:** Generating replaces the current question list outright. Since that's destructive to any
manually-typed content, the frontend asks for confirmation first if any question already has non-empty text —
see `CreateQuizPage.tsx`'s `handleGenerate`. Nothing is persisted until the teacher clicks "Save Quiz", same as
the fully-manual flow; a failed generation (no LLM key, guardrail block, network error) leaves the existing
question list completely untouched, since the state update only happens after a successful response.

**Consequence:** This endpoint is a thin proxy — Java does no persistence and doesn't scope anything to the
authenticated teacher (there's nothing teacher-specific to scope; the generated questions aren't saved anywhere
until the normal `POST /api/v1/quizzes` call). Authentication is still enforced by `SecurityConfig`'s default
`anyRequest().authenticated()` rule, it's just not reflected in the controller method's parameters.

## AD-42: Removed the community `opentelemetry-instrumentation-fastapi` package — `fastapi>=0.165` already
instruments itself natively

**Decision:** `app/quality/monitoring/tracing.py` no longer calls `FastAPIInstrumentor.instrument_app(app)`.
`opentelemetry-instrumentation-fastapi` was removed from `requirements.txt` entirely. `configure_tracing()` now
only builds the `TracerProvider`/OTLP exporter and instruments `httpx` (for outgoing calls); it no longer takes
an `app` parameter at all.

**Why:** Found via real user testing, not caught during Phase 6's own verification (which only ever exercised
guardrail-*blocked* requests — see Phase 6's honesty note — never a request that reached deep application code
and then genuinely failed). The user tried the new AI-quiz-generation feature and saw a scary
`ExceptionGroup`/`create_collapsing_task_group` traceback in the AI engine's logs. Investigating it surfaced
something neither Phase 6 nor any earlier phase had checked: `fastapi==0.165.0` (pinned back in Phase 4 for an
unrelated MCP/starlette compatibility reason — AD-25) ships its **own built-in, native OpenTelemetry
instrumentation**, enabled by default, that creates HTTP server spans from the same global `TracerProvider` and
correctly extracts incoming W3C trace context — with zero extra code. Phase 6 added the community
`opentelemetry-instrumentation-fastapi` package on top of this without knowing it was redundant, double-wrapping
the ASGI app (confirmed by inspecting the actual stack trace: both `opentelemetry/instrumentation/fastapi` and
`fastapi/telemetry/_asgi.py` appeared in it).

**What this fix actually resolved:** Removing the community instrumentor eliminates one real, unnecessary layer
of ASGI wrapping and one now-redundant dependency. Verified via Docker: traces still appear correctly in Jaeger
after the change — in fact with *more* detail than before (FastAPI's native layer adds `fastapi.dependencies`/
`fastapi.endpoint`/`fastapi.serialization` child spans for free), and the existing manual spans
(`teacher_graph.invoke`, etc.) and log/trace correlation (`trace_id`/`span_id` in structlog output) both
continued working identically, confirmed by matching an exact `trace_id` between a log line and its Jaeger trace.

**What this fix did NOT resolve, and why that's the correct stopping point:** The `ExceptionGroup` log noise
itself is a **separate, pre-existing issue, unrelated to Phase 6 or to this fix** — confirmed by reproducing the
identical `create_collapsing_task_group`/`ExceptionGroup` crash log on `/teacher/explain`, a code path unchanged
since Phase 2, and by reproducing the same signature in a minimal standalone FastAPI app with zero custom
middleware and zero OpenTelemetry involved at all. The mechanism: when an unhandled exception reaches the
registered catch-all `@app.exception_handler(Exception)`, Starlette correctly calls the handler and sends a
clean response (confirmed: the client always receives the correct status code and JSON body, matching
`AiEngineUnavailableException`'s clean `503` on the Java side) — but the pinned `starlette==1.10.0`/`anyio`
combination *also* separately logs the full exception traceback at the ASGI level via uvicorn's own
`run_asgi`, formatted as an `ExceptionGroup` because the original failure in this app's error paths
(an `anyio.create_task_group()`-managed subprocess or connection failure, e.g. the MCP client's `stdio_client`
or an LLM provider's connection error) is itself raised from inside a task group. This has evidently been
happening on *every* LLM/MCP connection failure since Phase 2 — it was simply never noticed before because
nobody had grepped the AI engine's raw Docker logs for `ExceptionGroup` specifically; every prior phase's
"clean failure" verification checked the client-facing response only, which has always been correct.

**Initial call to not fix the remaining noise further, and why that was revisited:** The first pass at this
investigation concluded the remaining `ExceptionGroup` log noise was a Starlette/anyio internals interaction not
worth the risk of touching, since the client-facing response was always correct regardless. Asked the user
directly whether to invest in the deeper fix anyway (given they'd flagged this twice); they asked for it — see
AD-43 for the actual fix and why it turned out to be cheaper and more conclusive than first estimated.

## AD-43: Converted the three custom ASGI middlewares from `BaseHTTPMiddleware` to raw ASGI middleware

**Decision:** `CorrelationIdMiddleware`, `RateLimitMiddleware`, and `MetricsMiddleware` no longer subclass
`starlette.middleware.base.BaseHTTPMiddleware`. Each is now a plain ASGI middleware class implementing
`__call__(self, scope, receive, send)` directly — intercepting the outgoing `send` callable to read the
response status/inject a header, instead of using `BaseHTTPMiddleware`'s `dispatch(request, call_next)` pattern.

**Why:** Root-caused the `ExceptionGroup`/`create_collapsing_task_group` log noise from AD-42 to
`BaseHTTPMiddleware` itself: its `__call__` runs the downstream app inside an `anyio.create_task_group()`
(`starlette/middleware/base.py`, via `starlette._utils.create_collapsing_task_group`) so that `call_next` and the
middleware's own `dispatch` body can run concurrently. With three of these nested (our three middlewares, plus
the `Starlette.ExceptionMiddleware`/`ServerErrorMiddleware` layers underneath), an exception originating from
*another* task group deeper in the stack — e.g. the MCP client's `stdio_client`, or an LLM SDK's own connection
retry logic — occasionally failed to collapse cleanly back into a single plain exception at every nesting level,
and uvicorn's own ASGI-level exception logging printed the still-grouped result. This was confirmed empirically:
a minimal standalone FastAPI app with zero custom middleware reproduced the identical signature, proving the
*count* of `BaseHTTPMiddleware` layers wasn't strictly required to trigger it — but removing all of ours still
eliminated it in this app, and is the one part of the interaction actually within this project's control. Pure
ASGI middleware doesn't use `call_next`/task groups at all, so there's nothing for a downstream exception to
interact with.

**Result:** Verified via Docker — the exact same failure (an MCP connection error on `/api/v1/quiz/generate`)
now logs a single, ordinary Python traceback (the same kind the Java side's `GlobalExceptionHandler` already
logs for its own catch-all), with no `ExceptionGroup` wrapping at all. Confirmed zero behavior change for
clients: correlation ID round-trips (explicit header preserved, one auto-generated when absent), rate limiting
still returns `429` after the configured budget, metrics are still recorded with identical labels, and
log/trace correlation (`request_id` + `trace_id`/`span_id` together in one structlog line) still works. All 117
Python tests passed unmodified — the external contract of each middleware was fully preserved.

**How to apply:** Default to pure ASGI middleware (`__call__(scope, receive, send)`) over `BaseHTTPMiddleware`
for new middleware in this app, unless something specifically needs `BaseHTTPMiddleware`'s request/response
object convenience (e.g. buffering and re-reading the request body) — that convenience is not free, and this is
the second time in this project an `anyio`-task-group-based abstraction (the first was AD-26's MCP client fix)
has produced confusing exception propagation under real failure conditions.

## AD-44: Raised `AI_ENGINE_READ_TIMEOUT_MS`'s default from 5s to 60s, and wired it through Docker Compose

**Decision:** The Java→Python `RestClient`'s read timeout default (`AiEngineProperties`, `application.yml`,
`.env.example`) changed from `5000` to `60000`. `docker-compose.yml`'s `java-app` service now explicitly passes
`AI_ENGINE_CONNECT_TIMEOUT_MS`/`AI_ENGINE_READ_TIMEOUT_MS` through — previously it did not pass either at all,
so the Compose stack always silently used `application.yml`'s hardcoded fallback regardless of `.env`.

**Why:** Found via real user testing with a genuine `ANTHROPIC_API_KEY` configured — the only environment in
this entire project, across every phase, where a request has ever actually reached a live LLM provider rather
than failing instantly on "no network path" (see AD-16 and every phase's honesty notes). The Anthropic SDK's own
retry/backoff on a transient connection error (visible in the AI engine's logs as `Retrying request to
.../v1/messages`) took longer than 5 seconds, so Java's `RestClient` gave up first with a `ResourceAccessException:
Request timed out`, surfaced to the teacher as the same generic `AiEngineUnavailableException` message a genuine
AI-engine-side failure produces — technically correct, but needlessly impatient for a request that was still
legitimately in progress. This is the first time this specific gap was observable: every earlier phase's "clean
failure" testing (AD-16, Phase 2-6 verification) only ever exercised the *instant*-failure path (no network at
all), which never approaches any timeout at all, let alone a 5-second one.

**Why 60s, not something per-endpoint:** All AI-calling endpoints share one `RestClient` bean/timeout
(`RestClientConfig`) — splitting a shorter timeout for `/health` from a longer one for genuine LLM calls would
need a second `RestClient` bean (and a decision about which endpoints use which), which is more complexity than
the actual problem (nothing in this app currently needs a *fast* failure on a slow-but-working LLM call) justifies.
60 seconds comfortably covers a real model round trip plus a couple of provider-side retries, while still bounding
worst-case wait time to something a synchronous HTTP request can reasonably ask a teacher to wait for.

**Consequence:** A genuinely hung or extremely slow AI engine now takes up to 60s to report `503` to the
teacher, instead of 5s — an explicit, deliberate trade: slower failure reporting in the rare truly-broken case, in
exchange for not cutting off slow-but-working real LLM calls. Revisit if a future endpoint (e.g. a cheap health
check reused for liveness probes) needs to stay fast regardless of what else shares this client.

## AD-45: MCP subprocess spawning now passes the full parent environment — the SDK's default silently
dropped every LLM provider key since Phase 4

**Decision:** `mcp_stdio_session` (`app/integration/mcp/mcp_client.py`) now constructs
`StdioServerParameters(..., env=os.environ.copy())` explicitly, instead of omitting `env` entirely.

**Why — the most significant bug found via the user's testing so far:** With `env` unset,
`StdioServerParameters` falls back to the official `mcp` SDK's `get_default_environment()`, which
**deliberately only inherits a small security allowlist** — on Linux, exactly `HOME`, `LOGNAME`, `PATH`,
`SHELL`, `TERM`, `USER` (confirmed by reading the SDK's own source,
`mcp.client.stdio.DEFAULT_INHERITED_ENV_VARS`). That default makes sense for connecting to an arbitrary
*third-party* MCP server, where leaking the parent process's secrets would be a real risk. It is wrong here:
the process being spawned is our own first-party code (`mcp_servers/quiz_management_server.py`), running in the
same trusted container, and `get_chat_model()`/`get_settings()` inside that subprocess need the exact same
`ANTHROPIC_API_KEY`/`LLM_PROVIDER`/etc. the parent `ai-engine` process already has. Without them, every MCP tool
call that constructs its own LLM client (`generate_quiz`; `evaluate_assignment`'s feedback-generation path for
wrong answers) has been running with **no API key and no provider configuration at all** since Phase 4 — this
had been true in every verification this project has ever done, completely invisible, because a missing API key
and a missing network path produce the same generic connection failure a guardrail/test can't tell apart without
a real key to compare against.

**Why this was only found now:** Every test and manual verification across Phases 4-6 ran without any real
provider API key in the environment at all (see AD-16 and every phase's honesty notes) — so quiz generation
"failing cleanly with a connection error" looked completely normal and expected, identical to how it would look
whether or not the subprocess environment was correctly propagated. The bug only became observable the moment
a user tested this feature with a genuine `ANTHROPIC_API_KEY` configured: the *parent* process could reach
Anthropic's servers just fine (confirmed directly: `GET https://api.anthropic.com` from inside the `ai-engine`
container returned a real `404`, not a connection error), but the MCP subprocess still failed, because the key
never reached it.

**How found:** Read the installed `mcp` package's own source (`StdioServerParameters.env`'s docstring points at
`get_default_environment()`; that function's implementation shows the literal allowlist) rather than guessing —
consistent with this project's established practice of verifying library behavior empirically instead of from
assumption (see AD-13).

**Verification:** Added `test_call_mcp_tool_passes_the_parent_processs_environment_to_the_subprocess`
(`tests/integration/test_mcp_client.py`), using a new minimal test-only MCP server
(`tests/fixtures/echo_env_mcp_server.py`) that echoes an environment variable's value back from inside the
spawned subprocess — independent of any real LLM call, so it runs in CI/this sandboxed environment without a
provider key. Confirmed failing (returns `""`) against the pre-fix code and passing against the fix. Full Python
suite: 118 passed, 2 skipped (one new test, no regressions).

**Consequence:** Passing the full environment is safe specifically *because* the subprocess is our own trusted,
first-party code with a fixed, known set of tools — this reasoning would not apply to a hypothetical future MCP
integration that spawns genuinely third-party server code, which should keep the SDK's restrictive default (or an
explicit, narrow allowlist) instead.

## AD-46: Omit `temperature` entirely for the Claude 5 model family — Anthropic removed the parameter, not just
changed its default

**Decision:** `app/ai/llm_factory.py` now checks the configured model name against a small, explicit
`_MODELS_WITHOUT_TEMPERATURE_SUPPORT` set (`claude-sonnet-5`, `claude-sonnet-5-5`, `claude-opus-5`,
`claude-fable-5`, `claude-fable-5-1`, `claude-mythos-5`) before passing `temperature` to `init_chat_model`,
rather than always passing `settings.llm_temperature` unconditionally.

**Why — found via the same live-API-key testing session as AD-44/AD-45, the fourth and final bug in that
chain:** With the MCP environment-propagation bug (AD-45) fixed, quiz generation finally reached Anthropic's API
for real — and Anthropic rejected the request outright with `400 invalid_request_error: "temperature" is
deprecated for this model`. Confirmed via web research (not guessed — this is dated well past this model's
training cutoff): Anthropic removed the sampling parameters (`temperature`/`top_p`/`top_k`) entirely for the
whole Claude 5 generation (Opus 5, Sonnet 5, Fable 5.1, and their variants) — sending *any* value, including
what this app considered its ordinary configured default (`LLM_TEMPERATURE=0.3`), triggers the error. Older
models (Claude 4.5 and earlier, e.g. Haiku 4.5) are unaffected and still use the parameter normally. This is a
real correctness bug in the project's own shipped defaults: `.env.example`'s own default `LLM_MODEL=claude-sonnet-5`
was broken out of the box for anyone who plugged in a real `ANTHROPIC_API_KEY` — invisible for the entire
project's history because this was the first time any environment had a working key and network path at once.

**Why an explicit model-name set, not a regex or a try/retry-without-temperature fallback:** A regex risks
false-positives/negatives against model names this project doesn't control the format of; a try/fail/retry
approach doubles latency and round-trips on every affected model forever, for a condition that's actually
static per model. An explicit set is the most predictable, most testable option, at the cost of needing a
one-line update whenever Anthropic ships a new model with the same limitation (or lifts it) — an acceptable,
low-frequency maintenance cost for a provider-specific quirk like this.

**Verification:** `test_get_chat_model_omits_temperature_for_claude_5_family_models` and
`test_get_chat_model_still_sets_temperature_for_older_models` (`tests/unit/test_llm_factory.py`) assert directly
on the constructed `ChatAnthropic` instance's `.temperature` attribute (`None` vs. the configured value) —
`init_chat_model` doesn't validate credentials or reach the network at construction time (AD-14), so this is
fully unit-testable without a real key. Then verified live, for real, using the reporting user's own configured
`ANTHROPIC_API_KEY`: `POST /api/v1/quiz/generate` for "fractions", Grade 5 returned a genuine, correct,
LLM-generated multiple-choice quiz with a real `200` — **the first fully successful end-to-end LLM response in
this project's entire history**, across every phase's "no live LLM call was possible" honesty notes (AD-16 and
others). That caveat now has its first exception, specific to this flow, verified with the user's own key rather
than one available in this sandboxed environment.

Sources consulted for the Claude 5 temperature removal: [icereed/paperless-gpt#1003](https://github.com/icereed/paperless-gpt/issues/1003),
[earendil-works/pi#7961](https://github.com/earendil-works/pi/pull/7961),
[Bino5150/lumina#5](https://github.com/Bino5150/lumina/issues/5).

## AD-47: Java proxy for `/knowledge/upload` — resolves AD-20's "not yet" with a plain `MultiValueMap`, not
`MultipartBodyBuilder`

**Decision:** Added `POST /api/v1/knowledge/upload` (`KnowledgeController.java`) and
`AiEngineClient.uploadDocument(...)`, proxying teacher-uploaded curriculum documents through to Python's
existing `/api/v1/knowledge/upload` (Phase 3). This resolves AD-20's deliberate Phase-3 scope cut ("no Java
proxy yet") now that a teacher-facing UI needs it. `application.yml` also raises Spring's default multipart
limits (1MB file / 10MB request) to 20MB/25MB (`KNOWLEDGE_UPLOAD_MAX_FILE_SIZE`/`_MAX_REQUEST_SIZE`) — the
defaults are too small for a real curriculum PDF.

**Why `LinkedMultiValueMap<String, Object>`, not `MultipartBodyBuilder`:** The first implementation used
`org.springframework.http.client.MultipartBodyBuilder`, which seems like the obvious, modern choice — but it
failed at runtime with `NoClassDefFoundError: org/reactivestreams/Publisher`. That class has `Publisher`-
accepting overloads (for WebFlux/reactive request bodies) baked into its bytecode, which the JVM tries to
resolve during class verification/loading even though this app never calls those specific overloads — and
`reactive-streams` isn't on the classpath at all (this app has no WebFlux dependency, only synchronous
`RestClient`). Found via a real test run, not guessed. The older, pre-reactive idiom — a plain
`LinkedMultiValueMap<String, Object>` of `Resource`/`String` values, processed by Spring's
`FormHttpMessageConverter` — has no such dependency and is what `RestTemplate`-era code has always used for
multipart uploads.

**A second bug found via the same test run**: a missing required `@RequestParam` (e.g. no `subject` field sent)
produced a `500 "An unexpected error occurred"` instead of a `400` — `GlobalExceptionHandler`'s existing
handlers covered `@RequestBody` validation failures (`MethodArgumentNotValidException`) but not
`MissingServletRequestParameterException`/`MissingServletRequestPartException`, which no prior endpoint in this
app had ever triggered (every other endpoint takes a JSON `@RequestBody`, not bare form `@RequestParam`s).
Fixed by adding both to the existing exception-handling pattern.

**Verification:** `KnowledgeControllerTest` (success, missing-auth, missing-subject-now-returns-400) and a new
`AiEngineClientTest.uploadDocument_...` test (real-JSON-shape deserialization, same `MockRestServiceServer`
pattern as every other client test). Live, through the full Docker stack with a real teacher JWT: the multipart
request correctly reached Java → Python and failed with Python's genuine "missing OpenAI credentials" error
(no real `OPENAI_API_KEY` in this environment) — proving the proxy plumbing itself is correct up to the point
where a real embeddings key would be needed, consistent with every other AI feature's honesty notes in this
project.

# OpenScholar Roadmap

> For a plain-English explanation of the project and terminology, begin with
> [START_HERE.md](START_HERE.md).

**Current phase:** Milestone 5 active — document ingestion
**Portfolio scope:** Milestones 0–15
**Legend:** ✅ complete · 🟡 active/in review · ⬜ pending

Milestone 0 was accepted on 2026-07-24 after the learner selected labelled
abstract evidence in ADR-005. No application code or project scaffolding was
created in this milestone.

## Ordering changes from the proposed roadmap

The overall scope is retained with two refinements:

1. Deterministic citation integrity moves before LangGraph. A multi-agent graph
   should inherit a tested evidence contract rather than invent it.
2. Security fixtures start with the first external document and grow in every
   milestone. Milestone 13 is a focused robustness gate, not the first time
   security is considered.

The single-agent slice remains before the general connector/ingestion/retrieval
architecture. It will use the thinnest real protocols required for one vertical
path, then those contracts will be hardened without discarding the slice.

## Milestones

### ✅ Milestone 0 — Scope and architecture

**Outcome:** A precise first-use-case contract, boundaries, domain model,
evidence policy, success metrics, risks, and architecture decisions.

**Artifacts:** `START_HERE.md`, `README.md`, `ARCHITECTURE.md`, `ROADMAP.md`,
and `LEARNING_LOG.md`.

**Exit criteria:**

- product, MVP, and non-goals are explicit;
- free model/embedding profiles and switching strategy are documented;
- component and agent contracts are reviewable;
- source-access tiers, terminal outcomes, provisional resource bounds, measurable
  targets, and risk mitigations are defined;
- ADR-005 records the learner's labelled-abstract policy and its evidence
  boundary; and
- no application code or premature scaffolding exists.

### ✅ Milestone 1 — Professional project foundation

**Outcome:** A reproducible Python 3.12 repository that proves configuration,
logging, tooling, packaging, and one health path work.

**Planned work:** Initialise Git and `uv`; add only the necessary package/API
structure; configure Ruff, mypy, pytest, pre-commit, settings, structured
logging, `.env.example`, and a minimal health command or endpoint.

**Exit criteria:** Fresh setup is documented; health path, unit tests, lint, and
type checks pass; no paid key or large model download is required.

### ✅ Milestone 2 — Local LLM boundary

**Outcome:** Application code can request validated structured output without
depending on Ollama types.

**Planned work:** `LanguageModel` protocol, Ollama adapter, fake model, Pydantic
schema output, timeouts, typed failures, one repair attempt, environment model
switching, and hardware preflight/benchmark.

**Completed on 2026-07-26:** Provider-independent async protocol; immutable
request, response, and reproducibility metadata; real Ollama HTTP adapter;
schema validation; typed unavailable, timeout, and invalid-output failures; one
bounded repair; scripted offline fake; environment-selected profiles; hardware
preflight; opt-in benchmark; and offline plus opt-in integration tests.

**Exit criteria:** Unit contract tests pass offline; opt-in Ollama integration
test covers success/unavailable/timeout/invalid-output paths; selected hardware
profile is documented.

**Acceptance evidence:** `make check` and
`uv run pre-commit run --all-files` pass. The default test run has 24 passing
tests and four deliberately skipped live-Ollama cases. Preflight selected the
Default 16 GiB profile on the reference Apple M5 MacBook Air. After local
installation, all four opt-in Ollama integration cases passed. The cold
benchmark took 20.284 seconds and recorded the resolved model digest and
24.74 completion tokens/second; the tiny six-token sample is an integration
measurement, not a general performance claim.

### ✅ Milestone 3 — Single-agent evidence slice

**Outcome:** One focused question produces a basic cited answer from one real
source connector, creating the baseline for later comparisons.

**Planned work:** Minimal `SourceConnector` contract; 1–3 arXiv queries; 3–8
selected works; bounded normalisation; evidence selected according to ADR-005;
one researcher/writer call; an evidence brief of at most 800 words; and a small
referential/excerpt citation primitive. No uploads, embeddings, vector database,
LangGraph, API, or UI belong in this slice.

**Completed on 2026-08-05:** Provider-independent connector contract and fake;
bounded real arXiv Atom adapter; stable normalised sources and abstract evidence;
one structured researcher/writer call; deterministic citation resolution and
800-word gate; explicit verified, insufficient-evidence, execution-failure, and
verification-failure results; adversarial and empty-result fixtures; and a live
command-line demo.

**Exit criteria:** A reproducible demo answers one fixture question or returns
`completed_insufficient_evidence`; citations resolve to exact stored passages;
connector/model fakes cover unit tests; prompt injection and empty-result
fixtures fail safely. M7 later generalises and hardens this primitive rather
than implementing a second incompatible citation path.

**Acceptance evidence:** `make check` and pre-commit pass with 42 offline tests
passing and five opt-in integrations skipped. The live arXiv integration test
passes. The fixed live demo selected three arXiv abstracts, made one local model
call with thinking disabled, produced a 281-word verified brief in 24.455
seconds, and recorded the resolved model digest. Two earlier over-broad demo
runs timed out safely without publishing a report; their result led to the
three-results-per-query limit and bounded 2,048-token non-thinking generation.

### ✅ Milestone 4 — Source connector architecture

**Outcome:** Two structured scholarly sources behave through the same
normalised contract.

**Planned work:** Harden connector protocol; add OpenAlex; canonical identifiers
and cross-source deduplication; field-level metadata provenance; rate limiting,
caching, access notes, timeouts, bounded retries, anonymous and optional-free-key
paths, quota preflight/fail-closed no-spend enforcement, and connector-specific
integration tests.

**Completed on 2026-08-05:** Real arXiv and anonymous/optional-key OpenAlex
connectors; exact DOI/arXiv/OpenAlex aliases; deterministic cross-source merge
with field provenance; visible partial-outage warnings; conservative request
spacing; in-memory TTL caches; bounded transient retries; access notes; and
fail-closed OpenAlex quota handling. Keyed search preflights daily allowance and
refuses accounts with prepaid balance; anonymous search cannot reach paid usage.

**Exit criteria:** arXiv and OpenAlex return valid `SourceRecord` objects; the
same DOI/arXiv work is merged with aliases preserved; partial outages are
visible and recoverable; OpenAlex free-quota exhaustion cannot trigger paid
usage and returns an explicit state.

**Acceptance evidence:** 50 offline tests pass and six opt-in integrations skip
by default. Combined live arXiv and anonymous OpenAlex integration tests pass in
1.91 seconds. Unit fixtures prove exact-identifier merging, non-merging on title
similarity alone, cached responses, partial outages, 429 handling, exhausted
daily allowance, and prepaid-balance refusal.

### 🟡 Milestone 5 — Document ingestion

**Outcome:** Supported content becomes immutable, idempotent, traceable chunks.

**Planned work:** PDF, Markdown, plain-text, and permitted HTML parsing;
normalisation; artifact storage; checksums; parser/chunker versioning; stable
IDs; file/resource limits; source-access/media validation; parse-quality
warnings; duplicate prevention.

**Exit criteria:** Re-ingesting unchanged content creates no duplicate document
or chunks; page/character locators resolve; malformed and adversarial fixtures
produce typed failures; OCR is clearly out of scope.

### ⬜ Milestone 6 — Local retrieval and retrieval evaluation

**Outcome:** Evidence can be indexed and retrieved locally through a testable
port.

**Planned work:** BGE embedding adapter, local Qdrant adapter, in-memory test
adapter, metadata filters, dense retrieval, simple lexical baseline, labelled
query/passage fixtures, and embedding-configuration fingerprinting.

**Exit criteria:** Recall@10 is measured against the target; changing embedding
model cannot mix incompatible vectors; index rebuild is documented; reranking
is added only if an experiment justifies it.

### ⬜ Milestone 7 — Evidence and citation contract

**Outcome:** Claims, excerpts, chunks, sources, and bibliography entries form a
deterministically verified provenance chain.

**Planned work:** `EvidenceItem`, `Finding`, `Claim`, and `Citation` schemas;
exact-span resolution; allowed-ID catalogue; coverage calculation; fabricated,
cross-source, altered-excerpt, and unsupported-claim tests.

**Exit criteria:** Referential and exact-excerpt validity reach 100% on tests;
invalid reports are blocked; semantic support is explicitly distinguished from
reference integrity and has a human-labelled evaluation path.

### ⬜ Milestone 8 — Bounded LangGraph workflow

**Outcome:** Planner, Researcher, Critic, and Writer coordinate through typed,
inspectable state and bounded conditional edges.

**Planned work:** Independent node implementations and tests, conditional
approve/revise/insufficient edges, node/event budgets, at most two revisions,
in-process checkpointing behind a state port, and graph visualisation.

**Exit criteria:** Nodes pass independently; graph cannot loop indefinitely;
all state mutations are attributable; critic failure is not treated as
approval; baseline and graph run the same demo question.

### ⬜ Milestone 9 — FastAPI run lifecycle

**Outcome:** A typed HTTP API starts and inspects bounded research runs.

**Planned work:** Request/response schemas; start/status/report/source/evidence
endpoints; application service; error mapping; cancellation semantics; local
resource policy; OpenAPI documentation; integration tests.

**Exit criteria:** Happy path and invalid input, conflict, unavailable model,
timeout, insufficient evidence, and failed-run responses are tested; business
logic remains outside endpoint functions.

### ⬜ Milestone 10 — Streamlit inspection UI

**Outcome:** A local user can submit a question/files and inspect progress,
evidence, report, and failures.

**Planned work:** Minimal professional screens, polling/status, source/evidence
panels, agent-event summaries, report rendering/export, upload limits, and
actionable failures.

**Exit criteria:** The complete demo is usable without a terminal after setup;
citations open their evidence passage; the UI does not duplicate domain logic.

### ⬜ Milestone 11 — Durable local persistence

**Outcome:** Runs survive process restart without treating the vector index as
the source of truth.

**Planned work:** PostgreSQL schema and migrations, repositories for runs,
sources/documents, events and reports, local artifact references, transaction
boundaries, explicit delete-run behaviour across authoritative and derived
stores, cleanup/retention policy, and repository integration tests.

**Exit criteria:** A stopped/restarted application can inspect completed runs;
schema migrations are reproducible; large artifacts are not duplicated in
relational rows; Qdrant can be rebuilt.

### ⬜ Milestone 12 — Product evaluation and ablations

**Outcome:** Versioned measurements show where the system works and whether the
agent architecture earns its complexity.

**Planned work:** At least 10 questions and 30 labelled retrieval examples;
retrieval relevance, citation validity/coverage/support, completeness,
unsupported claims, latency, memory, retries, failures; compare single-agent,
multi-agent, and critic-disabled runs; version the annotation rubric, blind
variant labels, double-review a sample, and report uncertainty.

**Exit criteria:** Results include configurations and hardware; failures are
analysed; no “multi-agent is better” claim is made without supporting results.

### ⬜ Milestone 13 — Security and robustness gate

**Outcome:** The accumulated safety controls withstand a focused adversarial
suite.

**Planned work:** Prompt-injected documents, malformed/oversized PDFs, URL and
media validation, unavailable/slow Ollama, invalid structured output, connector
failure, duplicates, empty retrieval, citation fabrication, cancellation, and
loop-limit tests; threat model and limitations.

**Exit criteria:** Every scenario has an expected safe state and actionable
error; tool permissions remain fixed; resource limits are enforced before
expensive work.

### ⬜ Milestone 14 — Containers and CI

**Outcome:** Setup and quality checks are reproducible locally and in a free
public-repository CI path.

**Planned work:** Minimal Dockerfiles, Docker Compose for required local
services, health checks, volumes, GitHub Actions for lint/type/unit tests, and
optional integration profiles that do not download a large model in CI.

**Exit criteria:** Documented compose setup passes health checks; CI passes
without secrets or model downloads; failure/recovery guidance is tested.

### ⬜ Milestone 15 — Portfolio handoff

**Outcome:** A recruiter can understand, run, evaluate, and discuss the project
without inflated claims.

**Planned work:** Architecture and workflow images, demo recording/screenshots,
benchmark tables, trade-offs, limitations, troubleshooting, CV bullets, likely
interview questions, and future-work priorities.

**Exit criteria:** Fresh-machine instructions are exercised; the demo is
reproducible; metrics are traceable; README clearly separates implemented,
evaluated, and planned capabilities.

## Dependency path

```mermaid
flowchart LR
    M0[M0 Scope] --> M1[M1 Foundation]
    M1 --> M2[M2 LLM port]
    M2 --> M3[M3 Baseline slice]
    M3 --> M4[M4 Sources]
    M4 --> M5[M5 Ingestion]
    M5 --> M6[M6 Retrieval]
    M6 --> M7[M7 Evidence contract]
    M7 --> M8[M8 Multi-agent graph]
    M8 --> M9[M9 API]
    M9 --> M10[M10 UI]
    M9 --> M11[M11 Persistence]
    M8 --> M12[M12 Evaluation]
    M10 --> M13[M13 Robustness]
    M11 --> M13
    M12 --> M13
    M13 --> M14[M14 Docker and CI]
    M14 --> M15[M15 Portfolio]
```

Evaluation fixtures and security cases grow alongside M3–M11 even though their
focused acceptance gates occur later.

## Quality gate for every implementation milestone

A milestone is accepted only when:

- the scoped behaviour runs and incomplete behaviour is named;
- relevant unit/integration tests pass and their exact commands are recorded;
- Ruff and type checking pass, or a narrowly justified exception is documented;
- failure paths and resource bounds are exercised;
- public behaviour and architecture documentation match implementation;
- no paid service, fabricated citation, fabricated metadata, or committed secret
  is required;
- the learner can explain the request flow and key trade-off; and
- the next milestone does not begin until the current review is accepted.

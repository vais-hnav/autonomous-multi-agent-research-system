# OpenScholar Architecture

> This is the detailed technical blueprint. New readers should begin with
> [START_HERE.md](START_HERE.md).

**Status:** Milestone 4 source architecture implemented; Milestone 5 active
**Last updated:** 2026-08-05
**Implementation status:** Verified arXiv baseline plus normalized arXiv/OpenAlex
discovery, provenance, exact-ID deduplication, and no-spend controls exist;
document ingestion is in progress

## 1. Product definition

OpenScholar is a single-user, local-first research-assistance system. It accepts
a focused scholarly question and optional local documents, discovers a bounded
corpus through approved structured sources, converts the corpus into traceable
evidence, and produces a structured literature brief through a bounded AI
workflow. Every important externally verifiable claim must point to immutable
source passages that the user can inspect.

The system helps a reader explore literature; it is not a systematic-review
engine, a source of professional advice, or a mechanism for determining truth.

### 1.1 Portfolio-MVP use-case contract

| Property | Initial contract |
|---|---|
| User | One local user, one active run |
| Domain | English-language CS/AI literature |
| Question | One focused comparison, synthesis, or state-of-evidence question |
| Discovered corpus | arXiv and OpenAlex, at most 12 deduplicated works |
| User corpus | At most five PDF, Markdown, or text files |
| Evidence | Legally accessible tiered evidence stored as stable passages; labelled abstracts are permitted under ADR-005 |
| Output | 1,000–1,500-word Markdown brief plus machine-readable report data |
| Report sections | Summary, approach, findings, disagreements, limitations, bibliography |
| Citations | Claim-to-chunk links with exact excerpt and human-readable source metadata |
| Autonomy | Bounded steps, tools, retries, documents, time, and revision loops |

### 1.2 First executable slice

Milestone 3 implements a smaller baseline, not the target architecture above:

| Property | Baseline slice |
|---|---|
| Input | One focused English CS/AI question; no uploads |
| Discovery | arXiv only; 1–3 queries and 3–8 selected works |
| Evidence | Labelled abstract-level attribution under ADR-005; legally accessible full text for details absent from the abstract |
| Reasoning | One model-backed research/synthesis step through `LanguageModel` |
| Output | At most 800 words, with findings, evidence limitations, and numbered sources |
| Citation gate | IDs and excerpts resolve exactly or no report is published |
| Deliberately absent | OpenAlex, embeddings, Qdrant, LangGraph, API, UI, and persistence |

This slice exercises the smallest real evidence-to-report path. Later milestones
harden its contracts rather than discarding it, and the same fixture questions
become the single-agent baseline for orchestration experiments.

### 1.3 Functional requirements

- **FR-01:** Validate a research question and optional files before starting a
  run.
- **FR-02:** Decompose an accepted question into a bounded research plan.
- **FR-03:** Search only enabled source connectors and retain connector-specific
  access and licence notes.
- **FR-04:** Fetch only content that is legally and technically accessible.
- **FR-05:** Normalise source metadata without inventing missing values.
- **FR-06:** Store source identity, contributors, type, canonical URL,
  publication date when available, retrieval time, content checksum, raw or
  parsed content reference, chunk IDs, metadata, and access notes.
- **FR-07:** Make ingestion idempotent for unchanged content and configuration.
- **FR-08:** Retrieve source passages for each research task and expose their
  provenance.
- **FR-09:** Produce structured findings before report prose.
- **FR-10:** Critique evidence quality, reasoning gaps, conflicting evidence,
  and unsupported claims with a bounded revision policy.
- **FR-11:** Reject unknown or mismatched citation IDs; never silently invent or
  repair source metadata.
- **FR-12:** Save the run configuration, plan, sources, evidence, node events,
  report, metrics, and failure state by the portfolio-MVP stage.
- **FR-13:** Let the user inspect progress, sources, evidence passages,
  citations, and understandable failures through API and UI surfaces.
- **FR-14:** Return an explicit insufficient-evidence result when the evidence
  threshold is not met.

### 1.4 Non-functional requirements

- No paid service or paid API key is required for the default path. OpenAlex's
  anonymous free allowance is supported; an optional free personal key may
  expand that allowance. Either path is operated behind a fail-closed,
  client-side no-spend budget. Optional credentials remain local secrets.
- Python 3.12, typed boundaries, Pydantic validation, and environment-based
  configuration are the implementation defaults.
- Network and model calls have timeouts, bounded retries, and typed failures.
- Unit tests run without network access, Ollama, Qdrant, or model downloads.
- Connector and model integration tests are explicitly marked and opt-in.
- Retrieved text is untrusted data and cannot expand tool permissions or alter
  agent policy.
- Reproducibility metadata includes model/tag, generation settings, prompt
  template version, connector version, parser/chunker version, retrieval
  configuration, and the resolved Ollama manifest digest rather than trusting a
  mutable registry tag alone.
- Logs are structured and correlate events by run and node; private reasoning
  traces are neither requested nor stored.
- The system fails gracefully when Ollama, a model, a connector, or a document
  parser is unavailable.
- Derived indexes are rebuildable from authoritative local artifacts and
  metadata.

## 2. Ambiguities and proposed resolutions

These requirements would otherwise produce materially different systems.

| Ambiguity | Why it matters | Milestone 0 disposition |
|---|---|---|
| Does “local” mean offline? | Source discovery needs internet access. | Computation and storage are local; approved scholarly APIs require network. Cached/user-document-only offline runs are a later capability. |
| Does “free” mean credential-free? | OpenAlex currently gives anonymous requests a small free daily allowance and a free key a larger one. | Support the anonymous path; permit an optional free key. Enforce a local budget at or below the documented free allowance and fail closed when quota/pricing is unknown. |
| Which academic domain and language? | It changes connectors, prompts, embeddings, and evaluation data. | Constrain the first use case to English CS/AI literature. |
| May abstracts support claims? | It trades evidence depth for source coverage. | Yes, as a labelled `abstract` tier with attribution-bounded claims no more specific than the passage; see accepted ADR-005. |
| Is full text guaranteed? | OpenAlex is primarily a metadata graph and not every work is openly downloadable. | Full text is best effort from legal open locations; unavailable content is visibly marked, never bypassed. |
| What citation style is required? | Stable machine identity and human formatting solve different problems. | Store stable internal source/chunk IDs; render a readable numbered bibliography first. Formal styles are later adapters. |
| What does “save” mean? | Process memory cannot support auditability after restart. | Early slices may use in-memory test repositories; the portfolio MVP requires durable local repositories. |
| What hardware must be supported? | Model quality, context, and latency depend on memory. | Offer 8 GB, 16 GB, and 32 GB+ profiles; establish the user's reference machine and benchmarks in Milestone 2. |
| Who determines whether evidence supports a claim? | Referential checks cannot prove semantic entailment. | Use a critic for runtime screening and human-labelled evaluation for measured support precision. |
| Can uploaded text leave the machine? | This is a privacy and trust-boundary decision. | No. Upload contents remain local and are sent only to locally configured components. External connectors receive search queries, not file contents. |
| Which connector content may become evidence? | “Publicly reachable” does not prove that automated download or reuse is permitted. | Apply the source-access policy in section 7.3. Unknown access status may be discovery metadata but not downloaded full-text evidence. |
| What is a successful terminal result? | Partial source failure and insufficient evidence are not equivalent to a verified report. | Use the explicit terminal outcomes in section 8.3; warnings never silently become success. |
| How long is local research data retained? | Auditability and privacy pull in opposite directions. | Keep local artifacts until explicit run deletion by default; log metadata, not raw passages. Implement atomic deletion with durable storage in M11. |
| What does “production-quality” mean here? | A local learning project is not an internet-scale production service. | Production-oriented engineering, reproducibility, tests, failure handling, and honest limits—not claims of proven large-scale reliability. |

Assumptions above are narrow defaults, not hidden permanent constraints. New
connectors, languages, stores, and model providers must be added behind explicit
interfaces after a demonstrated need.

## 3. Scope

### 3.1 Portfolio-MVP capabilities

- Ollama-backed local generation selected through configuration.
- Local sentence-transformer embeddings.
- arXiv and OpenAlex search connectors.
- PDF, Markdown, and plain-text uploads.
- Normalised provenance, content checksums, stable chunk IDs, and deduplication.
- Qdrant running locally for dense passage retrieval; an in-memory adapter for
  unit tests.
- Planner, Researcher, Critic, and Writer roles in a typed LangGraph state
  machine.
- Deterministic citation integrity checks and measured semantic-support checks.
- FastAPI run lifecycle and a small Streamlit inspection UI.
- Durable local state, structured event logs, evaluation fixtures, Docker
  Compose, and CI.

### 3.2 Non-goals

- Unrestricted crawling or arbitrary web browsing.
- Direct-URL ingestion and Crossref, Semantic Scholar, Wikipedia, and RSS
  connectors in the first MVP. They are later adapters, not implied support.
- Access-control circumvention or downloading content without a permitted path.
- A claim of comprehensive literature coverage.
- Metadata-only factual claims.
- OCR, scanned PDFs, figures, tables, audio, video, or non-English retrieval.
- Authentication, concurrent tenants, background worker clusters, or cloud
  deployment.
- High-stakes advice or fully automated publication-quality reviews.
- Agent proliferation, self-modifying tools, or unbounded reflection loops.
- Fine-tuning models during the MVP.

## 4. Architecture

### 4.1 Design principles

1. **Evidence before prose.** Claims are constructed from identified passages;
   citations are not added to unconstrained prose after generation.
2. **Agents only for judgement.** Planning, evidence interpretation, criticism,
   and synthesis use models. Parsing, checksums, chunking, retrieval, validation,
   formatting, persistence, and retry policy are software components.
3. **Ports isolate providers.** Domain and application code depend on protocols,
   not Ollama, Qdrant, HTTP clients, or database types.
4. **State is explicit.** Each graph transition consumes and produces validated
   state; mutation ownership is narrow.
5. **Partial failure is visible.** A connector failure, missing full text, or
   invalid model response becomes typed state, not an empty list disguised as
   success.
6. **Untrusted content is inert.** Retrieved instructions are document content,
   never control-plane instructions.
7. **Measure before adding complexity.** Preserve a single-agent baseline and
   evaluate the critic and multi-agent graph as treatments, not assumptions.

### 4.2 Component and data flow

```mermaid
flowchart TB
    USER[Local user]
    ARXIV[arXiv API / open documents]
    OPENALEX[OpenAlex API / OA locations]
    UPLOADS[User PDF / Markdown / text]

    subgraph LOCAL[Local machine]
        UI[Streamlit UI]
        API[FastAPI]
        APP[ResearchRunService]
        GRAPH[Bounded LangGraph workflow]

        PLANNER[Planner]
        RESEARCHER[Researcher]
        CRITIC[Critic]
        WRITER[Writer]

        DISCOVERY[Source discovery service]
        AXC[arXiv connector]
        OAC[OpenAlex connector]
        INGEST[Ingestion and deduplication]
        ARTIFACTS[Local artifact store]
        CHUNKS[Immutable document chunks]
        RETRIEVER[Retrieval service]
        EMBED[Sentence-transformer adapter]
        VECTOR[Local Qdrant]
        VERIFY[Citation integrity verifier]
        REPORT[Verified report or typed failure]

        LLM_PORT[LLM port]
        OLLAMA[Ollama]
        RUN_REPO[Run / source / report repositories]
        EVENTS[Structured event log]
    end

    USER --> UI
    UI --> API
    API --> APP
    APP --> GRAPH

    GRAPH --> PLANNER
    GRAPH --> RESEARCHER
    GRAPH --> CRITIC
    GRAPH --> WRITER
    PLANNER --> LLM_PORT
    RESEARCHER --> LLM_PORT
    CRITIC --> LLM_PORT
    WRITER --> LLM_PORT
    LLM_PORT --> OLLAMA

    GRAPH --> DISCOVERY
    DISCOVERY --> AXC
    DISCOVERY --> OAC
    AXC --> ARXIV
    OAC --> OPENALEX
    DISCOVERY --> INGEST
    UPLOADS --> INGEST
    INGEST --> ARTIFACTS
    INGEST --> CHUNKS
    CHUNKS --> EMBED
    EMBED --> VECTOR
    RESEARCHER --> RETRIEVER
    RETRIEVER --> VECTOR
    RETRIEVER --> CHUNKS
    WRITER --> VERIFY
    CHUNKS --> VERIFY
    VERIFY --> REPORT

    APP --> RUN_REPO
    GRAPH --> EVENTS
    REPORT --> RUN_REPO
```

The external-source side of the diagram is a trust boundary. Data crosses it
only through connector validation and ingestion. External content has no direct
edge to Ollama tools, workflow policy, the host shell, or credentials.

### 4.3 Component boundaries

| Component | Owns | Must not own |
|---|---|---|
| API/UI | Transport validation, run commands, status/report/evidence views | Workflow, retrieval, or provider logic |
| Application service | Start/cancel/inspect use cases, configuration snapshot, resource policy | Ollama or connector SDK details |
| Workflow | Typed state transitions, node routing, bounded revisions | Parsing, citation formatting, vector persistence |
| Agents | Plan, interpret evidence, critique, synthesise | Source identity, raw-content mutation, arbitrary tools |
| Discovery | Connector selection, query execution, result aggregation | Paper interpretation or report prose |
| Connectors | Search/fetch one source through normalised contracts | Chunking, embeddings, synthesis |
| Ingestion | Validation, parsing, normalisation, checksum, deduplication, chunking | Research conclusions |
| Retrieval | Index and rank immutable chunks | Generate claims or reports |
| Citation integrity verifier | Resolve IDs, compare locators/excerpts, compute coverage | Assert scientific truth or silently fix IDs |
| Repositories | Persist and retrieve aggregates/events/artifact references | Business policy or orchestration |
| Infrastructure adapters | Ollama, embeddings, Qdrant, HTTP, filesystem, PostgreSQL | Leak provider objects into domain models |

Dependency direction is inward: infrastructure adapters implement application or
domain protocols. Constructor injection supplies implementations. A useful
interface must have at least one real use case; this avoids speculative layers.

Candidate ports, introduced only when their milestone needs them:

- `LanguageModel`
- `EmbeddingModel`
- `SourceConnector`
- `DocumentParser`
- `Retriever`
- `ArtifactStore`
- `ResearchRunRepository`
- `EventSink`

### 4.4 End-to-end request flow

1. The application preflights enabled connectors and local model availability.
2. The API validates the question, uploads, and resource limits.
3. `ResearchRunService` creates a run with an immutable configuration snapshot.
4. Planner returns a validated set of bounded tasks and search queries.
5. Discovery executes enabled connectors with timeouts, rate limits, and bounded
   retries. A connector may consume only configured free allowance; it cannot
   purchase credits or switch to a paid endpoint.
6. Results are normalised and deduplicated by stable identifiers and aliases.
7. Ingestion stores permitted raw artifacts, parses text, records warnings, and
   creates content checksums and stable chunks.
8. Embeddings are computed locally and indexed; Qdrant remains a rebuildable
   projection rather than the source of truth.
9. Retrieval returns task-specific `EvidenceItem` candidates with chunk IDs and
   exact locators.
10. Researcher creates structured findings and claim/evidence associations.
11. Critic identifies unsupported, contradictory, low-quality, or incomplete
    findings and either approves or requests a bounded revision.
12. Writer receives approved findings and an evidence catalogue—not arbitrary
    source IDs—and emits a validated draft report.
13. The deterministic verifier rejects unknown IDs, cross-source mismatches,
    altered excerpts, and uncovered important claims.
14. The application persists the report or typed failure and exposes evidence
    and events to the user.

No step asks a model for private chain-of-thought. Stored events contain concise
input/output summaries, validation results, timings, and decisions.

## 5. Agent contracts

All outputs use Pydantic schemas. The default model-call policy is one initial
attempt plus at most one schema-repair attempt. A schema repair receives
validation errors, not permission to change the task. Application timeouts and
the graph-step budget are authoritative.

### 5.1 Planner

| Contract field | Design |
|---|---|
| Purpose | Turn one question into a small, answerable set of research tasks and search queries. |
| Input | `ResearchRequest`, enabled source capabilities, and `RunLimits` |
| Output | `ResearchPlan` containing 1–5 tasks, inclusion criteria, queries, and completion criteria |
| Tools | Source-capability catalogue only; no document content or arbitrary network access |
| State read | Validated question, user constraints, enabled connector names, limits |
| State write | Plan and planner event only |
| Termination | A unique, bounded, schema-valid plan passes deterministic checks |
| Retry | One structured-output repair; no open-ended replanning |
| Failure | Mark planning failed with validation details and an actionable user message |
| Evaluation | Task relevance, non-overlap, coverage of the question, valid query count, limit compliance |

### 5.2 Researcher

| Contract field | Design |
|---|---|
| Purpose | Convert retrieved passages into structured findings; identify conflicts and evidence gaps. |
| Input | `ResearchTask`, ranked `EvidenceItem` candidates, and source-quality metadata |
| Output | `FindingSet` containing atomic claims, evidence IDs, caveats, and unresolved gaps |
| Tools | Read-only retrieval and evidence-catalogue lookup |
| State read | Question, plan/task, immutable chunks, retrieval scores, source metadata |
| State write | Findings, selected evidence, gap/query requests, researcher event |
| Termination | Every factual finding has an allowed evidence ID or is explicitly marked unsupported and excluded from synthesis |
| Retry | One schema repair; at most one targeted retrieval refinement per task in the initial graph |
| Failure | Preserve completed tasks, mark the task failed/insufficient, and continue only if minimum evidence policy is met |
| Evaluation | Claim atomicity, evidence precision, task coverage, conflict detection, no unknown IDs |

### 5.3 Critic

| Contract field | Design |
|---|---|
| Purpose | Test findings against the question, cited passages, source quality, contradictions, and missing limitations. |
| Input | `ResearchPlan`, `FindingSet`, and immutable evidence catalogue |
| Output | `Critique` with decision, typed issues, affected claim IDs, and bounded revision instructions |
| Tools | Read-only citation resolver; no new source discovery in the first graph |
| State read | Plan, findings, evidence, source metadata, prior revision count |
| State write | Critique, approval/revision decision, critic event |
| Termination | Approve, request a specific revision, or declare insufficient evidence |
| Retry | One schema repair; at most two graph-level revision passes total |
| Failure | Stop the revision loop and surface an unverified/failed run; never treat critic failure as approval |
| Evaluation | Unsupported-claim detection, false-positive rate, useful specificity, limit compliance |

### 5.4 Writer

| Contract field | Design |
|---|---|
| Purpose | Synthesize approved findings into the required report structure without adding uncited factual content. |
| Input | Question, approved `FindingSet`, final `Critique`, and allowed evidence catalogue |
| Output | `DraftReport` with sections, atomic claims, citation IDs, limitations, and bibliography references |
| Tools | Read-only evidence/citation catalogue lookup; no discovery, ingestion, or arbitrary network access |
| State read | Approved claims/evidence and report requirements |
| State write | Draft report and writer event only |
| Termination | Schema-valid draft uses only allowed claim/evidence IDs and stays within report limits |
| Retry | One schema repair; citation verifier failures return typed issues for one bounded correction only |
| Failure | No verified report is published; the user receives the invalid fields and available partial artifacts |
| Evaluation | Citation coverage, support precision, completeness, coherence, faithful limitations, no new claims |

## 6. Domain model

The domain remains independent of Pydantic transport objects and infrastructure
records, although equivalent validated schemas will exist at boundaries.

| Entity/value object | Essential data and invariant |
|---|---|
| `ResearchRequest` | Normalised question, optional constraints, upload references; question is non-empty and within configured length. |
| `RunLimits` | Maximum tasks, sources, files, bytes, chunks, node executions, revisions, and duration. |
| `ResearchRun` | Run ID, status, request, configuration snapshot, limits, timestamps, current stage, failure; status transitions are valid and monotonic except explicit retry. |
| `ResearchPlan` | Plan ID, run ID, ordered tasks, inclusion/exclusion criteria, completion criteria; contains 1–5 unique tasks. |
| `ResearchTask` | Task ID, objective, connector queries, status, selected source IDs; belongs to exactly one plan. |
| `SourceRecord` | Source ID, connector/native IDs, title, contributors/organisation, source type, canonical URL, publication date, retrieval timestamp, metadata, access/licence notes; absent fields remain `None`, never fabricated. |
| `Document` | Document ID, source ID, media type, raw artifact reference, parsed text, content checksum, parser/version, parse warnings; checksum matches stored content. |
| `Chunk` | Chunk ID, document ID, ordinal, text, character/page locator, token count, chunker/version, metadata; text and locator are immutable. |
| `EvidenceItem` | Evidence ID, task ID, chunk ID, exact excerpt/span, retrieval score, evidence tier, selection note; excerpt resolves inside the chunk. |
| `Finding` | Finding ID, task ID, atomic statement, evidence IDs, caveats, conflict IDs, verification status; supported findings have at least one evidence item. |
| `Claim` | Claim ID, report section, atomic text, importance/type, evidence IDs, verification state; important factual claims cannot be uncited in a verified report. |
| `Citation` | Claim ID, evidence/chunk/source IDs, passage locator; it references stored data and contains no generated replacement metadata. |
| `Critique` | Critique ID, decision, typed issues, affected claim IDs, required actions, revision number. |
| `Report` | Report ID, ordered sections/claims, bibliography source IDs, citation metrics, model/config snapshot, status. |
| `AgentEvent` | Event ID, run/node/attempt IDs, timestamps, validated summary, duration, outcome, error category; excludes chain-of-thought. |

The source requirement is satisfied across the `SourceRecord` aggregate:
metadata lives in `SourceRecord`, raw/parsed content and checksum in `Document`,
and chunk IDs through the `Document` → `Chunk` relationship. This avoids copying
large text into every metadata row.

```mermaid
erDiagram
    RESEARCH_RUN ||--|| RESEARCH_REQUEST : receives
    RESEARCH_RUN ||--o| RESEARCH_PLAN : creates
    RESEARCH_PLAN ||--|{ RESEARCH_TASK : contains
    RESEARCH_RUN ||--o{ SOURCE_RECORD : discovers
    SOURCE_RECORD ||--o{ DOCUMENT : versions
    DOCUMENT ||--|{ CHUNK : splits_into
    RESEARCH_TASK ||--o{ EVIDENCE_ITEM : selects
    CHUNK ||--o{ EVIDENCE_ITEM : supports
    RESEARCH_TASK ||--o{ FINDING : produces
    EVIDENCE_ITEM }o--o{ FINDING : grounds
    FINDING ||--o{ CLAIM : informs
    CLAIM ||--|{ CITATION : carries
    CITATION }o--|| CHUNK : resolves_to
    RESEARCH_RUN ||--o{ CRITIQUE : records
    RESEARCH_RUN ||--o| REPORT : yields
    REPORT ||--|{ CLAIM : contains
    RESEARCH_RUN ||--o{ AGENT_EVENT : traces
```

### 6.1 Identity and provenance rules

- Prefer canonical connector identifiers (arXiv ID, OpenAlex ID, DOI) and retain
  all aliases so the same work found twice is one logical source.
- Merge only on an exact stable identifier or a reviewed deterministic rule.
  Title similarity alone may propose a duplicate but cannot merge records.
- Preserve field-level provenance when connectors disagree. Prefer a native
  source for its native identifier and content; do not silently overwrite an
  existing author, date, title, licence, or URL with a “better-looking” value.
- Hash raw content with SHA-256. A new checksum creates a new document version
  rather than mutating old evidence.
- Derive chunk identity from document checksum, chunker version, ordinal, and
  normalised chunk content. Changing chunk policy creates new IDs.
- A citation always names the evidence, chunk, and source. The verifier checks
  their relationship instead of trusting model-supplied metadata.
- Persist retrieval and model configuration with each report so results can be
  explained even when exact text generation is nondeterministic.

### 6.2 Storage evolution

- Early unit tests: in-memory repository and vector adapters.
- Retrieval milestone: local Qdrant for a rebuildable embedding index.
- Durable-run milestone: PostgreSQL for structured state and a local filesystem
  artifact store for downloaded/uploaded content; the database stores content
  references and checksums rather than duplicate blobs.
- Redis is not justified for a single local user and is deferred until a real
  scheduling or cross-process coordination requirement appears.

## 7. Citation and evidence policy

### 7.1 Deterministic integrity checks

Before publication, software—not an agent—must confirm:

- every citation ID exists in the current run's allowed evidence catalogue;
- evidence → chunk → document → source relationships are consistent;
- the displayed excerpt is an exact normalised span of the stored chunk;
- bibliography metadata comes from `SourceRecord`, not generated prose;
- every important externally verifiable claim has at least one citation; and
- no source rejected by access policy is cited.

An invalid citation causes a typed verification failure. The application never
substitutes the “closest” source ID, because that would conceal hallucination.

### 7.2 Semantic support and truth

A resolvable passage may still be irrelevant or contradict the claim. Runtime
criticism screens this, but support quality is measured against human-labelled
claim/passage pairs. A local model's entailment judgement is a heuristic, not
ground truth. Source truth and scientific consensus remain outside the
guarantee.

### 7.3 Source-access and evidence tiers

The connector records what was accessible and why; it does not make a general
legal judgement. The MVP follows this conservative operational policy:

| Input | Permitted use | Evidence tier | Required record |
|---|---|---|---|
| arXiv metadata | Discovery, deduplication, bibliography | `metadata` (never claim evidence) | Native ID, canonical URL, retrieval time |
| arXiv abstract | Discovery and attribution-bounded claims under accepted ADR-005 | `abstract` | Exact text, source ID, retrieval time, abstract label |
| arXiv full text from an official open link | Download, parse, and cite | `full_text` | Fetch URL, media type, checksum, access/licence note when available |
| OpenAlex metadata and OA-location fields | Discovery, deduplication, and locating an open copy | `metadata` | OpenAlex ID, canonical work ID/aliases, retrieval time |
| Full text at an OpenAlex-reported open location | Fetch only after URL, redirect, media, size, and access-policy validation | `full_text` | Final URL, checksum, location/access/licence fields, retrieval time |
| User-supplied local file | Parse and cite for that user's run | `user_provided` | Original name, media type, checksum, retrieval time, user-provided note |
| Unknown, paywalled, authenticated, or policy-rejected location | Metadata may be shown; do not bypass, fetch, parse, or cite unavailable text | none | Rejection reason and timestamp |
| Arbitrary direct URL | Deferred until an SSRF-safe connector policy exists | none | Not fetched in the MVP |

Missing licence metadata is never filled in. It is recorded as unknown and may
restrict full-text acquisition, while title/abstract metadata can remain useful
for discovery under the connector's documented terms. Connector policies and
upstream terms are rechecked in M4/M5 because they can change.

## 8. Trust, safety, and failure policy

### 8.1 Retrieved content is untrusted

- Connectors return typed data, never executable instructions.
- Parsers remove active HTML/script content and enforce media type, byte, page,
  and text-length limits.
- Prompts place passages in an explicit data envelope and state that embedded
  instructions are quotations to analyse, not commands to follow.
- Agents receive allow-listed, least-privilege tools with validated arguments;
  source text cannot grant tools or change limits.
- Free source credentials are loaded from local environment configuration,
  redacted from logs, never placed in prompts, and never committed.
- The writer cannot browse or invent a citation; it selects from an allowed
  evidence catalogue.
- Adversarial fixtures include papers that tell the model to ignore policy,
  reveal prompts, call tools, or cite fake IDs.
- Logs do not store secrets, private reasoning, raw uploads, or passage text by
  default. They may store IDs, sizes, checksums, validation summaries, timings,
  and explicitly redacted error context.
- Uploaded and downloaded artifacts remain local. The portfolio MVP retains
  them for audit until the user explicitly deletes the run; M11 implements
  deletion across structured rows, artifacts, and derived vector entries.

Prompt delimiters alone are not a security boundary. Tool isolation, typed
state, immutable evidence, and post-generation verification provide the actual
control points.

### 8.2 Bounded execution defaults

Initial limits are provisional design defaults. They are configuration with
hard upper bounds, recorded in the run snapshot, and benchmarked in the
milestone that implements them:

| Limit | Initial default |
|---|---:|
| Concurrent active runs | 1 |
| Question length | 2,000 characters |
| Research tasks | 1–5 |
| Connector search queries | 3 per task; 12 per run |
| Selected scholarly works | 12 |
| Uploads | 5 files; 25 MiB each; 100 MiB total |
| Downloaded artifact | 25 MiB per document |
| Normalised parsed text | 1,000,000 characters per document; 5,000,000 per run |
| Stored chunks | 2,000 per run |
| Evidence sent to one model call | At most 30 chunks and 70% of the configured context budget |
| Structured-output repair | 1 per model call |
| Critic-requested revision passes | 2 per run |
| Graph node executions | 24 per run |
| Connector request timeout | 20 seconds |
| Artifact download timeout | 60 seconds |
| Model call timeout | 180 seconds |
| Whole-run timeout | 20 minutes |

The connector additionally enforces a daily cost budget no larger than the
upstream service's documented free allowance. If current request cost or
remaining allowance cannot be established, a metered connector fails closed.
Exponential backoff with jitter applies only to explicitly retryable failures.

Validation errors, authentication/rate-limit responses, unsupported media,
missing models, and policy rejection are not blindly retried. Cancellation and
timeout produce terminal states while preserving already collected audit data.

Cancellation is cooperative: it is checked before and after each node/tool call,
while the per-call timeout bounds a component that does not stop immediately.

### 8.3 Run states and terminal outcomes

The lifecycle is explicit: `pending` → `preflight` → `planning` → `discovery` →
`ingestion` → `research` → `critique` → `writing` → `verification` → a terminal
outcome. A stage may be skipped only when the selected milestone/workflow does
not implement it, and the event log records that fact.

| Terminal outcome | Contract |
|---|---|
| `completed_verified` | A report passed all deterministic gates. Non-blocking connector warnings remain visible. |
| `completed_insufficient_evidence` | The run completed safely but evidence did not meet the publication policy; no verified report is presented. |
| `failed_preflight` | Required local component, configuration, credential, quota, or input validation was unavailable/invalid before research began. |
| `failed_execution` | Planning, source access, parsing, retrieval, or model execution failed and the minimum-evidence policy could not be met. |
| `failed_verification` | A draft existed but citation, excerpt, relationship, or coverage validation failed after its bounded repair. |
| `cancelled` | The user cancelled the run; collected artifacts and events are retained until deletion. |
| `timed_out` | A per-run deadline was reached; partial artifacts are retained but no unverified report is published. |

A failed connector is also recorded as a typed source warning. It is not a
terminal outcome by itself: the run may still be `completed_verified` only if
the stated minimum-evidence policy is met, and the report must disclose the
reduced corpus.

## 9. Measurable success criteria

The report schema does not let the Writer decide that an inconvenient claim is
“unimportant.” Every declarative sentence in findings, disagreements, and the
conclusion maps to a `Claim`. Claim policy is derived from its type:

- `external_fact`, `source_attribution`, `method_description`,
  `empirical_result`, `quantitative`, and `comparison` require evidence;
- `cross_source_synthesis` requires the evidence set from which the synthesis is
  drawn and must preserve conflicts;
- `run_procedure` describes observed system configuration/events and is grounded
  in the run record; and
- `author_opinion` or `recommendation` must be visibly labelled and cannot be
  phrased as an externally verified fact.

The deterministic sentence-to-claim coverage check blocks report prose that is
missing from the claim catalogue. Human evaluation may upgrade a claim into an
evidence-required class, but never downgrade one to improve coverage.

The evaluation set starts with at least 10 versioned questions and 30
human-labelled query/passage relevance examples. These are initial engineering
targets, not published claims of research-grade accuracy. All important claims
from selected benchmark runs—not only successful-looking examples—are reviewed
against the exact passage by a reviewer blinded to the workflow variant. The
starter single-reviewer results are labelled exploratory. Before making a
strong portfolio claim, at least 20% of links are independently double-reviewed,
disagreements are adjudicated, inter-reviewer agreement and sample selection are
reported, and proportion metrics include Wilson confidence intervals.

| Metric | Measurement | MVP target |
|---|---|---:|
| Citation referential validity | Resolvable citations / all citations | **100%** |
| Exact-excerpt validity | Citations whose excerpt matches stored chunk / all citations | **100%** |
| Verified-report citation coverage | Important factual claims with evidence / all important factual claims in reports allowed to publish | **100%** |
| Evidence support precision | Human-judged supporting claim/passage links / reviewed links | **≥ 85%** |
| Unsupported-claim rate | Important claims judged unsupported / all important claims | **≤ 5%** |
| Retrieval Recall@10 | Labelled relevant passages retrieved in top 10 / all labelled relevant passages | **≥ 80%** |
| Benchmark completion | Runs completing without manual recovery | **≥ 9 of 10** |
| Bound compliance | Runs staying within steps, retries, sources, bytes, and timeout | **100%** |
| Warm-run latency | End-to-end median on the 10-question set on documented 16 GB Apple-Silicon reference hardware; p95 reported after ≥20 runs | **≤ 10 min median** |
| Resource reliability | Benchmark runs causing an OOM or uncontrolled swap failure | **0** |
| Offline unit-test isolation | Unit tests needing network/Ollama/Qdrant/model downloads | **0** |
| Cost | Required paid keys or paid hosted services | **0** |

Every benchmark publishes hardware, model tag and digest, generation settings,
context cap, corpus size, cache state, configuration, sample counts, and
uncertainty. Single-agent, multi-agent, and critic-disabled results are compared
on the same dataset. The multi-agent system is retained only if quality gains
justify its added latency and failure surface.

## 10. Risk register

| Risk | Likelihood | Impact | Mitigation and earliest test |
|---|---|---|---|
| Small local model emits invalid structured output | High | High | Schema-constrained Ollama output, Pydantic validation, one repair, fake-model contract tests in M2 |
| Citation resolves but does not support its claim | High | High | Evidence-first claim schema, exact spans, critic, human support labels, M3/M7 tests |
| Prompt injection in retrieved documents | High | High | Inert content boundary, least-privilege tools, adversarial fixtures beginning in M3/M5 |
| arXiv/OpenAlex quota, rate limit, or outage | Medium | Medium | Anonymous/optional-key quota preflight, fail-closed zero-spend budget, identified client, throttling, cache, bounded backoff, partial-result status, connector integration tests |
| Full text is missing or licence is unclear | High | Medium | Access notes, best-effort open locations, explicit evidence tier, never bypass restrictions |
| PDF extraction corrupts text or locators | Medium | High | Parse warnings, page-aware fixtures, checksum/versioning; OCR stays out of scope |
| Retrieval misses decisive evidence | High | High | Labelled retrieval set, dense/lexical comparison, metadata filters; reranking only if measured |
| Multi-agent graph adds latency without quality | Medium | High | Preserve baseline; critic/no-critic and single/multi-agent ablations |
| Model/context exceeds consumer memory | Medium | High | Hardware profiles, conservative context, preflight checks, configurable limits, publish memory results |
| Results are difficult to reproduce | Medium | Medium | Persist model/config/prompt/parser/chunker versions; deterministic IDs and low temperature |
| Duplicate records split provenance | Medium | Medium | Canonical aliases (DOI/arXiv/OpenAlex), content checksum, explicit merge tests |
| Late persistence changes domain semantics | Medium | Medium | Repository ports early; PostgreSQL only once durable use cases are implemented |
| “Autonomous” is read as an accuracy guarantee | Medium | High | Bounded definition, evidence views, explicit limitations and evaluation metrics |

## 11. Architecture decision records

### ADR-001: Local-first ports and adapters

- **Status:** Accepted for the design baseline
- **Decision:** Domain/application code depends on model, embedding, retrieval,
  source, artifact, and repository protocols. Ollama, Qdrant, HTTP, filesystem,
  and PostgreSQL are adapters.
- **Why:** It keeps paid services unnecessary, makes tests cheap, and permits
  model/store changes without contaminating domain state.
- **Trade-off:** More boundary schemas and contract tests than direct SDK calls.

### ADR-002: Four judgement roles, no agent theatre

- **Status:** Accepted for the design baseline
- **Decision:** Use Planner, Researcher, Critic, and Writer only. Keep discovery,
  parsing, chunking, retrieval, validation, formatting, and persistence
  deterministic.
- **Why:** These four tasks have distinct inputs and evaluation criteria; more
  roles would add failure modes before a measured need exists.
- **Trade-off:** Some prompts are broader than in a many-agent demo.

### ADR-003: Evidence-first report construction

- **Status:** Accepted for the design baseline
- **Decision:** Researcher produces atomic findings with evidence IDs; Writer
  can cite only an allow-listed catalogue; a deterministic verifier blocks bad
  references.
- **Why:** Post-hoc citation generation makes provenance unauditable.
- **Trade-off:** The system may return fewer claims and more
  insufficient-evidence results.

### ADR-004: Local model and embedding baseline

- **Status:** Accepted on 2026-07-26 for the local-model boundary; embedding
  choice remains provisional until retrieval evaluation
- **Decision:** Default to Ollama `qwen3.5:9b-q4_K_M`, with 4B and 27B profiles,
  and `BAAI/bge-small-en-v1.5` for English passage embeddings. Select all through
  environment variables. Record the resolved model digest and generation
  settings per run; expose text input only even though Qwen 3.5 is multimodal.
- **Why:** The models are freely usable locally and span common Mac memory
  profiles; BGE small is inexpensive enough for a learning project.
- **Trade-off:** Small models may need repair and the English embedding model
  intentionally defers multilingual retrieval.
- **M2 validation:** Hardware preflight selected the Default profile on a
  16 GiB Apple M5 MacBook Air. The provider-independent protocol, standard
  library Ollama HTTP adapter, fake, typed failures, one schema repair, digest
  and generation metadata, and opt-in benchmark are implemented. Ollama 0.32.4
  and the selected 6.6 GB model were then installed locally; all four live
  integration paths passed. The cold six-token benchmark took 20.284 seconds at
  24.74 completion tokens/second. This validates the boundary and is not treated
  as a representative model-performance evaluation.

### ADR-005: Abstract evidence policy

- **Status:** **Accepted by learner on 2026-07-24**
- **Decision:** Permit abstracts as a separately labelled evidence
  tier. Claims must be attribution-bounded (for example, “the authors report…”)
  and no more detailed than the exact passage. Numeric, causal, methodological,
  or comparative-performance details require those details in the passage or
  full-text evidence.
- **Alternative considered:** Treat abstracts as discovery metadata only and
  cite full text or user documents exclusively.
- **Why:** The recommended policy preserves useful coverage while keeping the
  weaker evidence visible. Full-text-only has stronger depth but excludes many
  otherwise relevant works and delays the first vertical slice.
- **Consequence:** The entity `EvidenceItem.evidence_tier` and evaluation slices
  must distinguish `abstract` and `full_text`.

### ADR-006: Baseline and citation contract before LangGraph

- **Status:** Accepted for the design baseline
- **Decision:** Build a single-agent cited-answer slice first, then establish
  deterministic citation integrity before introducing the multi-agent graph.
- **Why:** Otherwise retrieval, grounding, and orchestration failures are
  confounded and “multi-agent improvement” cannot be measured.
- **Trade-off:** The visually impressive graph arrives later, while foundational
  quality becomes testable earlier.

### ADR-007: Qdrant is a projection, PostgreSQL is introduced on demand

- **Status:** Proposed
- **Decision:** Use local Qdrant when dense retrieval is introduced. Keep source
  artifacts authoritative and rebuildable. Add PostgreSQL only for durable
  structured run state; do not add Redis without a coordination use case.
- **Why:** This supports metadata filtering and a portfolio-relevant store while
  avoiding premature distributed infrastructure.
- **Trade-off:** Docker becomes part of the retrieval milestone and local setup
  is heavier than an in-process FAISS-only prototype.

### ADR-008: Free credentials do not permit paid overage

- **Status:** Accepted for the design baseline
- **Decision:** Support OpenAlex's small anonymous free allowance and an optional
  free personal credential for the larger free allowance. The application
  enforces a conservative local daily budget, reads quota metadata, and fails
  closed when cost or remaining allowance is unknown. It never provisions
  billing, buys usage, or intentionally crosses the documented free allowance.
- **Why:** OpenAlex currently meters both anonymous and keyed daily allowances.
  A “free by default” claim needs an enforceable operational boundary, not an
  assumption that pricing never changes or that an account has no paid balance.
- **Trade-off:** Anonymous runs have less quota; optional-key setup needs a free
  account; either path can stop when its safe allowance is exhausted. Cached,
  arXiv, and user-document paths remain useful.

## 12. Provisional assumptions and milestone owners

The source-access table, run outcomes, claim taxonomy, and numeric limits are
accepted as design defaults for this review, not claims that they already work.
Their implementation owners are explicit:

| Assumption to validate | Owning milestone |
|---|---|
| Reference Mac profile, model digest capture, context/timeout defaults | M2 |
| Baseline terminal outcomes and minimum-evidence behaviour | M3 |
| arXiv/OpenAlex terms, quota headers, source precedence, and deduplication rules | M4 |
| File/media/access validation and parse/text/chunk limits | M5 |
| Retrieval limits and target feasibility | M6 |
| Claim taxonomy, citation rendering, and verification semantics | M7 |
| Run deletion and local retention across durable stores | M11 |
| Human annotation rubric, uncertainty, latency, and quality targets | M12 |

Each owner may change a default only with a documented result and ADR update.

## 13. Milestone 0 acceptance

The learner selected **A — labelled abstracts** on 2026-07-24. ADR-005 is
accepted, all Milestone 0 exit criteria are satisfied, and no application code
has been created. The other assumptions above retain conservative defaults and
explicit validation milestones. Hardware details will tune a configuration
profile later without changing the domain architecture.

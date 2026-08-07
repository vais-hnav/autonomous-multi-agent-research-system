# OpenScholar Learning Log

> If the terms below are unfamiliar, read [START_HERE.md](START_HERE.md) first.

This file records concepts, decisions, mistakes, exercises, and interview
preparation as the project evolves. It is a learning artifact, not a claim that
planned behaviour has been implemented.

## Milestone 0 — Scope and architecture

**Started:** 2026-07-23
**Completed:** 2026-07-24
**Status:** Complete; ADR-005 option A accepted

### What we designed

- A narrow, English CS/AI literature-brief use case instead of a general web
  research agent.
- A local-first system whose default path requires no paid API or hosted
  database.
- An evidence pipeline with stable source/document/chunk identity.
- Four judgement roles—Planner, Researcher, Critic, and Writer—with explicit
  state, tools, limits, retries, failures, and evaluation criteria.
- Deterministic components for discovery execution, parsing, checksums,
  chunking, retrieval, citation integrity, formatting, and persistence.
- Quantitative targets for retrieval, citation traceability/support, run
  completion, bounds, latency, cost, and test isolation.
- A roadmap that tests a single-agent baseline and citation contract before the
  multi-agent graph.
- A deliberately smaller arXiv-only executable slice so the portfolio MVP is
  not mistaken for the first implementation task.
- Conservative source-access tiers, explicit terminal outcomes, provisional
  resource limits, and a claim taxonomy for measurable evaluation.

### Concepts learned

#### 1. “Agent” is a responsibility, not a marketing label

Use an LLM where judgement over ambiguous language is valuable. Use ordinary
software where an invariant can be computed. A checksum function should never
be an agent; a critic assessing whether a passage supports a nuanced conclusion
may reasonably be one.

#### 2. Evidence-first generation

The Writer receives approved claims and an allow-listed evidence catalogue. It
does not write an unconstrained essay and search for citations afterward. This
shrinks the space of possible citation hallucinations and makes failure
detectable.

#### 3. Referential validity is not semantic support

A citation may resolve to a real passage yet fail to support the claim. ID and
excerpt integrity are deterministic. Semantic support needs fallible screening
and a human-labelled evaluation set. Neither property guarantees that a source
is true.

#### 4. Ports and adapters protect the learning architecture

The application owns interfaces such as `LanguageModel` and `SourceConnector`;
Ollama and arXiv implement them. This enables offline fakes and prevents vendor
response objects from becoming the domain model. The cost is extra contracts
that must earn their existence through real use cases.

#### 5. Idempotency needs versioned identity

Stable source aliases deduplicate discovery records. Content checksums identify
document versions. Chunk IDs also include the chunker version, so a changed
chunking policy creates a new, auditable index rather than silently invalidating
old citations.

#### 6. Local-first is not the same as offline

Inference, embeddings, storage, and uploaded files stay local. arXiv and
OpenAlex discovery still need a network connection. A cached or user-files-only
offline mode is a separate capability.

#### 7. Bounded autonomy is a safety and reliability feature

Maximum tasks, sources, bytes, graph steps, revision loops, and duration turn an
open-ended agent demonstration into an operable workflow with terminal states.

#### 8. Free access is not necessarily credential-free

OpenAlex currently offers a small anonymous free daily allowance and a larger
allowance with an optional free personal key. Supporting either path still
requires quota visibility and a fail-closed no-spend budget; the keyed path also
requires secret hygiene. External service terms are versioned assumptions that
must be rechecked during connector implementation.

#### 9. A use case is not an implementation slice

The portfolio use case describes the end-to-end user outcome. The first
executable slice proves only the thinnest real evidence path: one connector, a
small corpus, one model-backed reasoning step, and deterministic citation
checks. Keeping both scopes explicit prevents the architecture diagram from
turning into a mandate to build every component at once.

#### 10. Metrics need governance, not just formulas

“Citation coverage” is easy to game if the Writer can label difficult claims as
unimportant. The report therefore maps declarative prose to typed claims, and an
external evaluation rubric can upgrade—but not downgrade—the evidence
requirement. Sample selection, reviewer independence, disagreement handling,
and uncertainty are part of the metric definition.

### Decisions and rationale

| Decision | Status | Rationale |
|---|---|---|
| English CS/AI literature is the first domain | Proposed baseline | Narrow enough to evaluate; aligns with arXiv/OpenAlex and the portfolio goal. |
| Planner, Researcher, Critic, Writer only | Accepted design baseline | Distinct judgement tasks without agent proliferation. |
| Single-agent baseline before LangGraph | Accepted design baseline | Separates evidence/retrieval quality from orchestration complexity. |
| Deterministic citation integrity blocks publication | Accepted design baseline | Unknown IDs and altered excerpts are computable failures. |
| `qwen3.5:9b-q4_K_M` default through Ollama | Provisional until hardware benchmark | Appropriate quality/memory starting point for a 16 GB+ Mac; configurable. |
| `BAAI/bge-small-en-v1.5` default embedding | Provisional until retrieval evaluation | Small, MIT-licensed, local, and suitable for passage chunks. |
| Qdrant locally; PostgreSQL only when durability is needed | Proposed | Useful metadata-filtered retrieval without premature database complexity. |
| Anonymous or optional-free-key connector access may never trigger paid overage | Accepted design baseline | Keeps OpenAlex useful while making the mandatory zero-cost constraint enforceable. |
| Abstracts as labelled evidence | **Accepted by learner on 2026-07-24** | Better coverage, while the evidence tier and claim boundary prevent abstract evidence from implying full-paper support. |

### Repository discoveries and mistakes avoided

- The workspace contains only the five Milestone 0 documentation artifacts and
  is not initialised as Git. `START_HERE.md` provides the beginner learning path;
  Git/project scaffolding belongs to Milestone 1.
- No empty package directories, configuration files, containers, or placeholder
  functions were created merely to resemble the final tree.
- Model artifact size was not described as total runtime memory; context cache
  and the rest of the local stack need additional headroom.
- Citation resolution was not described as proof of claim truth.

### Prediction task — learner response

Which failure would damage user trust more: missing a relevant paper, or
presenting a polished claim whose citation does not support it? Why?

> Add your answer here after reviewing the risk register.

The design treats the unsupported polished claim as the publication-blocking
failure; a missed paper is still serious, but it can be disclosed as bounded
coverage. This is a precision/recall trade-off, not permission to ignore
retrieval quality. My related engineering risk ranking is:

1. **Retrieval relevance**, because missing the decisive passage silently limits
   every downstream agent.
2. **Semantic citation support**, because a real passage can still be weak or
   misinterpreted evidence.
3. **Structured LLM output**, because local small models will fail, but schema
   validation and bounded repair make the failure visible.
4. **Source discovery**, because bounded structured APIs are comparatively
   testable, though coverage and outages remain real risks.

Deterministic citation-ID verification should fail rarely once implemented; its
value is turning a dangerous silent error into an explicit failure.

### Knowledge check — learner response

Why should Writer receive validated `EvidenceItem` objects with stable chunk IDs
instead of arbitrary raw retrieved documents, and which citation failure does
that boundary prevent?

> Add your answer here. I will review it before Milestone 1.

### Architectural decision — learner response

**Selected:** A — labelled abstracts, on 2026-07-24.

An abstract may be cited with an explicit `abstract` tier. The associated claim
must be attribution-bounded and cannot be more specific than the exact cited
passage. Numeric, causal, methodological, or comparative details must appear in
that passage or use full-text evidence. The full-text-only alternative was not
selected because it would reduce coverage and make the first executable slice
unnecessarily difficult.

### Technical interview questions

1. Which OpenScholar operations should be agents, and why are parsing,
   retrieval, and citation-ID validation deliberately not agents?
2. Explain the difference between citation referential validity, evidence
   support precision, and factual truth. Which can software guarantee?
3. How do ports/adapters and dependency injection let unit tests run without
   Ollama, Qdrant, the network, or a paid API?

### Debugging exercise

A generated claim cites `evidence_id=EV-19`. `EV-19` exists, but its `chunk_id`
belongs to a different `source_id` than the citation's bibliography entry.
Identify:

1. the violated domain invariant;
2. the deterministic component that should catch it;
3. why substituting a similarly titled source would be unsafe; and
4. the correct terminal or repair behaviour for the run.

### Small extension task

Write three acceptance examples for your chosen abstract policy: one claim that
is allowed, one that must be rejected as too detailed, and one that must return
“insufficient evidence.” Do not write application code yet. We will turn these
examples into tests when the relevant schema is implemented.

### Open questions for later milestones

- What are the reference Mac's chip and memory size?
- Which exact demo question and small evaluation corpus should be versioned?
- Does the first report renderer need a formal citation style beyond the stable
  internal IDs and numbered bibliography?
- What measured gain would justify reranking or hybrid retrieval?

## Milestone 1 — Professional project foundation

**Started:** 2026-07-24
**Completed:** 2026-07-26
**Status:** Complete

### What we built

- A Git repository with a Python 3.12 project managed by `uv`.
- A `src/` package layout that tests the installed package.
- Immutable, environment-based settings validated by Pydantic.
- Standard-library structured JSON logging.
- A small local health command.
- Offline unit tests and automated Ruff, mypy, pytest, and pre-commit checks.

### Why these pieces come first

Every later connector, model adapter, and workflow node needs the same packaging,
configuration, error reporting, and test foundation. Building these once keeps
later failures attributable instead of mixing setup problems with AI behavior.

### Dependencies introduced

| Dependency | Scope | Reason |
|---|---|---|
| `pydantic-settings` | Runtime | Validate typed environment configuration and reject invalid values early. |
| Ruff | Development | Format code and detect common correctness/style problems. |
| mypy | Development | Check type contracts without running the application. |
| pytest | Development | Run small, isolated behavior tests. |
| pre-commit | Development | Run selected checks before a commit is created. |

Structured logging uses Python's standard library, so it does not add a runtime
dependency.

### Prediction task — learner response

What import or packaging mistake might a `src/` layout reveal that placing the
package directly beside the tests could hide?

**Learner response:** Initially unsure.

**Answer learned:** Without a `src/` layout, the repository root may be placed
on Python's import path. Tests can then import nearby source code even when the
package was never installed or the build configuration is broken. Requiring
imports from `src/openscholar/` makes the installed package boundary real and
exposes those mistakes.

### Health-command request flow

```text
openscholar-health console entry point
    → load and validate Settings
    → configure the root logger
    → build an immutable HealthReport
    → emit a structured log event
    → print the JSON report
    → exit with code 0
```

The command has no network, model, vector-store, or database dependency.

### Learner implementation

The learner added
`test_health_report_preserves_test_environment`, proving that injected test
configuration reaches the health report instead of being replaced by a
hard-coded development value. The first version passed behavior tests; Ruff then
identified import ordering, spacing, and trailing whitespace, which the learner
fixed using the configured tools.

### Final observed checks

- Python environment: 3.12.13
- Ruff formatting: passed
- Ruff linting: passed
- mypy strict checking: passed
- pytest: 6 tests passed
- pre-commit Ruff and mypy hooks: passed against all Python files
- local health command: returned status `ok`
- `uv lock --check`: passed
- wheel and source-archive build: passed

### Technical interview questions

1. What problem does a `src/` layout prevent, and why can a flat layout hide
   packaging errors?
2. What is the difference between dependency ranges in `pyproject.toml` and the
   exact versions recorded in `uv.lock`?
3. Why should invalid environment configuration fail during application startup
   instead of being handled deep inside a workflow?

### Debugging exercise

Set `OPENSCHOLAR_LOG_LEVEL=VERBOSE` and run the health command. Explain why
Pydantic rejects the value, where the failure occurs in the request flow, and
why silently falling back to `INFO` would hide a configuration mistake.

### Small extension task

Add a unit test proving that `OPENSCHOLAR_APP_NAME=OpenScholarDev` appears as the
health report's `service` value. Do not change production code unless the test
demonstrates that the existing environment configuration does not support it.

## Milestone 2 — Local LLM boundary

**Started:** 2026-07-25
**Completed:** 2026-07-26
**Status:** Complete

### What was built

- Added an async `LanguageModel` protocol that does not import Ollama types.
- Added immutable, validated model request, response, and metadata values.
- Added typed unavailable, timeout, and invalid-output failures.
- Added exactly one bounded repair attempt for schema-invalid answers.
- Added a scripted fake model so unit tests need no network, Ollama process, or
  model download.
- Added a real Ollama HTTP adapter that uses the local API while containing all
  provider-specific JSON inside the adapter.
- Added environment-selected model profiles, deterministic memory-based
  selection, hardware preflight, and a small opt-in benchmark.
- Added offline adapter tests and a separately gated live integration suite for
  success, unavailable, timeout, and invalid-output behavior.

### Beginner mental model

The protocol is a wall socket. Application code uses the socket without knowing
which provider supplies it. The fake and the Ollama adapter fit the same socket,
so tests replace a slow external dependency with a predictable local object. If
the first answer does not fit the requested Pydantic shape, the caller gets one
repair try before the failure becomes explicit.

### Reference-machine decision

The 16 GiB Apple M5 MacBook Air selects the Default profile:
`qwen3.5:9b-q4_K_M`, 16,384 context, and 180-second timeout. Ollama 0.32.4 and
the 6.6 GB model were installed locally. A cold benchmark took 20.284 seconds
at 24.74 completion tokens/second and captured digest
`6488c96fa5faab64bb65cbd30d4289e20e6130ef535a93ef9a49f42eda893ea7`.
An immediate loaded-model run took 24.709 seconds at 19.87 completion
tokens/second, with 0.189 seconds of load time. The answer contains only six
completion tokens, so this proves the integration rather than model quality or
representative throughput.

### Verification

```bash
make check
uv run pre-commit run --all-files
uv run openscholar-llm-preflight
```

The default suite passes 24 tests and skips four opt-in live-Ollama tests.
With `OPENSCHOLAR_RUN_OLLAMA_INTEGRATION=1`, all four live tests pass.

## Milestone 3 — Single-agent evidence slice

**Started:** 2026-07-27
**Completed:** 2026-08-05
**Status:** Complete — verified live arXiv evidence slice

### First slice

- Added a small async `SourceConnector` protocol with no arXiv response types.
- Added a bounded `SourceSearchRequest` allowing 1–8 results from one query.
- Added an immutable `SourceRecord` containing normalised identity, title,
  canonical URL, retrieval time, authors, publication date, and optional
  abstract.
- Derived `source_id` deterministically from connector name and native source
  ID instead of asking a model to invent identity.
- Rejected blank required fields, relative/non-HTTP URLs, timezone-free
  retrieval timestamps, and over-limit requests.
- Added a scripted fake connector so the application slice can be tested before
  the real arXiv network adapter exists.

### Beginner mental model

The connector protocol is another wall socket. OpenScholar asks the socket for
normalised scholarly records; a fake supplies predictable records during tests,
and the next slice will plug in arXiv. Retrieved abstracts remain inert,
untrusted text. They are stored as data and are never treated as instructions.

### Completed vertical path

- Added a bounded real arXiv Atom adapter with response-size, HTTPS, timeout,
  XML, URL, identifier, field-length, and timestamp checks.
- Added labelled abstract evidence whose ID is derived from the stable source ID,
  evidence tier, and exact stored text.
- Added one structured researcher/writer call. Retrieved text is wrapped as
  untrusted JSON data and the model receives no tools.
- Added a deterministic publication gate. Unknown evidence IDs, broken source
  relationships, and reports over 800 words cannot be published.
- Added explicit `completed_verified`, `completed_insufficient_evidence`,
  `failed_execution`, and `failed_verification` results.
- Added offline fakes for success, empty search, connector failure, and a prompt
  injection that attempts to cite a fabricated ID.
- Added an opt-in live arXiv integration test and the
  `openscholar-evidence-demo` command.

### Real demo result and adjustment

The first two end-to-end attempts safely reached the 180-second model timeout
and published nothing. Eight abstracts were initially too broad, and reducing
to three abstracts alone did not help because Qwen's thinking mode remained
enabled by default. The final runtime contract therefore selects three results
per query, disables hidden thinking for this synthesis task, and caps output at
2,048 tokens. The next run completed in 24.455 seconds and produced a verified
281-word brief from three real arXiv abstracts. The exact installed model digest
was recorded.

Default verification now passes 42 tests and skips five opt-in integrations.
The real arXiv integration also passes separately.

## Milestone 4 — Source connector architecture

**Started:** 2026-08-05
**Completed:** 2026-08-05
**Status:** Complete

### What was implemented

- Added a real OpenAlex Works search adapter without importing provider SDK
  response types into the domain.
- Reconstructed OpenAlex's inverted abstract index deterministically, but marked
  it discovery-only rather than silently expanding the accepted evidence policy.
- Added DOI, arXiv, and OpenAlex aliases and merged records only when an exact
  alias overlaps. Matching titles alone never merge.
- Preserved contributing connector records, field provenance, and access notes
  in the canonical merged source.
- Added conservative request spacing, TTL caching, timeouts, and at most one
  transient retry by default to both real connectors.
- Added multi-source search that keeps successful results and exposes typed
  warnings when another connector is unavailable.
- Added anonymous and optional-free-key OpenAlex paths. Keyed search checks the
  current free daily allowance and refuses any account with prepaid balance;
  anonymous access has no payment instrument and a conservative local cap.
- Added provider-specific offline tests and opt-in live integrations. The final
  combined live check passed for both arXiv and OpenAlex.

The default suite now passes 50 tests and skips six opt-in live integrations.

## Milestone 5 — Document ingestion

**Started:** 2026-08-05
**Status:** Active

The next work turns supported local or permitted remote content into immutable,
checksummed documents and stable chunks. No parser is allowed to execute content
or silently accept unsupported media.

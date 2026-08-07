# OpenScholar

> New to the project? Begin with the plain-English [START_HERE.md](START_HERE.md).

OpenScholar is a local-first research assistant for producing inspectable,
evidence-grounded literature briefs. Given a focused research question, it will
discover a bounded set of openly accessible scholarly sources, ingest and
retrieve passages, coordinate a small set of specialised AI roles, and produce
a structured report whose citations resolve to stored source passages.

> **Project status:** Milestones 3 and 4 are complete; Milestone 5 is active.
> OpenScholar can search real arXiv and OpenAlex records through one contract,
> merge exact DOI/arXiv aliases with provenance preserved, stop before OpenAlex
> can use paid credit, and produce the verified arXiv-abstract baseline brief.
> Document ingestion, retrieval, and multi-agent orchestration are not complete.

## Development foundation

Prerequisites on macOS:

```bash
brew install uv python@3.12
```

Create the locked environment and run the current health command:

```bash
uv sync --all-groups --python 3.12
uv run openscholar-health
```

Run every current quality check:

```bash
make check
```

The health command validates local configuration and returns a JSON report. It
does not contact the network, an LLM, or a database.

Inspect the model profile selected for this machine without contacting Ollama:

```bash
uv run openscholar-llm-preflight
```

After separately installing Ollama and the configured model, run the small live
benchmark:

```bash
uv run openscholar-llm-benchmark
```

The benchmark never installs Ollama or downloads a model. It either prints
validated JSON containing the model digest, generation settings, latency, and
available token timing, or exits with a typed failure.

Run the live Milestone 3 evidence demo after Ollama and the configured model are
available:

```bash
uv run openscholar-evidence-demo
```

The demo contacts the public arXiv API, selects three records per query, makes
one local structured model call, and prints a report only if its citation and
800-word gates pass. It never downloads a model or uses a paid service.

OpenAlex search defaults to its anonymous allowance. An optional free key may be
set with `OPENSCHOLAR_OPENALEX_API_KEY`, but no-spend mode first checks the daily
allowance and refuses keyed access when a prepaid balance exists. Keys remain
local secrets and are never placed in model prompts.

The name “autonomous” means **bounded and inspectable workflow execution**. It
does not mean unrestricted browsing, unsupervised crawling, or guaranteed truth.

## Narrow product use case

The product's first use case targets one local user asking a focused,
English-language CS/AI literature question, for example:

> How do retrieval-augmented generation and long-context prompting compare for
> knowledge-intensive question answering?

For one run at a time, the portfolio MVP will:

1. search arXiv and OpenAlex;
2. select at most 12 unique scholarly works;
3. ingest legally accessible text and up to five user-supplied PDF, Markdown,
   or plain-text files;
4. retrieve passages relevant to a small, explicit research plan;
5. coordinate Planner, Researcher, Critic, and Writer roles with bounded
   revisions;
6. produce a 1,000–1,500-word Markdown research brief containing a summary,
   approach, findings, disagreements, limitations, and bibliography; and
7. link every important externally verifiable claim to stable chunk IDs and
   show the exact evidence passage.

When the available evidence is insufficient, the correct output is an explicit
limitation—not a plausible-sounding completion.

### First executable slice

The completed first research slice in Milestone 3 is deliberately smaller than
the portfolio MVP: one focused question, arXiv only, 3–8 selected works, and a
Markdown evidence brief of at most 800 words. It uses one model-backed
research step and deterministic citation checks. It does not yet include
uploads, OpenAlex, embeddings, Qdrant, LangGraph, FastAPI, or Streamlit.

The accepted evidence policy permits clearly labelled abstract-level
attributions. A claim cannot be more specific than its exact abstract passage;
details absent from the abstract require legally accessible full text. This
baseline is kept so the later multi-agent design has something measurable to
beat.

## Portfolio MVP

The intended MVP includes:

- local inference through Ollama with no paid API key;
- a provider-independent LLM boundary and validated structured outputs;
- local sentence-transformer embeddings and a local Qdrant vector store;
- arXiv and OpenAlex connectors behind a common protocol;
- PDF, Markdown, and text uploads;
- deterministic parsing, normalisation, checksums, chunking, retrieval, and
  citation integrity checks;
- a bounded LangGraph workflow with Planner, Researcher, Critic, and Writer;
- claim-level provenance and visible evidence excerpts;
- FastAPI and a minimal Streamlit interface;
- durable local run, source, event, and report storage when persistence is
  introduced;
- unit, integration, adversarial, and evaluation tests; and
- Docker Compose, CI, a reproducible demo, and honest benchmark results.

### Explicit non-goals

- unrestricted web search or general-purpose scraping;
- direct arbitrary URLs, Crossref, Semantic Scholar, Wikipedia, and RSS
  connectors in the first MVP (they remain possible later adapters);
- bypassing paywalls, authentication, licences, or robots policies;
- claims based on titles or bibliographic metadata alone;
- automated systematic reviews or medical, legal, or financial advice;
- non-English retrieval, OCR, image/table understanding, or multimodal research
  in the first MVP;
- multiple users, concurrent scheduling, authentication, cloud deployment, or
  distributed workers;
- adding agents without evidence that they improve measured outcomes; and
- claims that the system eliminates hallucinations or guarantees factual truth.

## Free local model profiles

The selected default is `qwen3.5:9b-q4_K_M` through Ollama. Qwen 3.5 is
Apache-2.0 licensed, and Ollama exposes local schema-constrained structured
outputs. Model selection remains configuration—not a domain dependency.

| Profile | Practical system memory | Ollama model | Model artifact | Initial context cap | Trade-off |
|---|---:|---|---:|---:|---|
| Lightweight | 8 GB minimum; 12 GB comfortable | `qwen3.5:4b-q4_K_M` | about 3.4 GB | 8,192 | Practical floor for planning and critique; expect more schema repairs than the default. |
| Default | 16 GB+ | `qwen3.5:9b-q4_K_M` | about 6.6 GB | 16,384 | Best starting balance for planning, critique, and synthesis on a consumer Mac. |
| Strong | 32 GB+ | `qwen3.5:27b-q4_K_M` | about 17 GB | 16,384 | Better candidate for synthesis and criticism, with materially slower inference. |

Artifact size is not total runtime memory. Ollama, KV cache, embeddings, Qdrant,
Python, and macOS all need headroom. Although these model tags advertise a much
larger context window, the initial caps are deliberately conservative: retrieval
should select evidence instead of filling an enormous prompt. Ollama's general
guidance recommends larger contexts for broad tool-using agents; this narrower
workflow starts smaller to protect consumer-memory headroom and raises the cap
only when evidence and benchmarks justify it.

Environment-based switching is implemented:

```dotenv
OPENSCHOLAR_LLM_PROVIDER=ollama
OPENSCHOLAR_LLM_PROFILE=default
OPENSCHOLAR_LLM_MODEL=qwen3.5:9b-q4_K_M
OPENSCHOLAR_LLM_CONTEXT_WINDOW=16384
OPENSCHOLAR_LLM_MAX_OUTPUT_TOKENS=2048
OPENSCHOLAR_LLM_THINKING=false
OPENSCHOLAR_LLM_TIMEOUT_SECONDS=180
OPENSCHOLAR_OLLAMA_BASE_URL=http://127.0.0.1:11434
```

If profile, model, and context overrides are omitted, physical memory selects a
named profile. Explicit overrides are accepted, but preflight warns when their
memory fit can no longer be guaranteed.

For a severely constrained machine, `qwen3.5:2b-q4_K_M` (about 1.9 GB)
remains an emergency fallback, not the quality baseline. Named quantisation tags
are used instead of `latest`. Because registry tags can still be repointed, each
model response records the resolved Ollama digest, context cap, temperature,
timeout, and available token/duration counters.

### Milestone 2 reference hardware

Preflight was run on 2026-07-26 on a MacBook Air (`Mac17,3`) with an Apple M5,
10 CPU cores, and 16 GiB unified memory. It selected the **Default** profile:
`qwen3.5:9b-q4_K_M`, 16,384 context, and a 180-second timeout.

Ollama 0.32.4 and the 6.6 GB model were installed after the offline milestone
checks. The resolved model digest begins `6488c96fa5fa`. A cold benchmark took
20.284 seconds at 24.74 completion tokens/second; an immediate loaded-model run
took 24.709 seconds at 19.87 completion tokens/second, with only 0.189 seconds
spent loading. This tiny six-token benchmark validates the integration and
records reproducibility metadata; it is not a broad quality or speed claim.

The opt-in live suite passed all four paths on the reference machine:

```bash
OPENSCHOLAR_RUN_OLLAMA_INTEGRATION=1 uv run pytest \
  tests/integration/llm/test_ollama_integration.py -q
```

Qwen 3.5 is multimodal, but the first MVP intentionally exposes text input only;
image and table understanding remain out of scope.

The default embedding model is
[`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5):
an MIT-licensed, 33.4M-parameter English model with 384-dimensional embeddings
and direct Sentence Transformers support. Its 512-token input limit fits the
planned passage-sized chunks. Retrieval evaluation, rather than leaderboard
position alone, will decide whether it remains the default.

Current model references:

- [Ollama Qwen 3.5 tags and artifact sizes](https://ollama.com/library/qwen3.5/tags)
- [Official Qwen 3.5 9B model card and licence](https://huggingface.co/Qwen/Qwen3.5-9B)
- [Ollama context-length and memory guidance](https://docs.ollama.com/context-length)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [BGE small English model card](https://huggingface.co/BAAI/bge-small-en-v1.5)

### Zero-cost boundary

OpenAlex currently provides a small anonymous daily allowance and a larger daily
allowance with an optional **free** personal API key. The anonymous path remains
the default credential-free option; the free key is recommended for repeated
runs and content downloads. OpenScholar will enforce a client-side daily budget
at or below the documented free allowance, fail closed when remaining quota or
pricing cannot be established, and never provision billing or purchase credits.
It will cache results and return a typed `source_quota_exhausted` failure instead
of attempting paid overage. An optional key is supplied through local
environment configuration, excluded from Git, and redacted from logs. See the
[official OpenAlex authentication and pricing policy](https://developers.openalex.org/guides/authentication).

## Evidence guarantee

OpenScholar will distinguish three levels that are often incorrectly collapsed:

1. **Referential validity:** a citation ID resolves to an immutable stored chunk.
2. **Support:** the cited passage substantively supports the associated claim.
3. **Truth:** the claim is correct in the world.

The first can be enforced deterministically and must reach 100%. The second is
evaluated with human-labelled examples and a critic; it is fallible. The third
cannot be guaranteed by this system. A verified report means its references are
traceable and its support checks passed the documented policy—not that it is an
authoritative scientific conclusion.

## Architecture and roadmap

- [Architecture, requirements, domain model, risks, and ADRs](ARCHITECTURE.md)
- [Milestone plan and quality gates](ROADMAP.md)
- [Concepts, exercises, and interview preparation](LEARNING_LOG.md)

The roadmap deliberately establishes a single-agent evidence baseline and the
citation contract before adding a multi-agent graph. That gives the later
Planner/Researcher/Critic/Writer design something measurable to beat.

## Accepted evidence policy

On 2026-07-24, the learner selected **labelled abstracts**. An abstract may be
cited using the explicit `abstract` evidence tier, and an attribution-bounded
claim may be no more specific than the exact cited passage. Numeric, causal,
methodological, or comparative-performance details must appear in that passage;
otherwise they require full text. See ADR-005 in `ARCHITECTURE.md`.

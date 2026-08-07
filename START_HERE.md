# OpenScholar: Start Here

This is the beginner-friendly guide to OpenScholar.

You do **not** need to understand `ARCHITECTURE.md` yet. That file is the
professional blueprint we will use later and show to technical interviewers.

## 1. What exists today?

| Exists now | Does not exist yet |
|---|---|
| Python 3.12 project managed by `uv` | AI agents |
| Validated environment configuration | Source connectors and retrieval |
| Structured JSON logging | FastAPI and Streamlit |
| Local health command | Ollama integration |
| Ruff, mypy, pytest, and pre-commit configuration | Database and Docker |
| Architecture and learning documents | Research-report generation |

Milestone 0 planned the system. Milestone 1 built and tested the project
foundation. The health command is runnable, but OpenScholar cannot research a
question yet.

## 2. What are we building?

OpenScholar will be a local research assistant.

You will ask a question such as:

> How does retrieval-augmented generation compare with long-context prompting?

OpenScholar will:

1. find a small number of relevant research papers;
2. extract useful passages from them;
3. use local AI models to analyse those passages;
4. write a short research report; and
5. show the exact passage supporting each important claim.

The last step is essential. A report should not merely contain a citation that
looks real. The citation must lead to evidence that actually supports the claim.

## 3. Think of it as a small research team

The future system has four AI roles:

| Role | Plain-English job |
|---|---|
| Planner | Decides which smaller questions must be researched. |
| Researcher | Reads selected passages and extracts findings. |
| Critic | Looks for weak reasoning, missing evidence, and unsupported claims. |
| Writer | Turns approved findings into a readable report. |

These roles do not have unrestricted access to your computer or the internet.
They operate inside a workflow with fixed inputs, tools, limits, and stopping
conditions.

## 4. What happens when a user asks a question?

The planned request flow is:

```text
User question
    ↓
Validate the question
    ↓
Planner creates small research tasks
    ↓
Source connectors search arXiv and OpenAlex
    ↓
Documents are downloaded and split into passages
    ↓
Retrieval selects the most relevant passages
    ↓
Researcher extracts evidence-backed findings
    ↓
Critic checks the findings
    ↓
Writer creates the report
    ↓
Software verifies every citation
    ↓
Verified report OR a clear failure such as "insufficient evidence"
```

This is the final planned workflow. We will build it gradually.

## 5. AI work versus normal software

An important design rule is:

> Use AI for judgement. Use normal code for rules that must be exact.

| AI is useful for | Normal Python code is better for |
|---|---|
| Breaking down a complex question | Checking whether an ID exists |
| Interpreting a passage | Calculating a checksum |
| Comparing findings | Splitting documents into passages |
| Critiquing an argument | Enforcing file and time limits |
| Writing readable prose | Checking that a quotation exactly matches stored text |

For example, an AI model may judge whether a passage is relevant. It should not
be trusted to invent or repair a citation ID. Citation IDs are checked by normal
code.

## 6. Important vocabulary

### Local-first

The AI model, embeddings, files, and databases run on your Mac. Searching arXiv
or OpenAlex still needs an internet connection.

Local-first does not mean completely offline.

### LLM

A large language model. OpenScholar will initially use a local Qwen model
through Ollama.

### Agent

An LLM performing one clearly defined role inside a controlled workflow. An
agent is not an independent person and does not automatically receive tools.

### Source connector

Normal code that knows how to communicate with one source.

For example:

- an arXiv connector knows how to search arXiv;
- an OpenAlex connector knows how to search OpenAlex.

Both will return the same internal source format so the rest of the application
does not depend on their different API responses.

### Ingestion

Turning an external document into safe, normalised text that OpenScholar can
use.

Ingestion includes:

1. validating the file;
2. extracting text;
3. calculating a checksum;
4. detecting duplicates; and
5. splitting the text into chunks.

### Chunk

A small passage from a document. Retrieval works with manageable chunks instead
of sending an entire paper to the language model.

### Embedding

A list of numbers representing the meaning of a piece of text. Texts with
similar meanings should have similar embeddings.

### Vector database

A database used to find embeddings similar to a question's embedding.
OpenScholar plans to run Qdrant locally.

### Retrieval

Selecting the document chunks most relevant to a research task.

### Evidence item

A controlled record containing:

- an evidence ID;
- the source and chunk IDs;
- the exact supporting excerpt;
- its location; and
- its evidence type, such as `abstract` or `full_text`.

The Writer may cite these records. It may not create arbitrary source IDs.

### Deterministic

The same input follows an explicit rule and produces the same result.

Checking whether citation `EV-19` exists is deterministic. Asking whether a
paragraph is persuasive is a judgement and may not be deterministic.

### Pydantic

A Python library that checks whether data has the required fields and types. We
will use it to reject malformed agent outputs.

### LangGraph

A library for connecting AI steps into a controlled graph. It lets us define
which step runs next, when revision is allowed, and when the workflow must stop.

LangGraph will be introduced only after the simpler single-agent version works.

## 7. The evidence rule you selected

You selected **Option A: labelled abstracts**.

An abstract may support a claim when:

1. the evidence is visibly labelled `abstract`;
2. the exact abstract passage supports the claim; and
3. the claim does not pretend that we inspected details absent from the
   abstract.

Fictional abstract passage:

> We evaluated Method X on three question-answering datasets and observed an
> average five-point accuracy improvement over Baseline Y.

Allowed claim:

> The authors report that Method X improved average accuracy by five points over
> Baseline Y across three question-answering datasets.

Not allowed from this passage:

> Method X is more reliable, cheaper, and faster in real production systems.

The abstract says nothing about production reliability, cost, or speed. That
claim would require additional evidence.

## 8. Why build a single-agent version first?

Suppose the final report is poor. Possible causes include:

- bad source search;
- bad document parsing;
- bad retrieval;
- weak model output;
- bad agent coordination; or
- bad citation validation.

If we build everything simultaneously, we will not know which part failed.

The first research version therefore uses one source and one model-backed
research step. It becomes our baseline. Later, we run the same questions through
the multi-agent system and measure whether the extra agents improve the result.

## 9. Answers to the earlier questions

### Knowledge-check answer

**Question:** Why should the Writer receive validated `EvidenceItem` objects
instead of arbitrary documents?

**Answer:** A validated `EvidenceItem` gives the Writer a fixed list of evidence
it is allowed to cite. Each item already points to a real source, chunk, and
excerpt. This prevents the Writer from inventing citation IDs, attaching a real
citation to the wrong source, or adding citations after writing unsupported
prose.

It does not prove that the source is true. It makes the report traceable and
allows unsupported or mismatched citations to be detected.

### Trust question answer

**Question:** Which is worse: missing a relevant paper or presenting a polished
claim whose citation does not support it?

**Answer:** The unsupported polished claim is more damaging because it creates
false confidence. A missing paper reduces coverage and must be disclosed as a
limitation. A misleading citation makes an incorrect result look verified.

Both matter, so we measure retrieval quality as well as citation quality.

### Interview question 1

**Question:** Why are parsing, retrieval, and citation validation not agents?

**Answer:** They have explicit, testable rules and do not benefit from
open-ended language judgement. Normal code is cheaper, faster, reproducible,
and easier to test. Making them agents would add randomness without adding a
useful capability.

### Interview question 2

**Question:** What is the difference between citation validity, evidence
support, and truth?

**Answer:**

- Citation validity means the cited ID and passage really exist.
- Evidence support means the passage actually supports the associated claim.
- Truth means the claim is correct in the real world.

Software can guarantee referential checks such as ID and excerpt validity.
Evidence support requires evaluation and can still be judged incorrectly.
Neither property guarantees that the original source itself is true.

### Interview question 3

**Question:** How do ports and adapters let tests run without Ollama, Qdrant, or
the internet?

**Answer:** Application code depends on small interfaces such as
`LanguageModel`, `Retriever`, and `SourceConnector`. Ollama and Qdrant are real
implementations of those interfaces. Tests can supply small fake
implementations that return controlled data, so unit tests remain fast,
repeatable, and offline.

## 10. Debugging-exercise answer

Scenario:

> Citation `EV-19` exists, but its chunk belongs to a different source than the
> bibliography entry.

The answers are:

1. The citation has violated the evidence-to-chunk-to-source relationship.
2. The deterministic citation verifier must detect it.
3. The application must not substitute a similarly titled source because title
   similarity does not prove identity and would hide a hallucination.
4. The Writer may receive one bounded correction attempt using the real allowed
   IDs. If the mismatch remains, the terminal result is
   `failed_verification`, and no verified report is published.

## 11. Extension-exercise answers

The examples below use the fictional abstract passage from section 7.

### Allowed

> The authors report a five-point average accuracy improvement over Baseline Y
> on three question-answering datasets.

Why: every detail appears in the abstract passage.

### Rejected as too detailed

> Method X reduces inference cost by 30% while remaining more reliable in
> production.

Why: the abstract passage contains no cost or production-reliability evidence.

### Insufficient evidence

Question:

> Which GPU configuration did Method X require during training?

Result:

> Insufficient evidence: the available abstract does not describe the training
> hardware, and no permitted full text is available.

The system should admit the evidence gap instead of guessing.

## 12. What the other Markdown files are for

| File | Purpose | When you should read it |
|---|---|---|
| `START_HERE.md` | Plain-English learning guide | Read this now |
| `README.md` | Professional public introduction | Skim after each milestone |
| `ARCHITECTURE.md` | Detailed technical blueprint and decisions | Read one relevant section at a time with guidance |
| `ROADMAP.md` | Ordered construction plan | Check which milestone is active |
| `LEARNING_LOG.md` | Concepts, exercises, and lessons learned | Review after each milestone |

You are not expected to read `ARCHITECTURE.md` from beginning to end.

## 13. What happened in Milestone 1?

Milestone 1 created the professional Python foundation:

1. initialise Git;
2. create a Python 3.12 project with `uv`;
3. create the smallest useful package structure;
4. configure formatting, linting, type checking, and tests;
5. add environment-based configuration;
6. add structured logging; and
7. create one small health check.

The Git repository, `uv` environment, package structure, configuration,
structured logging, health command, pre-commit hook, and first tests now exist.
The package can also be built as a wheel and source archive.

This milestone does not search papers or call an LLM.

## 14. Milestone 2: the local LLM boundary

Milestone 2 ran from 2026-07-25 to 2026-07-26. Its job was to stop the rest of
OpenScholar from depending directly on Ollama.

Think of a wall socket. An appliance depends on the socket's agreed shape, not
on the power station behind the wall. In this project:

- `LanguageModel` is the socket shape;
- `ModelRequest` is the validated input;
- `StructuredModelResponse` is the validated output and model identity; and
- `FakeLanguageModel` is a safe test power source that needs no Ollama or model
  download.

`OllamaLanguageModel` is the real power source. It calls Ollama's local HTTP API,
checks that the configured model is installed, records its digest, requests a
JSON answer shaped like a Pydantic schema, and validates that answer again
inside Python.

The flow is:

1. Application code creates a `ModelRequest`.
2. It asks the `LanguageModel` socket for a particular output shape.
3. The fake or Ollama adapter returns JSON.
4. Pydantic checks every field and allowed value.
5. Valid output becomes a typed Python object.
6. Invalid output gets one repair attempt, then stops with an explicit error.

There are three expected failure labels:

- `ModelUnavailableError`: Ollama cannot be reached or the model is missing;
- `ModelTimeoutError`: the local call exceeded its time limit; and
- `InvalidModelOutputError`: Ollama replied, but the response was not valid.

These labels matter because the next milestone can react safely. A missing
model should not be mistaken for a bad answer, and a bad answer should not be
retried forever.

The configuration supports Lightweight, Default, and Strong profiles. A
preflight command uses physical memory to choose one unless the environment
explicitly overrides it:

```bash
uv run openscholar-llm-preflight
```

On the 16 GiB Apple M5 reference MacBook Air, it selects the Default
`qwen3.5:9b-q4_K_M` profile with a 16,384-token context cap. The cap is a safety
budget, not a goal to fill.

The live command is:

```bash
uv run openscholar-llm-benchmark
```

It does not install or download anything. Ollama 0.32.4 and the selected 6.6 GB
model are now installed separately. The benchmark successfully talks to the
model, records its exact digest and settings, and returns validated JSON. The
first cold call took about 20 seconds. Four real-Ollama integration tests also
passed; they remain opt-in so normal tests stay fast and offline.

Milestone 2 does not search papers, retrieve evidence, or create agents. It
only builds the safe local-model doorway that Milestone 3 can use.

## 15. Milestone 3: the first source doorway

Milestone 3 ran from 2026-07-27 to 2026-08-05. It now produces one small, cited
research brief from real arXiv abstract evidence.

The wall-socket idea from Milestone 2 appears again:

- `SourceConnector` is the agreed search socket;
- `SourceSearchRequest` is one query plus a hard result limit;
- `SourceRecord` is the normalised paper information returned through the
  socket; and
- `FakeSourceConnector` supplies predictable papers without using the network.

A source record currently contains the provider name, provider's native paper
ID, title, canonical URL, retrieval time, authors, publication date, and
optional abstract. Its stable OpenScholar ID is calculated from the provider
and native ID:

```text
connector + native ID → SHA-256 → stable source ID
```

The AI model does not create IDs, validate URLs, decide limits, or invent
missing metadata. Deterministic Python performs those jobs.

Abstract text is untrusted data. Storing an abstract does not give it permission
to issue commands, call Ollama, access files, or change the research question.

The completed path works like this:

```text
question → 1–3 arXiv queries → 3–8 papers → labelled abstract evidence
         → one local model call → deterministic citation check → report or stop
```

The model may choose only evidence IDs from the supplied catalogue. Python then
resolves each ID to its stored abstract and source. If an abstract tells the
model to reveal prompts or cite a made-up ID, that text receives no new powers;
the deterministic gate blocks the invalid report. Empty results return
`completed_insufficient_evidence` without calling the model.

The live command is:

```bash
uv run openscholar-evidence-demo
```

It uses public arXiv plus local Ollama. The accepted reference run used three
abstracts and produced a verified 281-word brief. It does not install or
download anything.

## 16. Milestone 4: more than one source

Milestone 4 added OpenAlex behind the same source socket. The difficult part was
not merely making another web request. The project had to recognize when arXiv
and OpenAlex describe the same paper, retain where every metadata field came
from, respect free quotas, cache safely, and show partial outages instead of
hiding them.

OpenScholar now merges records only when an exact DOI or arXiv identifier
matches. A similar title is not enough. It also remembers which connector
supplied each field. If OpenAlex is unavailable while arXiv succeeds, the arXiv
results remain usable and the OpenAlex failure stays visible as a warning.

OpenAlex currently has a freemium API. The default connector uses anonymous
access, which has no payment method. If a free key is configured, OpenScholar
checks the remaining daily allowance first and refuses the request when prepaid
credit exists. This is what “fail closed, no spend” means: uncertainty stops the
request instead of risking a charge.

## 17. Milestone 5: turning files into stable evidence pieces

Milestone 5 is now active. It will accept only supported PDF, Markdown, plain
text, and permitted HTML inputs; enforce file and text limits; calculate a
checksum; record parser and chunker versions; and create stable chunk IDs.
Reading the same unchanged content twice must not create duplicate documents or
chunks. Malformed or instruction-like text remains inert data.

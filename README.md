# TrajectoryEval

> An evaluation harness for **multi-step agents**. It scores the whole agent run — the *path*, not just the final answer — and gates releases on it.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-results%20API-009688?logo=fastapi&logoColor=white)
![Postgres](https://img.shields.io/badge/Postgres-result%20store-4169E1?logo=postgresql&logoColor=white)
![OpenTelemetry](https://img.shields.io/badge/OpenTelemetry-tracing-425CC7?logo=opentelemetry&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-default%20judge-412991?logo=openai&logoColor=white)
![Provider agnostic](https://img.shields.io/badge/providers-OpenAI%20%7C%20Gemini%20%7C%20NIM%20%7C%20local-555)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-building%20milestone%201-orange)

---

## The one idea

**Outcome evaluation** asks *"was the final answer right?"*
**Trajectory evaluation** asks *"was the path right?"* — the right tools, in the right order, with valid arguments, sane recovery after a failed call, inside the state and cost budget.

These come apart in production, and that gap is the whole reason this project exists:

- A run can reach the **right answer through a broken path** — it looped twice, called the wrong tool, burned 5× the tokens, and got there anyway. Outcome eval passes it. It is a time bomb.
- A run can take a **sound path to a wrong answer** — a tool returned bad data. Outcome eval fails it and you waste a day blaming the agent logic.

Evaluating the trajectory alongside the outcome helps distinguish execution failures from upstream data failures. Outcome-only scoring cannot explain that distinction.

---

## Why this exists — the business problem

```mermaid
flowchart LR
    classDef pain fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#4e342e
    classDef bad  fill:#fdecea,stroke:#c62828,stroke-width:2px,color:#7f0000
    P1["🚀 agent update<br/>ships Friday"]:::bad
    P2["🔧 by Monday:<br/>wrong tool, wrong order,<br/>loops on bad calls"]:::pain
    P3["💸 5× token bill +<br/>wrong answers<br/>reaching customers"]:::pain
    P4["🕵️ team debugs blind<br/>no trace, no category,<br/>cost unknown"]:::pain
    P5["↩️ rollback +<br/>lost trust"]:::bad
    P1 --> P2 --> P3 --> P4 --> P5
```

Teams ship agents they cannot measure, and the first person to notice a regression is a customer. The cost lands in two places at once: customers get wrong answers, and the LLM bill quietly multiplies.

---

## Why TrajectoryEval when LangSmith already exists?

LangSmith already provides tracing, custom evaluators, trajectory evaluation and regression testing. TrajectoryEval is not a replacement for LangSmith, nor is it a fork or wrapper around its SDK.

The goal is to **productize custom agent evaluation into a reusable, configurable, vendor-independent behavioural testing and release-gating framework**. Rather than implementing bespoke evaluators for each agent, teams can define version-controlled execution policies and evaluate normalized traces against them.

| Concern | Approach in TrajectoryEval |
|---|---|
| Observed behaviour | Capture traces directly or import them from LangSmith / Langfuse |
| Intended behaviour | Declarative golden trajectories: required tools, dependency constraints, arguments and state assertions |
| Performance | Parameterized token, cost and latency budgets |
| Release decisions | Deterministic policy checks and regression comparisons integrated into CI |
| Semantic evaluation | Calibrated LLM judge for open-ended checks only |

Golden trajectories express mandatory dependencies rather than blindly enforcing one exact sequence; independent operations may run in either order or concurrently. Passing a performance baseline does not override a mandatory policy violation.

```mermaid
flowchart LR
    A[Agent execution] --> B[Direct capture or trace import]
    B --> C[Canonical trace]
    C --> D[TrajectoryEval scoring engine]
    E[Versioned execution policies] --> D
    D --> F[Evaluation report]
    F --> G[CI release gate]
```

The scoring engine is designed to run without LangSmith or any other observability platform. LangSmith can be a trace source, not a mandatory dependency. These are planned architectural properties, not claims of capabilities unavailable in existing platforms.

**Build vs buy:** For teams whose needs are already covered by existing evaluation platforms, using those platforms may be preferable. This project explores the engineering of portable policy enforcement, deterministic scoring and release gates as a standalone library. Evaluation initially happens after execution; it is not a substitute for runtime guardrails.

---

## Target design

These infographics show the intended system. Most of it is **not built yet**; see [Status](#status).

![Business analytics questions and the AI approach for each](docs/images/business-problems-and-solutions.png)

![Evaluation dimensions and methods](docs/images/evaluation-framework.png)

![End-to-end architecture of the reference agent and evaluation engine](docs/images/end-to-end-architecture.png)

More views and notes on where they differ from the code: [docs/images](docs/images/README.md).

---

## What it answers

| Question | How |
|---|---|
| *Did the agent do the right thing?* | Not "did it sound right" — did it call the right tools, in the right order, with valid arguments, to the right end state. |
| *Is it getting worse?* | Every run is scored against golden trajectories and compared with the last release. Regressions are visible **before** they ship. |
| *Where exactly did it break?* | Failures are categorised — wrong tool, wrong order, bad arguments, no recovery, state drift, cost blow-up — not a single pass/fail. |
| *What did it cost?* | Tokens, cost **and latency** per step, per tool, per run. A prompt change that triples spend is visible the same day. |

---

## Architecture

```mermaid
flowchart TB
    classDef task  fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef run   fill:#ede7f6,stroke:#4527a0,stroke-width:2px,color:#311b92
    classDef trace fill:#e0f7fa,stroke:#00838f,stroke-width:2px,color:#004d40
    classDef score fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px,color:#4a148c
    classDef rep   fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20

    subgraph L1["① Task layer"]
        T1["Task set — versioned YAML<br/>task · expected tool sequence · end state"]:::task
        T2["Golden trajectories<br/>the correct tool-call path per task"]:::task
    end
    subgraph L2["② Run layer"]
        R1["Runner<br/>retries · checkpoints · concurrency cap"]:::run
        R2["Framework adapters<br/>LangGraph · plain function-calling"]:::run
        R3["Provider adapters<br/>OpenAI (default) · Gemini · NIM · local"]:::run
    end
    subgraph L3["③ Trace layer"]
        D1["Per-step trace<br/>tool · args · state · tokens · cost · latency"]:::trace
        D2["OpenTelemetry spans<br/>PII redacted before store"]:::trace
    end
    subgraph L4["④ Score layer"]
        S1["Deterministic scorers — run first<br/>tool correctness · order · args · state · recovery"]:::score
        S2["LLM judge — open-ended steps only<br/>calibrated vs human labels · Cohen's κ"]:::score
        S3["Failure taxonomy<br/>wrong tool · order · args · no-recovery · drift · cost"]:::score
    end
    subgraph L5["⑤ Report layer"]
        P1["Trajectory diff<br/>golden vs actual, step by step"]:::rep
        P2["Dashboard<br/>pass rate · failure mix · cost/task over time"]:::rep
        P3["Regression compare — this commit vs last"]:::rep
        P4["CI gate — blocks merge on eval regression"]:::rep
    end

    L1 --> L2 --> L3 --> L4 --> L5
```

Three concerns run through **every** layer, from day one — not bolted on later:

- **Observability** — OpenTelemetry trace per step, per-step cost and latency, the failure taxonomy.
- **Guardrails** — deterministic scoring before any judge call; golden-trajectory schemas as policy; PII redaction before storage.
- **Orchestration** — retries, checkpoints, flaky-task quarantine, and the CI gate.

---

## What makes this stand out

1. **Trajectory scoring, not outcome scoring** — the spine. A lucky right answer via the wrong path still fails.
2. **Provider-agnostic by design** — OpenAI is the default judge and call path, behind a thin adapter so Gemini / NIM / local swap in without touching the harness.
3. **Trajectory diff view** — the golden path vs the actual path, step by step, bad step highlighted. A failure is legible in ten seconds.
4. **Cost *and* latency as first-class signals** — every run is also a spend and a latency measurement, so the cost ledger folds in later as a view, not a rewrite.
5. **Deterministic-first + calibrated judge** — code scores what code can; the LLM judge is used only for open-ended steps and is itself measured against human labels every run.
6. **Adversarial trajectories (milestone 2.5)** — prompt-injection-via-tool-result, argument poisoning and scope-escape attempts are scored as just another task type. Security is sequenced in deliberately, once the core proves out.

---

## Challenges & how each is fixed

| Challenge | Fix — and the mechanism |
|---|---|
| Golden trajectories go stale when tools change | Version trajectories with the tool schema; a CI check fails the build when a tool signature changes without a matching trajectory update. |
| An LLM judge drifts from human judgement | Calibrate against a fixed human-labelled set every run; report Cohen's κ; quarantine the judge's scores if agreement drops below threshold. |
| Right answer reached by the wrong path | Score tool order, argument validity and state consistency independently of the final answer. |
| Evals are flaky | A failing run is re-run before it counts; flake rate is tracked as its own metric; a task over 10% flake is flagged, not trusted. |
| Eval cost explodes as the suite grows | Sample tasks per commit, run the full set nightly, cache deterministic steps, and budget the suite itself. |
| One harness, many frameworks | Thin adapter interface (run task → return trace); one adapter per framework. The scorer only ever reads the trace. |
| Task sets drift silently | Versioned task sets; every result is tagged with task-set + agent version; the compare view refuses cross-version comparison without a warning. |

---

## Tech stack

**Python** (library + CLI) · **FastAPI** (results API) · **Postgres** (result store; SQLite for local dev) · **YAML** (task + golden-trajectory format) · **OpenTelemetry** (per-step traces) · **OpenAI** (default judge, provider-agnostic via adapters) · **LangSmith / Langfuse** (trace import) · **GitHub Actions** (CI suite on every commit) · **Docker Compose** (one-command local run)

---

## Feature map

- **Core** — YAML task format, golden trajectories, trajectory scorer (tool correctness, order, arguments, state, recovery), failure taxonomy, regression comparison.
- **Observability** — OpenTelemetry capture, per-step cost + latency, dashboard over time, trace import from LangSmith/Langfuse.
- **Guardrails** — deterministic scoring before any judge call, judge calibration (κ), PII redaction, schema validation on tasks and trajectories.
- **Orchestration** — runner with retries + checkpoints, flaky-task quarantine, CI gate on regression, concurrency cap.
- **Security (m2.5)** — adversarial task type, scored like any other trajectory.
- **Developer experience** — CLI (one task / one suite / full regression), A/B compare of two agent versions, trajectory diff, worked failure analysis in the docs.

---

## Build roadmap

```mermaid
flowchart LR
    classDef s fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef sec fill:#ede7f6,stroke:#4527a0,stroke-width:2px,color:#311b92
    classDef done fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    M1["1 · Core harness<br/>trace schema → runner → scorer"]:::s
    M2["2 · Scorers + cost/latency<br/>+ failure taxonomy"]:::s
    M25["2.5 · Adversarial<br/>trajectories"]:::sec
    M3["3 · Regression compare<br/>+ CI gate"]:::s
    M4["4 · Dashboard<br/>+ trajectory diff"]:::s
    M5["5 · 20 golden tasks<br/>+ worked failure docs"]:::done
    M1 --> M2 --> M25 --> M3 --> M4 --> M5
```

1. **Core harness** — the trace schema (the contract every scorer reads), the runner, and the golden-trajectory scorer.
2. **Scorers + cost/latency capture** — categorised failures, tokens/cost/latency per step.
3. **Adversarial trajectories** — injection, argument-poisoning and scope-escape tasks scored by the same engine.
4. **Regression comparison** — this commit vs last, with the CI gate that blocks merges.
5. **Dashboard + trajectory diff** — pass rate, failure mix, cost per task over time; golden-vs-actual diff.
6. **Docs + 20 golden tasks** — across 2–3 agent types, with a worked failure analysis of a real agent.

---

## Status

**Current milestone: 10 — local Text-to-SQL zero-shot baseline | Next: generation experiments, structured output and runtime SQL validation.**

TraceStep, AgentTrace and the basic in-memory TraceRecorder are implemented. The trace schemas have 25 fields across two models and eight model-level validators. Separate `LLMResponse` (8 fields, 2 validators) and `LLMFailure` (4 fields) models normalize successful and failed model calls. The developer reported **103 passing tests in 0.20 seconds** locally on December 10, 2026. The committed suite contains 57 TraceStep tests, 32 AgentTrace tests and 14 TraceRecorder tests, reconstructed from the learning session with minor formatting changes and the reviewed assertions. A local re-run on December 11, 2026 also passed all 103 tests. After the `LLMResponse` model added 20 more and the `LLMFailure` model added 10 more, the suite passed 133 tests locally on December 12, 2026. CI is not set up. The initial core foundation is complete, subject to the limitations below.

### Implementation progress

| Step | Deliverable | Status | Cumulative tests |
|---|---|---|---:|
| 1 | Package scaffold and basic TraceStep schema | Implemented | — |
| 2 | Basic schema tests | Passed locally | 6 |
| 3 | Tool input and output fields | Passed locally | 10 |
| 4 | Optional state snapshots | Passed locally | 16 |
| 5 | Optional token consumption fields | Passed locally | 22 |
| 6 | Optional execution timestamps | Passed locally | 27 |
| 7.1 | Token consistency | Passed locally | 33 |
| 7.2 | Timestamp ordering | Passed locally | 39 |
| 7.3 | Timezone awareness | Deferred | — |
| 7.4 | Retry consistency | Passed locally | 46 |
| 7.5 | Error consistency | Passed locally | 57 |
| 8.1–8.2 | AgentTrace fields and nested models | Passed locally | 70 |
| 8.3.1 | Unique step IDs | Passed locally | 74 |
| 8.3.2–8.3.3 | Sequential indexes and dependencies | Passed locally | 84 |
| 8.3.4 | Retry reference, tool identity and attempt sequence | Passed locally | 89 |
| 9.1–9.8 | In-memory recorder, step creation and run assembly | Implemented | 89 |
| 9.9 | Recorder tests | Passed locally | 103 |
| 10.1 | Generate reproducible synthetic TechMart retail data | Baseline loaded and scenarios S01–S05 built in the development database; data-quality injection pending | — |
| 10.2 | PostgreSQL setup | Azure server deployed (developer reported); connection verified (developer reported); database, schema and baseline data loaded | — |
| 10.3 | Microsoft Foundry model integration | In progress: `LLMResponse` and `LLMFailure` schemas tested; client written but not covered by tests | 133 |
| 10.4 | Live Text2SQL agent and trace capture | In progress: schema-grounded SQL generation smoke-tested locally; trace wrapper exists, end-to-end integration pending | 133 |
| 10.5 | RAG with Azure AI Search | Planned | — |
| Later | Persistence, adapters, runner and scoring | Planned | — |

Implemented source: [trace.py](trajectory_eval/schemas/trace.py), [recorder.py](trajectory_eval/recorder.py) and [llm_response.py](trajectory_eval/schemas/llm_response.py) · Tests: [test_trace.py](tests/test_trace.py), [test_agent_trace.py](tests/test_agent_trace.py), [test_recorder.py](tests/test_recorder.py) and [test_llm_response.py](tests/test_llm_response.py) · Interactive revision notebook: [Test.ipynb](Test.ipynb).

Install the dependencies and run the tests from the repository root:

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```

Microsoft Foundry settings are defined in [config.py](trajectory_eval/config.py), with variable names in [.env.example](.env.example). The tests do not need them. `Settings` currently accepts only `AZURE_AUTH_METHOD=api_keys`, not the `entra_id` value in the template. [llm_client.py](trajectory_eval/llm_client.py) is a console client for the model endpoint. `invoke_llm()` returns an `LLMResponse` with content, token counts, latency and estimated cost, or an `LLMFailure` when the API raises `APIError`. Other exceptions propagate. It does not record trace steps yet and has no automated tests; it needs a real endpoint.

### Visual guide

Each diagram is a compact SVG with an intrinsic width of 400–440 px. These are teaching illustrations, not screenshots or generated execution traces.

| A complete run | Nested objects |
|---|---|
| ![AgentTrace structure](docs/diagrams/agent-trace.svg) | ![Dictionary and model access](docs/diagrams/nested-model-access.svg) |
| **Duplicate IDs** | **Dependency order** |
| ![Duplicate ID test](docs/diagrams/duplicate-step-ids.svg) | ![Dependency validation](docs/diagrams/dependency-validation.svg) |
| **Retry lookup** | **Retry validation** |
| ![Previous step lookup](docs/diagrams/retry-lookup.svg) | ![Retry validation flow](docs/diagrams/retry-validation.svg) |

**TraceRecorder: implemented.** The recorder currently accepts execution data from callers, assigns step IDs and indexes, constructs validated TraceStep objects, and assembles AgentTrace objects. It also accepts optional token counts. [traced_llm.py](trajectory_eval/traced_llm.py) records each LLM call as a step with latency, cost and tokens. Wrappers for other tools are planned.

| Independent recorder lists | Step sequence |
|---|---|
| ![Independent recorder lists](docs/diagrams/recorder-independent-lists.svg) | ![Next ID and index](docs/diagrams/recorder-step-sequence.svg) |
| **Record a step** | **Record failure and retry** |
| ![Record step flow](docs/diagrams/recorder-record-step.svg) | ![Failure and retry](docs/diagrams/recorder-failure-retry.svg) |
| **Expected exceptions** | **Build a trace** |
| ![Pytest exception context](docs/diagrams/recorder-pytest-exception.svg) | ![Build trace list independence](docs/diagrams/recorder-build-trace.svg) |

### Recorder quick start

```python
from trajectory_eval.recorder import TraceRecorder
from trajectory_eval.schemas.trace import StepStatus

recorder = TraceRecorder()
step = recorder.record_step(
    tool_name="get_schema",
    status=StepStatus.SUCCESS,
    attempt=1,
    depends_on=[],
    latency_ms=120.5,
    cost_usd=None,
    tool_input={"table": "bookings"},
    tool_output=["patient_id", "net_revenue"],
)
trace = recorder.build_trace(
    run_id="r1",
    agent_name="sql_agent",
    agent_version="v1",
    user_query="What is the total revenue?",
    final_answer=None,
)
```

This example uses simulated execution information, not a real SQL or LLM call. For a run with real model calls, see [examples/demo_trace.py](examples/demo_trace.py): a three-step generate, validate and explain flow printed as an AgentTrace. It needs a configured `.env`, spends tokens, and runs with `python -m examples.demo_trace` from the repository root. It has not been run as part of the test suite. One recorder per run; sequential append-only use is assumed.

The [learning notebook](Test.ipynb) explains these concepts with small examples and expected-error experiments. Study one concept at a time: diagram → simple example → code → test.

### TechMart data-generation foundation (December 13, 2026)

The new [data_generation](data_generation/) package is independent of `trajectory_eval` so it can be developed against the older local checkout without replacing the existing tracing modules.

- [config.py](data_generation/config.py): `DatabaseSettings` validates PostgreSQL connection settings from the repository-root `.env` using Pydantic Settings and masks the password with `SecretStr`. Unknown environment keys are ignored so Foundry and database settings can coexist.
- `PathSettings` resolves absolute paths relative to the repository root and creates `output/raw`, `output/processed`, `output/quarantine` and `output/ground_truth` idempotently. These are fixed default paths; overriding a parent path does not automatically recompute its children.
- Existing requirements were retained; psycopg (binary), NumPy, pandas, Faker and PyArrow were added. The environment template has blank credential placeholders. Generated outputs and credentials are excluded from Git.
- The developer reported successful settings loading, masked password output and directory creation locally. This checks configuration only; no database connection, schema or data load has been completed.

To reproduce the configuration check, add PostgreSQL variables from [.env.example](.env.example) to your local `.env` (do not commit credentials), install requirements and run:

```bash
python -m pip install -r requirements.txt
python -m data_generation.config
```

**Planned dataset:** fictional Saudi electronics retailer, 100,000 customers, 1,000 products, 50 centres and 1,000,000 transaction line items over December 2023–November 2026, in SAR. The generation design includes seasonal and promotional demand, heavy-tailed customer/SKU behaviour, timestamp-based basket reconstruction, delayed negative return rows, discounts, temporal integrity, controlled data-quality defects and five diagnostic scenarios with isolated ground truth. These are design targets, not generated or validated results. Initial bulk ingestion will use PostgreSQL; ADLS is deferred to the incremental-load phase.

`GenerationSettings` in [config.py](data_generation/config.py) now holds validated dataset sizes, targets, distributions and data-quality rates for an India (INR) dataset, and [database.py](data_generation/database.py) provides `get_connection()`. Where this differs from the earlier Saudi (SAR) design above and in the infographics, the code is current. The developer reported a successful connection on December 14, 2026. The suite passed 197 tests locally the same day.

To test the connection, create the database and apply [schema.sql](data_generation/schema.sql), once `.env` is filled in:

```bash
python -m data_generation.database
```

### Baseline data pipeline (December 14, 2026)

- [knowledge_schemas.py](data_generation/knowledge_schemas.py) and [generate_business_knowledge.py](data_generation/generate_business_knowledge.py): one Foundry model request per product category (retried up to three times on invalid output), with validated templates cached under `data_generation/output/`.
- [generate_data.py](data_generation/generate_data.py): seeded generation of items, centres, customers and transactions, including returns.
- [ingestion.py](data_generation/ingestion.py): loads empty tables with PostgreSQL `COPY` in one transaction.
- [main.py](data_generation/main.py): generates, validates, saves a Parquet snapshot and loads it.

```bash
python -m data_generation.main                  # generate, save snapshot and load
python -m data_generation.main --direct-load    # generate and load without a snapshot
python -m data_generation.main --generate-only  # generate only
python -m data_generation.main --load-only      # load the saved snapshot
```

On December 14, 2026 a read-only check of the development database found 100,000 customers, 1,000 products, 50 centres and 1,000,000 transactions.

**Known issue:** on the development machine, a Windows Application Control policy blocks a PyArrow library, so saving the Parquet snapshot fails. `--direct-load` skips the snapshot and loads straight from memory. `--load-only` needs a saved snapshot, so it does not work there. Data-quality defect injection is not implemented yet.

### Diagnostic scenarios

[inject_scenarios.py](data_generation/inject_scenarios.py) builds counterfactuals over the last six months of the baseline. Each scenario stores only its changed rows in `scenario_admin` and exposes a `scenario_s0N` schema of views, so the `public` tables are never updated. A scenario whose schema already exists is skipped. Each new build writes a ground-truth report under `data_generation/output/ground_truth/` (not committed).

| Scenario | Injected mechanism |
|---|---|
| S01 | Repeat offline buyers move to another centre in the same region, online |
| S02 | Buyers switch from one smartphone to a comparable one |
| S03 | A centre's revenue rises while gross profit falls: larger baskets, deeper discounts |
| S04 | Paired smartphone and accessory purchases at one centre are cancelled |
| S05 | A centre loses revenue through migration, cheaper substitutes and fewer purchases |

```bash
python -m data_generation.inject_scenarios                # all enabled scenarios
python -m data_generation.inject_scenarios --scenario S01 # one scenario
```

All five schemas exist in the development database. S01 there was built by an earlier version of the script, so its overlay table and report differ from what the current code produces. These are synthetic mechanisms for evaluation, not evidence of real-world causality.

### Sample data

[data_generation/sample_data/](data_generation/sample_data/) holds CSV extracts of the baseline: 5,000 customers with all their transactions, plus every product and centre. [export_sample.py](data_generation/export_sample.py) recreates them from a loaded database with `python -m data_generation.export_sample`. All records are synthetic. Some brand names are real; prices and sales are not market data.

### Local Text-to-SQL baseline (December 16, 2026)

The reference agent now has a minimal generation-only path, separate from the independent trajectory evaluator.

- [DuckDB utilities](trajectory_eval/database/connection.py): load the committed synthetic CSV extracts into a shared in-memory connection, discover table/column types and run trusted internal test queries.
- [SQL prompt builder](trajectory_eval/prompts/sql_generation.py): zero-shot full-schema grounding, DuckDB dialect, separate system and user messages, read-only guidance and an `UNANSWERABLE` convention.
- [LLM client](trajectory_eval/llm_client.py): accepts a string or a trusted backend-built message list; preserves token, estimated cost, latency and API failure handling.
- [FastAPI entrypoint](app/main.py): earlier generic LLM API integration; the SQL pipeline is not yet exposed as an endpoint.

```bash
python -m trajectory_eval.database.connection
python -m trajectory_eval.prompts.sql_generation
```

Developer-reported local table counts: centres 50, customers 5,000, items 1,000, transactions 48,967 (55,017 rows total).

**First generation-only smoke test:** GPT-4o (`gpt-4o-2024-08-06`) produced `SELECT COUNT(*) AS customer_count FROM customers;` inside a Markdown code fence, despite the raw-SQL-only instruction. The reported invocation used 1,037 input tokens, 13 output tokens, no cached tokens, 3,304.97 ms and an estimated USD 0.0027225. This is one observation, not an accuracy benchmark. The generated query was inspected, not executed.

**Safety and evaluation boundaries:** the local execution helper is unrestricted and intended only for trusted internal tests. Do not connect model output to it until runtime validation, authorization and resource controls are implemented. Prompt instructions are not security enforcement. Structured output, semantic and value grounding, SQL validation, PII handling, LangGraph orchestration, golden-case evaluation and trace integration are pending. The ten-case zero-shot experiment has not yet been run. The local smoke-test result is developer-reported; no new automated test suite or CI result is claimed.

### Next engineering tasks

- Revisit deferred timezone awareness: mixed naive/aware timestamps can currently raise TypeError. Whitespace-only references and error messages also remain unchecked.
- Step 10.1: add data-quality injection and quarantine, and resolve the PyArrow block. No real customer data.
- Step 10.2–10.4: set up PostgreSQL and Microsoft Foundry, then build a live Text2SQL agent with trace capture. Add automatic timing, token collection when provided by the model, and execution wrappers incrementally.
- Step 10.5: retrieve schema and business rules with Azure AI Search for a RAG-enabled SQL agent. Keep the core evaluation framework provider-independent.
- Implement trace persistence, adapters and scoring after the initial live integration.

The recorder captures caller-supplied execution data in memory. Only the LLM call wrapper in `traced_llm.py` captures live usage, and it has no automated tests; other tools are not executed or timed automatically. It does not yet persist traces, score trajectories or gate releases. The copied steps list is shallow; individual TraceStep objects can still be shared. Direct add_step calls and concurrent use are not hardened, and run-level retry/dependency checks occur when building AgentTrace. Arbitrary tool/state values are accepted for now; serialization and redaction policies remain to be implemented. The developer has provisioned Microsoft Foundry and an Azure PostgreSQL development server; the PostgreSQL database holds the synthetic baseline and scenarios.

See [`docs/trajectory-eval-overview.excalidraw`](docs/trajectory-eval-overview.excalidraw) for the one-canvas picture: the business problem, what we're building, and what we'll do.

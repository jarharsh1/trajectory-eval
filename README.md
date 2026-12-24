# Enterprise Analytical Intelligence Engine

A domain-agnostic conversational analytics engine that converts natural-language business questions into database-grounded answers. It combines schema-aware SQL generation, business definitions, relevant query examples, conditional routing and execution telemetry to improve answer reliability, latency and cost.

**Current stage:** V3 — intelligent routing and performance instrumentation. Notebook-first prototype; not yet a production deployment.

## Business problem

Business teams frequently depend on analysts to translate questions into SQL. A basic LLM may generate runnable SQL but use the wrong metric, join, filter or currency. It may also attempt to answer questions the database cannot support.

This engine is designed to make analytical access self-service while retaining a traceable query, explicit business rules, controlled database access and measurable execution behaviour.

| What a user needs | Engine approach |
|---|---|
| Ask a business question in natural language | Interpret the question against the schema and business definitions |
| Get a trustworthy result | Generate SQL, execute against the database and synthesize from returned records |
| Resolve ambiguous metrics or missing data | Classify intent, request clarification or abstain |
| Handle complex analytical patterns | Retrieve and rerank relevant SQL examples dynamically |
| Avoid unnecessary cost and delay | Route early, reuse indexes and instrument execution; optimize based on measured usage |
| Diagnose wrong answers | Inspect generated SQL, execution results and, as evaluation is integrated, the execution trajectory |

## Reference business use case: clinical prescription intelligence

The conversational analytics engine is an analytical interface within a broader prescription-intelligence workflow. The proposed integration supports operations and clinical analytics teams asking questions about prescription-to-purchase conversion, refill eligibility, outreach and fulfilment.

```mermaid
flowchart LR
    A[Prescription capture] --> B[Extract prescription details]
    B --> C[Match pharmacy purchases]
    C --> D[Refill intelligence]
    D --> E[Outreach workflow]
    C --> F[(Curated analytics data)]
    D --> F
    E --> F
    F --> G[Conversational analytics engine]
    F --> H[Operational dashboards]
```

This is a **reference integration architecture**, not a claim that prescription extraction, outreach or a clinical deployment is implemented in this repository. The current notebook experiments use synthetic retail data; no real patient data is required.

## Current analytical pipeline — V3

```mermaid
flowchart TD
    A[User question] --> B[Intent classifier: TypeSafe Jev]
    B --> C{Decision and confidence}
    C -->|Confident unanswerable| D[Return reason]
    C -->|Confident ambiguity| E[Ask for clarification]
    C -->|Proceed, uncertain or provider failure| F[Prepare schema, metadata and business rules]
    F --> G[BM25 lexical retrieval + Chroma semantic retrieval]
    G --> H[RRF fusion and cross-encoder reranking]
    H --> I[Dynamic few-shot prompt + SQL generation]
    I --> J[Pydantic SQLResponse]
    J --> K{SQL_READY?}
    K -->|No| L[Return reason]
    K -->|Yes| M[Read-only SQLite execution]
    M --> N{Execution successful?}
    N -->|No| O[Return execution error]
    N -->|Yes| P[LLM answer synthesis]
    P --> Q[Business-readable answer and query logic]
```

Pydantic enforces response shape, not semantic SQL correctness. The current prototype uses a read-only database connection and prompt constraints; independent SQL validation and comprehensive guardrails are still planned.

## Development path

| Version | Scope | Status |
|---|---|---|
| [V1 — Basic LLM](notebooks/V1_Basic_LLM.ipynb) | Native invocation, baseline QA and grounding failures | Complete prototype |
| [V2 — Grounded Text2SQL](notebooks/V2_Text2SQL.ipynb) | Schema, dynamic metadata, business rules, hybrid example retrieval, cross-encoder reranking, LangChain, structured output, deterministic routing and answer synthesis | Complete prototype |
| [V3 — Intelligent Text2SQL](notebooks/V3_Intelligent_Text2SQL.ipynb) | OOP refactor, early intent classification, confidence routing, bounded provider retries, fallback and block-wise latency | In progress |
| V4 | Native tool calling and MCP tool interfaces | Planned |
| V5 | Autonomous single-agent workflow, state and HITL | Planned |
| V6 | Multi-agent collaboration | Planned |

Each notebook follows a compact learning cycle: problem → implementation → observed results → Q&A → next improvement.

### V3 implementation checkpoint

| Capability | Status |
|---|---|
| Reusable parent class with child-class extensions | Implemented |
| Persistent example vectors and lazy BM25 index | Implemented |
| Intent classification with provisional 0.80 confidence threshold | Implemented |
| Bounded retry for selected transient classifier errors and parent fallback | Implemented; simulated fallback tested, live retries not verified |
| Method-level latency measurement | Implemented |
| Per-provider calls, tokens, cached tokens, cost and TTFT | **Next — model-call telemetry** |
| Application caching, context budgets and invalidation | Planned |
| SQL validation, reflection, bounded repair and human review | Planned |
| Multi-candidate generation and semantic evaluation | Planned |
| Golden-set execution, regression testing and latency/cost benchmark | Planned |

The most recent seven-question routing experiment matched six intended final statuses. One missing-data question was incorrectly reclassified as needing clarification during fallback. This small observed test is not evidence of production accuracy. Timing tests are preliminary; valid questions add classifier overhead, while confident rejections can skip expensive retrieval and generation.

## Evaluation and observability foundation

The existing `trajectory_eval/` package remains an independent evaluation component in this repository. It provides validated execution trace schemas, an in-memory trace recorder, and model-response schemas with latency, token and cost fields. It is intended to support future evaluation of the conversational pipeline, not presented as fully integrated today.

- [Trace schemas](trajectory_eval/schemas/trace.py)
- [Trace recorder](trajectory_eval/recorder.py)
- [Model response schemas](trajectory_eval/schemas/llm_response.py)
- [Traced model client](trajectory_eval/traced_llm.py)
- [Tests](tests/)

Future evaluation compares **actual executed results** with reviewed expected results, checks tool dependencies and failure recovery, and tracks token, cost and latency regressions. Retrieval precision/recall may be measured separately for labeled examples. LLM judging is supplemental to deterministic checks.

## Technology and data

| Layer | Current technology |
|---|---|
| Notebook generation | OpenAI GPT-4o, LangChain LCEL, Pydantic |
| Early intent routing | TypeSafe Jev via LangChain |
| Example retrieval | BM25, OpenAI embeddings, Chroma, RRF, sentence-transformers cross-encoder |
| Database | SQLite for V1–V3 exercises; separately included DuckDB/local TechMart data foundation and PostgreSQL ingestion code |
| Evaluation foundation | Python, Pydantic, pytest |
| Model deployment | Managed model APIs; Microsoft Foundry client and configuration also included |

## Getting started

The active learning path starts with the notebooks above. The V2/V3 SQLite exercises reference local `india_retail.sqlite` and V3 also references `repository/examples.txt` and a persistent `chroma_db/` directory at the repository root. These local artifacts are not committed. V2 includes SQL examples that can be reused to prepare that example file. The separate [synthetic TechMart sample data](data_generation/sample_data/) is not a drop-in replacement for the Indian retail database.

Install the core dependencies:

```bash
python -m pip install -r requirements.txt
```

The notebook environment additionally requires `langchain-openai`, `langchain-core`, `langchain-chroma`, `rank-bm25`, `sentence-transformers`, and `langchain-typesafe` for the V3 experiments. Configure `OPENAI_API_KEY` and `TYPESAFE_API_KEY` in a local `.env`. The separate Foundry integration uses the settings described in [.env.example](.env.example). Never commit credentials or identifying local paths.

Run the existing evaluation-foundation tests:

```bash
python -m pytest tests/ -v
```

The [FastAPI baseline](app/main.py) currently exposes basic model invocation; it is not yet wired to the full notebook Text2SQL pipeline. No end-to-end production benchmark, validation suite or deployment is claimed.

## Next engineering step

**V3.2.3 — Model-call telemetry:** capture raw provider usage and parsed output separately; measure model calls, input/output/cached tokens, costs, retries and latency. Then use the measured baseline to choose caching and context optimization priorities.

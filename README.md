# TrajectoryEval

An evaluation harness for multi-step agents. It scores whole agent runs, not single prompts.

## The problem

Most LLM evaluation scores one turn of chat. What actually breaks in production is the multi-step trajectory: the wrong tool, the wrong order, silent state drift, a run that quietly costs ten times what it should. Teams ship agents they cannot measure, and the first person to notice a regression is a customer.

### Diagram 1 — The problem today

```mermaid
flowchart TD
    classDef problem fill:#fdecea,stroke:#c62828,stroke-width:2px,color:#7f0000
    classDef pain fill:#fff3e0,stroke:#e65100,stroke-width:2px,color:#4e342e
    P1["New agent version<br/>ready to release"]:::problem
    P2["No whole-run tests<br/>Only single prompts checked"]:::pain
    P3["Bad run ships<br/>Wrong tool, wrong order,<br/>silent state drift"]:::pain
    P4["Customer hits the failure<br/>First person to notice"]:::pain
    P5["Team debugs blind<br/>No trace, no failure category,<br/>cost unknown"]:::pain
    P6["Rollback and lost trust<br/>Nobody knows what broke<br/>or what it cost"]:::problem
    P1 --> P2 --> P3 --> P4 --> P5 --> P6
```

## What it solves

- **"Did the agent do the right thing?"** — not "did it sound right", but did it call the right tools, in the right order, with valid arguments, and reach the right end state.
- **"Is it getting worse?"** — every run is scored against golden trajectories and compared with the previous release, so regressions are visible before they ship.
- **"Where exactly did it go wrong?"** — failures are categorised (wrong tool, wrong order, bad arguments, no recovery, state drift, cost blow-up) instead of a single pass/fail.
- **"What did it cost?"** — tokens and cost per step, per tool, per run, so a prompt change that triples spend is visible the same day.

## How it is solved

### Diagram 2 — How TrajectoryEval works

```mermaid
flowchart TD
    classDef problem fill:#fdecea,stroke:#c62828,stroke-width:2px,color:#7f0000
    classDef stage fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef decide fill:#f3e5f5,stroke:#6a1b9a,stroke-width:2px,color:#4a148c
    classDef outcome fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    A["THE PROBLEM<br/>Agent releases ship untested.<br/>Bad runs reach customers first."]:::problem
    B["Task set<br/>Scripted tasks in YAML"]:::stage
    C["Run agent<br/>LangGraph or plain<br/>function-calling agent"]:::stage
    D["Capture trace<br/>Tools, order, arguments,<br/>state, cost, latency"]:::stage
    E{"Score vs<br/>golden trajectory"}:::decide
    F["PASS<br/>Recorded with cost"]:::outcome
    G["FAIL + failure category<br/>Wrong tool, order, args<br/>No recovery, state drift"]:::problem
    H["Dashboard<br/>Pass rates, failure mix,<br/>cost per task over time"]:::stage
    I["Regression compare<br/>This commit vs last commit<br/>CI gate blocks merges<br/>on eval regression"]:::stage
    J["BUSINESS OUTCOME<br/>Bad agent deploys get caught<br/>by a test, not a customer."]:::outcome
    A --> B --> C --> D --> E
    E -->|"Match"| F
    E -->|"Mismatch"| G
    F --> H
    G --> H
    H --> I --> J
```

### Diagram 3 — Solution architecture

```mermaid
flowchart TD
    classDef stage fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef obs fill:#fff8e1,stroke:#f9a825,stroke-width:2px,color:#4e342e
    classDef grd fill:#fce4ec,stroke:#c62828,stroke-width:2px,color:#880e4f
    classDef orc fill:#e0f2f1,stroke:#00695c,stroke-width:2px,color:#004d40
    C1["Task set (YAML)"]:::stage --> C2["Run agent"]:::stage --> C3["Capture trace"]:::stage --> C4["Score vs golden trajectory"]:::stage --> C5["Dashboard + regression"]:::stage
    O1["Observability<br/>OpenTelemetry traces, per-step cost<br/>and latency, failure taxonomy"]:::obs
    G1["Guardrails<br/>Golden-trajectory schemas, PII redaction,<br/>deterministic scoring before any judge call"]:::grd
    R1["Orchestration<br/>Retries, checkpoints, flaky-task<br/>quarantine, CI gate"]:::orc
    C3 -.-> O1
    C4 -.-> G1
    C2 -.-> R1
```

## Challenges and how we fix them

| Challenge | Fix — using what |
|---|---|
| Golden trajectories go stale when tools change | Version trajectories with the tool schema; a CI check fails the build when a tool signature changes without a trajectory update |
| An LLM judge drifts from human judgement | Calibrate the judge against a human-labelled set and report agreement (Cohen's kappa) on every run |
| Flaky evals block the team | Quarantine flaky tasks automatically after repeated inconsistent results, and report them separately instead of failing the suite |
| Right answer reached by the wrong path | Score the trajectory, not just the end state — a correct answer via the wrong tools still fails |
| Evals get expensive | Sample costly judge calls, cache identical tool-call sequences, and run the full suite only on release branches |
| One harness, many agent frameworks | Framework adapters (LangGraph first, plain function-calling second) behind a single runner interface |
| Task sets grow unversioned | Every task set is versioned YAML, reviewed like code, with a changelog per task |

## Tech stack

- **Python** — library + CLI
- **FastAPI** — results API
- **Postgres** — result store (SQLite for local dev)
- **YAML** — task and golden-trajectory format
- **LLM-as-judge** — rubric scoring for open-ended steps, calibrated against human labels
- **LangSmith / Langfuse** — trace import
- **GitHub Actions** — CI running the suite on every commit

## Features

- **Core:** YAML task format, golden trajectories, trajectory scorer (tool correctness, order, arguments, state consistency), failure taxonomy, regression comparison across runs.
- **Observability:** OpenTelemetry trace capture, per-step cost and latency, dashboard of pass rates and failure categories over time, trace import from LangSmith/Langfuse.
- **Guardrails:** deterministic scoring before any judge call, PII redaction in stored traces, schema validation on tasks and trajectories.
- **Orchestration:** task runner with retries and checkpoints, CI gate that blocks merges on eval regression, flaky-task quarantine.
- **Developer experience:** CLI to run one task or the whole suite, A/B comparison of two agent versions, worked failure analysis in the docs.

## What next

1. **Core harness** — task format, runner, trace capture, golden-trajectory scorer.
2. **Failure taxonomy + cost capture** — categorised failures, cost and latency per step.
3. **Regression comparison** — this commit vs last, with the CI gate.
4. **Dashboard** — pass rates, failure mix, cost per task over time.
5. **Docs + 20 golden tasks** — across 2–3 agent types, with a worked failure analysis of a real agent.

### Diagram 4 — Roadmap: what we will do next

```mermaid
flowchart LR
    classDef stage fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#0d47a1
    classDef next fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,color:#1b5e20
    M1["1. Core harness<br/>Runner + scorer"]:::stage --> M2["2. Failure taxonomy<br/>+ cost capture"]:::stage --> M3["3. Regression compare<br/>+ CI gate"]:::next --> M4["4. Dashboard"]:::stage --> M5["5. Docs + 20 tasks"]:::stage
```

## Status

Scaffold — README only. Build starts from milestone 1.

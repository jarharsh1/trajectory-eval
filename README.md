# TrajectoryEval

An evaluation harness for multi-step agents. It scores whole agent runs, not single prompts.

## The problem

Most LLM evaluation scores one turn of chat. What actually breaks in production is the multi-step trajectory: the wrong tool, the wrong order, silent state drift, a run that quietly costs ten times what it should. Teams ship agents they cannot measure, and the first person to notice a regression is a customer.

TrajectoryEval measures the whole run, so a bad deploy gets caught by a test, not by a complaint.

## What it solves

- **"Did the agent do the right thing?"** — not "did it sound right", but did it call the right tools, in the right order, with valid arguments, and reach the right end state.
- **"Is it getting worse?"** — every run is scored against golden trajectories and compared with the previous release, so regressions are visible before they ship.
- **"Where exactly did it go wrong?"** — failures are categorised (wrong tool, wrong order, bad arguments, no recovery, state drift, cost blow-up) instead of a single pass/fail.
- **"What did it cost?"** — tokens and cost per step, per tool, per run, so a prompt change that triples spend is visible the same day.

## How it works

```mermaid
flowchart TD
    A["THE PROBLEM<br/>Agent releases ship untested.<br/>Bad runs reach customers first."] --> B["Task set<br/>Scripted tasks in YAML"]
    B --> C["Run agent<br/>LangGraph or plain<br/>function-calling agent"]
    C --> D["Capture trace<br/>Tools, order, arguments,<br/>state, cost, latency"]
    D --> E{"Score vs<br/>golden trajectory"}
    E -->|"Match"| F["PASS<br/>Recorded with cost"]
    E -->|"Mismatch"| G["FAIL + failure category<br/>Wrong tool / order / args<br/>No recovery / state drift"]
    F --> H["Dashboard<br/>Pass rates, failure mix,<br/>cost per task over time"]
    G --> H
    H --> I["Regression compare<br/>This commit vs last commit<br/>CI gate blocks merges<br/>on eval regression"]
    I --> J["BUSINESS OUTCOME<br/>Bad agent deploys get caught<br/>by a test, not a customer."]

    subgraph OBS["Observability"]
        O1["OpenTelemetry traces"]
        O2["Per-step cost + latency"]
        O3["Failure taxonomy dashboard"]
    end
    subgraph GRD["Guardrails"]
        G1["Golden-trajectory schemas"]
        G2["PII redaction in traces"]
        G3["Deterministic scoring first,<br/>LLM-as-judge only for<br/>open-ended steps"]
    end
    subgraph ORC["Orchestration"]
        R1["Task runner with retries"]
        R2["Checkpoints per run"]
        R3["CI gate on regression"]
    end
    D -.-> OBS
    E -.-> GRD
    C -.-> ORC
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

## Status

Scaffold — README only. Build starts from milestone 1.

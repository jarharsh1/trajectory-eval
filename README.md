# TrajectoryEval

An evaluation harness for multi-step agents. It scores whole agent runs, not single prompts.

## The problem

Most LLM evaluation scores one turn of chat. What actually breaks in production is the multi-step trajectory: the wrong tool, the wrong order, silent state drift, a run that quietly costs 10x what it should. Almost nobody measures that in the open.

TrajectoryEval does. You give it scripted tasks; it runs an agent against them and scores the trajectory.

## What it measures

- **Tool-call correctness** — were the right tools called, in the right order, with valid arguments?
- **Recovery** — did the agent recover after a failed tool call, or spiral?
- **State consistency** — did the agent's working state stay valid through the run?
- **Cost and latency** — tokens and cost per step, per tool, per run.
- **Failure categories** — where exactly the run went wrong, in terms a developer can act on.

## How it works

```
Task set (YAML) → Run agent → Capture trace (tools, order, state, cost)
    → Score vs golden trajectory → Pass/fail + failure category
    → Dashboard + regression compare (this commit vs last)
```

Tasks and golden trajectories are plain YAML: the task, the correct tool-call sequence, and the expected end state. The harness is framework-agnostic — it works with LangGraph agents and plain function-calling agents through adapters, not tied to one model provider.

## Core layers — observability, guardrails, orchestration

These are built in from the start, not added later.

- **Observability** — OpenTelemetry traces for every step, token and cost attribution per run, plus a dashboard of pass rates, failure categories and cost per task over time.
- **Guardrails** — Golden trajectories act as policy: a run must match the approved tool sequence and argument schema, or it fails the gate. No release passes with an unreviewed failure category.
- **Orchestration** — A LangGraph runner executes tasks with retries on flaky calls and checkpoints agent state; the regression compare runs on every commit and blocks merges on failure.

## Tech stack

- **Python** — library + CLI
- **FastAPI** — results API
- **Postgres** — result store (SQLite for local dev)
- **YAML** — task and golden-trajectory format
- **LLM-as-judge** — rubric scoring for open-ended steps
- **LangSmith / Langfuse** — trace import
- **GitHub Actions** — CI running the suite on every commit

## Milestones

1. Core harness: task format, runner, trace capture, golden-trajectory scorer.
2. Failure categorisation + cost/latency capture per step.
3. Regression comparison across runs (this commit vs last).
4. Dashboard: pass rates, failure categories, cost per task over time.
5. Docs with a worked failure analysis of a real agent, and 20 golden tasks across 2–3 agent types.

## What it is not

Not a prompt-eval tool. Not tied to one framework or provider. No single-turn chat scoring.

## Status

Scaffold. Building in progress.

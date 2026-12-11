# Design infographics

These images show where TrajectoryEval is **intended to go**. They are design illustrations, not screenshots or output from a running system. For what is implemented today, see [Status](../../README.md#status).

Suggested reading order:

| # | Image | What it shows |
|---|---|---|
| 1 | [Business problems and solutions](business-problems-and-solutions.png) | Five business questions and the approach for each |
| 2 | [Evaluation framework](evaluation-framework.png) | Four evaluation dimensions and eight methods |
| 3 | [End-to-end architecture](end-to-end-architecture.png) | Data stores, reference agents, trace capture, evaluation and deployment |
| 4 | [Reference agent architecture](reference-agent-architecture.png) | Query routing, three specialist agents and an example release gate |
| 5 | [Detailed reference architecture](reference-agent-architecture-detailed.png) | Tool steps per agent and captured trace signals |
| 6 | [Build workflow](build-workflow.png) | Five build stages from the current foundation to shipping |

## Where the images differ from the repository

- **Dataset:** the build workflow shows synthetic healthcare data, as does the roadmap. The architecture images show a retail-style schema (customers, items, centres, transactions).
- **Components:** LangGraph, Neo4j, forecasting models, FastAPI, Docker and Azure deployment appear in the images but are not implemented.
- **Trace fields:** some field names are simplified. [trace.py](../../trajectory_eval/schemas/trace.py) is the authoritative schema.
- **Thresholds:** the release-gate numbers are examples, not measured results.

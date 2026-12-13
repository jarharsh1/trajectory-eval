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
| 7 | [TechMart dataset overview](techmart-dataset-overview.png) | Planned retail dataset: schema, targets, segments and scenarios |
| 8 | [TechMart generation blueprint](techmart-data-blueprint.png) | Generation rules, pipeline, data-quality defects and limitations |

## Where the images differ from the repository

- **Dataset:** the current plan is TechMart retail data (images 7 and 8). The build workflow still shows the earlier healthcare idea. No data has been generated yet.
- **Components:** LangGraph, Neo4j, forecasting models, FastAPI, Docker and Azure deployment appear in the images but are not implemented.
- **Trace fields:** some field names are simplified. [trace.py](../../trajectory_eval/schemas/trace.py) is the authoritative schema.
- **Thresholds:** the release-gate numbers are examples, not measured results.

## Differences between the two TechMart images

Settle these before writing the table definitions:

- **Centres:** the overview has `centre_type` and `size_sqft`; the blueprint does not.
- **Transaction status:** the overview lists completed and returned; the blueprint adds cancelled.
- **Year 3 offline revenue:** the overview shows SAR 113.5M; the blueprint shows 113.85M, which matches 55% of 207M.

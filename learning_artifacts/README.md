# LLM-to-multi-agent learning artifacts

This folder is a reference archive for the notebook-first learning path. It does not replace the active project code or the notebook in [notebooks/Agent_Fundamentals_Lab.ipynb](../notebooks/Agent_Fundamentals_Lab.ipynb).

## Notebook-first learning path

The previous combined SQLite checkpoint has been split into two active revision notebooks:

| Version | Notebook | Completed scope |
| --- | --- | --- |
| V1 | [V1_Basic_LLM.ipynb](../notebooks/V1_Basic_LLM.ipynb) | Native LLM invocation, token usage, baseline QA and grounding failure |
| V2 | [V2_Text2SQL.ipynb](../notebooks/V2_Text2SQL.ipynb) | Static context, schema and metadata, native SQL execution and answer synthesis, LangChain LCEL generation, business rules, BM25 + Chroma + RRF + cross-encoder dynamic few-shot prompting |

Each notebook uses hierarchical sections: problem, implementation, observed result, concise interview Q&A, next step. Only the synthetic learning exercise is included; the local Indian retail database and vector-store files remain uncommitted. Large execution dumps and redundant images are replaced by compact outcome tables and links to the architecture diagrams.

- Validation during restructuring: Python cells parsed successfully; all 15 reference SQL queries executed on an independent small SQLite fixture, with seven focused assertions passing. No live OpenAI/Chroma rerun or execution on the user's full dataset was performed.
- Final generation checkpoint: persistent edge cases include NULL customer groups, partial time coverage and inconsistent text response formats. Manual logic reviews are not execution-accuracy metrics.
- Next in V2: Pydantic structured output, conditional routing and LCEL orchestration. Later versions will have their own notebooks.

## Architecture

- [Combined seven-flow diagram](architecture/LLM_to_Multi_Agent_7_Flows.png)
- [Earlier business-knowledge roadmap](architecture/TrajectoryEval_Business_Knowledge_Roadmap.png)

| Version | Focus |
| --- | --- |
| [V1](architecture/individual/V1_basic_llm.png) | Basic LLM invocation |
| [V2](architecture/individual/V2_database_knowledge.png) | Schema grounding, SQL execution and factual answers |
| [V3](architecture/individual/V3_database_and_reasoning.png) | Database facts plus LLM reasoning |
| [V4A](architecture/individual/V4A_native_tool_calling.png) | Native Python tools |
| [V4B](architecture/individual/V4B_mcp_tool_calling.png) | The same tools exposed through MCP |
| [V5](architecture/individual/V5_single_agent.png) | Autonomous single-agent loop |
| [V6](architecture/individual/V6_multi_agent.png) | Multi-agent collaboration |

## Data generation

[generate_sales_data.py](data_generation/generate_sales_data.py) is an earlier standalone synthetic retail data generator, not the newer Indian retail notebook or its generated SQLite database.

## Legacy

The [legacy](legacy/) directory contains earlier standalone code and ZIP snapshots for reference. They are historical learning material, not the current application implementation. Byte-identical duplicate files are kept only once.

No credentials, private screenshots, conversation exports, or generated local databases are included.

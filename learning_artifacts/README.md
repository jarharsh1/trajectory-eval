# LLM-to-multi-agent learning artifacts

This folder is a reference archive for the notebook-first learning path. It does not replace the active project code or the notebook in [notebooks/Agent_Fundamentals_Lab.ipynb](../notebooks/Agent_Fundamentals_Lab.ipynb).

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

"""Demo: record a three-step LLM run as an AgentTrace and print it as JSON.

Steps: generate_sql -> validate_sql -> explain_sql. Each step feeds the next.
Makes real model calls, so it needs a configured .env and costs tokens.
Run from the repository root with: python -m examples.demo_trace
"""

from trajectory_eval.recorder import TraceRecorder
from trajectory_eval.traced_llm import invoke_llm_with_trace
from trajectory_eval.schemas.llm_response import LLMFailure, LLMResponse

from uuid import uuid4

recorder = TraceRecorder()
# Stays None if any step fails, so a partial run is still traced without an answer.
final_answer = None

# Step 1 (s1): generate the SQL. No dependencies.
sql_response = invoke_llm_with_trace(
    question="Generate a PostgreSQL query to calculate total revenue from a transactions table having a net_amount column.",
    recorder=recorder,
    tool_name="generate_sql",
    depends_on=[],
    attempt=1,
    retry_of=None
)

# Each later step runs only if the previous one succeeded (an LLMResponse, not an LLMFailure).
# Step IDs are assigned by the recorder in order, so depends_on uses "s1", "s2".
if isinstance(sql_response,LLMResponse):
    # Step 2 (s2): review the generated SQL; depends on s1.
    validation_response= invoke_llm_with_trace(
    question=f"Review this PostgreSQL query for correctness: {sql_response.content}",
    recorder=recorder,
    tool_name="validate_sql",
    depends_on=["s1"],
    attempt=1,
    retry_of=None
    )
    if isinstance(validation_response,LLMResponse):
        # Step 3 (s3): explain the review in business terms; depends on s2.
        explanation_response = invoke_llm_with_trace(
        question=f"Explain this SQL review in simple business language, followed by {validation_response.content}",
        recorder=recorder,
        tool_name="explain_sql",
        depends_on=["s2"],
        attempt=1,
        retry_of=None
        )
        if isinstance(explanation_response,LLMResponse):
            final_answer = explanation_response.content

# Assemble the recorded steps; run-level checks (dependency order, retries) run here.
agent_trace = recorder.build_trace(
    run_id=str(uuid4()),
    agent_name="sql_demo_agent",
    agent_version="0.1.0",
    user_query="What is the total revenue?",
    final_answer=final_answer
)

print(agent_trace.model_dump_json(indent=4))

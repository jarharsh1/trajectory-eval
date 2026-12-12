from trajectory_eval.recorder import TraceRecorder
from trajectory_eval.traced_llm import invoke_llm_with_trace
from trajectory_eval.schemas.llm_response import LLMFailure, LLMResponse

from uuid import uuid4

recorder = TraceRecorder()
final_answer = None

sql_response = invoke_llm_with_trace(
    question="Generate a PostgreSQL query to calculate total revenue from a transactions table having a net_amount column.",
    recorder=recorder,
    tool_name="generate_sql",
    depends_on=[],
    attempt=1,
    retry_of=None
)

if isinstance(sql_response,LLMResponse):
    validation_response= invoke_llm_with_trace(
    question=f"Review this PostgreSQL query for correctness: {sql_response.content}",
    recorder=recorder,
    tool_name="validate_sql",
    depends_on=["s1"],
    attempt=1,
    retry_of=None
    )
    if isinstance(validation_response,LLMResponse):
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

agent_trace = recorder.build_trace(
    run_id=str(uuid4()),
    agent_name="sql_demo_agent",
    agent_version="0.1.0",
    user_query="What is the total revenue?",
    final_answer=final_answer
)

print(agent_trace.model_dump_json(indent=4))

import pytest
from pydantic import ValidationError

from trajectory_eval.schemas.trace import AgentTrace, StepStatus, TraceStep


raw_agent_trace = {
    "run_id": "r1",
    "agent_name": "sql_rag_agent",
    "agent_version": "v1",
    "user_query": "What is the revenue generated in Q1 of 2026 ?",
    "steps": [
        TraceStep(
            step_id="s1",
            step_index=0,
            tool_name="get_schema",
            attempt=1,
            status=StepStatus.SUCCESS,
            depends_on=[],
            latency_ms=0.0,
            cost_usd=None,
            tool_input={"table": "transactions"},
            tool_output=["customer_id", "revenue"],
        ),
        TraceStep(
            step_id="s2",
            step_index=1,
            tool_name="generate_sql",
            attempt=1,
            status=StepStatus.SUCCESS,
            depends_on=["s1"],
            latency_ms=0.3,
            cost_usd=None,
            tool_input={"columns": ["customer_id", "revenue"]},
            tool_output="Select sum(revenue) from booking where Quarter = 'Q1'",
        ),
    ],
    "final_answer": None,
}


def test_valid_agent_trace():
    trace = AgentTrace(**raw_agent_trace)
    assert trace.run_id == raw_agent_trace["run_id"]
    assert trace.agent_name == raw_agent_trace["agent_name"]
    assert trace.agent_version == raw_agent_trace["agent_version"]
    assert trace.user_query == raw_agent_trace["user_query"]
    assert len(trace.steps) == 2
    assert trace.steps[0] == raw_agent_trace["steps"][0]
    assert trace.steps[1] == raw_agent_trace["steps"][1]
    assert trace.final_answer == raw_agent_trace["final_answer"]


def test_empty_run_id():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["run_id"] = ""
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_empty_agent_name():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["agent_name"] = ""
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_empty_agent_version():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["agent_version"] = ""
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_empty_user_query():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["user_query"] = ""
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_missing_final_answer():
    test_raw_agent_trace = raw_agent_trace.copy()
    del test_raw_agent_trace["final_answer"]
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_null_final_answer():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["final_answer"] = None
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.final_answer is None


def test_missing_steps():
    test_raw_agent_trace = raw_agent_trace.copy()
    del test_raw_agent_trace["steps"]
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_null_steps():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["steps"] = None
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_invalid_steps_type():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["steps"] = "get_schema"
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_empty_steps():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["steps"] = []
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps == []


def test_invalid_step_item():
    test_raw_agent_trace = raw_agent_trace.copy()
    test_raw_agent_trace["steps"] = ["get_schema"]
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_invalid_nested_trace():
    test_raw_agent_trace = raw_agent_trace.copy()
    step = raw_agent_trace["steps"][0].model_dump()
    step["step_index"] = -1
    test_raw_agent_trace["steps"] = [step]
    with pytest.raises(ValidationError):
        AgentTrace(**test_raw_agent_trace)


def test_unique_step_ids():
    test_raw_agent_trace = raw_agent_trace.copy()
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[0].step_id == "s1"
    assert trace.steps[1].step_id == "s2"


def test_duplicate_step_ids():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step2["step_id"] = "s1"
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="Duplicate step_id detected"):
        AgentTrace(**test_raw_agent_trace)


def test_single_step_id():
    test_raw_agent_trace = raw_agent_trace.copy()
    step = raw_agent_trace["steps"][0].model_dump()
    test_raw_agent_trace["steps"] = [step]
    trace = AgentTrace(**test_raw_agent_trace)
    assert len(trace.steps) == 1
    assert trace.steps[0].step_id == "s1"


def test_non_consecutive_duplicate_ids():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step3 = raw_agent_trace["steps"][0].model_dump()
    step3["step_id"] = "s1"
    step3["step_index"] = 2
    test_raw_agent_trace["steps"] = [step1, step2, step3]
    with pytest.raises(ValidationError, match="Duplicate step_id detected"):
        AgentTrace(**test_raw_agent_trace)


def test_valid_step_indexes():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["step_index"] = 0
    step2["step_index"] = 1
    test_raw_agent_trace["steps"] = [step1, step2]
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[0].step_index == 0
    assert trace.steps[1].step_index == 1


def test_duplicate_step_indexes():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["step_index"] = 0
    step2["step_index"] = 0
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="step_index must be sequential starting from 0"):
        AgentTrace(**test_raw_agent_trace)


def test_missing_step_index():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["step_index"] = 0
    step2["step_index"] = 2
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="step_index must be sequential starting from 0"):
        AgentTrace(**test_raw_agent_trace)


def test_non_zero_starting_index():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["step_index"] = 1
    step2["step_index"] = 2
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="step_index must be sequential starting from 0"):
        AgentTrace(**test_raw_agent_trace)


def test_unordered_step_indexes():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["step_index"] = 1
    step2["step_index"] = 0
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="step_index must be sequential starting from 0"):
        AgentTrace(**test_raw_agent_trace)


def test_valid_dependency():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["depends_on"] = []
    step2["depends_on"] = ["s1"]
    test_raw_agent_trace["steps"] = [step1, step2]
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[0].depends_on == []
    assert trace.steps[1].depends_on == ["s1"]


def test_missing_dependency():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["depends_on"] = []
    step2["depends_on"] = ["s9"]
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="Dependency must reference a previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_self_dependency():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["depends_on"] = []
    step2["depends_on"] = ["s2"]
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="Dependency must reference a previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_future_dependency():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["depends_on"] = ["s2"]
    step2["depends_on"] = []
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="Dependency must reference a previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_no_dependencies():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = raw_agent_trace["steps"][0].model_dump()
    step2 = raw_agent_trace["steps"][1].model_dump()
    step1["depends_on"] = []
    step2["depends_on"] = []
    test_raw_agent_trace["steps"] = [step1, step2]
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[0].depends_on == []
    assert trace.steps[1].depends_on == []


def test_valid_retry_reference():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = test_raw_agent_trace["steps"][0].model_dump()
    step2 = test_raw_agent_trace["steps"][1].model_dump()
    step1["tool_name"] = "generate_sql"
    step2["tool_name"] = "generate_sql"
    step2["attempt"] = 2
    step2["retry_of"] = "s1"
    test_raw_agent_trace["steps"] = [step1, step2]
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[1].retry_of == "s1"
    assert trace.steps[1].attempt == 2
    assert trace.steps[1].tool_name == "generate_sql"
    assert trace.steps[0].tool_name == "generate_sql"


def test_nonexistent_retry_reference():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = test_raw_agent_trace["steps"][0].model_dump()
    step2 = test_raw_agent_trace["steps"][1].model_dump()
    step1["tool_name"] = "generate_sql"
    step2["tool_name"] = "generate_sql"
    step2["attempt"] = 2
    step2["retry_of"] = "s9"
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="retry_of must reference a previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_retry_tool_mismatch():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = test_raw_agent_trace["steps"][0].model_dump()
    step2 = test_raw_agent_trace["steps"][1].model_dump()
    step1["tool_name"] = "get_schema"
    step2["tool_name"] = "generate_sql"
    step2["attempt"] = 2
    step2["retry_of"] = "s1"
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="retry_of the current step must have same tool_name of previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_retry_attempt_mismatch():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = test_raw_agent_trace["steps"][0].model_dump()
    step2 = test_raw_agent_trace["steps"][1].model_dump()
    step1["tool_name"] = "generate_sql"
    step2["tool_name"] = "generate_sql"
    step2["attempt"] = 3
    step2["retry_of"] = "s1"
    test_raw_agent_trace["steps"] = [step1, step2]
    with pytest.raises(ValidationError, match="retry_of the current step must have attempt 1 more than attempt of the previous step"):
        AgentTrace(**test_raw_agent_trace)


def test_no_retry_reference():
    test_raw_agent_trace = raw_agent_trace.copy()
    step1 = test_raw_agent_trace["steps"][0].model_dump()
    step2 = test_raw_agent_trace["steps"][1].model_dump()
    step1["tool_name"] = "generate_sql"
    step2["tool_name"] = "generate_sql"
    step2["attempt"] = 1
    step2["retry_of"] = None
    test_raw_agent_trace["steps"] = [step1, step2]
    trace = AgentTrace(**test_raw_agent_trace)
    assert trace.steps[1].retry_of is None
    assert trace.steps[1].attempt == 1
    assert trace.steps[1].tool_name == "generate_sql"
    assert trace.steps[0].tool_name == "generate_sql"

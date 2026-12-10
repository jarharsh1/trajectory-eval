import pytest
from pydantic import ValidationError

from trajectory_eval.recorder import TraceRecorder
from trajectory_eval.schemas.trace import AgentTrace, StepStatus, TraceStep


raw_step = {
    "tool_name": "get_schema",
    "status": StepStatus.SUCCESS,
    "attempt": 1,
    "depends_on": [],
    "latency_ms": 120.5,
    "cost_usd": None,
    "tool_input": {"table": "bookings"},
    "tool_output": ["patient_id", "net_revenue"],
}

raw_run = {
    "run_id": "r1",
    "agent_name": "sql_agent",
    "agent_version": "v1",
    "user_query": "What is the total revenue?",
    "final_answer": "SAR 5000",
}


def test_empty_recorder():
    recorder = TraceRecorder()
    assert len(recorder.steps) == 0


def test_initial_step_id():
    recorder = TraceRecorder()
    assert recorder.get_next_step_id() == "s1"


def test_initial_step_index():
    recorder = TraceRecorder()
    assert recorder.get_next_step_index() == 0


def test_independent_recorders():
    recorder1 = TraceRecorder()
    recorder2 = TraceRecorder()
    assert recorder1.steps is not recorder2.steps


def test_record_step():
    recorder = TraceRecorder()
    step = recorder.record_step(**raw_step)
    assert isinstance(step, TraceStep)


def test_record_step_storage():
    recorder = TraceRecorder()
    step = recorder.record_step(**raw_step)
    assert len(recorder.steps) == 1
    assert recorder.steps[0] is step


def test_sequential_step_ids():
    recorder = TraceRecorder()
    step1 = recorder.record_step(**raw_step)
    step2 = recorder.record_step(**raw_step)
    assert step1.step_id == "s1"
    assert step2.step_id == "s2"


def test_sequential_step_indexes():
    recorder = TraceRecorder()
    step1 = recorder.record_step(**raw_step)
    step2 = recorder.record_step(**raw_step)
    assert step1.step_index == 0
    assert step2.step_index == 1


def test_record_failed_step():
    failed_step = raw_step.copy()
    failed_step["status"] = StepStatus.FAILED
    failed_step["error"] = "connection failed"

    recorder = TraceRecorder()
    step = recorder.record_step(**failed_step)
    assert step.error == "connection failed"
    assert step.status == StepStatus.FAILED


def test_record_retry_step():
    recorder = TraceRecorder()

    failed_step = raw_step.copy()
    failed_step["status"] = StepStatus.FAILED
    failed_step["error"] = "connection failed"
    step1 = recorder.record_step(**failed_step)

    retry_step = raw_step.copy()
    retry_step["attempt"] = 2
    retry_step["retry_of"] = step1.step_id
    step2 = recorder.record_step(**retry_step)

    assert step2.attempt == 2
    assert step2.error is None
    assert step2.retry_of == step1.step_id
    assert step2.status == StepStatus.SUCCESS


def test_invalid_failed_step():
    recorder = TraceRecorder()
    failed_step = raw_step.copy()
    failed_step["status"] = StepStatus.FAILED
    failed_step["error"] = None

    with pytest.raises(ValidationError):
        recorder.record_step(**failed_step)

    assert len(recorder.steps) == 0


def test_build_trace():
    recorder = TraceRecorder()
    recorder.record_step(**raw_step)
    trace = recorder.build_trace(**raw_run)
    assert isinstance(trace, AgentTrace)


def test_build_trace_contents():
    recorder = TraceRecorder()
    recorder.record_step(**raw_step)
    trace = recorder.build_trace(**raw_run)

    assert trace.run_id == "r1"
    assert trace.agent_name == "sql_agent"
    assert trace.final_answer == "SAR 5000"
    assert len(trace.steps) == 1
    assert trace.steps[0].step_id == "s1"
    assert trace.steps[0].tool_name == "get_schema"
    assert trace.steps[0].status == StepStatus.SUCCESS


def test_build_trace_independence():
    recorder = TraceRecorder()
    recorder.record_step(**raw_step)
    recorder.record_step(**raw_step)
    trace = recorder.build_trace(**raw_run)

    recorder.record_step(**raw_step)
    assert len(recorder.steps) == 3
    assert len(trace.steps) == 2

from datetime import datetime, timezone

import pytest

from pydantic import ValidationError
from trajectory_eval.schemas.trace import StepStatus, TraceStep

raw_trace = {
    "step_id": "s1",
    "step_index": 0,
    "tool_name": "get_schema",
    "status": StepStatus.SUCCESS,
    "attempt": 1,
    "retry_of": None,
    "error": None,
    "depends_on": [],
    "latency_ms": 120.5,
    "cost_usd": None,
    "tool_input": {"table": "transactions"},
    "tool_output": ["customer_id", "bookingdate", "revenue"],
    "state_before": {"schema": None},
    "state_after": {"schema": ["customer_id", "bookingdate", "revenue"]},
    "input_tokens": 200,
    "output_tokens": 50,
    "total_tokens": 250,
    "started_at": datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc),
    "ended_at": datetime(2026, 12, 9, 10, 0, 0, 120500, tzinfo=timezone.utc),
}


def test_valid_trace():
    trace = TraceStep(**raw_trace)
    assert trace.model_dump() == raw_trace


def test_negative_step_index():
    test_trace = raw_trace.copy()
    test_trace["step_index"] = -1
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_attempt():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = "1"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_status():
    test_trace = raw_trace.copy()
    test_trace["status"] = "success"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_negative_cost():
    test_trace = raw_trace.copy()
    test_trace["cost_usd"] = -0.05
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_dependencies():
    test_trace = raw_trace.copy()
    test_trace["depends_on"] = "s1"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_tool_input():
    test_trace = raw_trace.copy()
    test_trace["tool_input"] = "transactions"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_missing_tool_input():
    test_trace = raw_trace.copy()
    del test_trace["tool_input"]
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_missing_tool_output():
    test_trace = raw_trace.copy()
    del test_trace["tool_output"]
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_null_tool_output():
    test_trace = raw_trace.copy()
    test_trace["tool_output"] = None
    trace = TraceStep(**test_trace)
    assert trace.tool_output is None


def test_missing_state_before():
    test_trace = raw_trace.copy()
    del test_trace["state_before"]
    trace = TraceStep(**test_trace)
    assert trace.state_before is None


def test_missing_state_after():
    test_trace = raw_trace.copy()
    del test_trace["state_after"]
    trace = TraceStep(**test_trace)
    assert trace.state_after is None


def test_null_state_before():
    test_trace = raw_trace.copy()
    test_trace["state_before"] = None
    trace = TraceStep(**test_trace)
    assert trace.state_before is None


def test_null_state_after():
    test_trace = raw_trace.copy()
    test_trace["state_after"] = None
    trace = TraceStep(**test_trace)
    assert trace.state_after is None


def test_invalid_state_before():
    test_trace = raw_trace.copy()
    test_trace["state_before"] = "initial_state"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_state_after():
    test_trace = raw_trace.copy()
    test_trace["state_after"] = ["customer_id"]
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_negative_input_tokens():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = -10
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_negative_output_tokens():
    test_trace = raw_trace.copy()
    test_trace["output_tokens"] = -10
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_negative_total_tokens():
    test_trace = raw_trace.copy()
    test_trace["total_tokens"] = -10
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_input_tokens_type():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = "100"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_missing_tokens():
    test_trace = raw_trace.copy()
    del test_trace["input_tokens"]
    del test_trace["output_tokens"]
    del test_trace["total_tokens"]
    trace = TraceStep(**test_trace)
    assert trace.input_tokens is None
    assert trace.output_tokens is None
    assert trace.total_tokens is None


def test_zero_tokens():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = 0
    test_trace["output_tokens"] = 0
    test_trace["total_tokens"] = 0
    trace = TraceStep(**test_trace)
    assert trace.input_tokens == 0
    assert trace.output_tokens == 0
    assert trace.total_tokens == 0


def test_invalid_started_at():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = "2026-12-09"
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_invalid_ended_at():
    test_trace = raw_trace.copy()
    test_trace["ended_at"] = 12345
    with pytest.raises(ValidationError):
        TraceStep(**test_trace)


def test_missing_timestamps():
    test_trace = raw_trace.copy()
    del test_trace["started_at"]
    del test_trace["ended_at"]
    trace = TraceStep(**test_trace)
    assert trace.started_at is None
    assert trace.ended_at is None


def test_null_timestamps():
    test_trace = raw_trace.copy()
    test_trace["started_at"], test_trace["ended_at"] = None, None
    trace = TraceStep(**test_trace)
    assert trace.started_at is None
    assert trace.ended_at is None


def test_valid_timestamps():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
    test_trace["ended_at"] = datetime(2026, 12, 9, 10, 0, 0, 120500, tzinfo=timezone.utc)
    trace = TraceStep(**test_trace)
    assert trace.started_at == datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
    assert trace.ended_at == datetime(2026, 12, 9, 10, 0, 0, 120500, tzinfo=timezone.utc)


def test_valid_token_sum():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = 200
    test_trace["output_tokens"] = 50
    test_trace["total_tokens"] = 250
    trace = TraceStep(**test_trace)
    assert trace.total_tokens == 250


def test_excess_total_tokens():
    test_trace = raw_trace.copy()
    test_trace["total_tokens"] = 900
    with pytest.raises(ValidationError, match="total_tokens must equal"):
        TraceStep(**test_trace)


def test_insufficient_total_tokens():
    test_trace = raw_trace.copy()
    test_trace["total_tokens"] = 100
    with pytest.raises(ValidationError, match="total_tokens must equal"):
        TraceStep(**test_trace)


def test_missing_input_tokens():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = None
    trace = TraceStep(**test_trace)
    assert trace.input_tokens is None
    assert trace.output_tokens == 50
    assert trace.total_tokens == 250


def test_missing_total_tokens():
    test_trace = raw_trace.copy()
    test_trace["total_tokens"] = None
    trace = TraceStep(**test_trace)
    assert trace.total_tokens is None
    assert trace.input_tokens == 200
    assert trace.output_tokens == 50


def test_inconsistent_zero_tokens():
    test_trace = raw_trace.copy()
    test_trace["input_tokens"] = 0
    test_trace["output_tokens"] = 0
    test_trace["total_tokens"] = 100
    with pytest.raises(ValidationError, match="total_tokens must equal"):
        TraceStep(**test_trace)


def test_valid_timestamp_order():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
    test_trace["ended_at"] = datetime(2026, 12, 9, 10, 0, 5, tzinfo=timezone.utc)
    trace = TraceStep(**test_trace)
    assert trace.started_at == test_trace["started_at"]
    assert trace.ended_at == test_trace["ended_at"]


def test_invalid_timestamp_order():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = datetime(2026, 12, 9, 10, 0, 5, tzinfo=timezone.utc)
    test_trace["ended_at"] = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError, match="started_at should always be less than or equal to ended_at"):
        TraceStep(**test_trace)


def test_equal_timestamps():
    test_trace = raw_trace.copy()
    test_trace["ended_at"] = test_trace["started_at"]
    trace = TraceStep(**test_trace)
    assert trace.ended_at == trace.started_at


def test_missing_started_at():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = None
    trace = TraceStep(**test_trace)
    assert trace.started_at is None
    assert trace.ended_at == test_trace["ended_at"]


def test_missing_ended_at():
    test_trace = raw_trace.copy()
    test_trace["ended_at"] = None
    trace = TraceStep(**test_trace)
    assert trace.ended_at is None
    assert trace.started_at == test_trace["started_at"]


def test_both_timestamps_missing():
    test_trace = raw_trace.copy()
    test_trace["started_at"] = None
    test_trace["ended_at"] = None
    trace = TraceStep(**test_trace)
    assert trace.started_at is None
    assert trace.ended_at is None


def test_valid_first_attempt():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 1
    test_trace["step_id"] = "s1"
    test_trace["retry_of"] = None
    trace = TraceStep(**test_trace)
    assert trace.attempt == 1
    assert trace.retry_of is None


def test_invalid_first_attempt():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 1
    test_trace["step_id"] = "s2"
    test_trace["retry_of"] = "s1"
    with pytest.raises(ValidationError, match="If attempt is 1 then retry_of should be None"):
        TraceStep(**test_trace)


def test_valid_retry():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 2
    test_trace["step_id"] = "s2"
    test_trace["retry_of"] = "s1"
    trace = TraceStep(**test_trace)
    assert trace.attempt == 2
    assert trace.retry_of == "s1"


def test_missing_retry_reference():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 2
    test_trace["step_id"] = "s2"
    test_trace["retry_of"] = None
    with pytest.raises(ValidationError, match="Retry attempts must have a non-empty retry_of reference"):
        TraceStep(**test_trace)


def test_empty_retry_reference():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 2
    test_trace["step_id"] = "s2"
    test_trace["retry_of"] = ""
    with pytest.raises(ValidationError, match="Retry attempts must have a non-empty retry_of reference"):
        TraceStep(**test_trace)


def test_self_retry():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 2
    test_trace["step_id"] = "s2"
    test_trace["retry_of"] = "s2"
    with pytest.raises(ValidationError, match="retry_of should never be equal to step_id"):
        TraceStep(**test_trace)


def test_valid_third_attempt():
    test_trace = raw_trace.copy()
    test_trace["attempt"] = 3
    test_trace["step_id"] = "s3"
    test_trace["retry_of"] = "s2"
    trace = TraceStep(**test_trace)
    assert trace.attempt == 3
    assert trace.retry_of == "s2"


def test_success_without_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.SUCCESS
    test_trace["error"] = None
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.SUCCESS
    assert trace.error is None


def test_success_with_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.SUCCESS
    test_trace["error"] = "Connection failed"
    with pytest.raises(ValidationError, match="If the status is SUCCESS, the error field must be None"):
        TraceStep(**test_trace)


def test_failed_with_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.FAILED
    test_trace["error"] = "Connection failed"
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.FAILED
    assert trace.error == "Connection failed"


def test_failed_without_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.FAILED
    test_trace["error"] = None
    with pytest.raises(ValidationError, match="FAILED or TIMEOUT status requires a non-empty error message"):
        TraceStep(**test_trace)


def test_failed_with_empty_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.FAILED
    test_trace["error"] = ""
    with pytest.raises(ValidationError, match="FAILED or TIMEOUT status requires a non-empty error message"):
        TraceStep(**test_trace)


def test_timeout_with_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.TIMEOUT
    test_trace["error"] = "Request timed out"
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.TIMEOUT
    assert trace.error == "Request timed out"


def test_timeout_without_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.TIMEOUT
    test_trace["error"] = None
    with pytest.raises(ValidationError, match="FAILED or TIMEOUT status requires a non-empty error message"):
        TraceStep(**test_trace)


def test_timeout_with_empty_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.TIMEOUT
    test_trace["error"] = ""
    with pytest.raises(ValidationError, match="FAILED or TIMEOUT status requires a non-empty error message"):
        TraceStep(**test_trace)


def test_cancelled_with_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.CANCELLED
    test_trace["error"] = "Cancelled by user"
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.CANCELLED
    assert trace.error == "Cancelled by user"


def test_cancelled_without_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.CANCELLED
    test_trace["error"] = None
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.CANCELLED
    assert trace.error is None


def test_skipped_without_error():
    test_trace = raw_trace.copy()
    test_trace["status"] = StepStatus.SKIPPED
    test_trace["error"] = None
    trace = TraceStep(**test_trace)
    assert trace.status == StepStatus.SKIPPED
    assert trace.error is None

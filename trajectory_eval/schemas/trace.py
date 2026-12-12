"""Trace schema: the contract every scorer reads.

TraceStep records one tool call. AgentTrace holds the ordered steps of one
agent run. Field-level rules are enforced by Pydantic; rules that compare
several fields run in `model_validator(mode="after")` methods, after all
fields have been validated individually.
"""

from datetime import datetime
from typing import Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StepStatus(str, Enum):
    """Outcome of a single step. Subclassing str keeps the values JSON-friendly."""

    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class TraceStep(BaseModel):
    """One tool call made by the agent, with its result, cost and timing."""

    # extra="forbid": unknown fields are rejected, so typos fail loudly.
    # strict=True: no type coercion (for example "5" is not accepted as 5).
    model_config = ConfigDict(extra="forbid", strict=True)

    # Identity and position within the run.
    step_id: str = Field(min_length=1)
    step_index: int = Field(ge=0)  # zero-based position in AgentTrace.steps
    tool_name: str = Field(min_length=1)
    status: StepStatus
    # Retry bookkeeping: attempt 1 is the first try; retry_of names the step being retried.
    attempt: int = Field(ge=1)
    retry_of: str | None = Field(default=None)
    error: str | None = Field(default=None)
    # step_ids of earlier steps that must finish before this one can run.
    depends_on: list[str]
    latency_ms: float = Field(ge=0)
    # Required but nullable: callers must state explicitly when cost is unknown.
    cost_usd: float | None = Field(ge=0)
    tool_input: dict[str, Any] = Field(description="The input to the tool, a dictionary with string keys and anything as values")
    tool_output: Any = Field(description="The output of the tool, can be anything")
    state_before: dict[str, Any] | None = Field(default=None, description="The state of the system before the step was executed, a dictionary with string keys and anything as values, the field is optional and can be None")
    state_after: dict[str, Any] | None = Field(default=None, description="The state of the system after the step was executed, a dictionary with string keys and anything as values, the field is optional and can be None")
    input_tokens: int | None = Field(ge=0, default=None, description="Optional non-negative integer representing input tokens")
    output_tokens: int | None = Field(ge=0, default=None, description="Optional non-negative integer representing output tokens")
    total_tokens: int | None = Field(ge=0, default=None, description="Optional non-negative integer representing total tokens")
    started_at: datetime | None = Field(default=None, description="Timestamp at which the step started, if available")
    ended_at: datetime | None = Field(default=None, description="Timestamp at which the step ended, if available")


    # Cross-field validators. Each raises ValueError, which Pydantic reports as a ValidationError.

    @model_validator(mode="after")
    def validate_token_consistency(self):
        # Only checked when all three counts are given; partial data is allowed.
        if self.input_tokens is not None and self.output_tokens is not None and self.total_tokens is not None:
            if self.input_tokens + self.output_tokens != self.total_tokens:
                raise ValueError("total_tokens must equal input_tokens + output_tokens")
        return self

    @model_validator(mode="after")
    def validate_timestamp_order(self):
        # Equal timestamps are allowed. Mixing timezone-aware and naive values
        # raises TypeError on comparison (a known, deferred limitation).
        if self.started_at is not None and self.ended_at is not None:
            if self.started_at > self.ended_at:
                raise ValueError("started_at should always be less than or equal to ended_at")
        return self

    @model_validator(mode="after")
    def validate_retry_consistency(self):
        # Single-step rules only. Whether retry_of points at a real earlier step
        # is checked at run level in AgentTrace.validate_retry_references.
        if self.attempt == 1 and self.retry_of is not None:
            raise ValueError("If attempt is 1 then retry_of should be None")
        elif self.attempt > 1 and (self.retry_of is None or self.retry_of == ""):
            raise ValueError("Retry attempts must have a non-empty retry_of reference")
        elif self.retry_of == self.step_id:
            raise ValueError("retry_of should never be equal to step_id")
        return self

    @model_validator(mode="after")
    def validate_error_consistency(self):
        # SUCCESS must carry no error; FAILED and TIMEOUT must explain themselves.
        # CANCELLED and SKIPPED may or may not include an error message.
        if self.status == StepStatus.SUCCESS and self.error is not None:
            raise ValueError("If the status is SUCCESS, the error field must be None")
        elif (self.status == StepStatus.FAILED or self.status == StepStatus.TIMEOUT) and (self.error is None or self.error == ""):
            raise ValueError("FAILED or TIMEOUT status requires a non-empty error message")
        return self


class AgentTrace(BaseModel):
    """The complete record of one agent run: who ran, what was asked, every step taken."""

    model_config = ConfigDict(strict=True, extra="forbid")

    run_id: str = Field(min_length=1)
    agent_name: str = Field(min_length=1)
    agent_version: str = Field(min_length=1)
    user_query: str = Field(min_length=1)
    # Steps in execution order; the validators below check them as a whole.
    steps: list[TraceStep]
    # Required but nullable: None means the run produced no answer.
    final_answer: Any | None

    # Run-level validators: rules that need to look across several steps.

    @model_validator(mode="after")
    def validate_unique_step_ids(self):
        # A set drops duplicates, so a length mismatch means a step_id repeats.
        step_ids = []
        for trace in self.steps:
            step_ids.append(trace.step_id)

        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Duplicate step_id detected")

        return self

    @model_validator(mode="after")
    def validate_step_indexes(self):
        # Each step's stored index must equal its actual position in the list.
        for index, step in enumerate(self.steps):
            if index != step.step_index:
                raise ValueError("step_index must be sequential starting from 0")

        return self

    @model_validator(mode="after")
    def validate_dependencies(self):
        # A step may only depend on steps listed before it, which also rules out cycles.
        seen_step_ids = set()
        for step in self.steps:
            for dependency in step.depends_on:
                if dependency not in seen_step_ids:
                    raise ValueError("Dependency must reference a previous step")
            seen_step_ids.add(step.step_id)

        return self

    @model_validator(mode="after")
    def validate_retry_references(self):
        # A retry must point at an earlier step that used the same tool, and its
        # attempt number must be exactly one higher than that step's.
        seen_steps = {}
        for step in self.steps:
            if step.retry_of is not None:
                if step.retry_of not in seen_steps:
                    raise ValueError("retry_of must reference a previous step")

                previous_step = seen_steps[step.retry_of]

                if previous_step.tool_name != step.tool_name:
                    raise ValueError("retry_of the current step must have same tool_name of previous step")

                if step.attempt != previous_step.attempt + 1:
                    raise ValueError("retry_of the current step must have attempt 1 more than attempt of the previous step")

            seen_steps[step.step_id] = step

        return self

from datetime import datetime
from typing import Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StepStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class TraceStep(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    step_id: str = Field(min_length=1)
    step_index: int = Field(ge=0)
    tool_name: str = Field(min_length=1)
    status: StepStatus
    attempt: int = Field(ge=1)
    retry_of: str | None = Field(default=None)
    error: str | None = Field(default=None)
    depends_on: list[str]
    latency_ms: float = Field(ge=0)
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


    @model_validator(mode="after")
    def validate_token_consistency(self):
        if self.input_tokens is not None and self.output_tokens is not None and self.total_tokens is not None:
            if self.input_tokens + self.output_tokens != self.total_tokens:
                raise ValueError("total_tokens must equal input_tokens + output_tokens")
        return self

    @model_validator(mode="after")
    def validate_timestamp_order(self):
        if self.started_at is not None and self.ended_at is not None:
            if self.started_at > self.ended_at:
                raise ValueError("started_at should always be less than or equal to ended_at")
        return self

    @model_validator(mode="after")
    def validate_retry_consistency(self):
        if self.attempt == 1 and self.retry_of is not None:
            raise ValueError("If attempt is 1 then retry_of should be None")
        elif self.attempt > 1 and (self.retry_of is None or self.retry_of == ""):
            raise ValueError("Retry attempts must have a non-empty retry_of reference")
        elif self.retry_of == self.step_id:
            raise ValueError("retry_of should never be equal to step_id")
        return self

    @model_validator(mode="after")
    def validate_error_consistency(self):
        if self.status == StepStatus.SUCCESS and self.error is not None:
            raise ValueError("If the status is SUCCESS, the error field must be None")
        elif (self.status == StepStatus.FAILED or self.status == StepStatus.TIMEOUT) and (self.error is None or self.error == ""):
            raise ValueError("FAILED or TIMEOUT status requires a non-empty error message")
        return self


class AgentTrace(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    run_id: str = Field(min_length=1)
    agent_name: str = Field(min_length=1)
    agent_version: str = Field(min_length=1)
    user_query: str = Field(min_length=1)
    steps: list[TraceStep]
    final_answer: Any | None

    @model_validator(mode="after")
    def validate_unique_step_ids(self):
        step_ids = []
        for trace in self.steps:
            step_ids.append(trace.step_id)

        if len(step_ids) != len(set(step_ids)):
            raise ValueError("Duplicate step_id detected")

        return self

    @model_validator(mode="after")
    def validate_step_indexes(self):
        for index, step in enumerate(self.steps):
            if index != step.step_index:
                raise ValueError("step_index must be sequential starting from 0")

        return self

    @model_validator(mode="after")
    def validate_dependencies(self):
        seen_step_ids = set()
        for step in self.steps:
            for dependency in step.depends_on:
                if dependency not in seen_step_ids:
                    raise ValueError("Dependency must reference a previous step")
            seen_step_ids.add(step.step_id)

        return self

    @model_validator(mode="after")
    def validate_retry_references(self):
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

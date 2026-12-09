from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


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

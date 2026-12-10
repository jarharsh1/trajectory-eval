from typing import Any

from trajectory_eval.schemas.trace import AgentTrace, StepStatus, TraceStep


class TraceRecorder:
    def __init__(self):
        self.steps: list[TraceStep] = []

    def add_step(self, step: TraceStep) -> None:
        self.steps.append(step)

    def get_next_step_index(self) -> int:
        return len(self.steps)

    def get_next_step_id(self) -> str:
        idx = self.get_next_step_index()
        return f"s{idx+1}"

    def record_step(
        self,
        tool_name: str,
        status: StepStatus,
        attempt: int,
        depends_on: list[str],
        latency_ms: float,
        cost_usd: float | None,
        tool_input: dict[str, Any],
        tool_output: Any,
        error: str | None = None,
        retry_of: str | None = None,
    ) -> TraceStep:
        step_id = self.get_next_step_id()
        idx = self.get_next_step_index()
        step = TraceStep(
            step_id=step_id,
            step_index=idx,
            status=status,
            attempt=attempt,
            depends_on=depends_on,
            latency_ms=latency_ms,
            cost_usd=cost_usd,
            tool_name=tool_name,
            tool_input=tool_input,
            tool_output=tool_output,
            error=error,
            retry_of=retry_of,
        )
        self.add_step(step)
        return step

    def build_trace(
        self,
        run_id: str,
        agent_name: str,
        agent_version: str,
        user_query: str,
        final_answer: Any,
    ) -> AgentTrace:
        agent = AgentTrace(
            run_id=run_id,
            agent_name=agent_name,
            agent_version=agent_version,
            user_query=user_query,
            final_answer=final_answer,
            steps=self.steps.copy(),
        )
        return agent

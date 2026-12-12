from typing import Any

from trajectory_eval.schemas.trace import AgentTrace, StepStatus, TraceStep


class TraceRecorder:
    """Collects the steps of one agent run in memory and assembles an AgentTrace.

    Use one recorder per run. It assumes sequential, append-only use and is
    not safe for concurrent callers. It stores what the caller supplies; it
    does not execute or time tools itself.
    """

    def __init__(self):
        # Created per instance, so two recorders never share a list.
        self.steps: list[TraceStep] = []

    def add_step(self, step: TraceStep) -> None:
        """Append an already-built step. Prefer record_step(), which assigns the ID and index."""
        self.steps.append(step)

    def get_next_step_index(self) -> int:
        """Zero-based index the next step will get (the number of steps so far)."""
        return len(self.steps)

    def get_next_step_id(self) -> str:
        """ID for the next step: "s1", "s2", ... (one-based, unlike the index)."""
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
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        total_tokens: int | None = None
    ) -> TraceStep:
        """Build a validated TraceStep, append it and return it.

        The step ID and index are assigned here. Everything else is supplied
        by the caller. Raises pydantic.ValidationError if the step breaks a
        TraceStep rule; in that case nothing is appended.
        """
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
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens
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
        """Assemble the recorded steps into a validated AgentTrace.

        Run-level checks (unique IDs, dependency order, retry links) run here.
        The list is copied so later recording does not alter the returned
        trace, but the TraceStep objects themselves are shared, not copied.
        """
        agent = AgentTrace(
            run_id=run_id,
            agent_name=agent_name,
            agent_version=agent_version,
            user_query=user_query,
            final_answer=final_answer,
            steps=self.steps.copy(),
        )
        return agent

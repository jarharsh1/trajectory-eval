"""Wrapper that records each LLM call as a TraceStep.

Importing this module also imports llm_client, which loads the .env settings.
"""

from trajectory_eval.llm_client import invoke_llm
from trajectory_eval.recorder import TraceRecorder
from trajectory_eval.schemas.trace import StepStatus
from trajectory_eval.schemas.llm_response import LLMResponse, LLMFailure

def invoke_llm_with_trace(question:str,
                          recorder:TraceRecorder,
                          tool_name:str,
                          depends_on:list[str],
                          attempt:int,
                          retry_of:str|None
                          )->LLMResponse| LLMFailure:
    """Call the model, record the call as one step, and return the result unchanged.

    tool_name, depends_on, attempt and retry_of describe the step's place in the
    run and are passed to the recorder as given. The caller checks the returned
    type to decide whether to continue. An exception other than APIError
    propagates and no step is recorded.
    """
    model_response = invoke_llm(question=question)
    # Success: store the answer with its usage, latency and estimated cost.
    if isinstance(model_response,LLMResponse):
        recorder.record_step(
            tool_name=tool_name,
            status=StepStatus.SUCCESS,
            attempt=attempt,
            depends_on=depends_on,
            retry_of=retry_of,
            latency_ms=model_response.latency_ms,
            cost_usd=model_response.cost_usd,
            tool_input={'question':question},
            tool_output=model_response.content,
            input_tokens=model_response.input_tokens,
            output_tokens=model_response.output_tokens,
            total_tokens=model_response.total_tokens,
            error=None
        )
    # Failure: no answer, cost or tokens exist, so those fields are None;
    # the error message is what TraceStep requires for a FAILED status.
    elif isinstance(model_response,LLMFailure):
        recorder.record_step(
                    tool_name=tool_name,
                    status=StepStatus.FAILED,
                    attempt=attempt,
                    depends_on=depends_on,
                    retry_of=retry_of,
                    latency_ms=model_response.latency_ms,
                    cost_usd=None,
                    tool_input={'question':question},
                    tool_output=None,
                    input_tokens=None,
                    output_tokens=None,
                    total_tokens=None,
                    error=model_response.error_message
                )

    return model_response


    
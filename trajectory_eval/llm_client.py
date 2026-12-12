"""Minimal chat client for the Microsoft Foundry model endpoint.

Sends a question to the configured model and reports the response, the
latency and an estimated cost. This is the first step toward the live
Text2SQL agent; it does not yet record trace steps.

Run interactively from the repository root:
    python -m trajectory_eval.llm_client
"""

from openai import OpenAI
from trajectory_eval.config import Settings
import time

# Settings are loaded at import time, so importing this module raises a
# validation error if the .env file is missing or incomplete.
settings = Settings()

API_KEY = settings.azure_ai_api_key.get_secret_value()
BASE_URL = str(settings.azure_ai_endpoint)

# USD per 1,000,000 tokens. Hard-coded estimates; verify against current pricing.
INPUT_TOKEN_RATE = 0.19
OUTPUT_TOKEN_RATE = 0.51
CACHED_TOKEN_RATE = 0.028

client = OpenAI(
    api_key=API_KEY,
    base_url=BASE_URL,
    )

def invoke_llm(question:str):
    """Send one question to the model.

    Returns a tuple of (the full API response, wall-clock latency in milliseconds).
    API errors propagate to the caller.
    """
    start_time = time.perf_counter()
    response = client.chat.completions.create(
            model=settings.azure_ai_model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful business analytics assistant."
                },
                {
                    "role": "user",
                    "content": question
                }
            ]
        )
    end_time = time.perf_counter()
    latency_ms = (end_time - start_time)*1000
    return response, latency_ms

def calculate_cost(response)->float:
    """Estimate the cost of one response in USD from its token usage.

    Cached input tokens are billed at CACHED_TOKEN_RATE, the remaining input
    tokens at INPUT_TOKEN_RATE and output tokens at OUTPUT_TOKEN_RATE.
    """
    mil = 1_000_000
    input_tokens = response.usage.prompt_tokens
    output_tokens = response.usage.completion_tokens
    # prompt_tokens_details is optional in the API response.
    if  response.usage.prompt_tokens_details is None or response.usage.prompt_tokens_details.cached_tokens is None:
        cached_tokens = 0
    else:
        cached_tokens = response.usage.prompt_tokens_details.cached_tokens

    # Cached tokens are included in prompt_tokens; subtract them to avoid double billing.
    normal_input_tokens_cost = (input_tokens - cached_tokens)*INPUT_TOKEN_RATE/mil
    normal_output_tokens_cost = output_tokens*OUTPUT_TOKEN_RATE/mil
    # Despite the name, this is the cost of cached *input* tokens.
    cached_output_tokens_cost = cached_tokens*CACHED_TOKEN_RATE/mil
    total_cost = normal_input_tokens_cost + normal_output_tokens_cost + cached_output_tokens_cost

    return total_cost

if __name__ == "__main__":

    while True:
        question = input("Enter your question (or type 'exit', 'bye', or 'tata' to quit): ")
        if question.lower() in ['exit','bye','tata']:
            print("Thank you for using this service. goodbye!")
            break
        try:
            response, latency = invoke_llm(question)
            print(f"AI Response: {response.choices[0].message.content}")
            print(f"Usage: {response.usage}")
            print(f"Time taken: {latency:.4f} ms")
            print(f"Estimated cost: ${calculate_cost(response):.6f}")
            print("\n")
        except Exception as e:
            print(f"Error while invoking LLM: {e}")

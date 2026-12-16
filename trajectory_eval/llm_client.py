"""Console client for the Microsoft Foundry model endpoint.

invoke_llm() sends a question or a backend-built message list and returns an LLMResponse (content, tokens,
latency, estimated cost) or, if the API raises APIError, an LLMFailure.
Run it from the repository root with: python -m trajectory_eval.llm_client
"""

from openai import OpenAI,APIError
from trajectory_eval.config import Settings
import time
from trajectory_eval.schemas.llm_response import LLMResponse, LLMFailure
import traceback
from dotenv import load_dotenv
import os

load_dotenv()

# Loaded at import time: importing this module fails if .env is missing or invalid.
settings = Settings()

API_KEY = settings.azure_ai_api_key.get_secret_value()
BASE_URL = str(settings.azure_ai_endpoint)


# USD per 1,000,000 tokens. Hard-coded estimates; verify against current pricing.
INPUT_TOKEN_RATE = 2.50 if os.getenv("OPENAI_API_KEY") else 0.19
OUTPUT_TOKEN_RATE = 10.00 if os.getenv("OPENAI_API_KEY") else 0.51
CACHED_TOKEN_RATE = 1.25 if os.getenv("OPENAI_API_KEY") else 0.028

# base_url points the OpenAI SDK at the Foundry (OpenAI-compatible) endpoint.
if os.getenv("OPENAI_API_KEY"):
    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY")
    )
    temp_model = "gpt-4o"
else:
    client = OpenAI(
        api_key=API_KEY,
        base_url=BASE_URL,
    )
    


def invoke_llm(question:list[dict]|str,max_tokens:int = 1000,temperature:float=0.0) -> LLMResponse|LLMFailure:
    """Send a question or a trusted message list to the model and time the call.

    Only openai.APIError is converted to an LLMFailure; any other exception
    propagates to the caller.
    """
    # perf_counter is monotonic, so system clock changes cannot skew the latency.
    start_time = time.perf_counter()

    if isinstance(question, list):
        messages = question
    else:
        messages = [
            {
                "role": "system",
                "content": "You are a helpful business analytics assistant."
            },
            {
                "role": "user",
                "content": question
            }
        ]

    try:
        response = client.chat.completions.create(
                model = temp_model if os.getenv("OPENAI_API_KEY") else settings.azure_ai_model,
                # model="invalid-model-for-testing",
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
        
        end_time = time.perf_counter()
        
        # latency
        latency_ms = (end_time - start_time)*1000
        
        # tokens
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens
        # prompt_tokens_details is optional in the API response.
        if  response.usage.prompt_tokens_details is None or response.usage.prompt_tokens_details.cached_tokens is None:
            cached_tokens = 0
        else:
            cached_tokens = response.usage.prompt_tokens_details.cached_tokens
    
        # Total cost usd. Cached tokens are included in prompt_tokens, so they are
        # subtracted from the full-price input and billed at the cached rate instead.
        mil = 1_000_000
        normal_input_tokens_cost = (input_tokens - cached_tokens)*INPUT_TOKEN_RATE/mil
        normal_output_tokens_cost = output_tokens*OUTPUT_TOKEN_RATE/mil
        cached_input_cost = cached_tokens*CACHED_TOKEN_RATE/mil
        total_cost = normal_input_tokens_cost + normal_output_tokens_cost + cached_input_cost
    
        # content 
        content = response.choices[0].message.content
    
        # model_used: the model name reported by the API, which may differ from the configured one.
        model_name  = response.model
    
        modelresponse = LLMResponse(content=content, 
                                  model_name=model_name, 
                                  input_tokens=input_tokens, 
                                  output_tokens=output_tokens, 
                                  cached_tokens=cached_tokens,
                                  total_tokens=response.usage.total_tokens, 
                                  latency_ms=latency_ms, 
                                  cost_usd=total_cost)
    
    except APIError as e:

        # Model Name: no response exists, so use the configured name.
        model_name = temp_model if os.getenv("OPENAI_API_KEY") else settings.azure_ai_model 

        # Latency: time elapsed until the error was raised.
        end_time = time.perf_counter()
        latency_ms = (end_time - start_time)*1000

        # Error type
        error_type = type(e).__name__

        # Error Message
        error_msg = str(e)

        modelresponse = LLMFailure(
                                   model_name=model_name,
                                   error_type=error_type,
                                   error_message=error_msg,
                                   latency_ms=latency_ms)

    return modelresponse


# Interactive loop for manual testing; not run when the module is imported.
if __name__ == "__main__":

    while True:
        question = input("Enter your question (or type 'exit', 'bye', or 'tata' to quit): ")
        if question.lower() in ['exit','bye','tata']:
            print("Thank you for using this service. goodbye!")
            break
        try:
            llm_output = invoke_llm(question)
            if isinstance(llm_output,LLMResponse):
                print(f"AI Response: {llm_output.content}")
                print(f"Model Name: {llm_output.model_name}")
                print(f"Input Tokens: {llm_output.input_tokens}")
                print(f"Output Tokens: {llm_output.output_tokens}")
                print(f"Cached Tokens: {llm_output.cached_tokens}")
                print(f"Total Tokens Consumed: {llm_output.total_tokens}")
                print(f"Estimated cost: ${llm_output.cost_usd:.6f}")
                print(f"Time taken: {llm_output.latency_ms:.4f} ms")
                print("\n")
            elif isinstance(llm_output, LLMFailure):
                print(f"Model Name: {llm_output.model_name}")
                print(f"Error Type: {llm_output.error_type}")
                print(f"Error message: {llm_output.error_message}")
                print(f"Time taken: {llm_output.latency_ms:.4f} ms")
                print("\n")

        # Catches what invoke_llm() lets through (non-APIError exceptions) so the loop keeps running.
        except Exception as e:
            print(f"Error while invoking LLM: {e}")
            traceback.print_exc()

from pydantic import BaseModel, Field, ConfigDict,model_validator

class LLMResponse(BaseModel):
    """Result of a successful model call, with usage, latency and estimated cost."""

    # strict: no type coercion. forbid: unknown fields are rejected.
    model_config = ConfigDict(
        strict=True,
        extra="forbid")

    content:str = Field(min_length = 1)
    model_name:str = Field(min_length = 1)
    input_tokens:int = Field(ge=0)
    output_tokens:int = Field(ge=0)
    # Part of input_tokens that was served from the provider's prompt cache.
    cached_tokens:int = Field(ge=0)
    total_tokens:int = Field(ge=0)
    latency_ms:float = Field(ge=0)
    # Estimated from the rates in llm_client, not a billed amount.
    cost_usd:float = Field(ge=0)

    @model_validator(mode='after')
    def validate_total_tokens(self):
        # The provider's total must equal input plus output tokens.
        if not(self.input_tokens + self.output_tokens == self.total_tokens):
            raise ValueError("Total tokens consumed is not correct")
        return self

    @model_validator(mode='after')
    def validate_cached_tokens(self):
        # Cached tokens are a subset of the input, so they cannot exceed it.
        if not self.input_tokens>=self.cached_tokens:
            raise ValueError("Cached tokens must always be less than equal to Input tokens")
        return self

class LLMFailure(BaseModel):
    """Result of a model call that raised an API error, in place of an LLMResponse."""

    model_config = ConfigDict(strict=True,extra='forbid')
    # The configured model name; the API returned no response to read it from.
    model_name:str = Field(min_length=1)
    # Exception class name, for example RateLimitError.
    error_type:str = Field(min_length=1)
    error_message:str = Field(min_length=1)
    # Time spent before the call failed.
    latency_ms:float = Field(ge=0)


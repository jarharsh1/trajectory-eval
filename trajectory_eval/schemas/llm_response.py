from pydantic import BaseModel, Field, ConfigDict,model_validator

class LLMResponse(BaseModel):
    model_config = ConfigDict(
        strict=True, 
        extra="forbid")

    content:str = Field(min_length = 1)
    model_name:str = Field(min_length = 1)
    input_tokens:int = Field(ge=0)
    output_tokens:int = Field(ge=0)
    cached_tokens:int = Field(ge=0)
    total_tokens:int = Field(ge=0)
    latency_ms:float = Field(ge=0)
    cost_usd:float = Field(ge=0)

    @model_validator(mode='after')
    def validate_total_tokens(self):
        if not(self.input_tokens + self.output_tokens == self.total_tokens):
            raise ValueError("Total tokens consumed is not correct")
        return self

    @model_validator(mode='after')
    def validate_cached_tokens(self):
        if not self.input_tokens>=self.cached_tokens:
            raise ValueError("Cached tokens must always be less than equal to Input tokens")
        return self

class LLMFailure(BaseModel):
    model_config = ConfigDict(strict=True,extra='forbid')
    model_name:str = Field(min_length=1)
    error_type:str = Field(min_length=1)
    error_message:str = Field(min_length=1)
    latency_ms:float = Field(ge=0)


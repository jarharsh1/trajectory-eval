from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field, field_validator,ConfigDict

from trajectory_eval.llm_client import invoke_llm
from trajectory_eval.schemas.llm_response import LLMResponse, LLMFailure


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
        strict=True
    )

    question:str = Field(min_length=1,max_length=2000)
    temperature:float = Field(default=0.0,ge=0, le=1)
    max_tokens:int = Field(default=1000,ge=1, le=4096)

    @field_validator("question")
    @classmethod
    def validate_question(cls,value:str)-> str:
        trimmed = value.strip()
        if trimmed == "":
            raise ValueError("Question cannot be blank")
        return trimmed

class ChatResponse(BaseModel):

    question:str
    status:str
    latency_ms:float = Field(default=0.0,ge=0)
    total_tokens:int= Field(default=0,ge=0)
    cost_usd:float|None = Field(None,ge=0)
    answer:str
    model_name:str


app = FastAPI()

@app.post("/chat",response_model=ChatResponse)
def chat(request:ChatRequest):

    llm_output = invoke_llm(question=request.question,max_tokens=request.max_tokens,temperature=request.temperature)
    
    if isinstance(llm_output,LLMResponse):
        return{
            "question":request.question,
            "status":"success",
            "answer":llm_output.content,
            "model_name":llm_output.model_name,
            "latency_ms":llm_output.latency_ms,
            "total_tokens":llm_output.total_tokens,
            "cost_usd":llm_output.cost_usd
        }
    
    if isinstance(llm_output, LLMFailure):
        print("Error Type:", llm_output.error_type)
        print("Error Message:", llm_output.error_message)

    raise HTTPException(
        status_code=502,
        detail="LLM provider invocation failed"
    )

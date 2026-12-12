import pytest
from pydantic import ValidationError
from trajectory_eval.schemas.llm_response import LLMResponse

response = {
    "content" : "Customer retention is...",
    "model_name" : "DeepSeek-V4-Flash",
    "input_tokens": 100,
    "output_tokens":50,
    "cached_tokens":50,
    "total_tokens":150,
    "latency_ms":2500.0,
    "cost_usd":0.00004126
}

def test_valid_llm_response():
    dummy_response = LLMResponse(**response)
    assert dummy_response.content == response['content']
    assert dummy_response.model_name == response['model_name']
    assert dummy_response.input_tokens == response['input_tokens']
    assert dummy_response.output_tokens == response['output_tokens']
    assert dummy_response.total_tokens == response['total_tokens']
    assert dummy_response.cached_tokens == response['cached_tokens']
    assert dummy_response.latency_ms == response['latency_ms']
    assert dummy_response.cost_usd == response['cost_usd']

def test_invalid_input_tokens_type():
    dummy_response = response.copy()
    dummy_response['input_tokens'] = '100'
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_invalid_output_tokens_type():
    dummy_response = response.copy()
    dummy_response['output_tokens'] = '100.0'
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_empty_content():
    dummy_response = response.copy()
    dummy_response["content"] = ''
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response) 

def test_empty_model_name():
    dummy_response = response.copy()
    dummy_response["model_name"] = ''
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response) 

def test_negative_input_tokens():
    dummy_response = response.copy()
    dummy_response["input_tokens"] = -1
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_negative_output_tokens():
    dummy_response = response.copy()
    dummy_response["output_tokens"] = -100
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_negative_cached_tokens():
    dummy_response = response.copy()
    dummy_response["cached_tokens"] = -100
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_negative_total_tokens():
    dummy_response = response.copy()
    dummy_response["total_tokens"] = -100
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_negative_latency():
    dummy_response = response.copy()
    dummy_response["latency_ms"] = -100
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_negative_cost():
    dummy_response = response.copy()
    dummy_response["cost_usd"] = -100
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_missing_required_field():
    dummy_response = response.copy()
    del dummy_response["cost_usd"]
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_extra_field():
    dummy_response = response.copy()
    dummy_response["waiting_time"] = 19
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)

def test_invalid_total_tokens():
    dummy_response = response.copy()
    dummy_response["input_tokens"] = 100
    dummy_response["output_tokens"] = 50
    dummy_response["total_tokens"] = 200
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)    

def test_cached_tokens_exceed_input():
    dummy_response = response.copy()
    dummy_response["input_tokens"] = 100
    dummy_response["cached_tokens"] = 350
    with pytest.raises(ValidationError):
        LLMResponse(**dummy_response)   

def test_cached_tokens_equal_input():
    changed_data = response.copy()
    changed_data["cached_tokens"] = changed_data["input_tokens"]
    dummy_response = LLMResponse(**changed_data)
    assert dummy_response.input_tokens == dummy_response.cached_tokens

def test_zero_cached_tokens():
    changed_data = response.copy()
    changed_data['cached_tokens'] = 0
    dummy_response = LLMResponse(**changed_data)
    assert dummy_response.cached_tokens == 0

def test_zero_token_counts():
    changed_data = response.copy()
    changed_data["input_tokens"] = 0
    changed_data["output_tokens"] = 0
    changed_data["cached_tokens"] = 0
    changed_data["total_tokens"] = 0
    dummy_response = LLMResponse(**changed_data)
    assert dummy_response.cached_tokens == 0
    assert dummy_response.input_tokens == 0
    assert dummy_response.output_tokens == 0
    assert dummy_response.total_tokens == 0

def test_zero_latency_and_cost():
    changed_data = response.copy()
    changed_data["latency_ms"] = 0.0
    changed_data["cost_usd"] = 0.0
    dummy_response = LLMResponse(**changed_data)
    assert dummy_response.latency_ms == 0.0
    assert dummy_response.cost_usd == 0.0

def test_single_character_content():
    changed_data = response.copy()
    changed_data["content"] = "A"
    dummy_response = LLMResponse(**changed_data)
    assert dummy_response.content == "A"
    assert len(dummy_response.content) == 1
    


from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, SecretStr, Field
from typing import Literal
from pathlib import Path

ENV_FILE = Path(__file__).parent.parent / ".env"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8",extra='ignore')

    azure_ai_endpoint:AnyHttpUrl
    azure_ai_model:str = Field(min_length=1)
    azure_auth_method:Literal["api_keys"] = "api_keys"
    azure_ai_api_key:SecretStr = Field(min_length=1)

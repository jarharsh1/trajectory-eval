"""Application settings for the Microsoft Foundry model endpoint.

Values are read from environment variables, or from a `.env` file in the
repository root. Copy `.env.example` to `.env` and fill it in. `.env` is
git-ignored and must never be committed.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, SecretStr, Field
from typing import Literal
from pathlib import Path

# The .env file sits one level above this package (the repository root),
# so settings load the same way regardless of the current working directory.
ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    """Validated configuration. Creating an instance fails fast if a value
    is missing or malformed, rather than failing later at the first API call."""

    # extra="ignore": unrelated variables in .env do not cause an error.
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8",extra='ignore')

    # Env var AZURE_AI_ENDPOINT: base URL of the Foundry / OpenAI-compatible endpoint.
    azure_ai_endpoint:AnyHttpUrl
    # Env var AZURE_AI_MODEL: model or deployment name sent with each request.
    azure_ai_model:str = Field(min_length=1)
    # Env var AZURE_AUTH_METHOD. Only "api_keys" is accepted today.
    # NOTE: .env.example currently sets "entra_id", which this field rejects.
    azure_auth_method:Literal["api_keys"] = "api_keys"
    # Env var AZURE_AI_API_KEY. SecretStr keeps the key out of repr() and logs;
    # call .get_secret_value() only where the key is actually needed.
    azure_ai_api_key:SecretStr = Field(min_length=1)

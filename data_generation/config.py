from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT_DIR / ".env"


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    postgres_host: str = Field(min_length=1)
    postgres_port: int = Field(ge=1, le=65535, default=5432)
    postgres_user: str = Field(min_length=1)
    postgres_password: SecretStr = Field(min_length=1)
    postgres_db: str = Field(min_length=1)
    postgres_sslmode: Literal["require", "verify-ca", "verify-full"] = Field(
        default="require"
    )


if __name__ == "__main__":
    settings = DatabaseSettings()
    print(settings.model_dump_json(indent=4))

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr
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


class PathSettings(BaseModel):
    base_dir: Path = ROOT_DIR / "data_generation"
    schema_file: Path = base_dir / "schema.sql"
    output_dir: Path = base_dir / "output"
    raw_dir: Path = output_dir / "raw"
    processed_dir: Path = output_dir / "processed"
    quarantine_dir: Path = output_dir / "quarantine"
    ground_truth_dir: Path = output_dir / "ground_truth"

    def create_directories(self) -> None:
        dirs_to_build = [
            self.output_dir,
            self.raw_dir,
            self.processed_dir,
            self.quarantine_dir,
            self.ground_truth_dir,
        ]
        for directory in dirs_to_build:
            directory.mkdir(exist_ok=True, parents=True)
            print("Directory built :", directory.name)


if __name__ == "__main__":
    settings = DatabaseSettings()
    print(settings.model_dump_json(indent=4))

    path_settings = PathSettings()
    print(path_settings.model_dump_json(indent=4))
    path_settings.create_directories()

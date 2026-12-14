from pathlib import Path
from typing import Literal
from datetime import date, timedelta

from pydantic import (
    BaseModel,
    Field,
    SecretStr,
    ConfigDict,
    model_validator
)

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

class GenerationSettings(BaseModel):

    model_config = ConfigDict(validate_default=True)

    # A. Basic generation parameters

    random_seed: int = Field(ge=0, default=42)

    num_customers: int = Field(gt=0, default=100_000)
    num_items: int = Field(gt=0, default=1_000)
    num_centres: int = Field(gt=0, default=50)
    num_transactions: int = Field(gt=0, default=1_000_000)

    start_date: date = date(2023, 12, 1)
    end_date: date = date(2026, 11, 30)

    currency: Literal["INR"] = "INR"
    country: Literal["India"] = "India"

    # B. Product and regional distributions

    category_distribution: dict[str, int] = Field(
        default_factory=lambda: {
            "Smartphones": 120,
            "Computers": 130,
            "Audio": 100,
            "Wearables": 70,
            "Gaming": 80,
            "Televisions": 60,
            "Home Appliances": 120,
            "Accessories": 200,
            "Smart Home": 70,
            "Networking": 50
        }
    )

    regional_distribution: dict[str, int] = Field(
        default_factory=lambda: {
            "Central": 5,
            "West": 12,
            "East": 7,
            "South": 14,
            "North": 12
        }
    )

    # C. Annual business targets

    annual_transaction_targets: dict[int, int] = Field(
        default_factory=lambda: {
            1: 280_000,
            2: 330_000,
            3: 390_000
        }
    )

    annual_revenue_targets: dict[int, int] = Field(
        default_factory=lambda: {
            1: 5_120_065_012,
            2: 6_523_712_293,
            3: 8_841_758_971
        }
    )

    annual_online_share: dict[int, float] = Field(
        default_factory=lambda: {
            1: 0.25,
            2: 0.38,
            3: 0.58
        }
    )

    # D. Seasonality

    monthly_demand_weights: dict[int, int] = Field(
        default_factory=lambda: {
            1: 105,
            2: 85,
            3: 95,
            4: 110,
            5: 115,
            6: 90,
            7: 85,
            8: 110,
            9: 120,
            10: 160,
            11: 145,
            12: 115
        }
    )

    # E. Customer behaviour and returns

    high_value_customer_share: float = Field(
        gt=0, lt=1, default=0.20
    )

    high_value_revenue_share: float = Field(
        gt=0, lt=1, default=0.80
    )

    annual_retention_rate: float = Field(
        ge=0, le=1, default=0.65
    )

    return_rate: float = Field(
        ge=0, le=1, default=0.04
    )

    cancellation_rate: float = Field(
        ge=0, le=1, default=0.02
    )

    churn_threshold_days: int = Field(
        gt=0, default=365
    )

    max_return_days: int = Field(
        gt=0, default=30
    )

    # F. Scenario injection and data quality

    enable_scenario_injection: bool = True
    enable_data_quality_injection: bool = True

    enabled_scenarios: tuple[
        Literal["S01", "S02", "S03", "S04", "S05"], ...
    ] = ("S01", "S02", "S03", "S04", "S05")

    null_injection_rate: float = Field(
        ge=0, le=1, default=0.005
    )

    duplicate_injection_rate: float = Field(
        ge=0, le=1, default=0.003
    )

    inconsistent_city_rate: float = Field(
        ge=0, le=1, default=0.005
    )

    invalid_discount_rate: float = Field(
        ge=0, le=1, default=0.002
    )

    invalid_age_rate: float = Field(
        ge=0, le=1, default=0.001
    )

    orphan_record_rate: float = Field(
        ge=0, le=1, default=0.001
    )

    test_record_rate: float = Field(
        ge=0, le=1, default=0.001
    )

    # G. Business identity and transaction attributes

    company_name: str = Field(min_length=1, default="TechMart")
    timezone: str = "Asia/Kolkata"
    faker_locale: str = "en_IN"

    channels: tuple[str, ...] = ("online", "offline")
    transaction_statuses: tuple[str, ...] = ("completed", "returned", "cancelled")
    payment_methods: tuple[str, ...] = (
        "cash", "credit_card", "debit_card", "upi", "net_banking", "emi"
    )
    promotional_events: tuple[str, ...] = (
        "Republic Day", "Holi", "Independence Day", "Durga Puja", "Dussehra",
        "Dhanteras", "Diwali", "Black Friday", "Year End Sale"
    )

    revenue_tolerance: float = Field(ge=0, le=1, default=0.05)
    monthly_noise: float = Field(ge=0, le=1, default=0.08)
    min_return_delay_days: int = Field(ge=0, default=1)

    # ----------------------------------------
    # Model Validators
    # ----------------------------------------

    @model_validator(mode="after")
    def date_check(self):

        if self.start_date >= self.end_date:
            raise ValueError(
                "Start date must be before end date"
            )

        if self.start_date.day != 1:
            raise ValueError(
                "Start date must be the first day of a month"
            )

        expected_end_date = self.start_date.replace(
            year=self.start_date.year + 3
        ) - timedelta(days=1)

        if self.end_date != expected_end_date:
            raise ValueError(
                "Date range must cover exactly three business years"
            )

        return self

    @model_validator(mode="after")
    def validate_distributions(self):

        if sum(self.category_distribution.values()) != self.num_items:
            raise ValueError(
                "Category counts must equal num_items"
            )

        if sum(self.regional_distribution.values()) != self.num_centres:
            raise ValueError(
                "Regional counts must equal num_centres"
            )

        if any(count <= 0 for count in self.category_distribution.values()):
            raise ValueError(
                "Category counts must be positive"
            )

        if any(count <= 0 for count in self.regional_distribution.values()):
            raise ValueError(
                "Regional counts must be positive"
            )

        return self

    @model_validator(mode="after")
    def validate_annual_targets(self):

        expected_years = {1, 2, 3}

        if set(self.annual_transaction_targets) != expected_years:
            raise ValueError(
                "Invalid transaction target years"
            )

        if set(self.annual_revenue_targets) != expected_years:
            raise ValueError(
                "Invalid revenue target years"
            )

        if set(self.annual_online_share) != expected_years:
            raise ValueError(
                "Invalid online share years"
            )

        if sum(self.annual_transaction_targets.values()) != self.num_transactions:
            raise ValueError(
                "Annual transaction total must equal num_transactions"
            )

        if any(count <= 0 for count in self.annual_transaction_targets.values()):
            raise ValueError(
                "Annual transaction counts must be positive"
            )

        if any(revenue <= 0 for revenue in self.annual_revenue_targets.values()):
            raise ValueError(
                "Annual revenue must be positive"
            )

        if any(not 0 <= share <= 1 for share in self.annual_online_share.values()):
            raise ValueError(
                "Online share must be between 0 and 1"
            )

        return self

    @model_validator(mode="after")
    def validate_seasonality(self):

        if set(self.monthly_demand_weights) != set(range(1, 13)):
            raise ValueError(
                "All 12 months must be present"
            )

        if any(weight <= 0 for weight in self.monthly_demand_weights.values()):
            raise ValueError(
                "Monthly demand weights must be positive"
            )

        return self

    @model_validator(mode="after")
    def validate_scenarios(self):

        if len(self.enabled_scenarios) != len(set(self.enabled_scenarios)):
            raise ValueError(
                "Duplicate scenario IDs are not allowed"
            )

        if self.enable_scenario_injection and not self.enabled_scenarios:
            raise ValueError(
                "At least one scenario must be selected"
            )

        return self


if __name__ == "__main__":
    settings = DatabaseSettings()
    print(settings.model_dump_json(indent=4))

    path_settings = PathSettings()
    print(path_settings.model_dump_json(indent=4))
    path_settings.create_directories()

    generation_settings = GenerationSettings()
    print(generation_settings.model_dump_json(indent=4))

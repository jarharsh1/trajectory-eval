import pytest

from datetime import date
from pydantic import ValidationError
from data_generation.config import GenerationSettings


def test_default_generation_settings():
    settings = GenerationSettings()
    assert settings.random_seed == 42
    assert settings.num_customers == 1_00_000
    assert settings.num_items == 1_000
    assert settings.num_centres == 50
    assert settings.num_transactions == 1_000_000
    assert settings.currency == 'INR'
    assert settings.country == 'India'
    assert settings.start_date == date(2023, 12, 1)
    assert settings.end_date == date(2026, 11, 30)


@pytest.mark.parametrize("invalid_input", [
    {"random_seed": -11},
    {"num_customers": 0},
    {"num_items": -100},
    {"num_centres": 0},
    {"num_transactions": 0}
])
def test_invalid_basic_parameters(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("start_date, end_date", [
    ('2027-01-01', '2026-11-30'),
    ('2023-12-01', '2023-12-01'),
    ('2023-12-15', '2026-11-30'),
    ('2023-12-01', '2025-11-30'),
    ('2023-12-01', '2027-11-30')
])
def test_invalid_date_range(start_date, end_date):
    with pytest.raises(ValidationError):
        GenerationSettings(start_date=start_date, end_date=end_date)


@pytest.mark.parametrize("invalid_input", [
    {'category_distribution': {'Audio': 99}},
    {'category_distribution': {'Audio': -100, 'Gaming': 1100}},
    {'category_distribution': {'Audio': 0, 'Gaming': 1000}},
    {'regional_distribution': {'North': 49}},
    {'regional_distribution': {'North': -10, 'South': 60}},
    {'regional_distribution': {'North': 0, 'South': 50}}
])
def test_invalid_distributions(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("invalid_input", [
    {"annual_transaction_targets": {1: 280000, 2: 330000, 3: 380000}},
    {"annual_transaction_targets": {1: -10000, 2: 330000, 3: 680000}},
    {"annual_transaction_targets": {1: 0, 2: 330000, 3: 670000}},
    {"annual_revenue_targets": {1: -100, 2: 500, 3: 600}},
    {"annual_revenue_targets": {1: 0, 2: 500, 3: 600}},
    {"annual_online_share": {1: -0.25, 2: 0.38, 3: 0.58}},
    {"annual_online_share": {1: 1.25, 2: 0.38, 3: 0.58}},
    {"annual_transaction_targets": {1: 280000, 2: 330000, 4: 390000}},
    {"annual_revenue_targets": {1: 100, 2: 200, 4: 300}},
    {"annual_online_share": {1: 0.25, 2: 0.38, 4: 0.58}}
])
def test_invalid_annual_targets(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("invalid_input", [
    {"monthly_demand_weights": {month: 100 for month in range(1, 12)}},
    {"monthly_demand_weights": {month: 100 for month in range(1, 14)}},
    {"monthly_demand_weights": {month: 100 for month in range(0, 12)}},
    {"monthly_demand_weights": {month: 0 if month == 1 else 100 for month in range(1, 13)}},
    {"monthly_demand_weights": {month: -100 if month == 1 else 100 for month in range(1, 13)}}
])
def test_invalid_seasonality(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("invalid_input", [
    {"high_value_customer_share": 0},
    {"high_value_customer_share": 1},
    {"high_value_revenue_share": 0},
    {"high_value_revenue_share": 1},
    {"annual_retention_rate": -0.1},
    {"annual_retention_rate": 1.1},
    {"return_rate": -0.1},
    {"return_rate": 1.1},
    {"cancellation_rate": -0.1},
    {"cancellation_rate": 1.1},
    {"churn_threshold_days": 0},
    {"churn_threshold_days": -1},
    {"max_return_days": 0},
    {"max_return_days": -1}
])
def test_invalid_customer_behaviour(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("invalid_input", [
    {"enabled_scenarios": ("S01", "S01")},
    {"enabled_scenarios": ("S06",)},
    {"enable_scenario_injection": True, "enabled_scenarios": ()},
    {"enabled_scenarios": ("S01", "S99")}
])
def test_invalid_scenarios(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)


@pytest.mark.parametrize("invalid_input", [
    {"null_injection_rate": -0.1},
    {"null_injection_rate": 1.1},
    {"duplicate_injection_rate": -0.1},
    {'duplicate_injection_rate': 1.1},
    {'inconsistent_city_rate': -0.1},
    {'inconsistent_city_rate': 1.1},
    {'invalid_discount_rate': -0.1},
    {'invalid_discount_rate': 1.1},
    {'invalid_age_rate': -0.1},
    {'invalid_age_rate': 1.1},
    {'orphan_record_rate': -0.1},
    {'orphan_record_rate': 1.1},
    {'test_record_rate': -0.1},
    {'test_record_rate': 1.1}
])
def test_invalid_data_quality_rates(invalid_input):
    with pytest.raises(ValidationError):
        GenerationSettings(**invalid_input)

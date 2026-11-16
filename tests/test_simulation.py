"""Unit tests for Resilio resilience simulator and model training."""

import math
import numpy as np
import pandas as pd
import pytest

from scripts.simulate_resilience import (
    create_scenario_result,
    simulate,
    train_latest_model,
)


@pytest.fixture
def sample_dataset():
    """Create a minimal synthetic supply-chain DataFrame for testing."""
    dates = pd.date_range("2024-01-01", periods=30, freq="D")
    records = []
    for d in dates:
        records.append({
            "Date": d.strftime("%Y-%m-%d"),  # String format to test coercion
            "SKU_ID": "SKU_TEST",
            "Warehouse_ID": "WH_TEST",
            "Units_Sold": 10.0 + (d.day % 5),
            "Supplier_Lead_Time_Days": 7,
            "Supplier_ID": "SUP_1",
            "Promotion_Flag": 0,
        })
    return pd.DataFrame(records)


def test_train_latest_model_with_raw_string_dates(sample_dataset):
    """train_latest_model must handle string dates without throwing AttributeError."""
    assert isinstance(sample_dataset["Date"].iloc[0], str)
    model, encoder, scaler, last_date = train_latest_model(sample_dataset)
    assert model is not None
    assert encoder is not None
    assert scaler is not None
    assert isinstance(last_date, pd.Timestamp)
    assert last_date == pd.Timestamp("2024-01-30")


def test_expedite_reduces_baseline_lead_time():
    """Expediting should be able to reduce normal lead time even when delivery delay is 0."""
    forecast = [
        {"date": f"2024-02-{day:02d}", "forecast_units": 10.0}
        for day in range(1, 15)
    ]
    # Normal lead time = 7 days. If delay = 0 and expedite = 2, arrival should be day 5 (2024-02-05).
    res_normal = simulate(
        forecast,
        opening_stock=50,
        order_units=50,
        lead_time_days=7,
        delivery_delay_days=0,
        expedite_days=0,
    )
    res_expedited = simulate(
        forecast,
        opening_stock=50,
        order_units=50,
        lead_time_days=7,
        delivery_delay_days=0,
        expedite_days=2,
    )
    assert res_normal["summary"]["arrival_date"] == "2024-02-07"
    assert res_expedited["summary"]["arrival_date"] == "2024-02-05"


def test_simulation_edge_cases():
    """Test boundary conditions like 0 starting stock, 100% loss, and zero demand."""
    forecast = [
        {"date": f"2024-02-{day:02d}", "forecast_units": 10.0}
        for day in range(1, 15)
    ]
    # 100% shipment loss
    res_loss = simulate(
        forecast,
        opening_stock=20,
        order_units=100,
        lead_time_days=3,
        shipment_loss_fraction=1.0,
    )
    assert res_loss["summary"]["received_units"] == 0.0

    # Zero opening stock and zero order units
    res_zero = simulate(
        forecast,
        opening_stock=0,
        order_units=0,
        lead_time_days=3,
    )
    assert res_zero["summary"]["shortage_days"] == 14
    assert res_zero["summary"]["ending_stock_units"] == 0.0


def test_create_scenario_result_end_to_end(sample_dataset):
    """End-to-end scenario comparison generation with date coercion and safety bounds."""
    res = create_scenario_result(
        sample_dataset,
        sku="SKU_TEST",
        warehouse="WH_TEST",
        opening_stock=50.0,
        order_units=40.0,
        demand_multiplier=1.2,
        delay_days=2,
        shipment_loss=0.1,
        extra_stock=10.0,
        expedite_days=1,
    )
    assert "comparisons" in res
    comps = res["comparisons"]
    assert "normal_conditions" in comps
    assert "selected_disruption" in comps
    assert "disruption_with_response" in comps

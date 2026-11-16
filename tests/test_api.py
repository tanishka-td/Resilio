"""Unit and integration tests for Resilio REST API and service layer."""

import json
from pathlib import Path
import pandas as pd
import pytest

from scripts.resilio_api import ResilioService, is_allowed_origin


@pytest.fixture(scope="module")
def api_service():
    """Initialise service with demo dataset."""
    csv_path = Path("Data/demo/resilio_demo.csv")
    return ResilioService(csv_path)


def test_cors_origin_matcher():
    """Verify dynamic localhost / 127.0.0.1 port matching."""
    assert is_allowed_origin("http://localhost:3000") is True
    assert is_allowed_origin("http://127.0.0.1:5173") is True
    assert is_allowed_origin("http://localhost:5500") is True
    assert is_allowed_origin("http://localhost:8080") is True
    assert is_allowed_origin("https://localhost:8000") is True
    # Disallowed external domains
    assert is_allowed_origin("http://evil-site.com") is False
    assert is_allowed_origin("http://malicious.localhost.attacker.com") is False
    assert is_allowed_origin(None) is False


def test_api_items(api_service):
    """Items endpoint returns list of valid SKU/warehouse combinations."""
    items = api_service.items()
    assert len(items) > 0
    first = items[0]
    assert "sku_id" in first
    assert "warehouse_id" in first
    assert "lead_time_days" in first
    assert first["lead_time_days"] > 0


def test_api_presets(api_service):
    """Presets endpoint provides realistic scenarios and starting stock hints."""
    presets = api_service.presets("SKU_1", "WH_1")
    assert "presets" in presets
    assert len(presets["presets"]) >= 3
    assert "suggested_stock" in presets
    assert presets["suggested_stock"]["recommended_opening_stock"] > 0
    assert presets["suggested_stock"]["recommended_order_units"] > 0


def test_api_simulate_with_expediting_and_backorders(api_service):
    """Simulation accepts valid inputs, expediting, and backorders."""
    req = {
        "sku_id": "SKU_1",
        "warehouse_id": "WH_1",
        "opening_stock": 60,
        "order_units": 80,
        "demand_multiplier": 1.25,
        "delay_days": 3,
        "shipment_loss_fraction": 0.2,
        "extra_stock_units": 15,
        "expedite_days": 2,
        "allow_backorders": True,
    }
    res = api_service.simulate(req)
    assert "comparisons" in res
    assert "disruption_with_response" in res["comparisons"]
    summary = res["comparisons"]["disruption_with_response"]["summary"]
    assert "shortage_days" in summary
    assert "unmet_demand_units" in summary
    assert "ending_stock_units" in summary


def test_api_simulate_input_validation(api_service):
    """Ensure invalid inputs reject with clear ValueError."""
    with pytest.raises(ValueError, match="Required fields missing"):
        api_service.simulate({"sku_id": "SKU_1"})

    with pytest.raises(ValueError, match="must be a finite, nonnegative number"):
        api_service.simulate({
            "sku_id": "SKU_1",
            "warehouse_id": "WH_1",
            "opening_stock": -5,
            "order_units": 50,
        })

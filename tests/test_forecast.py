"""Unit tests for Resilio demand forecasting components."""

import numpy as np
import pandas as pd
import pytest
from sklearn.preprocessing import OneHotEncoder

from scripts.forecast_demand import (
    build_training_matrix,
    compute_cyclical_calendar,
)


def test_cyclical_calendar_encoding():
    """Verify sine/cosine calendar feature generation and bounds."""
    dates = pd.Series(["2024-01-01", "2024-06-15", "2024-12-30"])
    cal_df = compute_cyclical_calendar(dates)
    expected_cols = {"sin_doy", "cos_doy", "sin_dow", "cos_dow"}
    assert set(cal_df.columns) == expected_cols
    assert len(cal_df) == 3
    # All values must be in [-1, 1]
    assert np.all(cal_df >= -1.0) and np.all(cal_df <= 1.0)


def test_build_training_matrix_leakage_and_shape():
    """Ensure training matrix respects train_end_date and outputs correct feature dims."""
    dates = pd.date_range("2024-01-01", periods=45, freq="D")
    records = []
    for d in dates:
        records.append({
            "Date": d.strftime("%Y-%m-%d"),
            "SKU_ID": "SKU_1",
            "Warehouse_ID": "WH_1",
            "Units_Sold": 15.0 + (d.day % 7),
        })
    df = pd.DataFrame(records)
    encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
    encoder.fit(df[["SKU_ID", "Warehouse_ID"]])

    # Cutoff at day 30
    X, y = build_training_matrix(df, encoder, train_end_date="2024-01-30")
    # 30 days minus 14 lag warm-up days = 16 valid rows
    assert len(X) == 16
    assert len(y) == 16
    # 7 lag features + 4 cyclical features + 2 entity one-hot columns (SKU + Warehouse) = 13 columns
    assert X.shape[1] == 13
    assert not np.isnan(X).any()
    assert not np.isnan(y).any()

"""Unit tests for dataset auditing functionality."""

from pathlib import Path
import pytest

from scripts.audit_dataset import audit_csv


def test_audit_csv_demo():
    """Verify audit_csv produces an informative report with all core sections."""
    csv_path = Path("Data/demo/resilio_demo.csv")
    report = audit_csv(csv_path)
    assert isinstance(report, str)
    assert "# Dataset Audit Report: Supply Chain Inventory Candidate" in report
    assert "Executive Summary & Verdict" in report
    assert "Instantaneous Replenishment" in report
    assert "Zero Stockout Events" in report
    assert "Demand & Sales Analysis" in report

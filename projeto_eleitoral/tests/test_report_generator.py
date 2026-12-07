from pathlib import Path
import sys

import pytest
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from report_generator import generate_technical_summary, generate_gemini_report


def test_generate_technical_summary() -> None:
    metrics = {
        "total_sections": 100,
        "valid_votes": 900,
        "blank_votes": 50,
        "null_votes": 50,
        "history_summary": pd.DataFrame(
            [
                {
                    "municipality": "NITERÓI",
                    "matched_sections": 80,
                    "median_hhi_2018": 0.3,
                    "median_hhi_2022": 0.35,
                    "median_hhi_2026": 0.4,
                    "median_delta_2018_2022": 0.05,
                    "median_delta_2022_2026": 0.05,
                }
            ]
        ),
    }
    report = generate_technical_summary(metrics)
    assert "100" in report
    assert "900" in report
    assert "Relatório Técnico" in report
    assert "não calcula taxa de comparecimento" in report
    assert "Seções Sinalizadas" not in report
    assert "HHI mediano 2018" in report
    assert "NITERÓI | 80 | 0.3000 | 0.3500 | 0.4000" in report


def test_generate_gemini_report_fallback(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    metrics = {"total_sections": 100, "flagged_sections": 5}
    report = generate_gemini_report(metrics, api_key="")
    assert "Relatório Técnico" in report
    assert "GEMINI_API_KEY" in report

from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from main_pipeline import (
    compute_model_agreement,
    detect_statistical_anomalies,
    run_sensitivity_analysis,
)


def test_detect_statistical_anomalies_uses_history_and_leaves_unmatched_sections_unscored() -> None:
    data = pd.DataFrame(
        {
            "share_candidate": [0.4 + (index % 10) / 100 for index in range(25)],
            "concentration_index": [0.25 + (index % 8) / 100 for index in range(25)],
            "delta_historico": [(index % 6) / 100 for index in range(25)],
            "delta_historico_previo": [(index % 5) / 100 for index in range(25)],
        }
    )
    data.loc[24, "delta_historico"] = np.nan

    result = detect_statistical_anomalies(data)

    assert pd.isna(result.loc[24, "anomaly_label"])
    assert pd.isna(result.loc[24, "anomaly_score"])
    assert set(result.loc[:23, "anomaly_label"].dropna().unique()).issubset({-1, 1})
    assert not {"x", "y", "turnout_rate", "synthetic_pattern"}.intersection(result.columns)
    assert {"lof_label", "ocsvm_label", "consensus_votes", "consensus_label"}.issubset(result.columns)


def test_model_agreement_and_sensitivity_cover_all_three_models() -> None:
    rng = np.random.default_rng(7)
    data = pd.DataFrame(
        {
            "share_candidate": rng.uniform(0.35, 0.75, 60),
            "concentration_index": rng.uniform(0.25, 0.65, 60),
            "delta_historico": rng.normal(0.08, 0.05, 60),
            "delta_historico_previo": rng.normal(0.10, 0.05, 60),
        }
    )
    scored = detect_statistical_anomalies(data, contamination=0.05)
    summary, pairs = compute_model_agreement(scored)
    sens = run_sensitivity_analysis(data)

    assert len(summary) == 5
    assert len(pairs) == 3
    assert set(sens["contamination"]) == {0.01, 0.03, 0.05}

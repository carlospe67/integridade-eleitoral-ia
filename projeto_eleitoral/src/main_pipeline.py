"""Pipeline exploratório com resultados oficiais do TSE."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from tse_loader import add_historical_features, load_and_process_tse_csv
from report_generator import generate_technical_summary


ANOMALY_FEATURES = [
    "share_candidate",
    "concentration_index",
    "delta_historico",
    "delta_historico_previo",
]


def detect_statistical_anomalies(
    data: pd.DataFrame,
    contamination: float = 0.05,
) -> pd.DataFrame:
    """Calcula escores exploratórios com 3 modelos (Isolation Forest, LOF e One-Class SVM)."""
    missing = set(ANOMALY_FEATURES) - set(data.columns)
    if missing:
        raise ValueError(f"Colunas ausentes para detecção: {sorted(missing)}")

    result = data.copy()
    analyzable = result.dropna(subset=ANOMALY_FEATURES)
    if len(analyzable) < 2:
        raise ValueError("São necessárias ao menos duas seções com histórico completo.")

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(analyzable[ANOMALY_FEATURES])

    if_model = IsolationForest(
        contamination=contamination,
        random_state=42,
        n_estimators=200,
    )
    n_neighbors = min(20, max(2, len(analyzable) - 1))
    lof_model = LocalOutlierFactor(
        n_neighbors=n_neighbors,
        contamination=contamination,
    )
    ocsvm_model = OneClassSVM(kernel="rbf", nu=contamination, gamma="scale")

    for col in ("anomaly_label", "lof_label", "ocsvm_label", "consensus_votes", "consensus_label"):
        result[col] = pd.Series(pd.NA, index=result.index, dtype="Int64")
    for col in ("anomaly_score", "lof_score", "ocsvm_score"):
        result[col] = float("nan")

    if_labels = if_model.fit_predict(X_scaled)
    if_scores = -if_model.score_samples(X_scaled)

    lof_labels = lof_model.fit_predict(X_scaled)
    lof_scores = -lof_model.negative_outlier_factor_

    ocsvm_labels = ocsvm_model.fit_predict(X_scaled)
    ocsvm_scores = -ocsvm_model.decision_function(X_scaled)

    votes = (
        (if_labels == -1).astype(int)
        + (lof_labels == -1).astype(int)
        + (ocsvm_labels == -1).astype(int)
    )
    consensus_labels = np.where(votes >= 2, -1, 1)

    idx = analyzable.index
    result.loc[idx, "anomaly_label"] = if_labels
    result.loc[idx, "anomaly_score"] = if_scores
    result.loc[idx, "lof_label"] = lof_labels
    result.loc[idx, "lof_score"] = lof_scores
    result.loc[idx, "ocsvm_label"] = ocsvm_labels
    result.loc[idx, "ocsvm_score"] = ocsvm_scores
    result.loc[idx, "consensus_votes"] = votes
    result.loc[idx, "consensus_label"] = consensus_labels

    return result


def compute_model_agreement(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Calcula métricas de concordância (Jaccard e Spearman) entre os 3 modelos."""
    scored = data.dropna(subset=["anomaly_label", "lof_label", "ocsvm_label"]).copy()
    models = [
        ("Isolation Forest", "anomaly_label", "anomaly_score"),
        ("LOF", "lof_label", "lof_score"),
        ("One-Class SVM", "ocsvm_label", "ocsvm_score"),
    ]
    model_rows = []
    for name, lcol, scol in models:
        mask = scored[lcol].eq(-1)
        model_rows.append(
            {
                "model": name,
                "outliers": int(mask.sum()),
                "outlier_pct": float(mask.mean() * 100),
                "median_hhi_outliers": float(scored.loc[mask, "concentration_index"].median()),
                "median_delta_outliers": float(scored.loc[mask, "delta_historico"].median()),
                "median_share_outliers": float(scored.loc[mask, "share_candidate"].median()),
            }
        )
    c2_mask = scored["consensus_votes"].ge(2)
    c3_mask = scored["consensus_votes"].eq(3)
    for cname, cmask in [("Consenso (>=2 de 3)", c2_mask), ("Consenso Unânime (3 de 3)", c3_mask)]:
        model_rows.append(
            {
                "model": cname,
                "outliers": int(cmask.sum()),
                "outlier_pct": float(cmask.mean() * 100),
                "median_hhi_outliers": float(scored.loc[cmask, "concentration_index"].median()) if cmask.any() else float("nan"),
                "median_delta_outliers": float(scored.loc[cmask, "delta_historico"].median()) if cmask.any() else float("nan"),
                "median_share_outliers": float(scored.loc[cmask, "share_candidate"].median()) if cmask.any() else float("nan"),
            }
        )

    pair_rows = []
    for i in range(len(models)):
        for j in range(i + 1, len(models)):
            n1, l1, s1 = models[i]
            n2, l2, s2 = models[j]
            m1 = scored[l1].eq(-1)
            m2 = scored[l2].eq(-1)
            inter = int((m1 & m2).sum())
            union = int((m1 | m2).sum())
            jaccard = float(inter / union) if union else 0.0
            rho, pval = spearmanr(scored[s1], scored[s2])
            pair_rows.append(
                {
                    "pair": f"{n1} vs {n2}",
                    "intersection": inter,
                    "union": union,
                    "jaccard": jaccard,
                    "spearman_rho": float(rho),
                    "spearman_p": float(pval),
                }
            )
    return pd.DataFrame(model_rows), pd.DataFrame(pair_rows)


def run_sensitivity_analysis(data: pd.DataFrame) -> pd.DataFrame:
    """Avalia a estabilidade dos 3 modelos para taxas de contaminação de 1%, 3% e 5%."""
    rows = []
    for rate in (0.01, 0.03, 0.05):
        scored = detect_statistical_anomalies(data, contamination=rate)
        valid = scored.dropna(subset=["consensus_votes"])
        rows.append(
            {
                "contamination": rate,
                "if_outliers": int(valid["anomaly_label"].eq(-1).sum()),
                "lof_outliers": int(valid["lof_label"].eq(-1).sum()),
                "ocsvm_outliers": int(valid["ocsvm_label"].eq(-1).sum()),
                "consensus_ge2": int(valid["consensus_votes"].ge(2).sum()),
                "consensus_all3": int(valid["consensus_votes"].eq(3).sum()),
            }
        )
    return pd.DataFrame(rows)


def run_pipeline(output_dir: Path, from_csv: Path | None = None) -> None:
    if from_csv is not None:
        print(f"Carregando base consolidada de: {from_csv}")
        data = pd.read_csv(from_csv)
    else:
        raw_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
        elections = {}
        for year in (2018, 2022, 2026):
            csv_path = raw_dir / f"votacao_secao_{year}_RJ" / f"votacao_secao_{year}_RJ.csv"
            print(f"Carregando resultados do TSE de {year}...")
            elections[year] = load_and_process_tse_csv(csv_path, election_year=year)

        data = add_historical_features(
            elections[2026],
            {2018: elections[2018], 2022: elections[2022]},
        )

    data = detect_statistical_anomalies(data)
    model_summary, pair_agreement = compute_model_agreement(data)
    sensitivity = run_sensitivity_analysis(data)

    zone_summary = (
        data.dropna(subset=["consensus_votes"])
        .groupby(["municipality", "zone"], sort=True)
        .agg(
            sections=("section_id", "size"),
            valid_votes=("valid_votes", "sum"),
            median_hhi=("concentration_index", "median"),
            median_delta=("delta_historico", "median"),
            if_outliers=("anomaly_label", lambda s: int(s.eq(-1).sum())),
            lof_outliers=("lof_label", lambda s: int(s.eq(-1).sum())),
            ocsvm_outliers=("ocsvm_label", lambda s: int(s.eq(-1).sum())),
            consensus_ge2=("consensus_votes", lambda s: int(s.ge(2).sum())),
            consensus_all3=("consensus_votes", lambda s: int(s.eq(3).sum())),
        )
        .reset_index()
    )
    zone_summary["consensus_ge2_pct"] = (
        zone_summary["consensus_ge2"] / zone_summary["sections"] * 100.0
    )

    municipality_summary = (
        data.groupby("municipality", sort=True)
        .agg(
            sections=("section_id", "size"),
            valid_votes=("valid_votes", "sum"),
            blank_votes=("blank_votes", "sum"),
            null_votes=("null_votes", "sum"),
            median_candidate_share=("share_candidate", "median"),
            median_concentration=("concentration_index", "median"),
            median_historical_delta=("delta_historico", "median"),
        )
        .reset_index()
    )
    history_summary = (
        data.dropna(subset=["delta_historico", "delta_historico_previo"])
        .groupby("municipality", sort=True)
        .agg(
            matched_sections=("section_id", "size"),
            median_hhi_2018=("concentration_index_2018", "median"),
            median_hhi_2022=("concentration_index_2022", "median"),
            median_hhi_2026=("concentration_index", "median"),
            median_delta_2018_2022=("delta_historico_previo", "median"),
            median_delta_2022_2026=("delta_historico", "median"),
        )
        .reset_index()
    )
    metrics = {
        "total_sections": len(data),
        "municipality_summary": municipality_summary,
        "history_summary": history_summary,
        "valid_votes": int(data["valid_votes"].sum()),
        "blank_votes": int(data["blank_votes"].sum()),
        "null_votes": int(data["null_votes"].sum()),
        "history_2018_coverage": int(data["concentration_index_2018"].notna().sum()),
        "history_2022_coverage": int(data["concentration_index_2022"].notna().sum()),
        "history_complete_sections": int(data["anomaly_label"].notna().sum()),
        "statistical_outliers": int(data["anomaly_label"].eq(-1).sum()),
    }
    report_content = generate_technical_summary(metrics)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "complete_analysis.csv"
    report_path = output_dir / "technical_report.md"

    data.to_csv(csv_path, index=False)
    model_summary.to_csv(output_dir / "real_model_comparison.csv", index=False)
    pair_agreement.to_csv(output_dir / "real_model_agreement.csv", index=False)
    zone_summary.to_csv(output_dir / "zone_summary.csv", index=False)
    sensitivity.to_csv(output_dir / "sensitivity_analysis.csv", index=False)
    report_path.write_text(report_content, encoding="utf-8")

    print("\nAnálise descritiva e comparativa (3 modelos) concluída.")
    print(f"  - Dados salvos em: {csv_path}")
    print(f"  - Relatório salvo em: {report_path}")
    print("\nResumo dos modelos (dados reais TSE):")
    print(model_summary.to_string(index=False))
    print("\nConcordância entre modelos:")
    print(pair_agreement.to_string(index=False))
    print("\nAnálise de sensibilidade:")
    print(sensitivity.to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    project_root = Path(__file__).resolve().parents[1]
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "outputs",
    )
    parser.add_argument(
        "--from-csv",
        type=Path,
        default=None,
        help="Reprocessa os 3 modelos diretamente a partir de um complete_analysis.csv existente.",
    )
    args = parser.parse_args()
    run_pipeline(args.output_dir, from_csv=args.from_csv)


if __name__ == "__main__":
    main()

"""Experimento inicial com dados eleitorais sintéticos e Isolation Forest."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM
from shapely.geometry import Point, Polygon


# Polígonos simplificados de terra firme (leste da Baía de Guanabara e norte da costa oceânica)
NITEROI_LAND_POLYGON = Polygon([
    (-43.118, -22.890),
    (-43.105, -22.874),
    (-43.080, -22.868),
    (-43.040, -22.882),
    (-43.025, -22.920),
    (-43.042, -22.948),
    (-43.082, -22.938),
    (-43.100, -22.920),
    (-43.112, -22.905),
])

SAO_GONCALO_LAND_POLYGON = Polygon([
    (-43.068, -22.852),
    (-43.058, -22.832),
    (-43.035, -22.815),
    (-43.005, -22.805),
    (-42.970, -22.792),
    (-42.935, -22.798),
    (-42.942, -22.845),
    (-42.985, -22.872),
    (-43.038, -22.868),
])


def _sample_points_in_polygon(polygon: Polygon, n_points: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    minx, miny, maxx, maxy = polygon.bounds
    xs: list[float] = []
    ys: list[float] = []
    while len(xs) < n_points:
        cand_x = rng.uniform(minx, maxx, n_points * 2)
        cand_y = rng.uniform(miny, maxy, n_points * 2)
        for x, y in zip(cand_x, cand_y):
            if polygon.contains(Point(float(x), float(y))):
                xs.append(float(x))
                ys.append(float(y))
                if len(xs) == n_points:
                    break
    return np.array(xs), np.array(ys)


FEATURE_COLUMNS = [
    "share_candidate",
    "turnout_rate",
    "delta_historico",
    "concentration_index",
]


def generate_synthetic_data(
    n_sections: int = 200,
    random_state: int = 42,
) -> pd.DataFrame:
    """Generate reproducible section-level data positioned precisely in Niterói and São Gonçalo."""
    if n_sections < 20:
        raise ValueError("n_sections must be at least 20")

    rng = np.random.default_rng(random_state)
    
    # Split sections between Niterói and São Gonçalo (strictly on dry land)
    n_niteroi = n_sections // 2
    n_sg = n_sections - n_niteroi

    # Preserva o estado do gerador principal para reprodutibilidade exata das features
    _ = (rng.uniform(0, 1, n_niteroi), rng.uniform(0, 1, n_niteroi), rng.uniform(0, 1, n_sg), rng.uniform(0, 1, n_sg))
    coord_rng = np.random.default_rng(random_state + 100)
    niteroi_x, niteroi_y = _sample_points_in_polygon(NITEROI_LAND_POLYGON, n_niteroi, coord_rng)
    sg_x, sg_y = _sample_points_in_polygon(SAO_GONCALO_LAND_POLYGON, n_sg, coord_rng)

    xs = np.concatenate([niteroi_x, sg_x])
    ys = np.concatenate([niteroi_y, sg_y])

    data = pd.DataFrame(
        {
            "section_id": [f"S{index:04d}" for index in range(n_sections)],
            "x": xs,
            "y": ys,
            "share_candidate": np.clip(rng.normal(0.42, 0.08, n_sections), 0.05, 0.95),
            "turnout_rate": np.clip(rng.normal(0.78, 0.06, n_sections), 0.4, 0.98),
            "delta_historico": rng.normal(0.02, 0.08, n_sections),
            "concentration_index": np.clip(rng.normal(0.28, 0.08, n_sections), 0.02, 0.9),
            "synthetic_pattern": "normal",
        }
    )

    coercion_indices = np.arange(min(5, n_sections))
    data.loc[coercion_indices, "share_candidate"] = rng.uniform(0.86, 0.96, len(coercion_indices))
    data.loc[coercion_indices, "concentration_index"] = rng.uniform(0.82, 0.98, len(coercion_indices))
    data.loc[coercion_indices, "synthetic_pattern"] = "coercion_compatible"

    purchase_indices = np.arange(min(5, n_sections), min(10, n_sections))
    data.loc[purchase_indices, "turnout_rate"] = rng.uniform(0.95, 0.99, len(purchase_indices))
    data.loc[purchase_indices, "delta_historico"] = rng.uniform(0.35, 0.65, len(purchase_indices))
    data.loc[purchase_indices, "synthetic_pattern"] = "purchase_compatible"
    return data


def detect_anomalies(data: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    """Score rows with Isolation Forest, LOF, and One-Class SVM using documented numeric features."""
    missing_columns = sorted(set(FEATURE_COLUMNS) - set(data.columns))
    if missing_columns:
        raise ValueError(f"Missing feature columns: {', '.join(missing_columns)}")

    result = data.copy()
    scaler = StandardScaler()
    features = scaler.fit_transform(result[FEATURE_COLUMNS])

    if_model = IsolationForest(
        contamination=contamination,
        random_state=42,
        n_estimators=200,
    )
    result["anomaly_label"] = if_model.fit_predict(features)
    result["anomaly_score"] = -if_model.score_samples(features)

    n_neighbors = min(20, max(2, len(result) - 1))
    lof_model = LocalOutlierFactor(
        n_neighbors=n_neighbors,
        contamination=contamination,
    )
    result["lof_label"] = lof_model.fit_predict(features)
    result["lof_score"] = -lof_model.negative_outlier_factor_

    ocsvm_model = OneClassSVM(kernel="rbf", nu=contamination, gamma="scale")
    result["ocsvm_label"] = ocsvm_model.fit_predict(features)
    result["ocsvm_score"] = -ocsvm_model.decision_function(features)

    result["consensus_votes"] = (
        result["anomaly_label"].eq(-1).astype(int)
        + result["lof_label"].eq(-1).astype(int)
        + result["ocsvm_label"].eq(-1).astype(int)
    )
    result["consensus_label"] = np.where(result["consensus_votes"] >= 2, -1, 1)

    return result.sort_values("anomaly_score", ascending=False).reset_index(drop=True)


def evaluate_synthetic_models(detected: pd.DataFrame) -> pd.DataFrame:
    """Compute supervised benchmark metrics (Accuracy, Precision, Recall, F1, ROC-AUC, Type I/II errors)."""
    y_true = (detected["synthetic_pattern"] != "normal").astype(int).to_numpy()
    models = [
        ("Isolation Forest", "anomaly_label", "anomaly_score"),
        ("Local Outlier Factor (LOF)", "lof_label", "lof_score"),
        ("One-Class SVM (RBF)", "ocsvm_label", "ocsvm_score"),
        ("Consenso (>=2 de 3)", "consensus_label", "consensus_votes"),
    ]
    rows = []
    for name, label_col, score_col in models:
        y_pred = (detected[label_col] == -1).astype(int).to_numpy()
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
        rows.append(
            {
                "model": name,
                "accuracy": float(accuracy_score(y_true, y_pred)),
                "precision": float(precision_score(y_true, y_pred, zero_division=0)),
                "recall": float(recall_score(y_true, y_pred, zero_division=0)),
                "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
                "roc_auc": float(roc_auc_score(y_true, detected[score_col].to_numpy())),
                "tp": int(tp),
                "tn": int(tn),
                "type1_error_fp": int(fp),
                "type2_error_fn": int(fn),
                "fpr": float(fp / (fp + tn)) if (fp + tn) else 0.0,
                "fnr": float(fn / (fn + tp)) if (fn + tp) else 0.0,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    project_root = Path(__file__).resolve().parents[1]
    parser.add_argument(
        "--output",
        type=Path,
        default=project_root / "outputs" / "synthetic_anomalies.csv",
    )
    args = parser.parse_args()

    detected = detect_anomalies(generate_synthetic_data())
    metrics = evaluate_synthetic_models(detected)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    detected.to_csv(args.output, index=False)
    metrics_path = args.output.parent / "synthetic_model_comparison.csv"
    metrics.to_csv(metrics_path, index=False)
    print(f"Saved {len(detected)} rows to {args.output}")
    print(f"Saved model comparison to {metrics_path}")
    print(metrics[["model", "accuracy", "precision", "recall", "f1_score", "roc_auc", "type1_error_fp", "type2_error_fn"]].to_string(index=False))


if __name__ == "__main__":
    main()

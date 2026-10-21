"""Pipeline principal integrando os módulos de dados, atributos espaciais, anomalias e geração de relatórios."""

from __future__ import annotations

import argparse
from pathlib import Path

from synthetic_pipeline import detect_anomalies
from tse_loader import load_and_process_tse_csv
from spatial_features import calculate_spatial_indicators, compute_lisa
from report_generator import generate_gemini_report


def run_pipeline(output_dir: Path) -> None:
    print("1. Carregando dados oficiais do TSE (votacao_secao_2026_RJ.csv)...")
    tse_csv = Path(__file__).resolve().parents[1] / "data" / "raw" / "votacao_secao_2026_RJ" / "votacao_secao_2026_RJ.csv"
    if tse_csv.exists():
        data = load_and_process_tse_csv(tse_csv, n_max_sections=300)
    else:
        from cepesp_loader import load_cepesp_data
        data = load_cepesp_data()

    print("2. Calculando indicadores e LISA...")
    spatial_data = calculate_spatial_indicators(data)
    analyzed_spatial = compute_lisa(spatial_data, feature_col="share_candidate", k=5)

    print("3. Executando detecção de anomalias (Isolation Forest)...")
    detected = detect_anomalies(analyzed_spatial, contamination=0.05)
    
    # Atribuir padrões analíticos às anomalias detectadas no modelo
    anomaly_mask = detected["anomaly_label"] == -1
    coercion_mask = anomaly_mask & (detected["concentration_index"] > detected["concentration_index"].median())
    detected.loc[coercion_mask, "synthetic_pattern"] = "coercion_compatible"
    purchase_mask = anomaly_mask & ~coercion_mask
    detected.loc[purchase_mask, "synthetic_pattern"] = "purchase_compatible"

    print("4. Gerando relatório técnico...")
    metrics = {
        "total_sections": len(detected),
        "flagged_sections": int((detected["anomaly_label"] == -1).sum()),
        "patterns_detected": detected["synthetic_pattern"].unique().tolist(),
        "top_anomalies": detected,
    }
    report_content = generate_gemini_report(metrics)

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "complete_analysis.csv"
    report_path = output_dir / "technical_report.md"

    detected.to_csv(csv_path, index=False)
    report_path.write_text(report_content, encoding="utf-8")

    print(f"\nPipeline concluído com sucesso!")
    print(f"  - Dados salvos em: {csv_path}")
    print(f"  - Relatório salvo em: {report_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    project_root = Path(__file__).resolve().parents[1]
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "outputs",
    )
    args = parser.parse_args()
    run_pipeline(args.output_dir)


if __name__ == "__main__":
    main()

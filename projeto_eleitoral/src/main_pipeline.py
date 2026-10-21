"""Pipeline principal integrando todos os módulos do projeto eleitoral."""

from __future__ import annotations

import argparse
from pathlib import Path

from synthetic_pipeline import detect_anomalies
from tse_loader import load_and_process_tse_csv
from spatial_features import calculate_spatial_indicators, compute_lisa
from nlp_classifier import create_baseline_nlp_pipeline, train_classifier, classify_texts
from report_generator import generate_gemini_report
from social_collector import collect_all_sources


def run_pipeline(
    output_dir: Path,
    social_urls: list[str] | None = None,
) -> None:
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

    print("4. Coletando dados de redes sociais e notícias...")
    social_data = []
    if social_urls:
        social_data = collect_all_sources(social_urls)
        print(f"  Coletados {len(social_data)} registros de {len(social_urls)} URLs")

    print("5. Executando classificador PLN de relatos...")
    train_texts = [
        "homens armados impediram eleitores",
        "distribuiram dinheiro e cestas",
        "debate sobre propostas de governo",
    ]
    train_labels = ["coercao", "compra_de_votos", "discussao_politica"]
    nlp_pipe = create_baseline_nlp_pipeline()
    train_classifier(nlp_pipe, train_texts, train_labels)

    texts_to_classify = []
    for item in social_data:
        text = item.get("message_text") or item.get("description") or item.get("text_content") or ""
        if text:
            texts_to_classify.append(text)
    if not texts_to_classify:
        texts_to_classify = [
            "denuncia de homens armados na secao",
            "candidato pagou pix para votos",
        ]
    classifications = classify_texts(nlp_pipe, texts_to_classify)
    print(f"  Classificações: {len(classifications)} textos analisados")

    print("6. Gerando relatório técnico...")
    metrics = {
        "total_sections": len(detected),
        "flagged_sections": int((detected["anomaly_label"] == -1).sum()),
        "patterns_detected": detected["synthetic_pattern"].unique().tolist(),
        "top_anomalies": detected,
        "social_data": social_data,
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
    parser.add_argument(
        "--urls",
        type=str,
        nargs="*",
        default=[],
        help="URLs de redes sociais/notícias para coleta automática",
    )
    args = parser.parse_args()
    run_pipeline(args.output_dir, social_urls=args.urls or None)


if __name__ == "__main__":
    main()

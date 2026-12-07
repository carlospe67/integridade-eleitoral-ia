"""Gera gráficos descritivos com os indicadores eleitorais históricos."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns


PLOT_COLUMNS = [
    "delta_historico",
    "concentration_index",
    "anomaly_label",
    "municipality",
    "election_year",
    "share_candidate",
    "concentration_index_2018",
    "concentration_index_2022",
    "anomaly_score",
]


def generate_plots(csv_path: Path, output_dir: Path) -> None:
    data = pd.read_csv(csv_path)
    missing = sorted(set(PLOT_COLUMNS) - set(data.columns))
    if missing:
        raise ValueError(f"Colunas ausentes para os gráficos históricos: {', '.join(missing)}")

    plot_data = data.dropna(subset=PLOT_COLUMNS).copy()
    if plot_data.empty:
        raise ValueError("Não há seções com histórico completo para gerar os gráficos.")
    plot_data["status"] = plot_data["anomaly_label"].map(
        {-1: "Outlier estatístico", 1: "Demais seções"}
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    figure = px.scatter(
        plot_data,
        x="delta_historico",
        y="concentration_index",
        color="status",
        color_discrete_map={
            "Outlier estatístico": "#c0392b",
            "Demais seções": "#2980b9",
        },
        hover_data={
            "municipality": True,
            "election_year": True,
            "share_candidate": ":.3f",
            "concentration_index_2018": ":.3f",
            "concentration_index_2022": ":.3f",
            "anomaly_score": ":.3f",
            "status": False,
        },
        labels={
            "delta_historico": "Variação do HHI (2026 - 2022)",
            "concentration_index": "HHI em 2026",
            "status": "Resultado do Isolation Forest",
        },
        title="Variação histórica da concentração de votos por seção",
    )
    figure.write_html(
        output_dir / "historical_concentration_anomalies.html",
        include_plotlyjs="cdn",
    )

    plt.figure(figsize=(10, 6))
    sns.set_theme(style="whitegrid")
    sns.scatterplot(
        data=plot_data,
        x="delta_historico",
        y="concentration_index",
        hue="status",
        palette={
            "Outlier estatístico": "#c0392b",
            "Demais seções": "#2980b9",
        },
        alpha=0.75,
    )
    plt.title("Variação histórica do HHI por seção")
    plt.xlabel("Variação do HHI (2026 - 2022)")
    plt.ylabel("HHI em 2026")
    plt.tight_layout()
    figure_path = output_dir / "historical_concentration_scatter.png"
    plt.savefig(figure_path, dpi=200)
    plt.close()
    print(f"Gráficos históricos salvos em: {output_dir}")


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[1]
    csv_file = project_root / "outputs" / "complete_analysis.csv"
    generate_plots(csv_file, project_root / "outputs")

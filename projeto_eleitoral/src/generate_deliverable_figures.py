"""Gera todas as figuras de alta resolução (300 DPI) e mapas interativos para o relatório e slides."""

from __future__ import annotations

from pathlib import Path

import folium
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Coordenadas aproximadas de referência (centróides/sedes das zonas eleitorais de Niterói e São Gonçalo - RJ)
# Usadas exclusivamente para visualização agregada em nível de zona eleitoral (o CSV do TSE não traz lat/lon por seção).
ZONE_COORDS: dict[int, tuple[float, float, str]] = {
    # Niterói (terra firme)
    71: (-22.9020, -43.1110, "Z71 (Centro / Icaraí)"),
    72: (-22.9055, -43.0970, "Z72 (Santa Rosa / Fonseca)"),
    144: (-22.9260, -43.0580, "Z144 (Região Oceânica / Pendotiba)"),
    199: (-22.8820, -43.0890, "Z199 (Zona Norte / Barreto)"),
    # São Gonçalo (terra firme)
    36: (-22.8280, -43.0520, "Z36 (Centro / Neves)"),
    68: (-22.8450, -43.0250, "Z68 (Alcântara / Mutondo)"),
    69: (-22.8180, -43.0150, "Z69 (Gradim / Porto da Pedra)"),
    87: (-22.8600, -43.0050, "Z87 (Tribobó / Rio do Ouro)"),
    132: (-22.8220, -42.9780, "Z132 (Jardim Catarina / Laranjal)"),
    133: (-22.8050, -42.9650, "Z133 (Guaxindiba / Marambaia)"),
    135: (-22.8380, -42.9950, "Z135 (Colubandê / Raul Veiga)"),
}


def create_base_map(location: list[float], zoom_start: int = 11) -> folium.Map:
    """Cria mapa Folium com provedores de tiles compatíveis com abertura local (file://)."""
    m = folium.Map(location=location, zoom_start=zoom_start, tiles=None)
    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        attr="&copy; OpenStreetMap contributors &copy; CARTO",
        name="Mapa Claro (CARTO Positron)",
        max_zoom=19,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Ruas (Esri World Street Map)",
        max_zoom=19,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri",
        name="Satélite (Esri Imagery)",
        max_zoom=19,
    ).add_to(m)
    return m


def setup_style() -> None:
    sns.set_theme(style="whitegrid", context="talk")
    plt.rcParams["figure.dpi"] = 150
    plt.rcParams["savefig.dpi"] = 300
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
    plt.rcParams["axes.edgecolor"] = "#333333"
    plt.rcParams["axes.linewidth"] = 0.8


def fig1_synthetic_benchmark(metrics_df: pd.DataFrame, out_dir: Path) -> None:
    metrics_long = metrics_df.melt(
        id_vars="model",
        value_vars=["accuracy", "precision", "recall", "f1_score", "roc_auc"],
        var_name="Métrica",
        value_name="Valor",
    )
    metric_labels = {
        "accuracy": "Acurácia",
        "precision": "Precisão",
        "recall": "Recall",
        "f1_score": "F1-Score",
        "roc_auc": "ROC-AUC",
    }
    metrics_long["Métrica"] = metrics_long["Métrica"].map(metric_labels)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.8), gridspec_kw={"width_ratios": [2.2, 1.1]})
    palette = ["#1f4e79", "#2e8b57", "#d95f02", "#7570b3"]

    sns.barplot(
        data=metrics_long,
        x="Métrica",
        y="Valor",
        hue="model",
        palette=palette,
        ax=ax1,
    )
    ax1.set_ylim(0, 1.12)
    ax1.set_title("A) Métricas de Desempenho no Benchmark Sintético", fontsize=13, fontweight="bold")
    ax1.set_ylabel("Pontuação (0 a 1)")
    ax1.set_xlabel("")
    ax1.legend(title="Modelo", loc="lower right", fontsize=9, title_fontsize=10)
    for container in ax1.containers:
        ax1.bar_label(container, fmt="%.2f", fontsize=8, padding=2)

    err_df = metrics_df.melt(
        id_vars="model",
        value_vars=["type1_error_fp", "type2_error_fn"],
        var_name="Tipo de Erro",
        value_name="Quantidade",
    )
    err_df["Tipo de Erro"] = err_df["Tipo de Erro"].map(
        {"type1_error_fp": "Erro Tipo I (FP)", "type2_error_fn": "Erro Tipo II (FN)"}
    )
    sns.barplot(
        data=err_df,
        y="model",
        x="Quantidade",
        hue="Tipo de Erro",
        palette={"Erro Tipo I (FP)": "#e74c3c", "Erro Tipo II (FN)": "#f39c12"},
        ax=ax2,
    )
    ax2.set_title("B) Erros Tipo I (FP) e Tipo II (FN)", fontsize=13, fontweight="bold")
    ax2.set_xlabel("Nº de Seções (total = 200; 10 anômalas)")
    ax2.set_ylabel("")
    ax2.legend(title="", loc="lower right", fontsize=9)
    for container in ax2.containers:
        ax2.bar_label(container, fmt="%d", fontsize=9, padding=3)

    fig.suptitle(
        "Comparação dos 3 Modelos no Cenário Sintético Controlado (Contaminação = 5%)",
        fontsize=15,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_dir / "fig1_benchmark_sintetico_modelos.png", bbox_inches="tight")
    plt.close(fig)


def fig2_synthetic_map(synth_df: pd.DataFrame, out_dir: Path) -> None:
    fig, ax = plt.subplots(figsize=(10.5, 6.8))
    normal = synth_df[synth_df["synthetic_pattern"] == "normal"]
    coerc = synth_df[synth_df["synthetic_pattern"] == "coercion_compatible"]
    purch = synth_df[synth_df["synthetic_pattern"] == "purchase_compatible"]
    cons = synth_df[synth_df["consensus_votes"] >= 2]

    ax.scatter(normal["x"], normal["y"], c="#7f8c8d", alpha=0.55, s=45, label="Seção normal (sintética)")
    ax.scatter(
        coerc["x"], coerc["y"], c="#c0392b", marker="^", s=130, edgecolor="black", linewidth=0.8,
        label="Anomalia injetada: concentração extrema",
    )
    ax.scatter(
        purch["x"], purch["y"], c="#d35400", marker="s", s=120, edgecolor="black", linewidth=0.8,
        label="Anomalia injetada: salto histórico/comparecimento",
    )
    ax.scatter(
        cons["x"], cons["y"], facecolors="none", edgecolors="#1f4e79", s=260, linewidths=2.0,
        label="Sinalizada pelo Consenso (>=2 de 3 modelos)",
    )

    ax.text(-43.118, -22.950, "NITERÓI (terra firme)", fontsize=11, fontweight="bold", color="#1f4e79")
    ax.text(-43.015, -22.790, "SÃO GONÇALO (terra firme)", fontsize=11, fontweight="bold", color="#1f4e79")
    ax.set_title(
        "Mapa Espacial do Benchmark Sintético Controlado — Niterói e São Gonçalo (RJ)",
        fontsize=13.5,
        fontweight="bold",
    )
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    ax.legend(loc="lower right", fontsize=9.5, frameon=True)
    fig.text(
        0.5, -0.02,
        "Nota: Coordenadas geradas artificialmente nas caixas delimitadoras municipais apenas para validação controlada dos detectores.",
        ha="center", fontsize=9, style="italic", color="#555555",
    )
    fig.tight_layout()
    fig.savefig(out_dir / "fig2_mapa_sintetico_deteccao.png", bbox_inches="tight")
    plt.close(fig)

    # Mapa interativo HTML do cenário sintético
    m = create_base_map(location=[-22.87, -43.04], zoom_start=11)
    for _, row in synth_df.iterrows():
        pat = row["synthetic_pattern"]
        is_cons = int(row["consensus_votes"]) >= 2
        color = "#c0392b" if pat == "coercion_compatible" else ("#e67e22" if pat == "purchase_compatible" else "#3498db")
        folium.CircleMarker(
            location=[float(row["y"]), float(row["x"])],
            radius=7 if is_cons else 4,
            color="#1f4e79" if is_cons else color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85 if is_cons else 0.5,
            popup=(
                f"<b>{row['section_id']}</b> (Sintético)<br>"
                f"Padrão: {pat}<br>"
                f"Votos Consenso: {int(row['consensus_votes'])}/3<br>"
                f"HHI: {row['concentration_index']:.3f} | Share: {row['share_candidate']:.3f}"
            ),
        ).add_to(m)
    folium.LayerControl().add_to(m)
    m.save(str(out_dir / "mapa_interativo_sintetico.html"))


def fig3_historical_hhi(real_df: pd.DataFrame, out_dir: Path) -> None:
    matched = real_df.dropna(subset=["concentration_index_2018", "concentration_index_2022", "concentration_index"]).copy()
    long_df = matched.melt(
        id_vars=["municipality"],
        value_vars=["concentration_index_2018", "concentration_index_2022", "concentration_index"],
        var_name="Ano",
        value_name="HHI",
    )
    long_df["Ano"] = long_df["Ano"].map(
        {
            "concentration_index_2018": "2018",
            "concentration_index_2022": "2022",
            "concentration_index": "2026",
        }
    )

    fig, ax = plt.subplots(figsize=(10.5, 6.0))
    sns.boxplot(
        data=long_df,
        x="Ano",
        y="HHI",
        hue="municipality",
        palette={"NITERÓI": "#1f77b4", "SÃO GONÇALO": "#d95f02"},
        showfliers=True,
        flierprops={"marker": "o", "markersize": 2.5, "alpha": 0.35},
        ax=ax,
    )
    ax.set_title(
        "Evolução Histórica da Concentração de Votos (HHI) — Governador 1º Turno (2018–2026)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Ano da Eleição (2.982 seções pareadas)")
    ax.set_ylabel("Índice Herfindahl-Hirschman (HHI)")
    ax.legend(title="Município", loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "fig3_evolucao_historica_hhi.png", bbox_inches="tight")
    plt.close(fig)


def fig4_consensus_scatter(real_df: pd.DataFrame, out_dir: Path) -> None:
    scored = real_df.dropna(subset=["consensus_votes"]).copy()
    label_map = {
        0: "Normal (0/3 modelos)",
        1: "Sinalizada por 1/3 modelo",
        2: "Consenso Parcial (2/3 modelos)",
        3: "Consenso Unânime (3/3 modelos)",
    }
    scored["Categoria"] = scored["consensus_votes"].astype(int).map(label_map)
    order = [label_map[k] for k in (0, 1, 2, 3)]
    palette = {
        label_map[0]: "#bdc3c7",
        label_map[1]: "#f39c12",
        label_map[2]: "#e67e22",
        label_map[3]: "#c0392b",
    }
    sizes = {label_map[0]: 22, label_map[1]: 42, label_map[2]: 65, label_map[3]: 95}

    fig, ax = plt.subplots(figsize=(11, 6.5))
    for cat in order:
        sub = scored[scored["Categoria"] == cat]
        ax.scatter(
            sub["delta_historico"],
            sub["concentration_index"],
            c=palette[cat],
            s=sizes[cat],
            alpha=0.85 if cat != label_map[0] else 0.45,
            edgecolors="black" if cat == label_map[3] else "none",
            linewidths=0.6,
            label=f"{cat} (n={len(sub)})",
        )
    ax.set_title(
        "Dados Reais TSE (2026): Concentração (HHI) vs. Variação Histórica por Consenso dos 3 Modelos",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Variação Histórica do HHI (2026 - 2022)")
    ax.set_ylabel("Índice de Concentração HHI em 2026")
    ax.legend(loc="upper left", fontsize=9.5, frameon=True)
    fig.tight_layout()
    fig.savefig(out_dir / "fig4_dispersao_consenso_3modelos.png", bbox_inches="tight")
    plt.close(fig)


def fig5_agreement_and_sensitivity(pair_df: pd.DataFrame, sens_df: pd.DataFrame, out_dir: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    p_long = pair_df.melt(
        id_vars="pair",
        value_vars=["jaccard", "spearman_rho"],
        var_name="Métrica",
        value_name="Valor",
    )
    p_long["Métrica"] = p_long["Métrica"].map(
        {"jaccard": "Similaridade de Jaccard (Outliers)", "spearman_rho": "Correlação de Spearman (Scores)"}
    )
    sns.barplot(
        data=p_long,
        x="pair",
        y="Valor",
        hue="Métrica",
        palette=["#1f4e79", "#2e8b57"],
        ax=ax1,
    )
    ax1.set_ylim(0, 0.85)
    ax1.set_title("A) Concordância entre Pares de Modelos (TSE 2026)", fontsize=12.5, fontweight="bold")
    ax1.set_xlabel("")
    ax1.set_ylabel("Coeficiente (0 a 1)")
    ax1.tick_params(axis="x", rotation=12, labelsize=9.5)
    ax1.legend(loc="upper left", fontsize=9)
    for container in ax1.containers:
        ax1.bar_label(container, fmt="%.3f", fontsize=9, padding=2)

    sens_plot = sens_df.copy()
    sens_plot["Taxa (%)"] = (sens_plot["contamination"] * 100).astype(int).astype(str) + "%"
    ax2.plot(sens_plot["Taxa (%)"], sens_plot["if_outliers"], marker="o", linewidth=2.2, label="Isolation Forest")
    ax2.plot(sens_plot["Taxa (%)"], sens_plot["lof_outliers"], marker="s", linewidth=2.2, label="LOF")
    ax2.plot(sens_plot["Taxa (%)"], sens_plot["ocsvm_outliers"], marker="^", linewidth=2.2, label="One-Class SVM")
    ax2.plot(sens_plot["Taxa (%)"], sens_plot["consensus_ge2"], marker="D", linewidth=2.5, linestyle="--", color="#e67e22", label="Consenso (>=2 de 3)")
    ax2.plot(sens_plot["Taxa (%)"], sens_plot["consensus_all3"], marker="*", markersize=11, linewidth=2.5, color="#c0392b", label="Consenso Unânime (3/3)")
    ax2.set_title("B) Análise de Sensibilidade à Taxa de Contaminação", fontsize=12.5, fontweight="bold")
    ax2.set_xlabel("Taxa de Contaminação Configurada")
    ax2.set_ylabel("Número de Seções Sinalizadas")
    ax2.legend(loc="upper left", fontsize=8.8)

    fig.tight_layout()
    fig.savefig(out_dir / "fig5_concordancia_sensibilidade.png", bbox_inches="tight")
    plt.close(fig)


def fig6_geographic_zones_map(zone_df: pd.DataFrame, out_dir: Path) -> None:
    zdf = zone_df.copy()
    zdf["lat"] = zdf["zone"].map(lambda z: ZONE_COORDS[int(z)][0])
    zdf["lon"] = zdf["zone"].map(lambda z: ZONE_COORDS[int(z)][1])
    zdf["zone_label"] = zdf["zone"].map(lambda z: ZONE_COORDS[int(z)][2])
    zdf["short_label"] = zdf.apply(lambda r: f"Z{int(r['zone'])} ({'NIT' if r['municipality']=='NITERÓI' else 'SG'})", axis=1)

    fig, (ax_map, ax_bar) = plt.subplots(1, 2, figsize=(15, 6.8), gridspec_kw={"width_ratios": [1.35, 1.0]})

    # Painel A: Mapa geográfico das 11 zonas eleitorais
    sc = ax_map.scatter(
        zdf["lon"],
        zdf["lat"],
        c=zdf["median_hhi"],
        s=zdf["consensus_ge2_pct"] * 75 + 120,
        cmap="YlOrRd",
        edgecolors="#1a1a1a",
        linewidths=1.2,
        alpha=0.92,
        zorder=4,
    )
    cbar = plt.colorbar(sc, ax=ax_map, fraction=0.042, pad=0.02)
    cbar.set_label("HHI Mediano da Zona (2026)", fontsize=10)

    offsets = {
        71: (-0.022, 0.011),
        72: (-0.004, -0.017),
        144: (-0.022, -0.014),
        199: (-0.018, 0.010),
        36: (-0.020, 0.010),
        68: (-0.022, -0.014),
        69: (-0.020, 0.010),
        87: (-0.004, -0.018),
        132: (-0.056, -0.001),
        133: (-0.028, 0.011),
        135: (0.008, -0.022),
    }
    for _, row in zdf.iterrows():
        z = int(row["zone"])
        dx, dy = offsets.get(z, (0.005, 0.005))
        ax_map.annotate(
            f"Z{z}\n{row['consensus_ge2_pct']:.1f}% ({int(row['consensus_all3'])} unân.)",
            xy=(row["lon"], row["lat"]),
            xytext=(row["lon"] + dx, row["lat"] + dy),
            fontsize=8.3,
            fontweight="bold" if row["consensus_ge2_pct"] >= 7.0 else "normal",
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#888888", "alpha": 0.85},
            arrowprops={"arrowstyle": "-", "color": "#555555", "lw": 0.7},
            zorder=5,
        )

    ax_map.set_xlim(-43.155, -42.935)
    ax_map.set_ylim(-22.965, -22.775)
    ax_map.set_title(
        "A) Distribuição Geográfica por Zona Eleitoral (TSE 2026)\nCor = HHI Mediano | Tamanho = % Outliers Consenso (>=2/3)",
        fontsize=11.5,
        fontweight="bold",
    )
    ax_map.set_xlabel("Longitude (°)")
    ax_map.set_ylabel("Latitude (°)")
    ax_map.text(-43.148, -22.845, "Baía de\nGuanabara", fontsize=10, style="italic", color="#2980b9")

    # Painel B: Ranking das zonas por % consenso >=2/3
    z_sorted = zdf.sort_values("consensus_ge2_pct", ascending=True)
    colors = ["#1f77b4" if m == "NITERÓI" else "#d95f02" for m in z_sorted["municipality"]]
    bars = ax_bar.barh(z_sorted["short_label"], z_sorted["consensus_ge2_pct"], color=colors, edgecolor="#333333", linewidth=0.6)
    ax_bar.set_title("B) Taxa de Outliers de Consenso (>=2/3) por Zona", fontsize=11.5, fontweight="bold")
    ax_bar.set_xlabel("% de Seções em Consenso (>=2 de 3 modelos)")
    ax_bar.set_xlim(0, 10.5)
    for bar, (_, r) in zip(bars, z_sorted.iterrows()):
        ax_bar.text(
            bar.get_width() + 0.15,
            bar.get_y() + bar.get_height() / 2,
            f"{r['consensus_ge2_pct']:.1f}% ({int(r['consensus_ge2'])}/{int(r['sections'])})",
            va="center",
            fontsize=8.8,
        )

    from matplotlib.patches import Patch
    ax_bar.legend(
        handles=[
            Patch(facecolor="#1f77b4", label="Niterói"),
            Patch(facecolor="#d95f02", label="São Gonçalo"),
        ],
        loc="lower right",
        fontsize=9.5,
    )

    fig.suptitle(
        "Mapa Geográfico e Ranking das Zonas Eleitorais — Niterói e São Gonçalo (TSE 2026)",
        fontsize=14,
        fontweight="bold",
        y=1.01,
    )
    fig.text(
        0.5, -0.02,
        "Nota metodológica: Agregação geográfica em nível de Zona Eleitoral (centróides de referência), pois o CSV oficial do TSE não contém coordenadas por seção.",
        ha="center", fontsize=8.8, style="italic", color="#555555",
    )
    fig.tight_layout()
    fig.savefig(out_dir / "fig6_mapa_zonas_niteroi_sg.png", bbox_inches="tight")
    plt.close(fig)

    # Mapa interativo HTML com Folium (Dados Reais por Zona)
    m = create_base_map(location=[-22.86, -43.04], zoom_start=11)
    for _, row in zdf.iterrows():
        z = int(row["zone"])
        pct = float(row["consensus_ge2_pct"])
        color = "#c0392b" if pct >= 7.0 else ("#e67e22" if pct >= 4.0 else "#2980b9")
        folium.CircleMarker(
            location=[float(row["lat"]), float(row["lon"])],
            radius=max(8, pct * 2.8),
            color="#222222",
            weight=1.2,
            fill=True,
            fill_color=color,
            fill_opacity=0.82,
            popup=(
                f"<b>{row['municipality']} — {row['zone_label']}</b><br>"
                f"Seções pareadas: {int(row['sections'])}<br>"
                f"HHI mediano (2026): {row['median_hhi']:.4f}<br>"
                f"Δ HHI mediano (2026-2022): {row['median_delta']:+.4f}<br>"
                f"Consenso >=2/3: <b>{int(row['consensus_ge2'])} ({pct:.2f}%)</b><br>"
                f"Consenso Unânime (3/3): <b>{int(row['consensus_all3'])}</b>"
            ),
            tooltip=f"Zona {z} ({row['municipality']}): {pct:.1f}% consenso",
        ).add_to(m)
    folium.LayerControl().add_to(m)
    m.save(str(out_dir / "mapa_interativo_zonas_tse2026.html"))


def main() -> None:
    setup_style()
    project_root = Path(__file__).resolve().parents[1]
    out_base = project_root / "outputs" / "final_3models"
    fig_dir = out_base / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    synth_df = pd.read_csv(project_root / "outputs" / "synthetic_anomalies.csv")
    synth_metrics = pd.read_csv(project_root / "outputs" / "synthetic_model_comparison.csv")
    real_df = pd.read_csv(out_base / "complete_analysis.csv")
    pair_df = pd.read_csv(out_base / "real_model_agreement.csv")
    sens_df = pd.read_csv(out_base / "sensitivity_analysis.csv")
    zone_df = pd.read_csv(out_base / "zone_summary.csv")

    fig1_synthetic_benchmark(synth_metrics, fig_dir)
    fig2_synthetic_map(synth_df, fig_dir)
    fig3_historical_hhi(real_df, fig_dir)
    fig4_consensus_scatter(real_df, fig_dir)
    fig5_agreement_and_sensitivity(pair_df, sens_df, fig_dir)
    fig6_geographic_zones_map(zone_df, fig_dir)
    print(f"Todas as 6 figuras PNG (300 DPI) e 2 mapas HTML foram gerados em: {fig_dir}")


if __name__ == "__main__":
    main()

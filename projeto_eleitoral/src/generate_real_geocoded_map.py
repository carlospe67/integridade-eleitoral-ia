"""Gera mapa interativo HTML e figura estática (300 DPI) com as coordenadas REAIS dos 283 locais de votação (TSE 2026)."""

from __future__ import annotations

from pathlib import Path

import folium
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


def create_base_map(location: list[float], zoom_start: int = 12) -> folium.Map:
    m = folium.Map(location=location, zoom_start=zoom_start, tiles=None)
    folium.TileLayer(
        tiles="https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}",
        attr="Map data &copy; Google",
        name="Google Maps (Ruas)",
        max_zoom=20,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}",
        attr="Map data &copy; Google",
        name="Google Maps (Satélite + Ruas)",
        max_zoom=20,
    ).add_to(m)
    folium.TileLayer(
        tiles="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png",
        attr="&copy; OpenStreetMap contributors &copy; CARTO",
        name="Mapa Claro (CARTO Positron)",
        max_zoom=19,
    ).add_to(m)
    return m


def main() -> None:
    project_root = Path(r"d:\TD_Mitre\projeto de IA\ai-course\projeto_eleitoral")
    out_dir = project_root / "outputs" / "final_3models"
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    analysis = pd.read_csv(out_dir / "complete_analysis.csv")
    sec_loc = pd.read_csv(out_dir / "locais_votacao_2026.csv", dtype=str)
    geo = pd.read_csv(out_dir / "locais_votacao_geocodificados.csv", dtype={"CD_MUNICIPIO": str, "NR_ZONA": str, "NR_LOCAL_VOTACAO": str})

    analysis["CD_MUNICIPIO"] = analysis["municipality_id_tse"].astype(str)
    analysis["NR_ZONA"] = analysis["zone"].astype(str)
    analysis["NR_SECAO"] = analysis["section"].astype(str)

    merged = analysis.merge(
        sec_loc[["CD_MUNICIPIO", "NR_ZONA", "NR_SECAO", "NR_LOCAL_VOTACAO", "NM_LOCAL_VOTACAO", "DS_LOCAL_VOTACAO_ENDERECO"]],
        on=["CD_MUNICIPIO", "NR_ZONA", "NR_SECAO"],
        how="left",
    ).merge(
        geo[["CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO", "NR_LATITUDE", "NR_LONGITUDE", "coord_source"]],
        on=["CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO"],
        how="left",
    )

    scored = merged.dropna(subset=["consensus_votes", "NR_LATITUDE", "NR_LONGITUDE"]).copy()
    loc_summary = (
        scored.groupby(
            ["municipality", "zone", "NR_LOCAL_VOTACAO", "NM_LOCAL_VOTACAO", "DS_LOCAL_VOTACAO_ENDERECO", "NR_LATITUDE", "NR_LONGITUDE"],
            as_index=False,
        )
        .agg(
            sections=("section_id", "size"),
            valid_votes=("valid_votes", "sum"),
            median_hhi=("concentration_index", "median"),
            median_share=("share_candidate", "median"),
            median_delta=("delta_historico", "median"),
            consensus_ge2=("consensus_votes", lambda s: int(s.ge(2).sum())),
            consensus_all3=("consensus_votes", lambda s: int(s.eq(3).sum())),
        )
    )
    loc_summary["consensus_ge2_pct"] = loc_summary["consensus_ge2"] / loc_summary["sections"] * 100.0
    loc_summary.to_csv(out_dir / "locais_votacao_resultados.csv", index=False)

    # 1. Mapa Interativo HTML com os 283 locais de votação reais + Google Maps
    m = create_base_map(location=[-22.86, -43.04], zoom_start=12)

    fg_unanimous = folium.FeatureGroup(name="Locais com Consenso Unânime (3/3)", show=True)
    fg_partial = folium.FeatureGroup(name="Locais com Consenso Parcial (2/3)", show=True)
    fg_normal = folium.FeatureGroup(name="Demais Locais de Votação", show=True)

    for _, row in loc_summary.iterrows():
        lat, lon = float(row["NR_LATITUDE"]), float(row["NR_LONGITUDE"])
        n3 = int(row["consensus_all3"])
        n2 = int(row["consensus_ge2"])
        gmaps_url = f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"
        popup_html = (
            f"<div style='width:280px;font-family:Arial,sans-serif;font-size:12px;'>"
            f"<b>{row['NM_LOCAL_VOTACAO']}</b><br>"
            f"<span style='color:#555;'>{row['DS_LOCAL_VOTACAO_ENDERECO']}</span><br>"
            f"<b>{row['municipality']}</b> — Zona {int(row['zone'])}<hr style='margin:5px 0;'>"
            f"Seções pareadas: <b>{int(row['sections'])}</b> | Votos válidos: {int(row['valid_votes']):,}<br>"
            f"HHI mediano (2026): <b>{row['median_hhi']:.4f}</b><br>"
            f"Participação líder: <b>{row['median_share']*100:.1f}%</b><br>"
            f"Δ HHI (2026–2022): <b>{row['median_delta']:+.4f}</b><br>"
            f"Consenso ≥2/3: <b>{n2} ({row['consensus_ge2_pct']:.1f}%)</b><br>"
            f"Consenso Unânime (3/3): <b style='color:#c0392b;'>{n3}</b><br>"
            f"<a href='{gmaps_url}' target='_blank'>Abrir posição exata no Google Maps ↗</a>"
            f"</div>"
        )
        tooltip = f"{row['NM_LOCAL_VOTACAO']} (Z{int(row['zone'])}) — {n3} unân. / {n2} cons."

        if n3 > 0:
            color, radius, target = "#c0392b", min(14, 6 + n3 * 1.8), fg_unanimous
        elif n2 > 0:
            color, radius, target = "#e67e22", min(11, 5 + n2 * 1.2), fg_partial
        else:
            color, radius, target = "#2980b9", 4.5, fg_normal

        folium.CircleMarker(
            location=[lat, lon],
            radius=radius,
            color="#111111" if n3 > 0 else color,
            weight=1.3 if n3 > 0 else 0.8,
            fill=True,
            fill_color=color,
            fill_opacity=0.88 if n3 > 0 else (0.75 if n2 > 0 else 0.50),
            popup=folium.Popup(popup_html, max_width=310),
            tooltip=tooltip,
        ).add_to(target)

    fg_normal.add_to(m)
    fg_partial.add_to(m)
    fg_unanimous.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    # Legenda fixa no canto inferior esquerdo
    legend_html = """
    <div style="position:fixed;bottom:25px;left:25px;z-index:9999;background:white;padding:10px 14px;
                border:1.5px solid #444;border-radius:6px;font-family:Arial,sans-serif;font-size:12px;box-shadow:0 2px 6px rgba(0,0,0,0.2);">
      <b>Locais de Votação Reais (TSE 2026)</b><br>
      <span style="color:#c0392b;font-size:15px;">●</span> Consenso Unânime (3/3 modelos)<br>
      <span style="color:#e67e22;font-size:15px;">●</span> Consenso Parcial (2/3 modelos)<br>
      <span style="color:#2980b9;font-size:15px;">●</span> Sem seções em consenso<br>
      <span style="font-size:10px;color:#555;">Geocodificação por endereço oficial do TSE (283 locais)</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    out_html = fig_dir / "mapa_interativo_locais_reais_tse2026.html"
    m.save(str(out_html))
    # Também atualiza mapa_interativo_zonas_tse2026.html para usar os centróides REAIS dos locais geocodificados + Google Maps
    zone_real = (
        scored.groupby(["municipality", "zone"], as_index=False)
        .agg(
            lat=("NR_LATITUDE", "mean"),
            lon=("NR_LONGITUDE", "mean"),
            sections=("section_id", "size"),
            median_hhi=("concentration_index", "median"),
            median_delta=("delta_historico", "median"),
            consensus_ge2=("consensus_votes", lambda s: int(s.ge(2).sum())),
            consensus_all3=("consensus_votes", lambda s: int(s.eq(3).sum())),
        )
    )
    zone_real["consensus_ge2_pct"] = zone_real["consensus_ge2"] / zone_real["sections"] * 100.0

    mz = create_base_map(location=[-22.86, -43.04], zoom_start=12)
    for _, row in zone_real.iterrows():
        z = int(row["zone"])
        pct = float(row["consensus_ge2_pct"])
        color = "#c0392b" if pct >= 7.0 else ("#e67e22" if pct >= 4.0 else "#2980b9")
        folium.CircleMarker(
            location=[float(row["lat"]), float(row["lon"])],
            radius=max(9, pct * 2.8),
            color="#111111",
            weight=1.3,
            fill=True,
            fill_color=color,
            fill_opacity=0.82,
            popup=(
                f"<b>{row['municipality']} — Zona {z}</b><br>"
                f"Centróide real (média dos locais geocodificados)<br>"
                f"Seções pareadas: {int(row['sections'])}<br>"
                f"HHI mediano (2026): {row['median_hhi']:.4f}<br>"
                f"Consenso ≥2/3: <b>{int(row['consensus_ge2'])} ({pct:.2f}%)</b><br>"
                f"Consenso Unânime (3/3): <b>{int(row['consensus_all3'])}</b>"
            ),
            tooltip=f"Zona {z} ({row['municipality']}): {pct:.1f}% consenso",
        ).add_to(mz)
    folium.LayerControl(collapsed=False).add_to(mz)
    mz.save(str(fig_dir / "mapa_interativo_zonas_tse2026.html"))

    # 2. Figura estática (300 DPI) com os locais de votação REAIS geocodificados
    sns.set_theme(style="whitegrid")
    fig, ax = plt.subplots(figsize=(11, 7))
    norm = loc_summary[loc_summary["consensus_ge2"] == 0]
    part = loc_summary[(loc_summary["consensus_ge2"] > 0) & (loc_summary["consensus_all3"] == 0)]
    unan = loc_summary[loc_summary["consensus_all3"] > 0]

    ax.scatter(norm["NR_LONGITUDE"], norm["NR_LATITUDE"], c="#2980b9", alpha=0.5, s=35, label=f"Locais sem consenso (n={len(norm)})")
    ax.scatter(part["NR_LONGITUDE"], part["NR_LATITUDE"], c="#e67e22", alpha=0.85, s=65, edgecolor="#333", linewidth=0.5, label=f"Locais com consenso 2/3 (n={len(part)})")
    ax.scatter(unan["NR_LONGITUDE"], unan["NR_LATITUDE"], c="#c0392b", alpha=0.95, s=unan["consensus_all3"] * 35 + 65, edgecolor="black", linewidth=0.9, label=f"Locais com consenso unânime 3/3 (n={len(unan)})")

    ax.set_title("Mapa dos Locais de Votação Reais Geocodificados — Niterói e São Gonçalo (TSE 2026)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    ax.legend(loc="lower right", fontsize=9.5, frameon=True)
    fig.tight_layout()
    fig.savefig(fig_dir / "fig7_mapa_locais_reais_tse2026.png", dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Locais de votação plotados no mapa real: {len(loc_summary)} (Unânimes: {len(unan)}, Parciais: {len(part)}, Normais: {len(norm)})")
    print(f"Mapa interativo com Google Maps salvo em: {out_html}")


if __name__ == "__main__":
    main()

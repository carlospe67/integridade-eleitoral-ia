"""Obtém coordenadas geográficas reais (latitude/longitude) dos 283 locais de votação de Niterói e São Gonçalo.

Fonte primária: arquivo oficial do TSE (eleitorado_local_votacao_2026.zip -> NR_LATITUDE / NR_LONGITUDE).
Fallback (somente para locais sem coordenada oficial válida no TSE): ArcGIS World Geocoder.
"""

from __future__ import annotations

import io
import json
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd


TSE_LOCAIS_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/"
    "eleitorado_locais_votacao/eleitorado_local_votacao_2026.zip"
)
TARGET_CODES = {"58653", "58971"}  # Niterói e São Gonçalo


def download_tse_locais(dest_zip: Path) -> Path:
    if dest_zip.exists() and dest_zip.stat().st_size > 1_000_000:
        print(f"ZIP oficial já existe: {dest_zip}")
        return dest_zip
    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    print(f"Baixando base oficial de locais de votação do TSE: {TSE_LOCAIS_URL}")
    req = urllib.request.Request(TSE_LOCAIS_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest_zip, "wb") as out:
        while True:
            chunk = resp.read(1024 * 512)
            if not chunk:
                break
            out.write(chunk)
    print(f"Download concluído ({dest_zip.stat().st_size / 1e6:.1f} MB).")
    return dest_zip


def extract_tse_coords(zip_path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path, "r") as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        print("CSVs no ZIP do TSE:", csv_names)
        target_csv = csv_names[0]
        parts = []
        with zf.open(target_csv) as raw:
            wrapper = io.TextIOWrapper(raw, encoding="cp1252", errors="replace")
            header_cols = pd.read_csv(wrapper, sep=";", nrows=0).columns.tolist()
            print("Colunas disponíveis:", header_cols)

        want = [
            c for c in [
                "CD_MUNICIPIO", "NM_MUNICIPIO", "NR_ZONA", "NR_SECAO",
                "NR_LOCAL_VOTACAO", "NM_LOCAL_VOTACAO", "DS_ENDERECO",
                "NM_BAIRRO", "NR_LATITUDE", "NR_LONGITUDE",
            ]
            if c in header_cols
        ]
        with zf.open(target_csv) as raw:
            for ch in pd.read_csv(raw, sep=";", encoding="cp1252", usecols=want, dtype=str, chunksize=250_000):
                sub = ch.loc[ch["CD_MUNICIPIO"].isin(TARGET_CODES)]
                if not sub.empty:
                    parts.append(sub)
    df = pd.concat(parts, ignore_index=True)
    key_cols = [c for c in ["CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO"] if c in df.columns]
    agg = df.drop_duplicates(subset=key_cols).copy()
    for col in ("NR_LATITUDE", "NR_LONGITUDE"):
        if col in agg.columns:
            agg[col] = pd.to_numeric(agg[col].str.replace(",", ".", regex=False), errors="coerce")
    return agg


def geocode_arcgis(query: str) -> tuple[float | None, float | None]:
    params = urllib.parse.urlencode({
        "SingleLine": query,
        "f": "pjson",
        "maxLocations": 1,
        "countryCode": "BRA",
    })
    url = f"https://geocode.arcgis.com/arcgis/rest/services/World/GeocodeServer/findAddressCandidates?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cands = data.get("candidates", [])
        if cands and cands[0].get("score", 0) >= 70:
            loc = cands[0]["location"]
            lat, lon = float(loc["y"]), float(loc["x"])
            if -23.05 <= lat <= -22.70 and -43.20 <= lon <= -42.85:
                return lat, lon
    except Exception:
        pass
    return None, None


def main() -> None:
    project_root = Path(r"d:\TD_Mitre\projeto de IA\ai-course\projeto_eleitoral")
    out_dir = project_root / "outputs" / "final_3models"
    locais_sections = pd.read_csv(out_dir / "locais_votacao_2026.csv", dtype=str)
    unique_locais = locais_sections[
        ["CD_MUNICIPIO", "NM_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO", "NM_LOCAL_VOTACAO", "DS_LOCAL_VOTACAO_ENDERECO"]
    ].drop_duplicates().copy()

    zip_path = project_root / "data" / "raw" / "eleitorado_local_votacao_2026.zip"
    try:
        tse_coords = extract_tse_coords(download_tse_locais(zip_path))
        merged = unique_locais.merge(
            tse_coords[["CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO", "NM_BAIRRO", "NR_LATITUDE", "NR_LONGITUDE"]],
            on=["CD_MUNICIPIO", "NR_ZONA", "NR_LOCAL_VOTACAO"],
            how="left",
        )
    except Exception as exc:
        print(f"Não foi possível baixar o ZIP oficial do TSE ({exc}). Usando geocodificação direta via ArcGIS para os {len(unique_locais)} locais...")
        merged = unique_locais.copy()
        merged["NM_BAIRRO"] = ""
        merged["NR_LATITUDE"] = float("nan")
        merged["NR_LONGITUDE"] = float("nan")

    valid_mask = (
        merged["NR_LATITUDE"].between(-23.05, -22.70)
        & merged["NR_LONGITUDE"].between(-43.20, -42.85)
    )
    merged["coord_source"] = "TSE_OFICIAL"
    merged.loc[~valid_mask, "coord_source"] = "MISSING"
    merged.loc[~valid_mask, ["NR_LATITUDE", "NR_LONGITUDE"]] = None

    print(f"Locais com coordenada oficial válida do TSE: {int(valid_mask.sum())} / {len(merged)}")

    missing_idx = merged.index[~valid_mask].tolist()
    if missing_idx:
        print(f"Geocodificando {len(missing_idx)} locais ausentes via ArcGIS...")
        for idx in missing_idx:
            row = merged.loc[idx]
            addr = f"{row['DS_LOCAL_VOTACAO_ENDERECO']}, {row['NM_MUNICIPIO']}, RJ, Brasil"
            lat, lon = geocode_arcgis(addr)
            if lat is None:
                addr2 = f"{row['NM_LOCAL_VOTACAO']}, {row['NM_MUNICIPIO']}, RJ, Brasil"
                lat, lon = geocode_arcgis(addr2)
            if lat is not None:
                merged.loc[idx, "NR_LATITUDE"] = lat
                merged.loc[idx, "NR_LONGITUDE"] = lon
                merged.loc[idx, "coord_source"] = "ARCGIS_GEOCODER"
            time.sleep(0.08)

    final_valid = merged["NR_LATITUDE"].notna() & merged["NR_LONGITUDE"].notna()
    print(f"Cobertura final de coordenadas reais: {int(final_valid.sum())} / {len(merged)}")
    print(merged["coord_source"].value_counts().to_string())

    out_path = out_dir / "locais_votacao_geocodificados.csv"
    merged.to_csv(out_path, index=False)
    print(f"Salvo em: {out_path}")


if __name__ == "__main__":
    main()

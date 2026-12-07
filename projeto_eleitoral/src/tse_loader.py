"""Carrega resultados oficiais do TSE para Niterói e São Gonçalo."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pandas as pd


CHUNK_SIZE = 250_000
TARGET_MUNICIPALITIES = {"NITEROI", "SAO GONCALO"}
INVALID_VOTE_NUMBERS = {95, 96}
TSE_COLUMNS = [
    "ANO_ELEICAO",
    "SG_UF",
    "NM_MUNICIPIO",
    "CD_MUNICIPIO",
    "DS_CARGO",
    "NR_TURNO",
    "NR_VOTAVEL",
    "NM_VOTAVEL",
    "QT_VOTOS",
    "NR_ZONA",
    "NR_SECAO",
]
SECTION_COLUMNS = ["CD_MUNICIPIO", "NM_MUNICIPIO", "NR_ZONA", "NR_SECAO"]


def _normalize_municipality(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(char for char in normalized if not unicodedata.combining(char)).upper().strip()


def load_and_process_tse_csv(
    csv_path: Path,
    n_max_sections: int | None = None,
    election_year: int = 2026,
) -> pd.DataFrame:
    """Lê a votação de governador de um ano e calcula indicadores observáveis por seção.

    O arquivo oficial contém votos por candidato, votos em branco e nulos. Não contém
    coordenadas, comparecimento ou série histórica; esses atributos não são estimados.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"Arquivo TSE não encontrado em: {csv_path}")
    if n_max_sections is not None and n_max_sections < 1:
        raise ValueError("n_max_sections deve ser positivo ou None")

    selected_chunks: list[pd.DataFrame] = []
    for chunk in pd.read_csv(
        csv_path,
        sep=";",
        encoding="cp1252",
        usecols=TSE_COLUMNS,
        dtype=str,
        chunksize=CHUNK_SIZE,
    ):
        election_mask = (
            chunk["ANO_ELEICAO"].eq(str(election_year))
            & chunk["SG_UF"].eq("RJ")
            & chunk["NR_TURNO"].eq("1")
            & chunk["DS_CARGO"].eq("Governador")
        )
        election_rows = chunk.loc[election_mask]
        if not election_rows.empty:
            municipality_names = election_rows["NM_MUNICIPIO"].fillna("").map(
                _normalize_municipality
            )
            municipality_mask = municipality_names.isin(TARGET_MUNICIPALITIES)
            if municipality_mask.any():
                selected_chunks.append(election_rows.loc[municipality_mask].copy())

    if not selected_chunks:
        raise ValueError(
            f"Nenhum registro de Governador de {election_year} foi encontrado para "
            "Niterói ou São Gonçalo."
        )

    data = pd.concat(selected_chunks, ignore_index=True)
    data["NR_VOTAVEL"] = pd.to_numeric(data["NR_VOTAVEL"], errors="raise").astype(int)
    data["QT_VOTOS"] = pd.to_numeric(data["QT_VOTOS"], errors="raise").astype(int)
    if (data["QT_VOTOS"] < 0).any():
        raise ValueError("A base do TSE contém quantidades de votos negativas.")

    unsupported_codes = set(data["NR_VOTAVEL"].unique()) - INVALID_VOTE_NUMBERS - set(range(1, 100))
    if unsupported_codes:
        raise ValueError(f"Códigos de votação não reconhecidos: {sorted(unsupported_codes)}")

    votes = (
        data.groupby(SECTION_COLUMNS + ["NR_VOTAVEL", "NM_VOTAVEL"], as_index=False, sort=False)[
            "QT_VOTOS"
        ]
        .sum()
    )
    totals = votes.groupby(SECTION_COLUMNS, sort=False)["QT_VOTOS"].sum().rename("total_votes")

    candidate_votes = votes.loc[~votes["NR_VOTAVEL"].isin(INVALID_VOTE_NUMBERS)].copy()
    valid_votes = candidate_votes.groupby(SECTION_COLUMNS, sort=False)["QT_VOTOS"].sum().rename(
        "valid_votes"
    )
    if (valid_votes == 0).any():
        raise ValueError("Há seções sem votos válidos para candidatos na base selecionada.")

    candidate_votes = candidate_votes.join(valid_votes, on=SECTION_COLUMNS)
    candidate_votes["share_candidate"] = candidate_votes["QT_VOTOS"] / candidate_votes["valid_votes"]
    candidate_votes["share_squared"] = candidate_votes["share_candidate"] ** 2
    concentration = candidate_votes.groupby(SECTION_COLUMNS, sort=False)["share_squared"].sum()
    top_candidates = (
        candidate_votes.sort_values(
            SECTION_COLUMNS + ["QT_VOTOS", "NR_VOTAVEL"],
            ascending=[True] * len(SECTION_COLUMNS) + [False, True],
        )
        .drop_duplicates(SECTION_COLUMNS)
        .set_index(SECTION_COLUMNS)
    )

    summary = totals.to_frame().join(valid_votes)
    for vote_number, column in ((95, "blank_votes"), (96, "null_votes")):
        category = (
            votes.loc[votes["NR_VOTAVEL"].eq(vote_number)]
            .groupby(SECTION_COLUMNS, sort=False)["QT_VOTOS"]
            .sum()
            .rename(column)
        )
        summary = summary.join(category)
    summary[["blank_votes", "null_votes"]] = summary[["blank_votes", "null_votes"]].fillna(0).astype(int)
    summary = summary.join(concentration.rename("concentration_index"))
    summary = summary.join(
        top_candidates[["NR_VOTAVEL", "NM_VOTAVEL", "QT_VOTOS", "share_candidate"]].rename(
            columns={
                "NR_VOTAVEL": "top_candidate_number",
                "NM_VOTAVEL": "top_candidate",
                "QT_VOTOS": "top_candidate_votes",
            }
        )
    )

    result = summary.reset_index().rename(
        columns={
            "CD_MUNICIPIO": "municipality_id_tse",
            "NM_MUNICIPIO": "municipality",
            "NR_ZONA": "zone",
            "NR_SECAO": "section",
        }
    )
    result["election_year"] = election_year
    result["section_id"] = (
        result["election_year"].astype(str)
        + "-"
        + result["municipality_id_tse"]
        + "-Z"
        + result["zone"]
        + "-S"
        + result["section"]
    )
    result = result[
        [
            "election_year",
            "section_id",
            "municipality_id_tse",
            "municipality",
            "zone",
            "section",
            "top_candidate_number",
            "top_candidate",
            "top_candidate_votes",
            "valid_votes",
            "blank_votes",
            "null_votes",
            "total_votes",
            "share_candidate",
            "concentration_index",
        ]
    ].sort_values(["municipality_id_tse", "zone", "section"], ignore_index=True)

    if n_max_sections is not None:
        result = result.head(n_max_sections)

    print(f"Processadas {len(result)} seções oficiais de Niterói e São Gonçalo.")
    return result


def add_historical_features(
    current: pd.DataFrame,
    historical: dict[int, pd.DataFrame],
) -> pd.DataFrame:
    """Compara a concentração eleitoral nas mesmas seções ao longo de três eleições."""
    section_keys = ["municipality_id_tse", "zone", "section"]
    required = set(section_keys + ["concentration_index", "election_year"])
    missing_current = required - set(current.columns)
    if missing_current:
        raise ValueError(f"Colunas ausentes nos dados atuais: {sorted(missing_current)}")
    if set(current["election_year"].unique()) != {2026}:
        raise ValueError("Os dados atuais devem conter somente a eleição de 2026.")
    if current.duplicated(section_keys).any():
        raise ValueError("Há seções duplicadas nos dados atuais.")

    result = current.copy()
    for year in (2018, 2022):
        if year not in historical:
            raise ValueError(f"Dados históricos de {year} não foram fornecidos.")
        previous = historical[year]
        missing_previous = required - set(previous.columns)
        if missing_previous:
            raise ValueError(
                f"Colunas ausentes nos dados de {year}: {sorted(missing_previous)}"
            )
        if set(previous["election_year"].unique()) != {year}:
            raise ValueError(f"Os dados históricos devem conter somente a eleição de {year}.")
        if previous.duplicated(section_keys).any():
            raise ValueError(f"Há seções duplicadas nos dados de {year}.")

        hhi_column = f"concentration_index_{year}"
        previous_hhi = previous[section_keys + ["concentration_index"]].rename(
            columns={"concentration_index": hhi_column}
        )
        result = result.merge(
            previous_hhi,
            on=section_keys,
            how="left",
            validate="one_to_one",
        )

    result["delta_historico"] = (
        result["concentration_index"] - result["concentration_index_2022"]
    )
    result["delta_historico_previo"] = (
        result["concentration_index_2022"] - result["concentration_index_2018"]
    )
    return result

from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from tse_loader import add_historical_features, load_and_process_tse_csv


def _row(
    municipality: str,
    municipality_code: str,
    vote_number: int,
    vote_name: str,
    votes: int,
    *,
    cargo: str = "Governador",
    year: int = 2026,
    turn: int = 1,
) -> dict[str, object]:
    return {
        "ANO_ELEICAO": year,
        "SG_UF": "RJ",
        "NM_MUNICIPIO": municipality,
        "CD_MUNICIPIO": municipality_code,
        "DS_CARGO": cargo,
        "NR_TURNO": turn,
        "NR_VOTAVEL": vote_number,
        "NM_VOTAVEL": vote_name,
        "QT_VOTOS": votes,
        "NR_ZONA": 10,
        "NR_SECAO": 1,
    }


def test_load_and_process_tse_csv_uses_only_official_vote_fields(tmp_path: Path) -> None:
    csv_path = tmp_path / "tse.csv"
    pd.DataFrame(
        [
            _row("NITERÓI", "58653", 10, "CANDIDATO A", 100),
            _row("NITERÓI", "58653", 22, "CANDIDATO B", 50),
            _row("NITERÓI", "58653", 95, "VOTO BRANCO", 10),
            _row("NITERÓI", "58653", 96, "VOTO NULO", 5),
            _row("SÃO GONÇALO", "58971", 14, "CANDIDATO C", 30),
            _row("SÃO GONÇALO", "58971", 22, "CANDIDATO D", 30),
            _row("SÃO GONÇALO", "58971", 95, "VOTO BRANCO", 1),
            _row("SÃO GONÇALO", "58971", 96, "VOTO NULO", 2),
            _row("MESQUITA", "58900", 10, "CANDIDATO A", 500),
            _row("NITERÓI", "58653", 10, "CANDIDATO A", 500, cargo="Presidente"),
            _row("NITERÓI", "58653", 10, "CANDIDATO A", 500, year=2022),
        ]
    ).to_csv(csv_path, sep=";", encoding="cp1252", index=False)

    result = load_and_process_tse_csv(csv_path)

    assert len(result) == 2
    niteroi = result.loc[result["municipality"].eq("NITERÓI")].iloc[0]
    assert niteroi["valid_votes"] == 150
    assert niteroi["blank_votes"] == 10
    assert niteroi["null_votes"] == 5
    assert niteroi["total_votes"] == 165
    assert niteroi["top_candidate"] == "CANDIDATO A"
    assert niteroi["share_candidate"] == pytest.approx(2 / 3)
    assert niteroi["concentration_index"] == pytest.approx(5 / 9)

    sao_goncalo = result.loc[result["municipality"].eq("SÃO GONÇALO")].iloc[0]
    assert sao_goncalo["top_candidate_number"] == 14
    assert sao_goncalo["share_candidate"] == pytest.approx(0.5)
    assert sao_goncalo["concentration_index"] == pytest.approx(0.5)
    assert not {"x", "y", "turnout_rate", "delta_historico"}.intersection(result.columns)


def test_load_and_process_tse_csv_errors_when_scope_has_no_rows(tmp_path: Path) -> None:
    csv_path = tmp_path / "tse.csv"
    pd.DataFrame(
        [_row("MESQUITA", "58900", 10, "CANDIDATO A", 500)]
    ).to_csv(csv_path, sep=";", encoding="cp1252", index=False)

    with pytest.raises(ValueError, match="Nenhum registro"):
        load_and_process_tse_csv(csv_path)


def test_add_historical_features_computes_changes_and_preserves_unmatched_sections() -> None:
    current = pd.DataFrame(
        [
            {
                "election_year": 2026,
                "municipality_id_tse": "58653",
                "zone": "10",
                "section": "1",
                "concentration_index": 0.42,
            },
            {
                "election_year": 2026,
                "municipality_id_tse": "58653",
                "zone": "10",
                "section": "2",
                "concentration_index": 0.5,
            },
        ]
    )
    historical = {
        2018: pd.DataFrame(
            [
                {
                    "election_year": 2018,
                    "municipality_id_tse": "58653",
                    "zone": "10",
                    "section": "1",
                    "concentration_index": 0.3,
                }
            ]
        ),
        2022: pd.DataFrame(
            [
                {
                    "election_year": 2022,
                    "municipality_id_tse": "58653",
                    "zone": "10",
                    "section": "1",
                    "concentration_index": 0.35,
                }
            ]
        ),
    }

    result = add_historical_features(current, historical)

    matched = result.loc[result["section"].eq("1")].iloc[0]
    unmatched = result.loc[result["section"].eq("2")].iloc[0]
    assert matched["delta_historico"] == pytest.approx(0.07)
    assert matched["delta_historico_previo"] == pytest.approx(0.05)
    assert pd.isna(unmatched["delta_historico"])
    assert pd.isna(unmatched["delta_historico_previo"])

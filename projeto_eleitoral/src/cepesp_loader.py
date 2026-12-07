"""Módulo de integração com a API do CEPESP (FGV) / electionsBR para obtenção de dados reais do TSE."""

from __future__ import annotations

import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

def load_cepesp_data(year: int = 2026, position: int = 1, state: str = "RJ") -> pd.DataFrame:
    """Tenta carregar dados reais de votação por seção via CEPESP API (electionsBR).
    Caso ocorra falha de conexão (ambiente offline), retorna dados simulados realistas de Niterói e São Gonçalo.
    """
    try:
        import electionsBR
        logger.info(f"Consultando API do CEPESP para o ano {year}, cargo {position}, UF {state}...")
        df = electionsBR.get_votes(year=year, position=position, state=state, municipio_zona=True)
        if df is not None and not df.empty:
            if "NOME_MUNICIPIO" in df.columns:
                mask = df["NOME_MUNICIPIO"].str.upper().isin(["NITEROI", "SÃO GONÇALO", "SAO GONCALO"])
                df_filtered = df[mask].copy()
                if not df_filtered.empty:
                    logger.info(f"Dados obtidos com sucesso via CEPESP: {len(df_filtered)} registros.")
                    return df_filtered
        logger.warning("Nenhum dado retornado do CEPESP. Usando gerador georreferenciado.")
    except Exception as e:
        logger.warning(f"Não foi possível conectar à API do CEPESP ({e}). Operando com dados locais georreferenciados.")

    from synthetic_pipeline import generate_synthetic_data
    return generate_synthetic_data(n_sections=200)

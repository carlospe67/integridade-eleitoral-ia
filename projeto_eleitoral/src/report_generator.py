"""Módulo de Relatório Técnico Automático com Evidências Detalhadas e Análise Espacial."""

from __future__ import annotations

import os
from typing import Dict, Any
import pandas as pd
from dotenv import load_dotenv

load_dotenv()


def generate_technical_summary(metrics: Dict[Any, Any]) -> str:
    """Gera um resumo descritivo sem inferir variáveis ausentes da fonte."""
    municipality_summary: pd.DataFrame = metrics.get("municipality_summary", pd.DataFrame())
    history_summary: pd.DataFrame = metrics.get("history_summary", pd.DataFrame())
    table_rows = []
    for _, row in municipality_summary.iterrows():
        table_rows.append(
            "| {municipality} | {sections} | {valid_votes} | {blank_votes} | "
            "{null_votes} | {median_candidate_share:.4f} | {median_concentration:.4f} | "
            "{median_historical_delta:+.4f} |".format(
                municipality=row["municipality"],
                sections=int(row["sections"]),
                valid_votes=int(row["valid_votes"]),
                blank_votes=int(row["blank_votes"]),
                null_votes=int(row["null_votes"]),
                median_candidate_share=float(row["median_candidate_share"]),
                median_concentration=float(row["median_concentration"]),
                median_historical_delta=float(row["median_historical_delta"]),
            )
        )
    municipality_table = "\n".join(
        [
            "| Município | Seções | Votos válidos | Brancos | Nulos | Mediana da participação do mais votado | Mediana do HHI | Mediana da variação do HHI (2026-2022) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
            *table_rows,
        ]
    )
    history_rows = []
    for _, row in history_summary.iterrows():
        history_rows.append(
            "| {municipality} | {matched_sections} | {median_hhi_2018:.4f} | "
            "{median_hhi_2022:.4f} | {median_hhi_2026:.4f} | "
            "{median_delta_2018_2022:+.4f} | {median_delta_2022_2026:+.4f} |".format(
                municipality=row["municipality"],
                matched_sections=int(row["matched_sections"]),
                median_hhi_2018=float(row["median_hhi_2018"]),
                median_hhi_2022=float(row["median_hhi_2022"]),
                median_hhi_2026=float(row["median_hhi_2026"]),
                median_delta_2018_2022=float(row["median_delta_2018_2022"]),
                median_delta_2022_2026=float(row["median_delta_2022_2026"]),
            )
        )
    history_table = "\n".join(
        [
            "| Município | Seções pareadas nos 3 anos | HHI mediano 2018 | HHI mediano 2022 | HHI mediano 2026 | Δ HHI 2018-2022 | Δ HHI 2022-2026 |",
            "|---|---:|---:|---:|---:|---:|---:|",
            *history_rows,
        ]
    )

    summary = f"""# Relatório Técnico: Resultados Eleitorais — Análise Descritiva

## 1. Escopo e resultados descritivos
- **Eleição:** 2026, 1º turno, Governador.
- **Recorte:** Niterói e São Gonçalo (RJ).
- **Seções processadas:** {metrics.get('total_sections', 0)}.
- **Votos válidos:** {metrics.get('valid_votes', 0)}.
- **Votos em branco:** {metrics.get('blank_votes', 0)}.
- **Votos nulos:** {metrics.get('null_votes', 0)}.
- **Seções com histórico de 2018:** {metrics.get('history_2018_coverage', 0)}.
- **Seções com histórico de 2022:** {metrics.get('history_2022_coverage', 0)}.
- **Seções incluídas no modelo:** {metrics.get('history_complete_sections', 0)}.
- **Outliers estatísticos sinalizados:** {metrics.get('statistical_outliers', 0)}.

---

## 2. Fontes e método
- **Fontes:** [TSE 2018](https://dadosabertos.tse.jus.br/dataset/resultados-2018), [TSE 2022](https://dadosabertos.tse.jus.br/dataset/resultados-2022) e [TSE 2026](https://dadosabertos.tse.jus.br/dataset/resultados-2026), votação por seção do RJ.
- Os votos são agregados por município, zona, seção e número de votação; o histórico é associado pela chave município TSE/zona/seção.
- Votos válidos são somados para candidaturas; os códigos 95 e 96 são tratados como votos em branco e nulos, respectivamente.
- `share_candidate` é a proporção de votos válidos do candidato mais votado na seção.
- `concentration_index` é o índice Herfindahl-Hirschman (HHI), calculado pela soma dos quadrados das proporções de votos válidos de cada candidatura.
- `delta_historico` é a diferença entre o HHI de 2026 e 2022; `delta_historico_previo` é a diferença entre 2022 e 2018.
- A comparação histórica mede concentração, não acompanha o mesmo candidato entre eleições; a oferta de candidaturas pode variar.
- Isolation Forest usa `share_candidate`, HHI de 2026 e as duas variações históricas, com padronização, contaminação de 5% e semente fixa 42. Um outlier estatístico não é evidência de irregularidade.

---

## 3. Resumo por município
{municipality_table}

---

## 4. Comparação histórica
{history_table}

As medianas históricas acima usam apenas seções pareadas nos três anos para manter a mesma base de comparação.

---

## 5. Limitações
O pareamento histórico usa somente município TSE, zona e seção; alterações de limites, numeração e quantidade de candidaturas podem reduzir a cobertura ou afetar a comparabilidade do HHI. O arquivo não fornece comparecimento/abstenção nem coordenadas confiáveis, portanto o pipeline não calcula taxa de comparecimento ou LISA. O modelo não classifica coação, compra de votos ou qualquer ilícito.

---

## 6. Considerações éticas
Concentração e outliers estatísticos são apenas descrições de resultados agregados; não demonstram irregularidade, intenção ou comportamento individual. Qualquer análise posterior deve incluir validação metodológica e revisão humana, e não deve publicar listas acusatórias nem dados pessoais.
"""
    return summary


def generate_gemini_report(metrics: Dict[Any, Any], api_key: str | None = None) -> str:
    """Utiliza o modelo Gemini para enriquecer a análise técnica com base nas evidências espaciais e estatísticas."""
    key = api_key or os.environ.get("GEMINI_API_KEY")
    base_report = generate_technical_summary(metrics)

    if not key:
        return base_report + "\n\n*[Nota: Chave GEMINI_API_KEY não configurada no arquivo .env. Relatório gerado em modo padrão.]*"

    try:
        from google import genai
        client = genai.Client(api_key=key)
        prompt = f"Com base nos dados empíricos detalhados e nas referências estatísticas e espaciais descritas abaixo, elabore uma análise crítica aprofundada sobre a detecção de anomalias espaciais em resultados eleitorais:\n\n{base_report}"
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        if response and response.text:
            return base_report + f"\n\n## 7. Análise Crítica Avançada (Gerada por Gemini)\n{response.text}"
    except Exception as e:
        return base_report + f"\n\n*[Nota: Falha ao chamar a API do Gemini: {e}]*"

    return base_report

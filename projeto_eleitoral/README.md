# Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção

## Identificação

- **Instituição:** Universidade Federal Fluminense (UFF) — Escola de Engenharia
- **Programa:** Doutorado Profissional em Montagem Industrial
- **Disciplina:** Inteligência Artificial: Fundamentos e Aplicações
- **Aluno:** Carlos Augusto Pereira (projeto individual)
- **Professor:** Prof. Dr. João Felipe Mitre
- **Repositório GitHub:** https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral
- **Mapa Interativo (HTML — Google Maps):** [Visualizar mapa online (GitHub Pages)](https://carlospe67.github.io/integridade-eleitoral-ia/projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html) (`outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html`)

## Problema e Objetivo

Comparar o comportamento de três métodos de aprendizado de máquina não supervisionado em Python (**Isolation Forest**, **Local Outlier Factor** e **One-Class SVM**) na detecção exploratória de padrões estatísticos atípicos em resultados eleitorais agregados por seção para **Governador (1º turno)** nos municípios de **Niterói** e **São Gonçalo (RJ)**, integrando séries históricas oficiais do TSE de **2018, 2022 e 2026**.

> **Premissa ética e metodológica:** Uma anomalia estatística em resultados agregados **não constitui prova de irregularidade, coação ou compra de votos**. O projeto é exploratório e didático (aderente aos conteúdos de Aprendizagem de Máquina, Avaliação de Modelos e Visualização da ementa), sem validação independente por gabarito real nos dados eleitorais.

## Dados e Pré-Processamento

1. **Dados reais oficiais (TSE):** `votacao_secao_2018_RJ.csv`, `votacao_secao_2022_RJ.csv` e `votacao_secao_2026_RJ.csv` (1º turno, Governador, Niterói e São Gonçalo).
   - Leitura em blocos (`chunksize = 250.000`, `cp1252`), separação de brancos (`95`) e nulos (`96`), e pareamento pela chave `(CD_MUNICIPIO, NR_ZONA, NR_SECAO)`.
   - Cobertura: **2.982 de 3.346 seções (89,1%)** com série histórica completa nos 3 pleitos; as 364 seções sem histórico completo ficam fora do modelo sem imputação artificial.
   - Atributos padronizados (`StandardScaler`): `share_candidate`, `concentration_index` (HHI 2026), `delta_historico` (HHI 2026 − 2022) e `delta_historico_previo` (HHI 2022 − 2018).
2. **Benchmark sintético controlado (`src/synthetic_pipeline.py`):** 200 seções simuladas (semente `42`) com 10 anomalias injetadas conhecidas (*ground truth*), usado para avaliação supervisionada (Acurácia, Precisão, Recall, F1-Score, ROC-AUC, Erro Tipo I e Erro Tipo II).

## Modelos Comparados

Foram comparados três paradigmas distintos do `scikit-learn` (contaminação nominal de `5%`, além de análise de sensibilidade em `1%`, `3%` e `5%`):

1. **Isolation Forest** (`n_estimators=200`, `random_state=42`)
2. **Local Outlier Factor — LOF** (`n_neighbors=20`)
3. **One-Class SVM** (`kernel="rbf"`, `nu=0.05`, `gamma="scale"`)
4. **Critério de Consenso:** Parcial (`>=2 de 3`) e Unânime (`3 de 3`).

## Principais Resultados (Versão Revisada)

- **Benchmark Sintético (`n = 200`; 10 alterações injetadas, semente 42):** LOF (`F1 = 1,00`, `FP = 0`, `FN = 0`) e Isolation Forest (`F1 = 0,90`, `ROC-AUC = 0,9995`, `FP = 1`, `FN = 1`) obtiveram melhores resultados do que One-Class SVM (`F1 = 0,38`, `FP = 11`, `FN = 5`) neste cenário e nestas configurações — sem demonstrar superioridade geral. O Consenso `>=2/3` manteve `F1 = 0,90`.
- **Dados Reais TSE (`n = 2.982` seções pareadas):**
  - O HHI mediano aumentou entre 2018 e 2026 em Niterói (`0,2298 → 0,4411`) e São Gonçalo (`0,2228 → 0,4785`), condicionado também à oferta de candidaturas.
  - O Consenso Majoritário (`>=2/3`) reuniu **131 seções (4,39%)** e o Consenso Unânime (`3/3`) reuniu **51 seções (1,71%)** — regra de seleção mais restritiva, sem equivaler à validação de irregularidade.
  - Na agregação descritiva por Zona Eleitoral (11 zonas) e nos 272 locais de votação geocodificados com histórico completo (283/283 endereços geocodificados via ArcGIS), as **Zonas 132 (8,2%; 13 unânimes)** e **133 (7,7%; 10 unânimes)** concentraram **82,1%** dos alertas unânimes de São Gonçalo, resultado condicionado aos atributos e ao ajuste global.

## Como Reproduzir

```powershell
# 1. Benchmark sintético (3 modelos + métricas)
python projeto_eleitoral\src\synthetic_pipeline.py

# 2. Pipeline real TSE (3 modelos + concordância + sensibilidade + zonas)
python projeto_eleitoral\src\main_pipeline.py --output-dir projeto_eleitoral\outputs\final_3models

# 3. Figuras (300 DPI) e mapas interativos HTML
python projeto_eleitoral\src\generate_deliverable_figures.py

# 4. Relatório DOCX, Pré-Projeto DOCX e Slides PPTX
python projeto_eleitoral\src\build_pre_projeto_docx.py
python projeto_eleitoral\src\build_report_docx.py
python projeto_eleitoral\src\build_slides_pptx.py

# 5. Testes automatizados
python -m pytest projeto_eleitoral\tests -v
```

## Entregáveis Gerados

- `relatorio/Pre_Projeto_IA_Carlos_Augusto_Pereira.docx` e `.pdf`
- `relatorio/Relatorio_Final_IA_Carlos_Augusto_Pereira.docx` e `.pdf`
- `slides/Apresentacao_IA_Carlos_Augusto_Pereira.pptx` e `.pdf`
- `video/roteiro_apresentacao_20min.md`
- `outputs/final_3models/figures/` (7 figuras PNG em 300 DPI + 3 mapas interativos HTML com Google Maps)

# Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção

## Identificação

- **Instituição:** Universidade Federal Fluminense (UFF) — Escola de Engenharia
- **Programa:** Doutorado Profissional em Montagem Industrial
- **Disciplina:** Inteligência Artificial: Fundamentos e Aplicações
- **Aluno:** Carlos Augusto Pereira (projeto individual)
- **Professor:** Prof. Dr. João Felipe Mitre
- **Repositório GitHub:** https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral
- **Mapa Interativo (HTML — Google Maps):** [Visualizar mapa online via HTMLPreview](https://htmlpreview.github.io/?https://github.com/carlospe67/integridade-eleitoral-ia/blob/master/projeto_eleitoral/outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html) (`outputs/final_3models/figures/mapa_interativo_locais_reais_tse2026.html`)

## Problema e Objetivo

Desenvolver, validar e comparar um pipeline reproduzível em Python para detecção não supervisionada de anomalias estatísticas em resultados eleitorais agregados por seção para **Governador (1º turno)** nos municípios de **Niterói** e **São Gonçalo (RJ)**, integrando séries históricas oficiais do TSE de **2018, 2022 e 2026**.

> **Premissa ética e estatística:** Uma anomalia estatística em resultados agregados **não constitui prova de crime, coação ou compra de votos**. O pipeline gera escores exploratórios e consenso entre algoritmos apenas para priorizar auditorias técnicas e revisão humana especializada.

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

## Principais Resultados

- **Benchmark Sintético (`n = 200`; 10 anômalas):** LOF (`F1 = 1,00`, `FP = 0`, `FN = 0`) e Isolation Forest (`F1 = 0,90`, `ROC-AUC = 0,9995`, `FP = 1`, `FN = 1`) superaram amplamente One-Class SVM (`F1 = 0,38`, `FP = 11`, `FN = 5`). O Consenso `>=2/3` manteve `F1 = 0,90`.
- **Dados Reais TSE (`n = 2.982` seções pareadas):**
  - O HHI mediano praticamente dobrou entre 2018 e 2026 em Niterói (`0,2298 → 0,4411`) e São Gonçalo (`0,2228 → 0,4785`).
  - O Consenso Unânime (`3/3`) focalizou **51 seções prioritárias (1,71%)**, com HHI mediano de `0,5174` e participação mediana do líder de `66,23%`.
  - Na agregação geográfica por Zona Eleitoral (11 zonas), as **Zonas 132 (8,2%; 13 unânimes)** e **133 (7,7%; 10 unânimes)** de São Gonçalo reuniram **82,1%** dos alertas unânimes do município, contrastando com a **Zona 68 (0,8%; 0 unânimes)**.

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

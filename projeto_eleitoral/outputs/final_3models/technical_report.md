# Relatório Técnico: Resultados Eleitorais — Análise Descritiva

## 1. Escopo e resultados descritivos
- **Eleição:** 2026, 1º turno, Governador.
- **Recorte:** Niterói e São Gonçalo (RJ).
- **Seções processadas:** 3346.
- **Votos válidos:** 740269.
- **Votos em branco:** 35216.
- **Votos nulos:** 54596.
- **Seções com histórico de 2018:** 3173.
- **Seções com histórico de 2022:** 3043.
- **Seções incluídas no modelo:** 2982.
- **Outliers estatísticos sinalizados:** 150.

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
| Município | Seções | Votos válidos | Brancos | Nulos | Mediana da participação do mais votado | Mediana do HHI | Mediana da variação do HHI (2026-2022) |
|---|---:|---:|---:|---:|---:|---:|---:|
| NITERÓI | 1327 | 299485 | 12006 | 18868 | 0.5200 | 0.4400 | +0.1136 |
| SÃO GONÇALO | 2019 | 440784 | 23210 | 35728 | 0.5980 | 0.4773 | +0.0975 |

---

## 4. Comparação histórica
| Município | Seções pareadas nos 3 anos | HHI mediano 2018 | HHI mediano 2022 | HHI mediano 2026 | Δ HHI 2018-2022 | Δ HHI 2022-2026 |
|---|---:|---:|---:|---:|---:|---:|
| NITERÓI | 1135 | 0.2298 | 0.3207 | 0.4411 | +0.0867 | +0.1134 |
| SÃO GONÇALO | 1847 | 0.2228 | 0.3837 | 0.4785 | +0.1596 | +0.0974 |

As medianas históricas acima usam apenas seções pareadas nos três anos para manter a mesma base de comparação.

---

## 5. Limitações
O pareamento histórico usa somente município TSE, zona e seção; alterações de limites, numeração e quantidade de candidaturas podem reduzir a cobertura ou afetar a comparabilidade do HHI. O arquivo não fornece comparecimento/abstenção nem coordenadas confiáveis, portanto o pipeline não calcula taxa de comparecimento ou LISA. O modelo não classifica coação, compra de votos ou qualquer ilícito.

---

## 6. Considerações éticas
Concentração e outliers estatísticos são apenas descrições de resultados agregados; não demonstram irregularidade, intenção ou comportamento individual. Qualquer análise posterior deve incluir validação metodológica e revisão humana, e não deve publicar listas acusatórias nem dados pessoais.

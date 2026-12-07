# Roteiro de Apresentação em Vídeo (22 a 25 minutos)

- **Título:** Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção
- **Apresentador:** Carlos Augusto Pereira (Doutorado Profissional em Montagem Industrial — UFF)
- **Disciplina:** Inteligência Artificial: Fundamentos e Aplicações — Prof. Dr. João Felipe Mitre
- **Repositório GitHub:** https://github.com/carlospe67/integridade-eleitoral-ia/tree/master/projeto_eleitoral
- **Material de apoio:** `slides/Apresentacao_IA_Carlos_Augusto_Pereira.pptx` (19 slides) + mapa interativo HTML (`mapa_interativo_locais_reais_tse2026.html`)
- **Dica de gravação:** Não é necessário ligar a câmera (conforme instruções do professor). Grave a tela em 1080p apresentando os slides em tela cheia; ao chegar nos Slides 10 e 16, você pode alternar por 30–40 segundos para os mapas interativos no navegador (`mapa_interativo_sintetico.html` e `mapa_interativo_zonas_tse2026.html`) para dar um toque profissional à demonstração!

---

## Cronograma por Slide (Total estimado: ~23 minutos)

### Slide 1 — Capa *(00:00 – 01:00 | 1 min)*
> Olá, professor João Felipe Mitre, olá a todos. Meu nome é Carlos Augusto Pereira, sou aluno do Doutorado Profissional em Montagem Industrial da Universidade Federal Fluminense. Hoje vou apresentar o meu projeto individual da disciplina de Inteligência Artificial: *Detecção Não Supervisionada de Anomalias Estatísticas em Resultados Eleitorais Agregados por Seção*, um estudo comparativo entre três algoritmos — Isolation Forest, Local Outlier Factor (LOF) e One-Class SVM — aplicado aos dados oficiais do TSE de 2018, 2022 e 2026 para os municípios de Niterói e São Gonçalo, no Rio de Janeiro. Todo o código e os mapas interativos estão públicos no meu GitHub indicado na capa.

### Slide 2 — Agenda *(01:00 – 01:45 | 45 s)*
> A apresentação está organizada em sete blocos, seguindo exatamente a estrutura do relatório técnico: primeiro contextualizo o problema e os cuidados éticos; depois explico a origem dos dados e o pré-processamento; em seguida detalho os três modelos de IA e as métricas escolhidas; passo então para os resultados do benchmark sintético controlado, os resultados empíricos dos dados reais do TSE e a visualização geográfica por zona eleitoral; e encerro com as limitações do estudo e as conclusões.

### Slide 3 — Introdução e Contextualização *(01:45 – 03:15 | 1 min 30 s)*
> Começando pela motivação: o Tribunal Superior Eleitoral divulga abertamente os resultados por seção eleitoral, o que é excelente para a transparência democrática. Porém, quando olhamos para regiões metropolitanas populosas como Niterói e São Gonçalo, somente no 1º turno para Governador em 2026 estamos falando de 3.346 seções e mais de 740 mil votos válidos, integrando uma série histórica de três eleições: 2018, 2022 e 2026.
> Inspecionar milhares de seções manualmente não escala. A Inteligência Artificial não supervisionada entra justamente para criar uma triagem objetiva e reproduzível. Mas deixo desde já uma premissa ética fundamental: **uma anomalia estatística não é prova de crime, coação ou compra de votos**. Ela é apenas um indicador quantitativo de atipicidade para priorizar revisões técnicas humanas.

### Slide 4 — Problema Estudado e Desafios Técnicos *(03:15 – 04:45 | 1 min 30 s)*
> Do ponto de vista de engenharia de dados e aprendizado de máquina, este problema traz três desafios bem concretos.
> Primeiro, **não existe rótulo verdadeiro** nos dados do TSE dizendo qual seção teve anomalia real. Por isso, estruturei a validação em duas camadas: um benchmark sintético com anomalias injetadas conhecidas e, nos dados reais, métricas de concordância e sensibilidade entre três famílias distintas de modelos.
> Segundo, o fenômeno é **multivariado e histórico**: olhar apenas a concentração de votos em 2026 pode enganar se aquela seção já era concentrada em 2018 e 2022.
> Terceiro, existe um **trade-off clássico entre Erro Tipo I (falsos positivos)** — que desperdiçam esforço de auditoria — e **Erro Tipo II (falsos negativos)** — que deixam escapar casos atípicos. Por isso a comparação entre três paradigmas e o uso de um critério de consenso são centrais no trabalho.

### Slide 5 — Origem dos Dados e Recorte Experimental *(04:45 – 06:00 | 1 min 15 s)*
> Aqui temos o resumo das fontes. Nos dados reais, utilizamos os arquivos oficiais do Portal de Dados Abertos do TSE para o Estado do Rio de Janeiro em 2018, 2022 e 2026, filtrando 1º turno, Governador, Niterói e São Gonçalo. Em 2026 são 3.346 seções; ao cruzar com 2018 (3.173 pareadas) e 2022 (3.043 pareadas), ficamos com **2.982 seções com histórico completo nos três ciclos**, o que dá 89,1% de cobertura.
> Um detalhe importante de engenharia: o pipeline nunca substitui dados ausentes por simulação. As 364 seções sem histórico completo ficam explicitamente fora do modelo e são reportadas separadamente. Paralelamente, mantemos uma base sintética independente com 200 seções (sendo 10 anômalas injetadas) exclusivamente para o benchmark supervisionado.

### Slide 6 — Pré-Processamento e Engenharia de Atributos *(06:00 – 07:30 | 1 min 30 s)*
> Como os arquivos estaduais do TSE são grandes, a leitura foi feita em blocos de 250 mil linhas, com normalização dos nomes de municípios, verificação contra votos negativos e separação rigorosa dos códigos 95 (brancos) e 96 (nulos), mantendo apenas candidaturas nominais nos votos válidos.
> Na tabela à direita estão os quatro atributos numéricos que alimentam os modelos, sempre padronizados com `StandardScaler`:
> 1. `share_candidate`: proporção de votos válidos do candidato mais votado na seção em 2026;
> 2. `concentration_index` (HHI): o Índice Herfindahl-Hirschman, dado pela soma dos quadrados das proporções de todas as candidaturas na seção;
> 3. `delta_historico`: variação do HHI de 2022 para 2026;
> 4. `delta_historico_previo`: variação do HHI de 2018 para 2022.

### Slide 7 — Os Três Modelos Comparados e Critério de Consenso *(07:30 – 09:00 | 1 min 30 s)*
> Atendendo à boa prática de comparar múltiplos modelos de famílias diferentes, implementamos três detectores no `scikit-learn`, todos calibrados na linha de base com contaminação nominal de 5%:
> - **Isolation Forest:** baseado em 200 árvores aleatórias; isola rapidamente pontos que estão nas caudas globais da distribuição.
> - **Local Outlier Factor (LOF):** baseado em densidade local com 20 vizinhos; detecta seções cuja densidade diverge fortemente dos seus vizinhos mais próximos no espaço de atributos.
> - **One-Class SVM com kernel RBF:** ajusta uma fronteira não linear em torno da massa de dados normais.
> Além da análise individual, definimos dois níveis de consenso: **Consenso Parcial (pelo menos 2 de 3 modelos)** e **Consenso Unânime (3 de 3 modelos)**, que funciona como núcleo conservador de priorização.

### Slide 8 — Estratégia de Avaliação e Métricas *(09:00 – 10:15 | 1 min 15 s)*
> Para avaliar os modelos com rigor, dividimos as métricas em duas camadas.
> No **benchmark sintético**, onde conhecemos o gabarito, calculamos Acurácia, Precisão, Recall, F1-Score, ROC-AUC e explicitamente os **Erros Tipo I (falsos positivos)** e **Tipo II (falsos negativos)**.
> Já nos **dados reais do TSE**, onde não há gabarito, medimos a consistência entre algoritmos usando **Similaridade de Jaccard** nos conjuntos de outliers, **Correlação de postos de Spearman (ρ)** nos escores contínuos e **Análise de Sensibilidade** variando a taxa de contaminação em 1%, 3% e 5%.

### Slide 9 — Benchmark Sintético: Comparação Quantitativa *(10:15 – 11:45 | 1 min 30 s)*
> Olhando para os resultados do benchmark sintético neste gráfico, a diferença entre os três paradigmas fica muito clara.
> O **LOF** atingiu desempenho perfeito nesse cenário: F1 de 1,00, ROC-AUC de 1,00, zero falsos positivos e zero falsos negativos.
> O **Isolation Forest** veio logo atrás, com Acurácia de 0,99, F1 de 0,90 e ROC-AUC de 0,9995, errando apenas 1 falso positivo e 1 falso negativo em 200 seções.
> Já o **One-Class SVM** com parâmetros padrão teve desempenho bem inferior: Precisão de 0,31, Recall de 0,50, F1 de 0,38, com 11 erros Tipo I e 5 erros Tipo II. Isso ilustra bem por que não devemos confiar em um único detector sem validação: a fronteira RBF padrão sofre quando os próprios outliers estão presentes na amostra de ajuste.

### Slide 10 — Benchmark Sintético: Mapa Espacial *(11:45 – 13:00 | 1 min 15 s)*
> Neste mapa espacial do cenário sintético — reforçando que estas coordenadas são simuladas apenas para o experimento controlado — podemos ver exatamente como o critério de consenso se comporta. Os triângulos vermelhos são anomalias injetadas de hiperconcentração, os quadrados laranjas são saltos históricos/comparecimento, e os círculos azuis indicam o que o **Consenso ≥2/3** sinalizou.
> Ele capturou 9 das 10 anomalias com apenas 1 falso positivo, neutralizando os 11 falsos positivos que o One-Class SVM teria gerado sozinho.
> *(Opcional: abrir rapidamente `mapa_interativo_sintetico.html` no navegador por 20s para mostrar o zoom interativo.)*

### Slide 11 — Dados Reais TSE (2026): Panorama por Município *(13:00 – 14:15 | 1 min 15 s)*
> Passando agora para os dados reais oficiais do TSE de 2026: São Gonçalo concentra o maior volume eleitoral do recorte (2.019 seções e 440.784 votos válidos) contra 1.327 seções e 299.485 votos válidos em Niterói.
> Notem que São Gonçalo já apresenta concentração basal maior: a mediana da participação do candidato mais votado chega a 59,8% (HHI de 0,4773), enquanto em Niterói é de 52,0% (HHI de 0,4400). E ambos tiveram um salto positivo de cerca de +0,10 no HHI entre 2022 e 2026.

### Slide 12 — Evolução Histórica da Concentração (2018–2026) *(14:15 – 15:30 | 1 min 15 s)*
> Este boxplot mostra um achado estrutural muito interessante nas 2.982 seções pareadas nos três pleitos: o HHI mediano **praticamente dobrou em 8 anos** nos dois municípios. Em Niterói subiu de 0,2298 em 2018 para 0,4411 em 2026; em São Gonçalo, de 0,2228 para 0,4785.
> Isso reflete principalmente mudanças na oferta e competitividade das candidaturas a Governador no estado. E reforça por que o modelo olha o conjunto multivariado (nível + variações históricas): o objetivo não é sinalizar o aumento geral do estado, mas sim as caudas que fogem fortemente do padrão da própria região.

### Slide 13 — Comparação dos 3 Modelos nos Dados Reais *(15:30 – 17:00 | 1 min 30 s)*
> Aplicando os três modelos às 2.982 seções reais com histórico completo, cada algoritmo sinalizou cerca de 150 seções (5%). Mas vejam o perfil mediano de cada um:
> - O **Isolation Forest** selecionou o grupo mais extremo em concentração: HHI mediano de 0,5455 e participação mediana do candidato líder de **69,08%**.
> - Já **LOF** e **One-Class SVM** trouxeram HHI mediano em torno de 0,47–0,48, pois também sinalizam seções que destoam da densidade local mesmo sem estarem no topo absoluto do HHI.
> Quando aplicamos o **Consenso ≥2/3**, ficamos com 131 seções (4,39%); e com o **Consenso Unânime (3/3)**, reduzimos a lista para **51 seções prioritárias (1,71% da base)**, com HHI mediano de 0,5174 e participação mediana de 66,23%.

### Slide 14 — Dispersão HHI vs. Variação Histórica *(17:00 – 18:15 | 1 min 15 s)*
> Visualmente, este gráfico de dispersão deixa muito claro o papel do consenso. No eixo X temos a variação do HHI de 2022 para 2026, e no eixo Y o HHI em 2026. A grande nuvem cinza central são as 2.715 seções consideradas normais pelos três modelos. Os pontos vermelhos com borda preta são as 51 seções em **Consenso Unânime (3/3)**: elas se posicionam claramente na fronteira externa da nuvem — combinando concentração muito alta, ou quedas/saltos históricos extremos.

### Slide 15 — Concordância entre Modelos e Sensibilidade *(18:15 – 19:45 | 1 min 30 s)*
> No painel A vemos a concordância quantitativa entre os pares de modelos. Todas as correlações de Spearman nos escores contínuos são positivas e altamente significativas (p < 0,001), variando de 0,494 até 0,637. Em termos de sobreposição discreta (Jaccard), LOF e One-Class SVM compartilham 102 outliers (Jaccard = 0,518), enquanto o Isolation Forest é mais distinto nas caudas globais.
> No painel B está a análise de sensibilidade variando a contaminação de 1% para 3% e 5%: o consenso unânime cresce de forma monotônica e estável — 9, 32 e 51 seções — mostrando que o ranking é consistente e não um artefato de um único limiar arbitrário.

### Slide 16 — Mapa Geográfico por Zona Eleitoral (TSE 2026) *(19:45 – 21:30 | 1 min 45 s)*
> Este é, na minha visão, o resultado visual mais revelador do trabalho. Como o CSV do TSE não traz latitude e longitude por seção, agregamos honestamente os resultados pelas **11 zonas eleitorais** do recorte (4 em Niterói e 7 em São Gonçalo), plotando os centróides de referência geográficos no mapa à esquerda e o ranking à direita.
> A cor indica o HHI mediano da zona e o tamanho da bolha indica o percentual de seções em consenso ≥2/3.
> Vejam o contraste marcante dentro de São Gonçalo: as **Zonas 132** (8,2% em consenso, 13 seções unânimes, HHI 0,5073) e **133** (7,7% em consenso, 10 seções unânimes, HHI 0,5254) reúnem **23 das 28 seções unânimes de todo o município — ou seja, 82,1%**. Enquanto isso, zonas vizinhas no mesmo município, como a **Zona 68** (0,8% e zero unânimes) e a **Zona 87** (1,1% e 1 unânime), apresentam comportamento praticamente normal. Em Niterói, a variação é mais suave, com destaque moderado para as Zonas 72 (7,0%) e 144 (5,9%).
> *(Opcional: abrir `mapa_interativo_zonas_tse2026.html` no navegador por 30s e clicar nas bolhas das Zonas 132, 133 e 68 para mostrar os popups com os números exatos.)*

### Slide 17 — Mapa dos 272 Locais de Votação Reais Geocodificados *(21:30 – 22:45 | 1 min 15 s)*
> Indo ainda mais fundo na precisão geográfica: extraímos os 283 locais de votação oficiais presentes no CSV do TSE de 2026 (com nome da escola e endereço) e geocodificamos 100% deles via ArcGIS World Geocoder. Aqui vemos os 272 locais com série histórica completa plotados em posição real: 35 escolas em vermelho com pelo menos uma seção em consenso unânime, 47 em laranja com consenso 2/3 e 190 em azul.
> *(Demonstrar brevemente `mapa_interativo_locais_reais_tse2026.html` sobre o Google Maps, clicando em uma escola da Zona 132/133 para exibir o popup com endereço, métricas e link direto pro Google Maps.)*

### Slide 18 — Limitações do Estudo e Considerações Éticas *(22:45 – 23:45 | 1 min)*
> Antes de concluir, é essencial reforçar quatro limitações transparentes do estudo:
> 1. O pareamento histórico cobre 89,1% das seções devido a rezoneamentos e criação/extinção de seções entre 2018 e 2026;
> 2. O HHI é influenciado pela oferta de candidaturas em cada pleito;
> 3. Os arquivos de votação por seção do TSE não trazem comparecimento/abstenção nem coordenadas por seção, justificando a agregação geográfica em nível de zona;
> 4. Sob o ponto de vista ético, os resultados são estritamente exploratórios e jamais podem ser tratados como acusação ou prova de ilícito.

### Slide 19 — Conclusão, Repositório Público e Trabalhos Futuros *(23:45 – 25:00 | 1 min 15 s)*
> Em síntese, construímos um pipeline completo, modular, testado automaticamente (11/11 testes aprovados) e 100% reproduzível. A comparação entre três algoritmos mostrou no benchmark sintético a superioridade do LOF (F1 = 1,00) e do Isolation Forest (F1 = 0,90) sobre o One-Class SVM (F1 = 0,38), e demonstrou nos dados reais do TSE o valor prático do consenso unânime ao focalizar 51 seções prioritárias (1,71%), com forte concentração territorial nas Zonas 132 e 133 de São Gonçalo.
> Como trabalhos futuros, o próximo passo natural é integrar os arquivos de comparecimento e abstenção do TSE, incorporar geocodificação oficial dos locais de votação para aplicar estatística espacial local (Moran/LISA) e expandir a análise para todos os municípios do Estado do Rio de Janeiro.
> Muito obrigado pela atenção!

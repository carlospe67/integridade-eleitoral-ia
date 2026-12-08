# Roteiro revisado - apresentação didática do projeto de IA

Carlos Augusto Pereira - UFF - Inteligência Artificial: Fundamentos e Aplicações

Base: versão pública consultada do projeto em 07/12/2026. Revisão de comunicação e metodologia: os resultados numéricos publicados foram preservados, não recalculados. A execução dos testes e a procedência dos CSVs devem ser conferidas antes da entrega final.

## Orientação de gravação

São 20 slides. Reserve de 22 a 25 minutos, ajustando o ritmo após um ensaio cronometrado: o texto não garante essa duração. Explique os mecanismos com calma, aponte os eixos dos gráficos e faça pausas entre dados sintéticos e dados eleitorais. Não leia todas as células das tabelas. Os mapas são visualizações de resultados: coordenadas não fazem parte dos quatro atributos do pipeline real consultado. Prefira uma demonstração geral, sem destacar nomes de escolas como locais suspeitos. Se os mapas não abrirem, continue com as figuras estáticas. Não afirme que executou testes que ainda não conferiu.

## Slide 1 - Capa

Olá, professor João Felipe Mitre, olá a todos. Sou Carlos Augusto Pereira, do Doutorado Profissional em Montagem Industrial da UFF. Este projeto compara três métodos de aprendizagem de máquina para detectar padrões estatisticamente atípicos: Isolation Forest, Local Outlier Factor e One-Class SVM. Os dados eleitorais são o domínio de aplicação; o centro do trabalho é entender como os algoritmos funcionam, como avaliá-los e até onde podemos interpretar seus resultados. Uma seção sinalizada não é prova de irregularidade eleitoral.

## Slide 2 - Agenda e aderência à disciplina

Vamos percorrer uma sequência simples: problema, dados, indicadores, algoritmos, avaliação e resultados. O projeto se relaciona aos conteúdos de Aprendizagem de Máquina, Introdução e Avaliação de Modelos e Técnicas de Visualização e Apresentação da ementa. Não estou afirmando que os três algoritmos foram nominalmente ensinados em aula. A pergunta que orienta a apresentação é: métodos diferentes sinalizam as mesmas observações ou enxergam aspectos diferentes dos dados?

## Slide 3 - Por que estudar este problema?

Os resultados eleitorais públicos permitem trabalhar com milhares de observações sem usar dados individuais de eleitores. Na versão publicada, o recorte reúne 3.346 seções e 740.269 votos válidos em Niterói e São Gonçalo. Esses números contextualizam o tamanho da base, mas não são evidência de irregularidade. A proposta é usar essa base para estudar uma tarefa de IA: identificar combinações de indicadores que se afastam do padrão observado. O produto é exploratório, não um sistema validado de auditoria eleitoral.

## Slide 4 - Objetivo e limites

O objetivo é comparar o comportamento dos três métodos, discutindo mecanismos, parâmetros, resultados e limitações. Existe um desafio fundamental: nos dados eleitorais não há um gabarito dizendo quais seções são anômalas. Por isso separamos duas avaliações. Na simulação, sabemos quais observações foram alteradas e podemos medir acertos e erros. Nos dados eleitorais, só podemos descrever os alertas, comparar a concordância e observar o efeito dos parâmetros. Concordância não substitui um gabarito independente.

## Slide 5 - Duas bases, duas finalidades

A base sintética tem 200 observações e 10 anomalias injetadas conhecidas. Ela serve para verificar o comportamento dos algoritmos nesse experimento controlado. A base eleitoral publicada integra os pleitos de 2018, 2022 e 2026, com o recorte de Governador, primeiro turno, Niterói e São Gonçalo. Das 3.346 seções da base principal, 2.982 têm histórico completo, ou 89,1%. As demais 364 ficam fora da modelagem histórica. As duas bases não são intercambiáveis: um bom resultado na simulação não comprova eficácia nos dados eleitorais.

## Slide 6 - Transformando votos em indicadores

Cada seção é representada por quatro números. O primeiro é a proporção de votos do candidato mais votado naquela seção; ele não acompanha necessariamente a mesma pessoa entre eleições. O segundo é o HHI, que mede a concentração dos votos: somamos os quadrados das proporções de todas as candidaturas. Como exemplo didático, duas candidaturas com metade dos votos cada têm HHI de 0,50; se todos os votos forem de uma candidatura, o HHI será 1. Os outros dois atributos são as diferenças do HHI entre 2026 e 2022 e entre 2022 e 2018. Antes dos modelos, usamos StandardScaler para colocar os atributos em escalas comparáveis. O pareamento pela mesma chave administrativa não garante que o eleitorado seja o mesmo ao longo do tempo.

## Slide 7 - Três perguntas diferentes sobre os mesmos dados

O Isolation Forest pergunta: quantos cortes aleatórios são necessários para separar esta observação? Pontos fáceis de isolar recebem maior atipicidade. Foram usadas 200 árvores. O LOF pergunta: esta observação está em uma região menos densa que seus vizinhos? Aqui são usados 20 vizinhos no espaço dos indicadores, não os vizinhos geográficos. O LOF não é um algoritmo de agrupamento. A One-Class SVM pergunta: esta observação fica fora da fronteira aprendida para caracterizar os dados? Foi usado kernel RBF, nu igual a 0,05 e gamma igual a scale. Nu controla o ajuste da fronteira e não garante exatamente 5% de alertas. Os parâmetros são configurações de referência, não valores demonstrados como ótimos.

## Slide 8 - Como avaliamos?

No experimento sintético, precisão responde: entre os alertas, quantos eram alterações injetadas? Recall responde: das alterações injetadas, quantas encontramos? F1 combina precisão e recall. A ROC-AUC avalia a ordenação dos escores em relação aos rótulos conhecidos. Também contamos falsos positivos e falsos negativos; sua associação aos erros Tipo I e II pressupõe tratar a normalidade como hipótese de referência. Nos dados eleitorais, Jaccard mede a sobreposição dos conjuntos sinalizados e Spearman mede a concordância dos rankings. Essas medidas não são acurácia eleitoral. A análise de sensibilidade mostra o efeito de mudar parâmetros, não prova estabilidade.

## Slide 9 - Resultados do experimento sintético

Neste cenário publicado, o LOF apresentou F1 de 1,00, sem falsos positivos nem falsos negativos. O Isolation Forest apresentou F1 de 0,90 e ROC-AUC de 0,9995, com um falso positivo e um falso negativo. A One-Class SVM apresentou F1 de 0,38, com 11 falsos positivos e 5 falsos negativos. A conclusão correta é restrita: LOF e Isolation Forest tiveram melhor desempenho nesta simulação e nestas configurações. Não demonstramos superioridade geral. Também não isolamos experimentalmente a causa do desempenho da SVM; parâmetros, geometria do cenário e amostra de ajuste são hipóteses a investigar.

## Slide 10 - Visualizando a simulação e o consenso

Este mapa usa coordenadas simuladas e mostra onde ficaram os casos injetados e os alertas do experimento. Não representa locais reais com irregularidades. O consenso de pelo menos dois modelos encontrou 9 das 10 alterações e produziu um falso positivo. Ele funciona como votação: cada detector contribui com um voto. Pelo menos dois votos formam o consenso majoritário; três votos formam o consenso unânime. O conjunto unânime está contido no majoritário. O resultado observado na simulação não garante redução de falsos positivos nos dados eleitorais.

## Slide 11 - Panorama da base eleitoral

Antes de interpretar alertas, precisamos conhecer o conjunto de dados. A tabela publicada apresenta 1.327 seções em Niterói e 2.019 em São Gonçalo. Ela descreve a base principal, enquanto a modelagem histórica usa o subconjunto de 2.982 seções completas. Essa diferença de denominador explica por que algumas medianas mudam entre tabelas. São Gonçalo apresenta maior concentração mediana nesse recorte, mas concentração elevada pode ter explicações legítimas. Os números não identificam sua causa.

## Slide 12 - Concentração ao longo dos pleitos

Leia primeiro os eixos: os grupos representam municípios e eleições; a distribuição mostra o HHI entre seções. Nas seções pareadas, as medianas publicadas de Niterói são 0,2298, 0,3207 e 0,4411. Em São Gonçalo são 0,2228, 0,3837 e 0,4785. Observamos maior concentração, mas não demonstramos causalidade. O HHI depende da quantidade e da distribuição das candidaturas. Além disso, a mediana das diferenças por seção não precisa ser igual à diferença entre as medianas. Não devemos interpretar a mudança histórica, sozinha, como irregularidade.

## Slide 13 - Os modelos sinalizam conjuntos diferentes

Na base de 2.982 seções pareadas, os resultados publicados são 150 alertas do Isolation Forest, 150 do LOF e 149 da One-Class SVM. Essa proximidade numérica não significa que sejam as mesmas seções, nem que exatamente 5% da população seja anômala. A votação entre detectores produz 131 seções em consenso de pelo menos dois modelos e 51 em consenso unânime. É um filtro mais restritivo, não um selo de verdade. A One-Class SVM não usa o mecanismo de densidade local do LOF, mesmo quando os conjuntos sinalizados se sobrepõem.

## Slide 14 - O que o gráfico de dispersão permite ver?

No eixo horizontal está a mudança recente do HHI; no vertical, o HHI da base principal. A figura ajuda a comparar as posições dos grupos sinalizados. Porém o modelo usa quatro atributos e o gráfico mostra apenas dois. Por isso nem todo alerta precisa aparecer isolado visualmente nesta projeção. Uma observação não sinalizada significa apenas que não ultrapassou os critérios desses modelos, com esses parâmetros. Não significa que foi certificada como normal ou regular.

## Slide 15 - Concordância e sensibilidade não são validação

O Jaccard compara conjuntos: LOF e One-Class SVM compartilham 102 alertas, com Jaccard de 0,518 na versão publicada. Spearman compara a ordenação dos escores, com correlações publicadas entre 0,494 e 0,637. Uma correlação positiva não prova correção dos alertas. Ao variar a configuração nominal de 1%, 3% e 5%, os consensos unânimes publicados são 9, 32 e 51 seções. Isso documenta sensibilidade dos resultados aos parâmetros; não demonstra que o ranking seja estável. Para investigar estabilidade seriam necessários, por exemplo, reamostragem e comparação dos mesmos top-k.

## Slide 16 - Distribuição por zona eleitoral

O mapa agrega as observações pelas 11 zonas eleitorais do recorte. Os pontos do mapa por zona são posições de referência, não limites oficiais nem posições exatas de todas as seções. As Zonas 132 e 133 concentram 23 das 28 seções em consenso unânime de São Gonçalo, ou 82,1%, conforme a versão publicada. Esse é um resultado descritivo condicionado aos atributos e ao ajuste global. Diferenças legítimas entre zonas também podem influenciar os alertas. Não concluímos que esses territórios tenham mais irregularidades.

## Slide 17 - Locais de votação geocodificados

O projeto registra 283 locais geocodificados, dos quais 272 têm seções com histórico completo. Há 35 locais com pelo menos uma seção em consenso unânime, 47 com consenso de exatamente dois modelos e 190 sem consenso majoritário. Um local pode reunir várias seções. A obtenção de coordenadas para todos os endereços não comprova que todas as posições estejam corretas: geocodificação também tem incerteza. O mapa apenas localiza os resultados; não valida os modelos. Na demonstração, vou mostrar sua navegação geral, sem identificar escolas como suspeitas.

## Slide 18 - Limitações e possibilidades de melhoria

As principais limitações são ausência de rótulos eleitorais independentes, uma única simulação publicada, parâmetros de referência sem busca de melhor configuração, dependência do HHI da oferta de candidaturas, possíveis mudanças de composição das seções e incerteza da geocodificação. Os algoritmos também foram ajustados globalmente; não controlam automaticamente diferenças entre municípios e zonas. Como continuação, proponho múltiplas sementes, cenários sintéticos variados, avaliação de estabilidade e comparação de ajustes por território. Nada disso deve ser narrado como já executado.

## Slide 19 - Conclusão

O principal aprendizado é que três algoritmos podem observar os mesmos dados por mecanismos diferentes e produzir conjuntos distintos de alertas. O benchmark sintético permite medir erros conhecidos no cenário construído. Nos dados eleitorais, os resultados permanecem exploratórios e o consenso é somente uma regra de seleção. O projeto se conecta à ementa pelo estudo de aprendizagem de máquina, avaliação de modelos e visualização. O código e os entregáveis estão no repositório indicado, com link direto para o mapa interativo. Como continuidade, proponho ampliar os cenários de teste e avaliar a estabilidade dos métodos.

## Slide 20 - Demonstração do Mapa Interativo (HTML / Google Maps)

Para encerrar, deixo esta visão do mapa interativo em HTML publicado no repositório. Nele podemos navegar sobre as camadas do Google Maps, alternando entre visualização de ruas e satélite, e filtrar os 272 locais de votação reais com histórico completo por nível de consenso: sem consenso majoritário em azul, consenso parcial de dois modelos em laranja e consenso unânime dos três modelos em vermelho. Ao clicar em qualquer marcador, o painel exibe o endereço oficial do TSE, a quantidade de seções pareadas, o HHI mediano, a participação do candidato mais votado, a variação histórica e um link direto para abrir o ponto no Google Maps. Reforço mais uma vez que esta ferramenta serve apenas para visualizar espacialmente os resultados exploratórios dos algoritmos, sem atribuir irregularidades a qualquer escola ou território. O resultado mais importante da disciplina é compreender o que cada algoritmo mede - e o que ele não permite concluir. Muito obrigado pela atenção.

## Checklist antes de gravar

1. Confirmar fonte, cargo, turno e ano dentro dos CSVs, não apenas pelo nome do arquivo.
2. Confirmar o resultado atual de pytest e atualizar o registro de entrega.
3. Abrir o PPTX e verificar se as figuras preservadas e as notas correspondem ao roteiro.
4. Ensaiar e cronometrar; evitar ler tabelas inteiras.
5. Manter o aviso de interpretação exploratória junto aos mapas.
6. Se mostrar uma execução, separar claramente o que foi executado ao vivo do que é resultado previamente publicado.

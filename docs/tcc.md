**UNIVERSIDADE ESTADUAL DE GOIÁS**

Programa de Pós-Graduação

**Monitoramento de Comportamento de Bovinos em Confinamento por**

**Identificação Dorsal, Rastreamento Multi-Objeto e Classificação**

**de Sequências de Vídeo com Câmeras Fixas**

*Behavior Monitoring of Confined Cattle via Dorsal Identification,*

*Multi-Object Tracking and Video-Sequence Classification*

*with Fixed Cameras*

**Paulo Renato Baliza Silva**

Goiânia — GO, 2026

## 1. Introdução e Justificativa

O monitoramento individual de bovinos em ambientes de confinamento é um problema central da pecuária de precisão. Sistemas tradicionais de identificação recorrem a dispositivos físicos — brincos eletrônicos (RFID), microchips subcutâneos ou tatuagens — que implicam manejo invasivo, geram estresse animal e estão sujeitos a falhas mecânicas como perda ou dano da marca. A visão computacional oferece uma via não invasiva, capaz de reconhecer animais e inferir seu comportamento de forma contínua e remota a partir de características visuais intrínsecas, como o padrão dorsal de pelagem e a dinâmica de movimento de cada indivíduo.

Este trabalho propõe um sistema de monitoramento comportamental para galpões de confinamento baseado em um pipeline de quatro etapas encadeadas. Primeiro, um módulo de identificação biométrica dorsal opera como gatilho de inicialização: ao detectar um animal em qualquer frame com grau de confiança acima de um limiar pré-definido (ponto de partida de 90%), o sistema aciona um módulo de rastreamento multi-objeto (MOT), que assume a responsabilidade de manter a identidade daquele animal ao longo dos frames subsequentes, independentemente de mudanças de pose, oclusão parcial ou deslocamento dentro do campo de visão da câmera. Terceiro, o tracker entrega uma sequência de N bounding boxes (BBs) consecutivos — um tracklet — que delimita a posição do animal ao longo de uma janela temporal. Quarto, essa sequência de BBs alimenta um classificador de comportamento baseado em modelagem temporal, que infere o estado comportamental do animal (alimentação, ruminação, repouso, locomoção, socialização, entre outros) a partir da dinâmica da sequência, e não de um frame isolado.

Diferentemente de propostas anteriores deste mesmo programa de pesquisa que exploraram câmeras PTZ em varredura panorâmica, o presente trabalho adota câmeras fixas, instaladas em posição elevada e inclinadas para o interior de um galpão de confinamento de 40×15 metros com pé-direito de aproximadamente 4 metros. A adoção de câmeras fixas, em vez de PTZ, elimina a necessidade de controle mecânico em tempo real e simplifica a predição de trajetória pelo filtro de Kalman utilizado pelos trackers multi-objeto, uma vez que a geometria da cena permanece estável entre frames. A inclinação das câmeras permite cobrir uma área maior por câmera do que a instalação em nadir, que nesse pé-direito exigiria dezenas de câmeras para cobrir o galpão. O número, a posição e a inclinação das câmeras não são premissas fixadas a priori: constituem um dos objetos de investigação deste trabalho, definidos por otimização (algoritmo genético) com base em critérios de cobertura da área útil, obstáculos físicos (como ventiladores de teto) e viabilidade de custo e infraestrutura. A associação de identidades entre câmeras por homografia (gêmeo digital do galpão) e o uso de uma plataforma móvel em trilhos ficam como extensões para trabalhos futuros, de modo que o escopo se concentre nos fundamentos: coletar, anotar e treinar os modelos de identificação e de comportamento com câmeras fixas.

O papel da identificação dorsal como gatilho de instância única — em vez de reconhecimento contínuo a cada frame — é uma escolha de arquitetura com respaldo direto na literatura: sistemas de tracking-by-classification (Wang et al., 2026) e de ancoragem periódica de identidade por reconhecimento facial ou por Re-ID (Han et al., 2025; Odo et al., 2025) demonstram que a reancoragem biométrica intermitente, combinada a um tracker robusto, é suficiente para preservar identidades ao longo de sessões de monitoramento de horas ou dias, sem o custo computacional de rodar o modelo de identificação em cada frame. Essa arquitetura de gatilho de alta confiança seguido de rastreamento contínuo e classificação por sequência é o núcleo metodológico deste TCC e orienta tanto a revisão de trabalhos correlatos (Seção 4) quanto o desenho experimental (Capítulo 6) apresentados a seguir.

O produto final deste trabalho será um sistema funcional de monitoramento comportamental, avaliado empiricamente em condições reais de campo, acompanhado de um dataset anotado que combina identidade biométrica individual, trajetórias de rastreamento e rótulos comportamentais temporais — uma combinação de dados ainda escassa na literatura, especialmente para rebanhos holandeses mantidos em confinamento sob condições tropicais brasileiras, contexto pouco representado nos benchmarks públicos hoje disponíveis, construídos majoritariamente em fazendas de clima temperado na Europa e na América do Norte.

## 2. Questões de Pesquisa

Este trabalho é orientado pelas seguintes questões de pesquisa:

- Um limiar de confiança de identificação dorsal em torno de 90%, operando como gatilho de inicialização do tracker, é suficiente para garantir a correta atribuição de identidade ao longo de sessões de rastreamento contínuo em um galpão de confinamento com múltiplos bovinos?

- Qual a configuração de rastreamento multi-objeto (tracker, política de reancoragem por Re-ID, tratamento de oclusão) mais adequada para preservar a identidade de um animal-alvo ao longo de horas de monitoramento com a rede de câmeras fixas definida para o galpão?

- Qual o tamanho de janela (N) e a estratégia de amostragem da sequência de bounding boxes extraída pelo tracker que melhor equilibram acurácia de classificação comportamental e custo computacional para inferência em tempo quase real?

- Em que medida a arquitetura de classificação comportamental por sequência de BBs (em vez de frame único) melhora a acurácia de reconhecimento de comportamentos de duração longa e assinatura visual sutil, como ruminação e repouso, em relação a abordagens de classificação por frame isolado?

- Qual o número, a posição e a inclinação de câmeras fixas necessários para cobrir a área útil de um galpão de 40×15 m (pé-direito de aproximadamente 4 m), considerando obstáculos físicos como ventiladores de teto, de modo a viabilizar a identificação individual e a classificação de comportamento?

## 3. Objetivos

### 3.1 Objetivo Geral

Desenvolver e avaliar um sistema de monitoramento de comportamento de bovinos em galpão de confinamento, baseado em um pipeline de identificação biométrica dorsal como gatilho de rastreamento, rastreamento multi-objeto contínuo por câmeras fixas em rede e classificação comportamental a partir de sequências de bounding boxes, mensurando a viabilidade e o desempenho de cada etapa em condições reais de campo.

### 3.2 Objetivos Específicos

- Gatilho de identificação: Selecionar, adaptar e avaliar um modelo de identificação biométrica dorsal capaz de operar como gatilho de instância única, calibrando experimentalmente o limiar de confiança mínimo (ponto de partida de 90%) para inicialização do tracker.

- Rastreamento: Implementar e avaliar um módulo de rastreamento multi-objeto (tracking-by-detection) para manutenção contínua de identidade de bovinos individuais, incorporando reancoragem periódica por Re-ID dorsal para mitigar deriva de identidade em sessões longas.

- Sequência de BBs: Definir o design da janela de entrada do classificador comportamental — tamanho N de frames, resolução dos crops e estratégia de amostragem (janela deslizante) — com base em valores de referência da literatura e validação experimental.

- Classificação comportamental: Implementar e avaliar um modelo de classificação de comportamento a partir da sequência de bounding boxes, comparando arquiteturas de referência (CNN-recorrente e/ou Transformer de vídeo) sobre os comportamentos de interesse do rebanho monitorado.

- Posicionamento das câmeras: Determinar, por otimização (algoritmo genético adaptado de Sourav e Peschel, 2022), o número, a posição e a inclinação de câmeras fixas que maximizem a cobertura da área útil do galpão, considerando obstáculos físicos (como ventiladores de teto) e zonas funcionais prioritárias (comedouro, bebedouro, área de descanso).

- Dataset: Coletar, anotar e disponibilizar um dataset de campo combinando identidade biométrica, trajetórias de rastreamento e rótulos comportamentais temporais, contribuindo para a lacuna identificada na literatura quanto à integração desses três eixos de anotação.

## 4. Trabalhos Correlatos

A revisão de literatura deste capítulo está organizada em seis eixos temáticos que correspondem diretamente às etapas do pipeline proposto: identificação dorsal como gatilho (4.1), rastreamento contínuo em galpão (4.2), sequência de bounding boxes como entrada do classificador (4.3), classificação de comportamento por sequência de vídeo (4.4), cobertura por câmeras fixas em rede (4.5) e datasets públicos disponíveis para benchmarking e treinamento (4.6). A seção 4.7 sintetiza os achados de cada eixo em relação ao pipeline proposto neste trabalho.

### 4.1 Identificação Biométrica Dorsal como Gatilho do Pipeline

A identificação individual de bovinos a partir da vista dorsal (top-down ou back-view) é a abordagem mais consolidada para sistemas de reconhecimento não invasivo em galpões de confinamento com câmeras fixas posicionadas acima dos animais. A perspectiva superior expõe o dorso — região de alta estabilidade morfológica e de padrão de pelagem — com menor variação de pose do que vistas laterais ou frontais, tornando-a especialmente adequada para câmeras fixas instaladas no teto ou em estruturas elevadas do galpão.

No pipeline proposto neste trabalho, a identificação dorsal opera como gatilho de inicialização do rastreamento: ao detectar um animal em qualquer frame com grau de confiança acima de um limiar pré-definido (ex.: 90%), o sistema extrai o bounding box correspondente e o entrega ao módulo de tracking, que assume a responsabilidade de manter a identidade daquele animal nos frames seguintes, independentemente da pose assumida. Esse papel de gatilho de instância única — ou ancoragem periódica de identidade — diferencia o uso do reconhecimento dorsal proposto aqui dos sistemas de câmera fixa que dependem de identificação contínua a cada frame.

Neste trabalho, as câmeras são fixas e inclinadas — e não em nadir —, de modo que o animal é visto em vista superior oblíqua, com o dorso e parte do flanco visíveis. Isso aumenta a variação de pose e a oclusão em relação ao top-down puro, e a acurácia de identificação passa a depender da inclinação das câmeras, parâmetro tratado na Fase 0 (Capítulo 6). Há suporte na literatura para identificação a partir de visões anguladas de teto: Yu et al. (2024) reportam acurácia de cerca de 96% com três câmeras de teto anguladas e mostram que adicionar câmeras melhora a identificação.

***4.1.1 Fundamentos e Evolução da Identificação Dorsal***

O trabalho pioneiro de Andrew et al. (2016) estabeleceu a viabilidade da identificação dorsal automática em condições reais de fazenda. Utilizando imagens RGB-D top-down e descritores locais ASIFT selecionados por SVM com kernel RBF, o sistema alcançou 97% de acurácia em aproximadamente 86.000 comparações de pares de imagens cobrindo um rebanho de 40 vacas Holstein-Friesian em ambiente real de fazenda. Um aspecto central do trabalho é sua operação sobre frames individuais estáticos — sem dependência de sequências temporais —, validando conceitualmente o uso da identificação dorsal como gatilho de instância única. O método, contudo, depende de padrões de pelagem individualmente distintos, o que limita sua aplicação a raças com marcações bem definidas como a Holstein-Friesian.

Xiao et al. (2022) avançaram nessa direção com segmentação dorsal aprendida: uma Mask R-CNN aprimorada extrai características de forma do dorso selecionadas pelo critério de Fisher, classificadas por SVM, alcançando 98,67% de acurácia em 48 vacas em galpão free-stall não controlado. O resultado é notável por superar a correspondência de padrões de pelagem em cenários com posições variadas — condição típica do ambiente de confinamento. Ferreira et al. (2022) estendem a abordagem dorsal para bezerros, demonstrando que a superfície dorsal é biometricamente estável o suficiente para identificação individual mesmo em animais jovens, com implicações para o monitoramento longitudinal de rebanhos desde as primeiras semanas de vida.

***4.1.2 Aprendizado de Métrica e Reconhecimento Open-Set***

A literatura mais recente migrou dos métodos de correspondência de características para embeddings de aprendizado de métrica (metric learning), que oferecem reconhecimento open-set — novos animais são cadastrados por imagens de referência sem necessidade de retreinamento. Esse paradigma é essencial para sistemas de campo, onde o rebanho muda ao longo do tempo com a entrada e saída de animais.

Wang et al. (2023) apresentam o ShuffleNet-Triplet, modelo leve treinado com perda triplet para Re-ID dorsal open-set, alcançando CMC-1 de 94,12% e mAP de 73,30% para novos indivíduos sem retreinamento. Wang et al. (2024a) propõem o ResSTN, com transformação de características espaciais e atenção, alcançando 94,58% de acurácia open-set sob variações de orientação, iluminação complexa e oclusão parcial. Wang et al. (2024b) apresentam o LightCowsNet, modelo ultra-leve (4,06 MB) baseado em ShuffleNet, com 94,26% de acurácia e requisitos mínimos de hardware — relevante para implantação embarcada no galpão.

Sharma et al. (2024, 2025) apresentam a abordagem mais robusta à diversidade de raças: em vez de padrões de pelagem, utilizam mapas de profundidade (depth maps) de câmeras 3D para capturar morfologia corporal via ResNet e PointNet, alcançando até 99,97% de acurácia k-NN em 99 vacas do dataset CowDepth2023 (21.490 pares RGB-D). Esse método é breed-agnostic — independente da raça —, eliminando a dependência de marcações de pelagem que limita os métodos clássicos em raças de coloração uniforme. Perneel et al. (2025) complementam demonstrando que incorporar metadados de orientação corporal e comportamento aos embeddings eleva a rank-1 accuracy de 0,822 para 0,894 — redução de 40% no erro —, evidenciando que o contexto postural melhora a identificação mesmo em frames isolados.

Gao et al. (2021) e Yu et al. (2024) exploram a auto-supervisão para reduzir a dependência de anotações manuais: o sistema de Yu et al. alcança mais de 96% de acurácia de identificação por frame único a partir de 101.329 imagens de 90 vacas em múltiplas câmeras, demonstrando que sistemas de Re-ID dorsal auto-supervisionados podem escalar para rebanhos maiores sem anotação exaustiva. Dubourvieux et al. (2023) abordam a adaptação de domínio não supervisionada entre fazendas, identificando a generalização cross-farm como o principal problema em aberto — um aspecto crítico para sistemas que precisam funcionar em diferentes propriedades sem retreinamento completo.

Uma abordagem alternativa às duas famílias anteriores — correspondência de padrões de pelagem e embeddings de aprendizado de métrica sobre a imagem completa — é a identificação por keypoints anatômicos, que dispensa dependência de padrão de pelagem e é, por isso, especialmente relevante quando a distinção visual entre indivíduos é sutil. Menezes et al. (2025) treinaram um modelo de estimativa de pose (stacked hourglass) para detectar 10 pontos anatômicos no dorso de vacas Holstein — quadris, ísquios, base da cauda, região sacral, dorso, vértebras cervicais, pescoço e cabeça —, calculando 19 distâncias euclidianas entre pares de keypoints como vetor de características de entrada para uma rede neural siamesa (SNN) com perda triplet. Em cenário closed-set, o método alcançou acurácia de 96,3% quando as predições de múltiplos frames foram agregadas por voto de maioria, e demonstrou que 18 imagens por animal já são suficientes para acurácia superior a 80% — valor bem abaixo dos 60 ou mais exigidos para generalização cross-farm em métodos de embedding de imagem completa (Seção 4.1.4). Em cenário open-set, com 20% do rebanho tratado como animais novos, o modelo alcançou acurácia de 72,5%, precisão de 100% e F1-score de 84,1%, usando um limiar de similaridade (0,42, calibrado pelo índice de Youden) para distinguir animais já cadastrados de novos indivíduos — estratégia diretamente análoga ao mecanismo de limiar de confiança proposto como gatilho neste TCC (Seção 4.1.3). Os autores também avaliaram a robustez do modelo a variações morfológicas simulando crescimento corporal (perturbações de 2% a 9% nas distâncias), observando queda acentuada de desempenho acima de 2% de perturbação — achado relevante para o planejamento da frequência de recadastramento de animais em crescimento no rebanho monitorado por este trabalho, composto por vacas Holstein.

***4.1.3 Limiar de Confiança como Mecanismo de Gatilho***

Um aspecto metodológico central do pipeline proposto — e pouco sistematizado na literatura — é o uso de um limiar de confiança mínimo do modelo de identificação como condição de disparo do tracker. A literatura de rastreamento bovino oferece referências concretas sobre valores utilizados na prática: Fuentes et al. (2023) reportam IoU de 0,75 e confiança de 0,60 como limiares de rastreamento em sistema multi-câmera de galpão, com track age de 5.000 frames para preservar IDs durante desaparecimentos temporários e janela de reaparecimento de 15 frames para recuperação de trajetória. Wang et al. (2026) e Mon et al. (2024) utilizam votação por maioria sobre predições por frame para estabilizar a identidade atribuída, reduzindo comutações causadas por variações temporárias de iluminação, sujeira ou ângulo.

Kyaw et al. (2025) utilizam IoU acumulado sobre os n frames anteriores antes de atribuir um novo ID local, e limiar de distância em nuvem de pontos para separar animais conhecidos de novos — abordagem que transfere o conceito de confiança mínima para o espaço 3D. Mg et al. (2024) utilizam IoU acima de limiar para restaurar IDs ocluídos após re-detecção. A literatura é consistente em um ponto: não existe um único limiar de confiança que generalize entre sistemas e fazendas — o valor ótimo depende do detector, do modelo de Re-ID, das características do ambiente e do nível de tolerância a falsos positivos de identidade. O limiar de 90% adotado como ponto de partida neste trabalho está alinhado com os valores relatados nos sistemas com melhor desempenho de precisão de identificação, sendo prevista calibração experimental durante as sessões de coleta de campo.

***4.1.4 Limitações e Desafios em Aberto***

Quatro limitações recorrentes são identificadas na literatura de identificação dorsal. Primeira, a variação de pose: Perneel et al. (2025) documentaram que diferentes orientações expõem diferentes regiões do corpo e que padrões de flanco esquerdo e direito podem diferir significativamente, sendo a variação de pose o principal modo de falha em sistemas baseados em pelagem. Segunda, condições adversas de iluminação e oclusão: Qi et al. (2025) demonstram que baixa luminosidade, oclusão e ângulos corporais extremos ainda degradam a extração de padrões e aumentam a taxa de erros de identificação. Terceira, a generalização cross-farm: Bošnjak et al. (2025) mostram que sistemas com acurácia superior a 90% na mesma fazenda caem abaixo de 63% em fazendas distintas, necessitando de 60 ou mais imagens de referência por animal para generalização — resultado que reforça a necessidade de protocolo de cadastro cuidadoso no sistema proposto. Quarta, a identificação few-shot: Ramesh et al. (2023) demonstraram que sistemas com apenas um exemplo por animal alcançam apenas 60% de acurácia em vídeo para quase 150 Holsteins, enquanto acurácia superior a 90% requer 10 ou mais imagens de referência por animal na mesma fazenda.

Quinta, a degradação por mudança morfológica de longo prazo — a limitação mais diretamente relevante para o monitoramento contínuo proposto neste TCC. Zhang et al. (2025) construíram o BECA, dataset de identificação dorsal de bovinos de corte com um subconjunto (BECA-L) de 103 animais rastreados por até cinco meses contínuos em galpão real, e observaram queda de acurácia de re-identificação justamente no curral com maior duração de coleta, atribuída a mudanças morfológicas acumuladas ao longo do período — resultado que confirma, com dado de campo real de longo prazo, o que Menezes et al. (2025) e Sharma et al. (2024, 2025) já haviam sinalizado por simulação de perturbação corporal (Seção 4.1.2). Os autores também introduzem bounding boxes orientadas (OBB), alinhadas à cabeça e à cauda do animal, para reduzir a interferência de animais vizinhos na identificação dorsal durante aglomeração — problema relevante para o galpão de confinamento deste trabalho, onde múltiplos animais podem se sobrepor junto a comedouros e bebedouros.

**Tabela 1 — Síntese dos principais métodos de identificação dorsal por frame único.**

| **Referência**             | **Método**                       | **Configuração**                   | **Resultado Principal**       | **Observação Chave**                            |
|----------------------------|----------------------------------|------------------------------------|-------------------------------|-------------------------------------------------|
| Andrew et al. (2016)       | ASIFT + SVM (RGB-D)              | Closed-set, 40 vacas               | 97% (86k comparações)         | Frame único; pelagem Holstein                   |
| Xiao et al. (2022)         | Mask R-CNN + SVM                 | Closed-set, 48 vacas               | 98,67%                        | Forma dorsal; galpão livre                      |
| Ferreira et al. (2022)     | Superfície dorsal 3D             | Bezerros                           | Robusto por semanas           | Válido para animais jovens                      |
| Wang et al. (2023)         | ShuffleNet-Triplet               | Open-set, novos animais            | CMC-1 94,12% / mAP 73,30%     | Leve; sem retreinamento                         |
| Wang et al. (2024a)        | ResSTN + metric learning         | Open-set                           | 94,58%                        | Pose e oclusão variadas                         |
| Wang et al. (2024b)        | LightCowsNet                     | Open-set, 4,06 MB                  | 94,26%                        | Ultra-leve; embarcado                           |
| Sharma et al. (2024, 2025) | ResNet/PointNet (depth)          | Open-set, 99 vacas                 | Até 99,97% k-NN               | Breed-agnostic; CowDepth2023                    |
| Yu et al. (2024)           | Auto-supervisão multi-câmera     | 90 vacas, 101k imgs                | \> 96% por frame único        | Sem anotação manual extensiva                   |
| Perneel et al. (2025)      | Embedding + metadados de pose    | Open-set, \> 11k segmentos         | Rank-1 0,894 (+0,072)         | Orientação como entrada auxiliar                |
| Dubourvieux et al. (2023)  | Adaptação de domínio             | Cross-farm                         | Limitada sem adaptação        | Generalização entre fazendas                    |
| Bošnjak et al. (2025)      | Avaliação cross-farm             | Cross-farm                         | \< 63% sem adaptação          | Requer 60+ refs. por animal                     |
| Ramesh et al. (2023)       | Keypoint alignment (eidetic)     | 1 exemplo/vaca, 150 vacas          | \> 60% em vídeo               | Few-shot ainda fraco                            |
| Menezes et al. (2025)      | Keypoints (10 pts) + SNN triplet | Closed/open-set, 41 vacas Holstein | 96,3% closed / 72,5% open     | 18 imgs/vaca bastam; independe de pelagem       |
| Zhang et al. (2025)        | OSNet + OBB, dorsal              | 103 bovinos, até 5 meses           | Queda por mudança morfológica | BECA-L; maior horizonte de longo prazo revisado |

### 4.2 Rastreamento Contínuo de Bovinos Individuais em Galpão

O rastreamento contínuo de um animal individual em um galpão com múltiplos bovinos é o elo central do pipeline proposto neste trabalho: uma vez que o modelo de identificação dorsal ancora a identidade de um animal-alvo com confiança acima do limiar estabelecido, um algoritmo de rastreamento multi-objeto (MOT) assume a responsabilidade de manter aquela identidade ao longo dos frames subsequentes, independentemente das mudanças de pose, posição, oclusão parcial ou ângulo de câmera. A literatura recente demonstra que essa tarefa — aparentemente simples quando o animal está isolado e visível — se torna substancialmente mais difícil em ambientes de confinamento com animais agrupados, movimentação não linear e saídas e retornos ao campo de visão da câmera.

***4.2.1 Paradigma Tracking-by-Detection e os Trackers Dominantes***

O paradigma dominante na literatura de rastreamento bovino em galpão é o tracking-by-detection: um detector de objetos (tipicamente da família YOLO) localiza todos os animais em cada frame, e um algoritmo de associação vincula as detecções entre frames consecutivos para formar trajetórias com IDs persistentes. Noe et al. (2023) realizaram a comparação mais abrangente de trackers disponíveis em contexto bovino, avaliando DeepSORT, ByteTrack, StrongSORT e OC-SORT sobre o mesmo conjunto de dados — resultado que evidencia não haver um tracker universalmente superior, dependendo a escolha das características do ambiente.

O DeepSORT é o tracker mais amplamente utilizado em galpões bovinos na literatura recente. Sua arquitetura combina predição de trajetória por filtro de Kalman com correspondência húngara (Hungarian matching) e características de aparência (Re-ID features) para manter identidades através de mudanças de pose e oclusão parcial. Sim et al. (2025) propõem versões aprimoradas de DeepSORT e StrongSORT com otimizações específicas para bovinos — detector melhorado, estado do Kalman adaptado e ajuste fino das features de Re-ID —, alcançando HOTA de 78,64%, MOTA de 90,29% e IDF1 de 91,41% em rastreamento multi-bovino. Guo et al. (2023) combinam YOLOv5s com atenção convolucional e DeepSORT com backbone ViT para Re-ID, reduzindo trocas de identidade em 50% (IDF1 88,5%, MOTA 84,4%) em dataset comercial de fazenda.

O ByteTrack ganhou adoção por sua velocidade e resiliência a detecções perdidas: em vez de descartar detecções de baixa confiança, associa-as às trajetórias existentes por IoU antes de decidir se são novas instâncias, reduzindo perdas de rastreamento em oclusões rápidas. Zheng et al. (2023) introduziram o YOLO-BYTE, adaptação do ByteTrack com modificações específicas para o filtro de Kalman de bovinos, obtendo ganhos de +4,4% em HOTA, +6,1% em MOTA, +3,8% em IDF1 e redução de 37,5% em trocas de identidade sobre o ByteTrack original em dataset de vacas leiteiras. Wu et al. (2026) apresentam o MTW-BYTE, variante do ByteTrack com buffer dinâmico e re-detecção explícita para galpões free-style, alcançando HOTA +1,1%, MOTA +3,6%, IDF1 +1,9% a 43,11 FPS — desempenho compatível com implantação em hardware de borda.

***4.2.2 O Problema Central: Trocas de Identidade sob Oclusão***

A troca de identidade (ID switch) é o modo de falha dominante em rastreamento bovino, ocorrendo principalmente quando animais se sobrepõem, desaparecem temporariamente e reaparecem em posições ou poses diferentes. Tong et al. (2024) identificaram que variações de pose, escala e iluminação desestabilizam diretamente a correspondência entre detecções, e que métodos de associação baseados apenas em IoU são insuficientes para ambientes de confinamento com animais visualmente similares. Fuentes et al. (2023) documentaram que, mesmo com câmeras múltiplas, animais que se ocluem mutuamente representam o principal desafio para a manutenção de identidade ao longo de sequências de monitoramento.

O benchmark 8-Calves de Fang et al. (2025) fornece evidência quantitativa da magnitude do problema: trackers avaliados nesse dataset alcançaram MOTA acima de 0,92 — indicando boa detecção — mas IDF1 em torno de 0,27, evidenciando falha severa de preservação de identidade em cenas com oclusão intensa. Esse desacoplamento entre acurácia de detecção e acurácia de identidade é uma característica estrutural do problema em galpões de confinamento e justifica a necessidade de mecanismos específicos de recuperação de identidade.

Duas estratégias demonstraram eficácia consistente para redução de ID switches em bovinos. A primeira é o refinamento da lógica de associação: o YOLO-BoT de Tong et al. (2024) substituiu o IoU padrão pelo DIoU (que penaliza distância entre centros), adicionou redefinição de confiança e atualizações de trajetória virtual, reduzindo ID switches em 30,9%. O YSD-BPTrack de Hao et al. (2025) adiciona re-correspondência com predições estendidas para rastreamentos perdidos sob oclusão, reduzindo IDSw em 88,9%. O algoritmo customizado de Mg et al. (2024) utiliza análise de sobreposição e reatribuição de IDs após recuperação de oclusão, alcançando 99% de rastreamento correto em currais densos.

***4.2.3 Re-Identificação como Âncora de Identidade em Rastreamento de Longa Duração***

O rastreamento de curta duração — segundos a poucos minutos — é razoavelmente resolvido pelos trackers atuais. O verdadeiro desafio, diretamente relevante para o monitoramento comportamental proposto neste TCC, é a preservação de identidade ao longo de horas ou dias. Wang et al. (2022) foram pioneiros ao demonstrar que sistemas de Re-ID guiada são necessários para rastreamento de longa duração em galpões com animais agrupados: seu sistema alcançou MOTA de 88% em clipes curtos, mas o desempenho de rastreamento por indivíduo caiu para 16,78% em um vídeo de 85 minutos — evidência de que associação por IoU ou aparência de curto prazo não é suficiente para monitoramento contínuo.

A abordagem mais robusta identificada na literatura para rastreamento de longa duração combina tracking convencional com ancoragem periódica de identidade por um segundo cue biométrico. Wang et al. (2026) propõem um sistema de tracking-by-classification para monitoramento contínuo de bovinos individuais em galpão free-stall: em vez de depender exclusivamente de associação de detecções, o sistema reclassifica periodicamente o animal rastreado por seu modelo de identidade, corrigindo derivação de ID acumulada ao longo do tempo. Avaliado em 13 vacas em galpão real, alcançou IDF1 de 0,946, HOTA de 0,929 e MOTA de 0,894 — os melhores resultados comparativos contra DeepSORT, ByteTrack e TrackFormer nesse contexto.

Esse paradigma de ancoragem periódica por Re-ID é conceitualmente o mesmo que o proposto neste TCC: o modelo de identificação dorsal não é acionado apenas no primeiro frame, mas também periodicamente — ou sempre que o tracker reportar baixa confiança de associação — para reancorar a identidade do animal rastreado. Odo et al. (2025) demonstraram a eficácia desse princípio com um sistema ViT de Re-ID para bovinos em fazendas múltiplas: integrado ao tracker, as features de Re-ID reduziram trocas de identidade quando identidades eram perdidas durante rastreamento. Han et al. (2025) implementam ancoragem por reconhecimento facial periódico em sistema multi-câmera com trajetórias BEV, preservando identidades ao longo de mais de 600.000 imagens de cinco câmeras sincronizadas.

***4.2.4 Frameworks de Pose e Rastreamento para Múltiplos Animais***

Dois frameworks de rastreamento multi-animal com estimativa de pose são relevantes como referências metodológicas. O DeepLabCut (Lauer et al., 2022), com 497 citações, adicionou estimativa de pose multi-animal, montagem de instâncias, rastreamento e predição de identidade em sequências com animais visualmente similares — demonstrando que a integração de pose e identidade melhora o rastreamento em condições de oclusão. O SLEAP (Pereira et al., 2022), com 679 citações, é um sistema de rastreamento multi-animal com estimativa de pose que integra modelos de movimento e aparência, operando em alta velocidade incluindo rastreamento end-to-end com baixa latência.

Perneel et al. (2025) demonstraram aplicação direta em bovinos: estimativa de pose com filtro de Kalman adaptativo melhora a consistência temporal dos keypoints de vacas e mantém robustez razoável de dia para noite. Psota et al. (2020) implementaram tracker baseado em keypoints para suínos em grupo — estimando orientação ombro-cauda e detectando marcadores auriculares — com precisão e recall médios acima de 0,9 em ambientes, idades, níveis de atividade e condições de iluminação variadas, incluindo interpolação para cobrir detecções perdidas por oclusão ou poses difíceis.

***4.2.5 Desafios em Aberto e Posicionamento do Trabalho Proposto***

Revisões recentes da literatura identificam consistentemente os mesmos problemas não resolvidos em rastreamento de múltiplos animais em pecuária: oclusão de longa duração, aparência similar entre indivíduos, movimento não linear e preservação de identidade em sequências longas (Nidhi et al., 2025). A maioria dos benchmarks disponíveis cobre apenas clipes curtos ou ambientes com marcadores físicos, e datasets realistas de longa duração sem marcadores ainda são escassos.

O pipeline proposto neste TCC posiciona-se nesse contexto ao utilizar a identificação dorsal como cue biométrico forte e periódico — análogo ao reconhecimento facial usado por Han et al. (2025) ou às features ViT usadas por Odo et al. (2025) — para ancorar a identidade do animal-alvo mesmo após perdas de rastreamento causadas por oclusão ou saída do campo de visão. A câmera fixa, ao contrário do cenário PTZ, garante um campo de visão estável que simplifica a predição de trajetória pelo filtro de Kalman e reduz o risco de perda de rastreamento por movimentação da câmera. O uso de câmeras fixas com sobreposição de cobertura (dois ou mais dispositivos) oferece ainda a possibilidade de handover de identidade entre câmeras via homografia, conforme demonstrado por Abbas et al. (2025) com IDF1 acima de 99% e trocas de identidade próximas de zero; essa associação entre câmeras não faz parte do escopo deste trabalho e fica como extensão futura.

**Tabela 2 — Síntese dos principais trabalhos de rastreamento contínuo e Re-ID em galpão bovino.**

| **Referência**      | **Tracker / Método**              | **Cenário**              | **Métricas Principais**         | **Contribuição Relevante**                   |
|---------------------|-----------------------------------|--------------------------|---------------------------------|----------------------------------------------|
| Wang et al. (2026)  | Tracking-by-classification        | Free-stall, 13 vacas     | IDF1 0,946 / HOTA 0,929         | Melhor que DeepSORT, ByteTrack, TrackFormer  |
| Sim et al. (2025)   | DeepSORT / StrongSORT aprimorados | Multi-bovino             | HOTA 78,64% / IDF1 91,41%       | Ajustes Kalman e Re-ID para bovinos          |
| Guo et al. (2023)   | YOLOv5s + DeepSORT-ViT            | Fazenda comercial        | IDF1 88,5% / MOTA 84,4%         | ViT Re-ID reduz ID switches em 50%           |
| Zheng et al. (2023) | YOLO-BYTE                         | Vacas leiteiras, MOT     | HOTA +4,4% / IDS −37,5%         | ByteTrack com Kalman bovino-específico       |
| Wu et al. (2026)    | MTW-BYTE                          | Free-style, borda        | IDF1 +1,9% / 43,11 FPS          | ByteTrack para edge deployment               |
| Tong et al. (2024)  | YOLO-BoT                          | Comportamento + tracking | IDS reduzido 30,9%              | DIoU matching + trajetória virtual           |
| Hao et al. (2025)   | YSD-BPTrack                       | Bezerros sob oclusão     | IDSw reduzido 88,9%             | Re-correspondência com predições estendidas  |
| Mg et al. (2024)    | Tracking customizado              | Curral denso             | 99% tracking correto            | Reatribuição de ID pós-oclusão por IoU       |
| Han et al. (2025)   | BEV + face recognition            | 5 câmeras, 600k+ imgs    | AssPr 84,48% / LocA 78,84%      | Ancoragem facial periódica anti-deriva       |
| Odo et al. (2025)   | ViT Re-ID + tracker               | Multi-fazenda            | Rank-1 90,5% / cross-farm 81,8% | Re-ID reduz ID switches no tracker           |
| Wang et al. (2022)  | Re-ID guiada, longa duração       | Suínos agrupados         | 16,78% por indivíduo (85 min)   | Evidencia limitação de longa duração         |
| Abbas et al. (2025) | Panorama multi-câmera             | 6 câmeras, homografia    | IDF1 \> 99% / ~0 switches       | Handover entre câmeras sem Re-ID separada    |
| Psota et al. (2020) | Keypoints + pose                  | Suínos, longa duração    | Precisão/Recall \> 0,9          | Interpolação para oclusão; tracker real-time |
| Noe et al. (2023)   | DeepSORT vs ByteTrack vs SORT     | Bovinos, comparação      | Variável por tracker            | Sem tracker universalmente superior          |

### 4.3 Sequência de Bounding Boxes como Entrada do Classificador de Comportamento

O elo entre o módulo de rastreamento e o classificador de comportamento no pipeline proposto é a sequência de bounding boxes extraídos pelo tracker para um animal de identidade conhecida. A cada frame, o tracker entrega um bounding box (BB) que delimita a posição e tamanho do animal rastreado; a sequência temporal desses BBs — um por frame, ao longo de N frames consecutivos — constitui a entrada do modelo de classificação comportamental. Essa formulação, denominada na literatura de tracklet-based behavior classification, é o paradigma dominante em sistemas de monitoramento de pecuária com múltiplos animais, e sua eficácia está bem documentada para comportamentos bovinos e suínos.

***4.3.1 Do Bounding Box ao Comportamento: o Paradigma Tracklet***

A formulação padrão dos sistemas mais eficazes na literatura é composta por três etapas encadeadas: detecção de todos os animais no frame com YOLO ou detector similar, gerando bounding boxes; atribuição e manutenção de IDs persistentes por um tracker MOT (DeepSORT, ByteTrack, OC-SORT); e extração de sequências de crops por ID para alimentar um classificador temporal. O ByteTrack (Zhang et al., 2022, com 2.382 citações) e trabalhos subsequentes estabeleceram esse fluxo como o padrão da área, e seu valor está justamente em converter um stream de vídeo contínuo com múltiplos animais em sequências individuais por ID — transformando um problema de visão de grupo em um problema de análise de indivíduo.

Tong et al. (2024) demonstram explicitamente esse encadeamento em bovinos: o sistema YOLO-BoT gera BBs por frame, o tracker mantém IDs persistentes, e os crops por ID são acumulados para análise de duração e classificação de comportamento. Fuentes et al. (2023) utilizam o mesmo padrão com duas câmeras, onde cada câmera alimenta um tracker independente e os crops por ID são enviados a um classificador de comportamento individual e grupal. Li et al. (2024) combinam YOLOv8n aprimorado com DeepSORT para rastreamento de múltiplos bovinos, usando os crops rastreados como entrada de um classificador de nove comportamentos. A qualidade do tracklet — determinada pela frequência de detecções corretas e pela ausência de trocas de ID — é apontada por todos esses trabalhos como o principal fator que limita a acurácia do classificador downstream.

***4.3.2 Por que Comportamentos Exigem Sequência, não Frame Único***

Um achado recorrente e consistente na literatura é que comportamentos relevantes para o monitoramento bovino não podem ser inferidos de forma confiável a partir de frames isolados. Chae et al. (2024) argumentam explicitamente que comportamentos lentos, repetitivos ou dependentes de contexto — como ruminação, interação social e descanso — requerem a observação de uma sequência de frames para distinção confiável de estados similares. Rao et al. (2026) confirmam que comportamentos como ruminação não são discrimináveis frame a frame e que modelos temporais são necessários para acurácia adequada.

A evidência experimental suporta essa afirmação em múltiplas espécies de pecuária. Para suínos, Tu et al. (2024) rastreiam grupos com YOLOv8 + OC-SORT em vídeos de 60 minutos, alcançando 99,7% de MOTA, e os tracklets resultantes permitem análise de duração e padrão temporal de comportamentos que seriam invisíveis em análise frame a frame. Para broilers, Hu et al. (2024) mostram que a acurácia de reconhecimento de comportamento com 3D-ResNet50 sobe de forma consistente com o aumento do comprimento da sequência, até 97,84% com trilhas de 32 frames. Esse resultado é diretamente relevante para a escolha do parâmetro N (número de frames na janela de entrada) no modelo proposto neste TCC.

***4.3.3 Design da Janela de Entrada: Tamanho, Resolução e Sobreposição***

Os parâmetros de design da sequência de entrada — número de frames N, resolução dos crops e estratégia de janela deslizante — têm impacto direto na acurácia e no custo computacional do classificador. A literatura fornece valores de referência concretos que orientam as escolhas do presente trabalho.

Quanto ao tamanho da sequência, múltiplos estudos identificaram janelas de 16 a 32 frames como a faixa com melhor equilíbrio entre contexto temporal e custo computacional para comportamentos bovinos e de pecuária em geral. Rao et al. (2026) adotam clips de comprimento fixo de 10 segundos com janelas deslizantes de 16 a 32 frames e 50% de sobreposição para preservar contexto temporal sem redundância excessiva. Cao et al. (2025) demonstram que 224×224 pixels por crop é uma boa resolução de compromisso para classificação comportamental, enquanto 112×112 reduz o custo computacional com perda modesta de acurácia — dado relevante para implantação em hardware de borda no galpão. Chae et al. (2024) utilizaram 30 frames como comprimento de sequência em seus experimentos com TimeSformer e FlowEQ, valor consistente com os 20 a 30 frames sugeridos pelo orientador como ponto de partida neste trabalho.

Quanto à estratégia de inferência, a janela deslizante (sliding window) é o padrão para processar vídeo contínuo de fazenda sem necessidade de segmentação manual prévia dos clips. O passo da janela — que determina a frequência de atualização do rótulo de comportamento — é configurável conforme a granularidade temporal desejada: passos menores (ex.: 5 frames) permitem detecção mais rápida de transições de comportamento, enquanto passos maiores reduzem o custo computacional. Para o monitoramento de comportamentos de longa duração como ruminação e descanso, passos de 10 a 15 frames são adequados; para comportamentos rápidos como ingestão ou interação social, passos menores são preferíveis.

***4.3.4 Modelos para Classificação de Sequências de Crops Bovinos***

A escolha do modelo de classificação é condicionada pelo formato da entrada: uma sequência de N crops (imagens recortadas em torno do BB do animal rastreado) com dimensões fixas, organizados em ordem temporal. Esse formato é compatível com três famílias de arquiteturas bem estabelecidas na literatura, detalhadas na Seção 4.4.

A primeira família são os modelos CNN + sequência temporal (LSTM, BiLSTM, GRU), que extraem features espaciais de cada crop com um encoder CNN e modelam a dependência temporal com uma rede recorrente — a família mais madura e com maior disponibilidade de implementações de referência. A segunda são os modelos espaçotemporais integrados (3D-CNN, C3D), que processam o volume de frames como um tensor 3D, aprendendo features de movimento diretamente; Hu et al. (2024) obtiveram 97,84% com 3D-ResNet50-TSAM em 32 frames de broilers, evidenciando a robustez dessa família para sequências longas com animais em movimento. A terceira são os Transformers de vídeo (TimeSformer), que utilizam self-attention para capturar dependências temporais de longo alcance, especialmente adequados a comportamentos lentos e de longa duração como a ruminação.

***4.3.5 Qualidade do Tracklet como Gargalo do Pipeline***

Um ponto crítico documentado consistentemente na literatura é que a qualidade do tracklet — definida pela taxa de detecções corretas, ausência de trocas de ID e continuidade das sequências — determina diretamente a qualidade dos rótulos de comportamento downstream. Tong et al. (2024) demonstram que trocas de ID no tracker corrompem os rótulos de comportamento atribuídos ao animal rastreado, contaminando as sequências de treinamento e avaliação do classificador. Myint et al. (2024) mostram que a combinação de tracking e segmentação de instâncias permite isolar melhor o animal de fundo e outros indivíduos, melhorando a qualidade das features extraídas dos crops.

Adriaens et al. (2022) demonstram que propriedades geométricas do bounding box por si só — razão de aspecto, área, velocidade de deslocamento — já permitem detectar algumas transições de comportamento com até 92,3% de acurácia para levantar e 80% para deitar, com erro de temporização inferior a dois segundos. Esse resultado sugere que, para comportamentos com clara assinatura geométrica, um pré-filtro baseado em propriedades do BB pode reduzir o número de inferências necessárias no modelo temporal completo — uma otimização relevante para implantação em hardware de borda no galpão.

Rao et al. (2026) padronizaram crops redimensionados para 224×224 pixels com comprimento fixo de clip de 10 segundos e janela deslizante de 16 a 32 frames com 50% de sobreposição, demonstrando que essa configuração é praticamente viável para inferência em tempo real em dataset de gado de corte. Tu et al. (2022, 2024) reportam resultados equivalentes em suínos — 99,7% MOTA em vídeos de 60 minutos — confirmando que o paradigma tracklet + classificador temporal é escalável para sessões longas de monitoramento.

**Tabela 3 — Síntese dos principais trabalhos sobre sequência de bounding boxes e tracklets para classificação comportamental.**

| **Referência**         | **Espécie**       | **Tracker / Input**         | **Classificador**       | **Resultado / Contribuição**                    |
|------------------------|-------------------|-----------------------------|-------------------------|-------------------------------------------------|
| Zhang et al. (2022)    | Geral (MOT)       | ByteTrack (todo BB)         | —                       | 2.382 citações; padrão tracking-by-detection    |
| Tong et al. (2024)     | Bovinos           | YOLO-BoT tracklets          | Por frame + duração     | ID switches corrompem labels; IDS −30,9%        |
| Li et al. (2024)       | Bovinos, corte    | YOLOv8n + DeepSORT          | 9 comportamentos        | mAP@0.5 0,778; oclusão como desafio             |
| Fuentes et al. (2023)  | Bovinos           | 2 câmeras + tracker         | Individual e grupal     | Multiview; 5 comport. individuais e 4 grupais   |
| Cao et al. (2025)      | Bovinos, corte    | ByteTrack + clips           | TimeSformer             | 90,33% acurácia; crops 224×224; 168h            |
| Chae et al. (2024)     | Bovinos           | Clips de 30 frames          | TimeSformer + FlowEQ    | 91,5% acurácia; +8% sobre baseline              |
| Rao et al. (2026)      | Bovinos           | Crops 224×224, 16-32 frames | Vários modelos          | Sliding window 50% sobreposição; padrão prático |
| Myint et al. (2024)    | Bovinos           | BB + segmentação            | Detecção de claudicação | Segmentação melhora features sobre BB simples   |
| Adriaens et al. (2022) | Bovinos leiteiros | Propriedades do BB          | Regras geométricas      | 92,3% levantar / 80% deitar; erro \< 2s         |
| Tu et al. (2024)       | Suínos            | YOLOv8 + OC-SORT            | Análise de duração      | 99,7% MOTA em vídeos de 60 min                  |
| Hu et al. (2024)       | Broilers          | Track + 3D-ResNet50-TSAM    | 32 frames               | 97,84% acurácia; sobe com comprimento           |

### 4.4 Classificação de Comportamento Bovino por Sequência de Vídeo

A classificação automática de comportamentos bovinos a partir de vídeo é uma área de pesquisa ativa e com resultados crescentemente robustos. O consenso emergente na literatura é que muitos comportamentos de interesse — ruminação, alimentação, repouso, locomoção — não podem ser inferidos de forma confiável a partir de frames isolados, exigindo modelos que capturem a dinâmica temporal ao longo de sequências de imagens. Esse requisito alinha-se diretamente à arquitetura proposta neste trabalho, que utiliza sequências de bounding boxes extraídas pelo tracker como entrada do modelo de classificação comportamental.

***4.4.1 Arquiteturas CNN + Sequência Temporal***

O padrão dominante na literatura combina um encoder CNN — responsável por extrair características espaciais de cada frame — com um módulo de modelagem temporal que captura a dinâmica da sequência. Wu et al. (2021) demonstraram que essa arquitetura CNN-LSTM alcança 97,6% de acurácia média em cinco comportamentos de uma única vaca em ambientes complexos, estabelecendo a combinação como baseline competitivo. Yin et al. (2020) estendem essa abordagem com EfficientNet como backbone, alcançando 97,87% de acurácia em cinco comportamentos de movimento a partir de 1.009 vídeos — um dos maiores benchmarks de vídeo bovino disponíveis até aquele momento.

Gao et al. (2023) avaliaram CNN-BiLSTM em cenários de fazenda complexos com oito comportamentos de bovinos de corte, alcançando 94,3% de acurácia. O uso de LSTM bidirecional — que captura contexto tanto de frames anteriores quanto posteriores — é justificado por vários autores como melhoria sobre LSTM unidirecional para reconhecimento de sequências comportamentais, onde o início e o fim de uma ação são igualmente informativos. Guo et al. (2021) propõem BiGRU com atenção para classificação comportamental a partir de vídeo, demonstrando que o mecanismo de atenção permite ponderar frames mais informativos da sequência — aspecto relevante para sequências de bounding boxes onde nem todos os crops são igualmente discriminativos.

Qiao et al. (2022) introduzem o C3D-ConvLSTM, que substitui a separação entre extração espacial e modelagem temporal por um módulo espaçotemporal integrado: features C3D são passadas a um ConvLSTM que aprende padrões de movimento diretamente nos volumes de frames. O modelo alcança 90,32% em bezerros e 86,67% em vacas adultas — resultado que evidencia a maior dificuldade de classificação em animais adultos, onde comportamentos como ruminação e repouso têm sobreposição visual maior.

***4.4.2 Modelos Baseados em Transformers***

A adoção de Transformers para reconhecimento de comportamento bovino em vídeo é uma tendência recente, motivada pela capacidade de self-attention em modelar dependências temporais de longo alcance sem as limitações de memória do LSTM. Cao et al. (2025) avaliam o TimeSformer — arquitetura Transformer com atenção separada no espaço e no tempo — no dataset CBVD-5, alcançando 90,33% de acurácia em cinco comportamentos de bovinos de corte (parado, deitado, bebendo, ingerindo, ruminando) ao longo de 168 horas de monitoramento. O TimeSformer é apontado como especialmente adequado para comportamentos lentos, repetitivos ou dependentes de contexto temporal amplo — como a ruminação, que pode durar dezenas de minutos.

Chae et al. (2024) aprimoram essa abordagem adicionando a transformação de entrada FlowEQ ao TimeSformer, obtendo 91,5% de acurácia — ganho de 8% sobre o baseline. A transformação FlowEQ codifica o fluxo temporal de forma normalizada, melhorando a discriminação de comportamentos com dinâmicas similares. O trabalho reforça que a qualidade da representação temporal da sequência de entrada tem impacto tão significativo quanto a arquitetura do classificador em si — observação diretamente aplicável ao design das sequências de bounding boxes como input do presente trabalho.

***4.4.3 Abordagens Baseadas em Detecção (YOLO) com Modelagem Temporal***

Uma linha alternativa de trabalhos integra detecção de objetos (família YOLO) com classificação comportamental, tratando o comportamento como uma propriedade da detecção em vez de uma tarefa separada. Yu et al. (2024) propõem o Res-DenseYOLO para reconhecimento de comportamentos diários de vacas leiteiras — parado, deitado, alimentando-se, bebendo e outros — alcançando 96,3% de mAP, superando o baseline YOLOv5. Li et al. (2024) combinam YOLOv8n aprimorado com DeepSORT para rastreamento e classificação de nove comportamentos de bovinos de corte incluindo deitado, comendo, bebendo e parado, com mAP@0.5 de 0,778 e identificação da oclusão como principal desafio.

Yu et al. (2022) apresentam o DRN-YOLO baseado em YOLOv4 para detecção de comportamento de alimentação em tempo real em ambientes de fazenda aberta, com ganhos de 1,70% em precisão, 1,82% em recall e 0,97% em mAP sobre o YOLOv4 original. Ayadi et al. (2021) focam especificamente na detecção de ruminação via CNN com imagens dinâmicas compactadas — representação que condensa o movimento temporal em uma única imagem sintética —, alcançando 98,12% de acurácia operando sobre posturas variadas sem dispositivos vestíveis.

***4.4.4 Desafios de Desbalanceamento de Classes***

Uma limitação transversal identificada nessa literatura é o desequilíbrio de classes: comportamentos como deitado e parado ocorrem com muito maior frequência do que socialização ou ingestão de água, o que infla as métricas de acurácia global e prejudica o reconhecimento de comportamentos minoritários. Estratégias de augmentação de dados — mosaic, random erasing, oversampling de classes raras — são amplamente recomendadas para mitigar esse problema, e serão consideradas no protocolo de treinamento deste trabalho.

Uma linha de trabalho mais recente ataca esse problema pela via do aprendizado multimodal. Liu et al. (2025) propõem o Cattle-CLIP, que reformula a classificação de comportamento como alinhamento semântico entre vídeo e texto em vez de classificação puramente visual, adaptando o modelo CLIP pré-treinado (ViT-B/16) com um módulo de integração temporal, aumentação de dados customizada e prompts textuais específicos para o domínio bovino. Avaliado no dataset CattleBehaviours6 (Seção 4.6.1), o modelo alcançou 96,1% de acurácia geral em cenário totalmente supervisionado, superando Video-Swin, X-CLIP e EVL. Mais relevante para o problema de desbalanceamento discutido nesta seção, os autores demonstram uma estratégia de transferência base-to-novel em regime few-shot: comportamentos raros, com apenas 2 a 16 exemplos de treinamento, mantêm desempenho estável quando o modelo é ajustado a partir de uma base pré-treinada nos comportamentos majoritários, com queda de recall bem menor do que a observada em modelos treinados do zero sobre o mesmo conjunto desbalanceado. Essa abordagem é uma alternativa direta às estratégias de augmentação e oversampling para lidar com comportamentos minoritários no rebanho monitorado por este trabalho, como socialização e ingestão de água, cuja baixa frequência de ocorrência é esperada mesmo após semanas de coleta de campo.

***4.4.5 Tamanho da Janela Temporal e Design da Sequência***

O tamanho da sequência temporal (número de frames ou duração do clip) é um hiperparâmetro crítico com impacto direto no desempenho dos modelos. Múltiplos estudos identificaram clips de aproximadamente 30 frames como configuração favorável para classificação comportamental bovina em vídeo com modelos recorrentes, equilibrando contexto temporal suficiente e custo computacional. A inferência por janela deslizante (sliding window) é a abordagem padrão para processar vídeo contínuo de fazenda sem necessidade de segmentação manual prévia dos clips.

Esses resultados são diretamente aplicáveis ao design da janela de sequência de bounding boxes proposta neste trabalho, detalhado na Seção 4.3.3. O uso de N bounding boxes consecutivos extraídos pelo tracker — equivalente a um clip de N frames centrado no animal rastreado — como input do classificador comportamental segue exatamente esse paradigma. A janela de N=20 a 30 frames, sugerida pelo orientador como ponto de partida, está alinhada com os valores mais reportados na literatura como favoráveis para comportamentos bovinos.

**Tabela 4 — Síntese dos principais modelos de classificação comportamental por sequência de vídeo.**

| **Referência**      | **Arquitetura**             | **Comportamentos**                | **Acurácia / mAP**   | **Dataset / Escala**             |
|---------------------|-----------------------------|-----------------------------------|----------------------|----------------------------------|
| Wu et al. (2021)    | CNN-LSTM                    | 5 comportamentos, 1 vaca          | 97,6% acurácia       | Ambiente complexo                |
| Yin et al. (2020)   | EfficientNet-LSTM           | 5 comportamentos de movimento     | 97,87% acurácia      | 1.009 vídeos                     |
| Gao et al. (2023)   | CNN-BiLSTM                  | 8 comportamentos, corte           | 94,3% acurácia       | Fazenda complexa                 |
| Guo et al. (2021)   | BiGRU + Atenção             | Comportamentos via vídeo          | Alta acurácia        | Atenção em frames-chave          |
| Qiao et al. (2022)  | C3D-ConvLSTM                | 5 comportamentos                  | 90,32% (bezerros)    | Espaçotemporal integrado         |
| Yu et al. (2024)    | Res-DenseYOLO               | Comportamentos diários, leiteiras | 96,3% mAP            | Supera YOLOv5                    |
| Li et al. (2024)    | YOLOv8n + DeepSORT          | 9 comportamentos, corte           | mAP@0.5 0,778        | CBVD-5; oclusão como desafio     |
| Ayadi et al. (2021) | CNN + imagem dinâmica       | Ruminação                         | 98,12% acurácia      | Sem vestíveis                    |
| Cao et al. (2025)   | TimeSformer                 | 5 comportamentos, corte           | 90,33% acurácia      | 168h monitoramento               |
| Chae et al. (2024)  | TimeSformer + FlowEQ        | Classificação de ação bovina      | 91,5% (+8% baseline) | Transformer com fluxo temporal   |
| Liu et al. (2025)   | Cattle-CLIP (CLIP ViT-B/16) | 6 comportamentos individuais      | 96,1% acurácia       | Vídeo-texto; robusto em few-shot |

### 4.5 Câmeras Fixas em Rede: Cobertura, Posicionamento e Sobreposição de Campo Visual

A cobertura completa de um galpão de confinamento com câmeras fixas requer, na prática, uma rede de múltiplos dispositivos, uma vez que câmeras individuais apresentam ângulos mortos, oclusões causadas por baias, comedouros e pelos próprios animais, além de campo de visão (FoV) limitado em relação às dimensões típicas dos ambientes. A literatura é consistente em apontar que câmeras únicas são insuficientes para monitoramento contínuo e que a transição para redes de câmeras fixas melhora substancialmente tanto a cobertura espacial quanto a acurácia de rastreamento e identificação. Este trabalho adota câmeras fixas inclinadas, que cobrem área maior por câmera do que a instalação em nadir, e define seu número, posição e inclinação por otimização, conforme detalhado na Seção 4.5.2.

***4.5.1 Configurações de Rede e Número de Câmeras***

As configurações mais relatadas na literatura variam de duas a quatorze câmeras por galpão, montadas overhead em alturas típicas de 3 a 6 metros — frequentemente ao longo do eixo central do galpão (ridge) ou nos cantos, para maximizar o campo de visão. Guzhva et al. (2018), em um dos trabalhos pioneiros com câmeras overhead para rastreamento de bovinos leiteiros, utilizaram três câmeras de teto em área de espera, alcançando 23 de 26 rastreamentos corretos em vacas. Yu et al. (2024) utilizam três câmeras de teto com visões anguladas, cobrindo áreas adjacentes do galpão e 90 vacas ao longo de sete dias. Abbas et al. (2025) empregam seis câmeras CCTV overhead com campo visual sobreposto para cobertura integral de um galpão de vacas leiteiras, alcançando mAP@0.50 de 0,97 e MOTA de 98,7–99,3% com YOLO11-m e segmentação SAMURAI. Aou et al. (2024) utilizam sete câmeras com bounding boxes orientadas para rastreamento de galpão inteiro, e Yamamoto et al. (2025) propõem um framework de rastreamento para galpão inteiro com dez câmeras, alcançando ~90% de MOTA com ~80% IDF1 ao longo de 31 dias em fazendas comerciais — juntos, esses dois são os únicos trabalhos identificados nesta revisão com cobertura contínua de galpão inteiro via múltiplas câmeras.

Em termos de densidade câmera-rebanho, Sourav e Peschel (2022, Seção 4.5.2) sugerem uma densidade ótima teórica de 8 a 10 vacas por câmera; Toulemonde et al. (2026, Seção 4.5.3) reportam razões empíricas de implantações reais na faixa de 1 câmera para cada 17 a 23 vacas, sugerindo que a densidade teoricamente ótima raramente é alcançada em condições comerciais reais — uma referência útil para dimensionar o número total de câmeras deste trabalho a partir do tamanho do rebanho.

Noe et al. (2025) posicionaram câmeras nos quatro cantos superiores do galpão para cobertura de uma área de 23,3 × 20 metros com 55 bovinos, alcançando 95,61% de MOTA com YOLOv8-MCMCT a 30 FPS. Rice e Costa (2021) adotaram uma estratégia zona-específica: quatro câmeras para comedouros, dez para baias e quatro para bebedouros em galpão free-stall, garantindo cobertura funcional de todas as zonas de interesse comportamental — alimentação, descanso e hidratação — sem necessidade de cobertura integral contínua do espaço. Fuentes et al. (2023) combinaram câmeras posicionadas centralmente com câmeras laterais, observando que a posição central favorece a observação individual enquanto câmeras de canto fornecem maior visão contextual do grupo.

***4.5.2 Otimização de Posicionamento***

Sourav e Peschel (2022) apresentam a abordagem mais sistemática para otimização de posicionamento: um algoritmo genético opera sobre um modelo 3D do galpão, maximizando a cobertura multi-câmera enquanto minimiza o custo de instalação. O método avalia configurações com diferentes números de câmeras, tamanhos de célula de cobertura e orientações, convergindo para soluções com menos de 3,5% de diferença entre as 25 melhores configurações — evidência de que múltiplas soluções praticamente equivalentes existem para a maioria dos galpões. A conclusão prática é que câmeras com campo de visão mais amplo proporcionam maior cobertura, mas aumentam substancialmente o custo computacional do cálculo de cobertura por célula menor.

Para o galpão de 40×15 metros do presente trabalho, contudo, o pé-direito de aproximadamente 4 metros inviabiliza a cobertura contínua com câmeras em nadir: com a câmera a essa altura e o dorso do animal a cerca de 1,4 metro, o footprint no chão cobre de 13 a 30 m² por câmera (para campos de visão de 76° a 100°), o que exigiria de cerca de 30 a 66 câmeras para cobrir 95% dos 600 m² do galpão — muito acima da faixa de duas a seis câmeras reportada na literatura (Seção 4.5.1). Câmeras inclinadas cobrem área maior por unidade, e por isso este trabalho adota câmeras fixas inclinadas e retoma o algoritmo genético de Sourav e Peschel (2022), concebido justamente para câmeras de orientação variável. O método é adaptado em cinco pontos: (i) as câmeras só podem ocupar pontos de fixação viáveis (paredes e, se houver, colunas e vigas), voltadas para o interior do galpão; (ii) a inclinação é limitada a uma faixa que preserve a visibilidade do dorso; (iii) obstáculos físicos, incluindo ventiladores de teto, colunas, comedouros e bebedouros, entram na verificação de oclusão; (iv) o alcance efetivo é limitado por uma densidade mínima de pixels sobre o animal; e (v) as zonas funcionais — comedouro, bebedouro e área de descanso — recebem peso adicional na função objetivo, como as zonas prioritárias do artigo original, em linha com a estratégia zona-específica de Rice e Costa (2021, Seção 4.5.1).

Essa escolha tem custos conhecidos. Câmeras inclinadas aumentam a variação de pose e a oclusão entre animais em relação às câmeras em nadir, e o resultado da otimização é sensível a dois parâmetros que só podem ser calibrados com imagens do próprio galpão: a inclinação mínima aceitável e o ângulo mínimo de visada sobre o dorso. Essa sensibilidade será analisada na Fase 0 (Capítulo 6).

Há suporte na literatura para câmeras de teto inclinadas, tanto para identificação quanto para comportamento. Yu et al. (2024) obtêm identificação com acurácia de cerca de 96% usando três câmeras de teto com visões anguladas, e mostram que adicionar câmeras melhora o desempenho; Liu et al. (2025) classificam seis comportamentos com 96,1% de acurácia a partir de câmeras de teto instaladas a cerca de 4 metros e anguladas para a face do comedouro ou a área de descanso.

***4.5.3 Sobreposição de Campo Visual: Oportunidade e Desafio***

Neste trabalho, a associação de identidades entre câmeras por homografia não faz parte do escopo (Capítulo 6): o rastreamento é avaliado por câmera, e a sobreposição de FoV é tratada apenas como critério de dimensionamento e como base para trabalhos futuros. A literatura a seguir fundamenta essa extensão. A sobreposição de FoV entre câmeras adjacentes é simultaneamente necessária — para eliminar pontos cegos e manter rastreamento contínuo na transição de câmera — e problemática, pois gera detecções duplicadas do mesmo animal por câmeras distintas. Abbas et al. (2025) resolvem esse problema via homografia: as seis câmeras são alinhadas a um plano de chão unificado por transformação homográfica, eliminando detecções duplicadas e permitindo rastreamento contínuo com quasi-zero trocas de identidade. Nasir et al. (2025) e Han et al. (2025) utilizam projeção bird's-eye view (BEV) das detecções de múltiplas câmeras para um espaço de coordenadas unificado, alcançando mapeamento preciso de posição mesmo em regiões de sobreposição e não sobreposição.

Yi et al. (2024) demonstram que associação espaço-temporal entre câmeras com sobreposição reduz o número de identificações de objetos em até 7×, evidenciando o impacto da duplicação em sistemas sem fusão adequada. Toulemonde et al. (2026) identificam que a densidade de animais acima de um por 9 m² degrada a acurácia de identificação mesmo em sistemas multi-câmera bem calibrados — dado relevante para o planejamento da ocupação do galpão durante as sessões de coleta. Sincronização de câmeras é outro fator crítico: gaps de 1 a 5 frames entre câmeras não sincronizadas introduzem erros de rastreamento quando animais transitam rapidamente entre campos de visão sobrepostos.

***4.5.4 Desempenho de Redes de Câmeras Fixas Overhead***

Os resultados de sistemas com câmeras fixas overhead em galpões bovinos são consistentemente superiores aos de câmera única, especialmente em métricas de identidade (IDF1) ao longo do tempo. Han et al. (2025) preservaram identidades de bovinos ao longo de mais de 600.000 imagens de cinco câmeras sincronizadas com 84,5% de precisão de associação. Yu et al. (2024) demonstraram que câmeras de teto cobrindo áreas adjacentes do galpão, quando combinadas em framework de Re-ID auto-supervisionado, alcançam mais de 96% de acurácia de identificação por frame único para 90 vacas Holstein-Friesian — evidência de que a rede multi-câmera fixa é o substrato ideal para o pipeline de identificação dorsal proposto neste trabalho. Kurras e Jakob (2024) relatam detecção e rastreamento com 99,94% de acurácia utilizando uma câmera de profundidade overhead em galpão de 56 a 64 vacas, demonstrando que câmeras únicas de profundidade podem ser suficientes para determinadas tarefas quando o ambiente é favorável.

**Tabela 5 — Síntese das configurações de câmeras fixas overhead reportadas para monitoramento bovino em galpão.**

| **Referência**          | **Câmeras / Posição**               | **Galpão / Escala**          | **Métrica Principal**       | **Observação**                                          |
|-------------------------|-------------------------------------|------------------------------|-----------------------------|---------------------------------------------------------|
| Abbas et al. (2025)     | 6 CCTV overhead + homografia        | Vacas leiteiras, indoor      | MOTA 98,7–99,3%             | Quasi-zero ID switches; YOLO11-m + SAMURAI              |
| Noe et al. (2025)       | 4 câmeras de canto, top-view        | 55 bovinos, 23,3×20 m        | MOTA 95,61% / 30 FPS        | Bovinos pretos; edge-deployable                         |
| Han et al. (2025)       | 5 câmeras sincronizadas             | 600k+ imagens                | 84,5% assoc. precisão       | BEV + face recognition anti-deriva                      |
| Yamamoto et al. (2025)  | 10 câmeras, barn-wide               | Fazendas comerciais, 31 dias | ~90% MOTA / ~80% IDF1       | Longa duração; queda noturna e lotação                  |
| Aou et al. (2024)       | 7 câmeras, BB orientadas            | Galpão inteiro               | —                           | Rastreamento multi-câmera com bounding boxes orientadas |
| Yu et al. (2024)        | 3 câmeras de teto, visões anguladas | 90 vacas, 101k+ imgs         | \> 96% identificação        | Auto-supervisionado; multi-câmera fixa                  |
| Kurras e Jakob (2024)   | 1 câmera profundidade overhead      | 56–64 vacas, galpão          | 99,94% detecção/tracking    | Depth camera; alta acurácia câmera única                |
| Fuentes et al. (2023)   | 2 câmeras CCTV fixas                | Galpão fechado               | Ident. individual + grupal  | Central + lateral; cobertura complementar               |
| Sourav e Peschel (2022) | Otimização algorítmica (GA)         | Modelo 3D de curral          | \< 3,5% diff. top-25        | Algoritmo genético p/ posicionamento ótimo              |
| Guzhva et al. (2018)    | 3 câmeras de teto                   | Área de espera, vacas        | 23/26 rastr. corretos       | Pioneiro overhead tracking bovino                       |
| Rice e Costa (2021)     | 18 câmeras zona-específicas         | Free-stall, zonas funcionais | Cobertura integral por zona | Comedouro, baia, bebedouro separados                    |

### 4.6 Datasets de Comportamento Bovino: Estado da Arte e Lacunas

A disponibilidade de datasets públicos anotados é um dos principais gargalos para o avanço da área de reconhecimento de comportamento bovino por vídeo. A maioria dos trabalhos publicados utiliza conjuntos de dados privados ou de pequena escala, coletados em ambientes controlados, o que limita a comparabilidade entre estudos e a generalização dos modelos treinados. Nos últimos anos, contudo, um conjunto de datasets públicos mais abrangentes começou a emergir, fornecendo referências para benchmarking e treinamento.

***4.6.1 Datasets Públicos de Vídeo Bovino***

O CBVD-5 (Li et al., 2024) é atualmente o dataset de vídeo bovino mais abrangente disponível publicamente. Cobre cinco comportamentos — parado, deitado, forrageando, bebendo água e ruminando — coletados de 107 vacas ao longo de 96 horas de monitoramento em condições variadas de iluminação, com sete câmeras, 687 segmentos de vídeo e 206.100 imagens anotadas com a ferramenta VIA web. O dataset está hospedado publicamente no Kaggle, mantido por um dos autores do artigo original, e confere as mesmas características descritas na publicação: 107 vacas, 96 horas, 687 clipes e 206.100 imagens nos cinco comportamentos citados.

A viabilidade de uso do CBVD-5 para validar o pipeline deste trabalho, contudo, depende de qual etapa se pretende testar. Para a classificação comportamental por sequência (Seções 4.3–4.4), o CBVD-5 é um candidato de validação externa razoável: os cinco comportamentos anotados sobrepõem-se em grande parte ao etograma de seis classes adotado neste trabalho (Seção 5.5), e o volume de dados permite tanto pré-treinamento quanto teste de generalização do classificador antes da coleta de campo. Para a etapa de identificação e rastreamento individual (Seções 4.1–4.2), porém, o dataset é limitado: suas anotações seguem o formato AVA (Gu et al., 2018), voltado à detecção espaçotemporal de comportamento por frame — cada bounding box recebe um rótulo comportamental, mas o dataset não disponibiliza identidade biométrica persistente ao longo das 96 horas de monitoramento nem re-identificação entre câmeras. Assim, o CBVD-5 pode servir como benchmark auxiliar e fonte de pré-treinamento para o classificador comportamental (Fase 3, Capítulo 6), mas não substitui a coleta de campo própria necessária para validar o gatilho de identificação dorsal e o rastreamento de longa duração, que dependem de rótulos de identidade individual ausentes nesse dataset.

Cao et al. (2025) disponibilizaram um dataset complementar de bovinos de corte com 168 horas de monitoramento, 4.974 clips de vídeo anotados semi-automaticamente com YOLOv8 e ByteTrack (redução de 83,34% no esforço de anotação manual), cobrindo os mesmos cinco comportamentos do CBVD-5. Zia et al. (2023) apresentam o CVB (Cattle Visual Behaviors), dataset de vídeo de bovinos com anotações para múltiplos comportamentos visuais e formato compatível com frameworks padrão de reconhecimento de ação.

Para comportamentos específicos, Martinez-Rau et al. (2023) disponibilizaram um dataset acústico de longa duração: 708 horas de gravações diárias com rótulos especializados de pastejo e ruminação, totalizando 392 horas de atividade e mais de 6.200 movimentos de mandíbula — o mais extenso dataset público de comportamento de ingestão bovino disponível. Nguyen et al. (2021) anunciaram o primeiro dataset público de vídeo para identificação e reconhecimento de ação de bovinos, com 1.715 vídeos em formato Kinetics-400 cobrindo bebida, pastejo e outras ações.

Datasets mais recentes incorporam modalidades adicionais e cenários mais complexos. Yao et al. (2025) apresentam o SideCow-VSS, com 921 clips de visão lateral e anotações pixel-level de segmentação semântica para oito arquiteturas benchmarkadas — o único dataset público com segmentação semântica densa para bovinos leiteiros. Han et al. (2024) anotaram 19.191 registros de comportamento de vacas pré-parto (incluindo contrações) com rede neural não-local alcançando ≥ 80% de classificação. Liu et al. (2025) disponibilizaram o CattleBehaviours6, dataset de 1.905 clipes anotados em seis comportamentos individuais — alimentação, bebida, autolimpeza em pé, ruminação em pé, autolimpeza deitada e ruminação deitada —, coletados de um rebanho de 200 vacas Holstein-Friesian ao longo de seis meses em sete câmeras não sobrepostas. Além do volume de dados, a principal contribuição do trabalho é um etograma padronizado com definições operacionais explícitas para cada comportamento — modelo direto de referência para a padronização do etograma de seis classes adotado neste TCC (Seção 5.5), com a vantagem adicional de cobrir a mesma raça (Holstein-Friesian) do rebanho que será monitorado neste trabalho, ainda que em rebanho e instalações distintas.

Mais recentemente, Zhang et al. (2025) disponibilizaram o BECA (Beef Cattle dataset), o dataset público com maior horizonte de monitoramento contínuo identificado nesta revisão: o subconjunto BECA-L acompanha 103 bovinos de corte por até cinco meses em câmeras fixas overhead, com anotações de identidade, bounding boxes orientadas e keypoints de pose, enquanto o BECA-D cobre 5.661 animais de múltiplas raças para diversidade visual. Como discutido na Seção 4.1.4, o BECA-L é particularmente relevante para este trabalho por documentar empiricamente, com dados de campo reais, a degradação de identificação por mudança morfológica ao longo de meses — exatamente o fenômeno de longo prazo que o monitoramento contínuo proposto neste TCC precisa enfrentar. Sua limitação para uso direto aqui é dupla: cobre bovinos de corte (não leiteiros) e sua coleta de identidade não é contínua em vídeo, mas por snapshots periódicos capturados quando o animal passa por um corredor ou balança — não substituindo, portanto, a necessidade de rastreamento contínuo em vídeo que este trabalho investiga, mas servindo como forte referência metodológica para o protocolo de anotação de identidade de longo prazo (Seção 5.5) e para a expectativa realista de degradação ao longo do tempo a ser monitorada durante a coleta de campo.

***4.6.2 Anotação de Ground Truth: Métodos e Desafios***

A anotação manual por observadores humanos treinados permanece o método predominante para geração de ground truth em monitoramento comportamental de pecuária. Cabezas et al. (2022) documentam uma metodologia rigorosa: equipe de dez cientistas anotando comportamentos bovinos em sessões de cinco horas, cada cientista rastreando um único animal, com codificação em arquivos de log compartilhados e revisão independente por supervisores para verificação de consistência. Os 238 padrões comportamentais anotados constituíram o gold standard para treinamento de classificadores baseados em acelerômetro.

A semi-automação do processo de anotação é uma tendência crescente que reduz significativamente o esforço manual. Cao et al. (2025) demonstram que a combinação de YOLOv8 para detecção automática e ByteTrack para atribuição de IDs e coordenadas de rastreamento reduz o esforço de anotação em 83,34%, com os anotadores humanos se concentrando apenas na rotulagem comportamental dos clips pré-segmentados. Meena e Agilandeeswari (2021) propõem o framework SLOD (Seed Labels focused Object Detector), que propaga rótulos semente para instâncias similares na imagem, necessitando de apenas 5 a 50 rótulos manuais iniciais. Zhou et al. (2025) sistematizam a análise de etogramas como base para definição padronizada de classes comportamentais — essencial para comparabilidade entre estudos.

A consistência inter-anotador é um desafio persistente. Sturman et al. (2020), em trabalho seminal com camundongos, demonstraram que redes neurais profundas alcançam acurácia de análise comportamental equivalente à humana e eliminam a variação intra e entre anotadores — resultado transferível para bovinos. Siegford et al. (2023) revisam o estado da arte em sistemas automatizados para monitoramento comportamental animal, identificando a variabilidade de definições comportamentais entre estudos como o principal obstáculo para a criação de benchmarks unificados. A padronização via etogramas formais — como os definidos para o CBVD-5 e para o CattleBehaviours6 (Liu et al., 2025) — é apontada como o caminho mais promissor para superar essa limitação.

***4.6.3 Lacunas e Posicionamento do Trabalho Proposto***

A análise dos datasets disponíveis revela três lacunas relevantes que o presente trabalho endereça. Primeira, a maioria dos datasets públicos de vídeo bovino foi coletada em fazendas de clima temperado na Europa e na América do Norte (incluindo o próprio CattleBehaviours6, coletado no Reino Unido) ou em condições de pastagem extensiva; há pouca representação de rebanhos leiteiros mantidos em confinamento sob condições tropicais, como as do galpão brasileiro considerado neste trabalho. Segunda, nenhum dataset público integra explicitamente o pipeline completo de identificação biométrica individual seguida de rastreamento e anotação comportamental — os datasets existentes ou focam em identificação (Seção 4.1) ou em comportamento (Seções 4.4 e 4.6.1), raramente em ambos. Terceira, a anotação de comportamentos associados a identidades individuais rastreadas — permitindo análise longitudinal do comportamento de um animal específico ao longo do dia — ainda não é coberta por nenhum benchmark público, incluindo o CBVD-5 e o CattleBehaviours6, conforme discutido na Seção 4.6.1.

O dataset produzido por este TCC, embora de menor escala que os benchmarks internacionais, tem como diferencial a combinação de rastreamento por identidade biométrica com anotação comportamental temporal, em galpão de confinamento brasileiro sob condições tropicais, constituindo uma contribuição inédita para o ecossistema de dados da área no contexto nacional.

**Tabela 6 — Síntese dos principais datasets públicos de comportamento bovino em vídeo.**

| **Dataset / Referência**              | **Escala**                                     | **Comportamentos**                                   | **Formato**                     | **Contribuição Principal**                                          |
|---------------------------------------|------------------------------------------------|------------------------------------------------------|---------------------------------|---------------------------------------------------------------------|
| CBVD-5 — Li et al. (2024)             | 107 vacas, 96h, 206k imgs                      | 5 (parado, deitado, forrageando, bebendo, ruminando) | Vídeo + tracking                | Maior benchmark público de vídeo bovino; multi-animal               |
| Cao et al. (2025)                     | Bovinos corte, 168h, 4.974 clips               | 5 comportamentos                                     | Vídeo semi-auto                 | 83,34% redução anotação manual; YOLOv8+ByteTrack                    |
| CVB — Zia et al. (2023)               | Bovinos, múltiplos ambientes                   | Comportamentos visuais variados                      | Vídeo, formato padrão           | Compatível com frameworks de action recognition                     |
| Martinez-Rau et al. (2023)            | 708h de gravações diárias                      | Pastejo, ruminação (6.200+ mov.)                     | Áudio + rótulos especializados  | Maior dataset de ingestão; 392h de atividade anotada                |
| Nguyen et al. (2021)                  | 1.715 vídeos, Kinetics-400                     | Bebida, pastejo, outras ações                        | Vídeo, formato Kinetics         | Primeiro dataset público vídeo bovino ID + ação                     |
| SideCow-VSS — Yao et al. (2025)       | 921 clips laterais                             | 8 comportamentos (pixel-level)                       | Vídeo + segmentação             | Único dataset com segmentação semântica densa                       |
| Han et al. (2024)                     | 19.191 registros pré-parto                     | 7 comportamentos + contrações                        | Vídeo + anotação comportamental | Monitoramento pré-parto; ≥ 80% acurácia                             |
| CattleBehaviours6 — Liu et al. (2025) | 200 vacas Holstein-Friesian, 1.905 clipes      | 6 comportamentos individuais                         | Vídeo + etograma padronizado    | Mesma raça do rebanho deste TCC; ~5h anotadas                       |
| BECA — Zhang et al. (2025)            | 103 (BECA-L) + 5.661 (BECA-D) bovinos de corte | Identidade (sem comportamento)                       | OBB + keypoints + Re-ID         | Maior horizonte contínuo (5 meses); snapshots periódicos, não vídeo |
| Fuentes et al. (2020)                 | Dia e noite, 15 tipos                          | 15 comportamentos (ind. e grupais)                   | Vídeo RGB, não público          | Hierárquico; cobre comportamentos noturnos                          |

### 4.7 Síntese Geral dos Trabalhos Correlatos

A Tabela 7 consolida os seis eixos temáticos revisados, relacionando cada etapa do pipeline proposto às principais referências, aos resultados mais relevantes reportados na literatura e às lacunas ou observações que orientam as escolhas metodológicas deste trabalho. Em conjunto, a revisão mostra que cada etapa do pipeline — gatilho de identificação, rastreamento, sequenciamento de BBs, classificação comportamental e cobertura por câmeras fixas — possui respaldo individual consistente na literatura recente, mas que a integração completa das quatro etapas em um único sistema, avaliado em condições reais de confinamento sob clima tropical, permanece pouco explorada. Essa constatação reforça a contribuição pretendida por este TCC, detalhada nos capítulos de Materiais e Métodos e Design dos Experimentos a seguir.

**Tabela 7 — Síntese geral dos trabalhos correlatos por etapa do pipeline proposto.**

| **Etapa do Pipeline**                    | **Seção** | **Principais Referências**                         | **Métrica-Chave**                                                 | **Lacuna / Observação**                                                        |
|------------------------------------------|-----------|----------------------------------------------------|-------------------------------------------------------------------|--------------------------------------------------------------------------------|
| Gatilho de identificação dorsal (\> 90%) | 4.1       | Andrew (2016); Sharma (2024, 2025); Bošnjak (2025) | Até 99,97% k-NN (mesma fazenda)                                   | Generalização cross-farm limitada (\< 63%)                                     |
| Rastreamento contínuo multi-objeto       | 4.2       | Wang et al. (2026), IDF1 0,946; Abbas (2025)       | IDF1 entre 0,27 e \> 0,99 conforme oclusão                        | Trocas de ID sob oclusão intensa (8-Calves)                                    |
| Sequência de BBs (tracklet)              | 4.3       | Rao (2026); Zhang (2022, ByteTrack)                | Janela de 16–32 frames, 50% sobreposição                          | Qualidade do tracklet limita o classificador                                   |
| Classificação comportamental             | 4.4       | Cao (2025, TimeSformer); Wu (2021, CNN-LSTM)       | 90–98% conforme arquitetura/comportamento                         | Desbalanceamento de classes comportamentais                                    |
| Cobertura por câmeras fixas              | 4.5       | Abbas (2025); Noe (2025)                           | MOTA 90–99% com 2 a 18 câmeras (zona-específica a galpão inteiro) | Sincronização e duplicação em zonas de overlap                                 |
| Datasets de referência                   | 4.6       | CBVD-5 — Li (2024); CattleBehaviours6 — Liu (2025) | 96–168h de monitoramento anotado                                  | Ausência de dataset com ID + comportamento integrados em confinamento tropical |

## 5. Materiais e Métodos

### 5.1 Infraestrutura de Hardware

A coleta de dados será realizada em um galpão de confinamento de 40×15 metros, com pé-direito de aproximadamente 4 metros e um rebanho de vacas Holstein, coberto por câmeras fixas IP (mínimo 4K, com suporte a PoE e protocolo ONVIF/RTSP) instaladas em posição elevada e inclinadas para o interior do galpão. O número de câmeras, suas posições e suas inclinações não são definidos a priori: serão determinados na Fase 0 do desenho experimental (Capítulo 6), por algoritmo genético sobre o modelo do galpão (paredes, colunas, comedouros, bebedouros e ventiladores de teto), conforme a Seção 4.5.2. A infraestrutura de rede será dimensionada com folga suficiente (switch PoE com portas e capacidade excedentes) para acomodar a configuração final, evitando retrabalho de instalação. As câmeras serão fixadas de forma rígida, sem alteração de foco ou zoom durante a coleta, para manter a aparência dos dados estável ao longo das semanas. A plataforma móvel em trilhos existente em outro projeto do grupo, a calibração geométrica das câmeras e a homografia para um gêmeo digital do galpão ficam fora do escopo deste trabalho e são indicadas como extensões futuras.

A conectividade será provida por switch PoE, eliminando a necessidade de alimentação elétrica separada para as câmeras. Um computador central, equipado com GPU dedicada, executará em tempo quase real os módulos de detecção, identificação dorsal, rastreamento e classificação comportamental, com acesso remoto via VPN (Tailscale) para monitoramento e manutenção à distância. O armazenamento dos frames, tracklets e metadados será realizado em disco de alta capacidade (SSD para processamento e HDD/NAS para arquivamento), dado o volume de dados gerado pelo monitoramento contínuo da rede de câmeras.

### 5.2 Pipeline de Identificação, Rastreamento e Classificação

O pipeline proposto é composto por quatro módulos encadeados, implementados em Python, refletindo diretamente a arquitetura discutida no Capítulo 4:

- Detecção e identificação dorsal (gatilho): um detector de objetos (YOLO, ultralytics) localiza os bovinos em cada frame das câmeras da rede; sobre cada detecção, um modelo de identificação biométrica dorsal calcula a similaridade contra o banco de referência de embeddings das vacas cadastradas. Dois paradigmas de extração de características serão avaliados: embeddings de aprendizado de métrica sobre a imagem completa (Seção 4.1.2) e, como alternativa independente de padrão de pelagem, distâncias euclidianas entre keypoints anatômicos combinadas a uma rede neural siamesa, conforme Menezes et al. (2025). Quando a confiança da identificação ultrapassa o limiar pré-definido (ponto de partida de 90%), o bounding box correspondente e o ID atribuído são entregues ao módulo de rastreamento como gatilho de inicialização (ou de reancoragem, se o animal já estiver sendo rastreado).

- Rastreamento multi-objeto contínuo: um tracker tracking-by-detection (ByteTrack ou DeepSORT, a serem comparados experimentalmente conforme Seção 6, Fase 2) mantém a identidade do animal ao longo dos frames subsequentes, com reancoragem periódica por identificação dorsal para mitigar deriva de identidade (Seção 4.2.3). O rastreamento é realizado por câmera; a associação de identidades entre câmeras por homografia (Seção 4.5.3) não faz parte do escopo deste trabalho e é indicada como extensão futura.

- Buffer de sequência de bounding boxes: para cada ID rastreado, um buffer circular acumula os N bounding boxes mais recentes (janela de partida de 20 a 30 frames, conforme Seção 4.3.3 e 4.4.5), com os respectivos crops recortados e redimensionados para resolução fixa (ponto de partida de 224×224 pixels). A inferência opera por janela deslizante, com passo configurável conforme a granularidade temporal do comportamento monitorado.

- Classificação comportamental: o classificador de comportamento (arquitetura CNN + módulo temporal recorrente, com Transformer de vídeo como alternativa a ser comparada experimentalmente) recebe a sequência de N crops e infere a classe comportamental do animal rastreado — alimentação, ruminação, repouso deitado, em pé estático, locomoção e socialização/interação —, atualizando o rótulo a cada passo da janela deslizante.

### 5.3 Módulos de Software e Fluxo de Dados

O pipeline de software é organizado nos seguintes módulos:

- Captura: aquisição dos streams RTSP das câmeras via OpenCV, com timestamps sincronizados entre câmeras (útil para uma futura associação multi-câmera).

- Detecção e Re-ID: módulo de inferência YOLO para detecção e módulo de embedding dorsal para identificação, ambos otimizados para execução em tempo quase real na GPU do computador central.

- Tracking: módulo de rastreamento multi-objeto por câmera, com lógica de reancoragem por Re-ID, registrando trajetórias e IDs persistentes em banco de dados local (SQLite/PostgreSQL).

- Buffer e amostragem: módulo responsável por manter os buffers de sequência de BBs por ID ativo e disparar a inferência do classificador comportamental por janela deslizante.

- Classificação: módulo de inferência do classificador de comportamento, com suporte a múltiplas arquiteturas candidatas (CNN-LSTM, CNN-BiLSTM, TimeSformer) para comparação experimental.

- Logging e exportação: registro de todas as associações (ID do animal, timestamp, câmera, trajetória, comportamento inferido, confiança de cada etapa) em banco de dados local, com exportação periódica para análise offline e para composição do dataset final.

### 5.4 Protocolo de Cadastro e Calibração do Limiar de Confiança

O cadastro de cada animal no banco de referência de embeddings será realizado com múltiplas imagens dorsais capturadas em diferentes condições de iluminação, pose e momento do dia, seguindo a recomendação da literatura de que sistemas cross-farm ou com maior robustez requerem 10 ou mais imagens de referência por animal (Seção 4.1.4). O limiar de confiança de 90%, adotado como ponto de partida para o gatilho de identificação, será calibrado experimentalmente durante as sessões de coleta de campo (Fase 1 do Capítulo 6), avaliando o compromisso entre falsos positivos de identidade (associação incorreta que contamina uma trajetória) e falsos negativos (falha em disparar o gatilho, atrasando a inicialização do rastreamento).

De forma análoga, os parâmetros do tracker — limiares de IoU e confiança para associação, track age para preservação de IDs durante desaparecimentos temporários e janela de reaparecimento para recuperação de trajetória — serão calibrados com base nos valores de referência reportados na literatura (Seção 4.1.3) e ajustados às condições específicas do galpão monitorado.

### 5.5 Anotação e Estrutura do Dataset

Cada entrada do dataset produzido conterá: sequência de N crops do animal rastreado (imagens recortadas, formato .jpg), ID do animal (identificação biométrica dorsal), timestamp de início e fim da sequência, câmera de origem (identificador da câmera), trajetória (coordenadas do BB por frame), comportamento anotado (label) e a confiança de cada etapa do pipeline (identificação, rastreamento, classificação). As classes comportamentais consideradas são: alimentação, ruminação, repouso deitado, em pé estático, locomoção e socialização/interação, alinhadas ao etograma adotado pelos principais datasets públicos revisados na Seção 4.6.

Um subconjunto das sequências será anotado manualmente por observação direta em campo ou por revisão de vídeo, servindo de ground truth para avaliação do módulo de classificação automática, seguindo boas práticas de anotação documentadas na literatura (Seção 4.6.2) — incluindo revisão independente de um segundo anotador para verificação de consistência em uma amostra das sequências. Estratégias de augmentação de dados — flips horizontais, variações de brilho e contraste, random erasing e oversampling de classes minoritárias — serão aplicadas no treinamento do classificador comportamental para mitigar o desbalanceamento de classes discutido na Seção 4.4.4.

## 6. Design dos Experimentos

Os experimentos são organizados em quatro fases progressivas e interdependentes, cada uma correspondendo a uma etapa crítica do pipeline proposto: definição do posicionamento das câmeras, calibração do gatilho de identificação e do tracker, avaliação do rastreamento por câmera e avaliação da classificação comportamental por sequência de bounding boxes.

**Fase 0 — Definição do Posicionamento das Câmeras Fixas Inclinadas**

Objetivo: determinar o número, a posição e a inclinação das câmeras fixas que maximizem a cobertura da área útil do galpão de 40×15 m e das zonas funcionais prioritárias (comedouro, bebedouro, área de descanso), respeitando obstáculos físicos, pontos de fixação viáveis e restrições de custo.

Método: algoritmo genético adaptado de Sourav e Peschel (2022, Seção 4.5.2), com o galpão descrito por caixas e cilindros (colunas, comedouros, bebedouros e ventiladores de teto) e a oclusão verificada por ray casting. As câmeras candidatas ocupam pontos de fixação nas paredes e, quando houver, em colunas ou vigas; a inclinação e o ângulo mínimo de visada sobre o dorso são parâmetros calibrados com fotos de teste do próprio galpão; o campo de visão usa os valores horizontal e vertical da ficha técnica da câmera. A otimização é repetida para diferentes números de câmeras, produzindo a curva de cobertura em função do número de câmeras e do custo, a partir da qual se escolhe a configuração.

Validação de campo: a configuração escolhida será instalada e comparada com a simulação, por meio de imagens reais que mostrem se as áreas previstas como cobertas realmente o são e se a densidade de pixels sobre o animal é suficiente para a identificação; ajustes finos de posição e inclinação serão feitos conforme obstáculos reais não capturados no modelo.

Critério de sucesso: cobertura da área útil e das zonas prioritárias compatível com o objetivo de coleta (valor mínimo a definir com a orientação), com imagens do dorso que permitam identificação individual, usando o menor número de câmeras possível dentro do orçamento.

**Fase 1 — Calibração do Limiar de Confiança de Identificação e do Tracker**

Objetivo: determinar o limiar de confiança de identificação dorsal e os parâmetros do tracker (IoU, track age, janela de reaparecimento) que maximizam a correção do gatilho de rastreamento, minimizando tanto falsos positivos quanto falsos negativos de identidade.

Variáveis avaliadas: limiar de confiança de identificação (80%, 85%, 90%, 95%); limiares de IoU e confiança de associação do tracker; track age (frames de tolerância para desaparecimento temporário); janela de reaparecimento para recuperação de trajetória.

Métricas: taxa de acerto do gatilho de identificação (precisão e recall de identidade no primeiro frame de disparo); taxa de falsos positivos de identidade (animal errado associado à trajetória); taxa de reancoragem bem-sucedida após perda de rastreamento.

Critério de sucesso: limiar de confiança que minimize falsos positivos de identidade sem comprometer excessivamente a taxa de disparo do gatilho, em sessões controladas com animais de identidade conhecida.

**Fase 2 — Avaliação do Rastreamento por Câmera**

Objetivo: comparar trackers candidatos (ByteTrack, DeepSORT) quanto à preservação de identidade dentro do campo de visão de cada câmera, com e sem reancoragem periódica por identificação dorsal. A associação de identidades entre câmeras por homografia não faz parte do escopo.

Métricas: MOTA, IDF1 e HOTA, calculados sobre sessões de rastreamento de diferentes durações (minutos a horas); taxa de trocas de identidade (ID switches) por hora; impacto da reancoragem periódica por identificação dorsal na redução de deriva de identidade ao longo do tempo.

Protocolo: sessões de rastreamento com diferentes níveis de ocupação do galpão (poucos e muitos animais), comparando o desempenho com e sem reancoragem periódica por Re-ID dorsal e avaliando a robustez do tracker à oclusão mútua, que tende a ser maior com câmeras inclinadas.

**Fase 3 — Avaliação da Classificação Comportamental por Sequência de BBs**

Objetivo: avaliar o módulo de classificação comportamental a partir de sequências de bounding boxes extraídas pelo tracker, comparando diferentes tamanhos de janela (N) e arquiteturas de classificador candidatas.

Variáveis avaliadas: tamanho da janela de entrada N (10, 20, 30 frames); passo da janela deslizante; arquitetura do classificador (CNN-LSTM/CNN-BiLSTM como baseline recorrente, TimeSformer como alternativa Transformer); resolução dos crops (224×224 vs. 112×112).

Métricas: acurácia por classe comportamental, macro-F1 e matriz de confusão; impacto da qualidade do tracklet (presença de trocas de ID) na acurácia do classificador downstream; tempo de inferência por janela, relevante para a viabilidade de operação em tempo quase real.

Protocolo: validação cruzada sobre o dataset anotado (Seção 5.5), com ground truth de observação direta ou revisão de vídeo; análise estatística do desbalanceamento de classes e do efeito das estratégias de augmentação de dados sobre comportamentos minoritários.

## 7. Cronograma de Execução

O cronograma cobre o período de desenvolvimento até a entrega do TCC, de julho de 2026 a fevereiro de 2027, organizado em quatro períodos bimestrais.

| Atividade | Jul–Ago 2026 | Set–Out 2026 | Nov–Dez 2026 | Jan–Fev 2027 |
|---|---|---|---|---|
| Revisão bibliográfica complementar e consolidação do referencial teórico | ✓ |  |  |  |
| Simulação e otimização de cobertura para definição do número e posicionamento de câmeras (Fase 0) | ✓ |  |  |  |
| Configuração da infraestrutura de câmeras fixas e rede no galpão conforme configuração definida | ✓ | ✓ |  |  |
| Implementação do módulo de detecção e identificação dorsal (gatilho) | ✓ | ✓ |  |  |
| Calibração do limiar de confiança e dos parâmetros do tracker (Fase 1) |  | ✓ |  |  |
| Implementação do módulo de rastreamento multi-objeto por câmera |  | ✓ | ✓ |  |
| Avaliação do rastreamento por câmera (Fase 2) |  |  | ✓ |  |
| Implementação do buffer de sequência de BBs e do classificador comportamental |  |  | ✓ |  |
| Sessões de coleta de dados no galpão |  |  | ✓ | ✓ |
| Anotação manual e validação por especialistas |  |  | ✓ | ✓ |
| Avaliação da classificação comportamental por sequência de BBs (Fase 3) |  |  |  | ✓ |
| Análise dos resultados e redação final do TCC |  |  |  | ✓ |

**Referências**

ABBAS, K. et al. Vision transformer-based multi-camera multi-object tracking framework for entire-barn dairy cow tracking. ArXiv, 2025.

ADRIAENS, I. et al. Video-based analysis of dairy cow behaviour: detection of lying-down and standing-up transitions from bounding-box properties. 2022.

AHMED, M. et al. YOLOv8-BS: an integrated method for identifying stationary and moving beef cattle behaviors. 2025.

ANDREW, W. et al. Automatic individual Holstein Friesian cattle identification via selective local coat pattern matching in RGB-D imagery. In: IEEE International Conference on Image Processing (ICIP), 2016.

AOU, S.; YAMAMOTO, Y.; NAKAMURA, K.; TANIGUCHI, Y. Multi-camera tracking of dairy cows using rotated bounding boxes. 2024.

AYADI, S. et al. Dairy cow rumination detection: a deep learning approach. In: International Conference on Intelligent Systems Design and Applications, 2021.

BOŠNJAK, A. et al. How many images are required to recognize a cow? 2025.

CABEZAS, J. et al. Analysis of accelerometer and GPS data for cattle behaviour identification and classification with multiple ML algorithms. 2022.

CAO, Z. et al. Semi-automated annotation for video-based beef cattle behavior recognition. 2025.

CHAE, J.-W. et al. Video-based analysis of cattle behaviors: improved classification using FlowEQ temporal input transformation. 2024.

DUBOURVIEUX, F. et al. Cumulative unsupervised multi-domain adaptation for Holstein cattle re-identification. 2023.

FANG, X. et al. 8-Calves image dataset for cattle tracking under occlusion. 2025.

FERREIRA, R. et al. Using dorsal surface for individual identification of dairy calves using depth images and convolutional neural networks. 2022.

FUENTES, A. et al. Deep learning-based hierarchical cattle behavior recognition with spatiotemporal information. 2020.

FUENTES, A. et al. Multiview monitoring of individual cattle behavior based on action recognition and tracking. Animals (MDPI), 2023.

GAO, G. et al. CNN-Bi-LSTM: a complex environment-oriented cattle behavior classification model using video sequence. 2023.

GAO, J. et al. Towards self-supervision for video identification of individual Holstein-Friesian cattle: making the most of video data. 2021.

GUO, Y. et al. BiGRU-attention based cow behavior classification using video data for precision livestock farming. 2021.

GUO, Y. et al. Vision-based cow tracking and feeding monitoring for autonomous livestock farming. 2023.

GUZHVA, O. et al. Now you see me: convolutional neural network based tracker for dairy cows. 2018.

HAN, S. et al. Knowledge-enhanced deep learning for identity-preserved multi-camera cattle tracking. Agriculture, 2025.

HAN, Y. et al. Beef cattle abnormal behaviour recognition based on dual-branch feature extraction. 2024.

HAO, W. et al. YSD-BPTrack: a multi-object tracking framework for calves in occlusion scenarios. 2025.

HU, Y. et al. Behavior recognition of cage-free multi-broilers based on spatiotemporal attention module and 3D-ResNet50. 2024.

KURRAS, F.; JAKOB, M. Smart dairy farming — the potential of automatic monitoring of individual cow behavior. 2024.

KYAW, P. P. et al. Automatic cattle identification system based on color point cloud data and deep learning. 2025.

LAUER, J. et al. Multi-animal pose estimation, identification and tracking with DeepLabCut. Nature Methods, 2022.

LI, G. et al. A new method for non-destructive identification and tracking of multi-cattle behavior. 2024.

LI, K. et al. A new dataset for video-based cow behavior recognition (CBVD-5). 2024.

LIU, H.; GAO, J.; BARAN, D.; MONTOUT, A. X.; CAMPBELL, N. W.; DOWSEY, A. W. Cattle-CLIP: a multimodal framework for cattle behaviour recognition from video. ArXiv:2510.09203, 2025.

MARTINEZ-RAU, L. et al. Daylong acoustic recordings of grazing and rumination activities in cattle. 2023.

MEENA, S. D.; AGILANDEESWARI, L. Smart animal detection and counting framework for monitoring livestock using SLOD. 2021.

MENEZES, G. L.; ALVES, A. A. C.; NEGREIRO, A.; FERREIRA, R. E. P.; HIGAKI, S.; CASELLA, E.; ROSA, G. J. M.; DOREA, J. R. R. Color-independent cattle identification using keypoint detection and Siamese neural networks in closed- and open-set scenarios. Journal of Dairy Science, v. 108, p. 9662–9680, 2025.

MG, W. H. E. et al. Customized tracking algorithm for robust cattle detection and tracking in crowded pens. 2024.

MON, S. L. et al. AI-enhanced real-time cattle identification system through tracking and voting. 2024.

MYINT, B. B. et al. Development of a real-time cattle lameness detection system using tracking and segmentation. 2024.

NASIR, M. F. et al. Multi-camera fusion and bird-eye view location mapping for deep learning-based cattle behavior monitoring. Artificial Intelligence in Agriculture, 2025.

NGUYEN, C. H. et al. Video-based cattle identification and action recognition. 2021.

NIDHI, M. H. et al. Review: multiobject tracking in livestock — from farm animal management to computer vision. 2025.

NOE, S. M. et al. Comparing state-of-the-art deep learning algorithms for the automatic monitoring of dairy cattle. 2023.

NOE, S. M. et al. Optimizing black cattle tracking in complex open ranch environments using YOLOv8-MCMCT. 2025.

ODO, A. et al. Re-identification for long-term tracking and management of health in livestock. 2025.

PEREIRA, T. D. et al. SLEAP: a deep learning system for multi-animal pose tracking. Nature Methods, 2022.

PERNEEL, M. et al. Consistent multi-animal pose estimation in cattle using dynamic Kalman filtering. 2025.

PERNEEL, M. et al. Dynamic multi-behaviour, orientation-invariant re-identification of Holstein dairy cows in a commercial barn. Sensors (Basel), 2025.

PSOTA, E. et al. Long-term tracking of group-housed livestock using keypoint detection and map estimation. 2020.

QI, H. et al. Dynamic bottleneck module fusing dynamic convolution and sparse self-attention for cattle identification. 2025.

QIAO, Y. et al. C3D-ConvLSTM based cow behaviour classification using video data for precision livestock farming. 2022.

RAMESH, M.; REIBMAN, A.; BOERMAN, J. Eidetic recognition of cattle using keypoint alignment. 2023.

RAO, S. et al. Video-based cattle behaviour detection for digital twin development in precision livestock farming. 2026.

RICE, E. M.; COSTA, J. H. C. Real-time localization system for dairy cattle in a commercial free-stall barn. 2021.

SHARMA, A. et al. Universal bovine identification via depth data and deep metric learning. ArXiv, 2024.

SHARMA, A. et al. Universal bovine identification via depth data and deep metric learning. Computers and Electronics in Agriculture, 2025.

SIEGFORD, J. et al. The quest to develop automated systems for monitoring animal behavior and welfare. 2023.

SIM, H. et al. Enhanced DeepSORT and StrongSORT for multicattle tracking with optimized detection. 2025.

SOURAV, A. A.; PESCHEL, J. Visual sensor placement optimization with 3D animation for cattle pen monitoring. 2022.

STURMAN, O. et al. Deep learning-based behavioral analysis reaches human accuracy and is capable of outperforming human experts. 2020.

TONG, L. et al. Research on cattle behavior recognition and multi-object tracking. 2024.

TOULEMONDE, A.-C. et al. Assessing the reliability of camera-based identification, activity and behavior monitoring for dairy cows. 2026.

TU, S. et al. Automated behavior recognition and tracking of group-housed pigs with the Transformer. 2022.

TU, S. et al. Tracking and behavior analysis of group-housed pigs based on a multi-object tracking algorithm. 2024.

WANG, B. et al. Open-set recognition of individual cows based on spatial feature transformation (ResSTN). Animals (MDPI), 2024a.

WANG, M. et al. A tracking-by-classification approach for continuous individual monitoring of dairy cows in free-stall barns. 2026.

WANG, M. et al. Towards re-identification for long-term tracking of group housed dairy cows. 2022.

WANG, R. et al. An ultra-lightweight method for individual identification of cow-back pattern images (LightCowsNet). Expert Systems with Applications, 2024b.

WANG, Y. et al. ShuffleNet-Triplet: a lightweight re-identification network for dairy cattle in complex environments. 2023.

WU, C. et al. MTW-BYTE: research on embedded algorithms for cow behavior recognition in free-style barns. 2026.

WU, D. et al. Using a CNN-LSTM for basic behaviors detection of a single dairy cow in a complex environment. 2021.

XIAO, J. et al. Cow identification in free-stall barns based on an improved Mask R-CNN and Fisher-selected dorsal shape features. 2022.

YAMAMOTO, Y. et al. Entire-barn dairy cow tracking framework for multi-camera systems. 2025.

YANG, L. et al. Fusion of RetinaFace and improved FaceNet for individual cow identification. 2023.

YAO, L. et al. SideCow-VSS: a video semantic segmentation dataset and benchmark for dairy cow monitoring. 2025.

YI, J. et al. Argus: enabling cross-camera collaboration for video analytics on distributed smart cameras. 2024.

YIN, X. et al. Using an EfficientNet-LSTM for the recognition of single cow's motion behaviors in a complicated background. 2020.

YU, P. et al. Holstein-Friesian re-identification using multiple cameras and self-supervision. Computers and Electronics in Agriculture, 2024.

YU, R. et al. Research on automatic recognition of dairy cow daily behaviors based on Res-DenseYOLO. 2024.

YU, Z. et al. Automatic detection method of dairy cow feeding behaviour based on DRN-YOLO. 2022.

ZHANG, Y. et al. A time-series neural network for pig feeding behavior recognition from video. 2024.

ZHANG, Y. et al. BECA: a computer vision dataset for long-term recognition in beef cattle. Scientific Data, v. 13, artigo 7, 2026.

ZHANG, Y. et al. ByteTrack: multi-object tracking by associating every detection box. ECCV, 2022.

ZHENG, Z. et al. YOLO-BYTE: an efficient multi-object tracking algorithm for automatic monitoring of dairy cattle. 2023.

ZHOU, S. et al. Foundations of livestock behavioral recognition: ethogram analysis and standardization. 2025.

ZIA, A. et al. CVB: a video dataset of cattle visual behaviors. 2023.

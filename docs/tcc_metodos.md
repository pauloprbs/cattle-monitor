# TCC — versão enxuta para o agente (Seções 1, 3, 5, 6 e 7)

> Gerada a partir de tcc.md. Omite 2 (questões), 4 (trabalhos correlatos) e as referências. Para a revisão de literatura, consulte tcc.md.

## 1. Introdução e Justificativa

O monitoramento individual de bovinos em ambientes de confinamento é um problema central da pecuária de precisão. Sistemas tradicionais de identificação recorrem a dispositivos físicos — brincos eletrônicos (RFID), microchips subcutâneos ou tatuagens — que implicam manejo invasivo, geram estresse animal e estão sujeitos a falhas mecânicas como perda ou dano da marca. A visão computacional oferece uma via não invasiva, capaz de reconhecer animais e inferir seu comportamento de forma contínua e remota a partir de características visuais intrínsecas, como o padrão dorsal de pelagem e a dinâmica de movimento de cada indivíduo.

Este trabalho propõe um sistema de monitoramento comportamental para galpões de confinamento baseado em um pipeline de quatro etapas encadeadas. Primeiro, um módulo de identificação biométrica dorsal opera como gatilho de inicialização: ao detectar um animal em qualquer frame com grau de confiança acima de um limiar pré-definido (ponto de partida de 90%), o sistema aciona um módulo de rastreamento multi-objeto (MOT), que assume a responsabilidade de manter a identidade daquele animal ao longo dos frames subsequentes, independentemente de mudanças de pose, oclusão parcial ou deslocamento dentro do campo de visão da câmera. Terceiro, o tracker entrega uma sequência de N bounding boxes (BBs) consecutivos — um tracklet — que delimita a posição do animal ao longo de uma janela temporal. Quarto, essa sequência de BBs alimenta um classificador de comportamento baseado em modelagem temporal, que infere o estado comportamental do animal (alimentação, ruminação, repouso, locomoção, socialização, entre outros) a partir da dinâmica da sequência, e não de um frame isolado.

Diferentemente de propostas anteriores deste mesmo programa de pesquisa que exploraram câmeras PTZ em varredura panorâmica, o presente trabalho adota câmeras fixas, instaladas em posição elevada e inclinadas para o interior de um galpão de confinamento de 40×15 metros com pé-direito de aproximadamente 4 metros. A adoção de câmeras fixas, em vez de PTZ, elimina a necessidade de controle mecânico em tempo real e simplifica a predição de trajetória pelo filtro de Kalman utilizado pelos trackers multi-objeto, uma vez que a geometria da cena permanece estável entre frames. A inclinação das câmeras permite cobrir uma área maior por câmera do que a instalação em nadir, que nesse pé-direito exigiria dezenas de câmeras para cobrir o galpão. O número, a posição e a inclinação das câmeras não são premissas fixadas a priori: constituem um dos objetos de investigação deste trabalho, definidos por otimização (algoritmo genético) com base em critérios de cobertura da área útil, obstáculos físicos (como ventiladores de teto) e viabilidade de custo e infraestrutura. A associação de identidades entre câmeras por homografia (gêmeo digital do galpão) e o uso de uma plataforma móvel em trilhos ficam como extensões para trabalhos futuros, de modo que o escopo se concentre nos fundamentos: coletar, anotar e treinar os modelos de identificação e de comportamento com câmeras fixas.

O papel da identificação dorsal como gatilho de instância única — em vez de reconhecimento contínuo a cada frame — é uma escolha de arquitetura com respaldo direto na literatura: sistemas de tracking-by-classification (Wang et al., 2026) e de ancoragem periódica de identidade por reconhecimento facial ou por Re-ID (Han et al., 2025; Odo et al., 2025) demonstram que a reancoragem biométrica intermitente, combinada a um tracker robusto, é suficiente para preservar identidades ao longo de sessões de monitoramento de horas ou dias, sem o custo computacional de rodar o modelo de identificação em cada frame. Essa arquitetura de gatilho de alta confiança seguido de rastreamento contínuo e classificação por sequência é o núcleo metodológico deste TCC e orienta tanto a revisão de trabalhos correlatos (Seção 4) quanto o desenho experimental (Capítulo 6) apresentados a seguir.

O produto final deste trabalho será um sistema funcional de monitoramento comportamental, avaliado empiricamente em condições reais de campo, acompanhado de um dataset anotado que combina identidade biométrica individual, trajetórias de rastreamento e rótulos comportamentais temporais — uma combinação de dados ainda escassa na literatura, especialmente para rebanhos holandeses mantidos em confinamento sob condições tropicais brasileiras, contexto pouco representado nos benchmarks públicos hoje disponíveis, construídos majoritariamente em fazendas de clima temperado na Europa e na América do Norte.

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


# Metodologia e Resultados (até 16/12/2026)

Os detalhes de cada experimento estão em [`diario_experimentos.md`](diario_experimentos.md) e as tabelas completas em `results/`.

## 1. Pipeline e onde estamos

```mermaid
flowchart LR
    A[Vídeo de câmera fixa] --> B[Detecção<br/>YOLO11n]
    B --> C[Tracking por câmera<br/>ByteTrack / BoT-SORT]
    C --> D[Identificação<br/>do animal]
    C --> E[Comportamento<br/>5 classes, por trilha]
```

| etapa | dataset | situação |
|---|---|---|
| Comportamento | CBVD-5 (vacas leiteiras, 537 vídeos de 10 s anotados) | **fechada**, nível do estado da arte |
| Detecção + tracking | 8-Calves (1 vídeo de 1 h, 8 bezerras com identidade) | primeira rodada feita (T01) |
| Identificação | 8-Calves | próximo passo, a discutir |

## 2. Comportamento (CBVD-5)

### 2.1 Dados e classes

- Anotação no formato AVA: uma caixa por vaca por segundo, só nos segundos 2 a 7 de cada vídeo.
  O dataset **não tem identidade** das vacas.
- Os rótulos são multirrótulo (postura + atividade). Convertemos para **5 classes exclusivas**,
  com a atividade valendo mais que a postura: alimentação, bebendo, ruminação, deitado, em pé.
- 82% da ruminação acontece com a vaca deitada. Por isso ruminação × deitado é, quase sempre,
  a mesma imagem, e a diferença é a mastigação. Esse é o erro principal de todos os modelos.
- Classes desbalanceadas (bebendo ≈ 3%), então a métrica principal é o **macro-F1**.

### 2.2 Problemas na divisão oficial

A divisão treino/validação/teste que vem com o dataset não pode ser usada:

1. **O teste oficial é cópia da validação** (mesmos 50 vídeos, mesmas linhas).
2. **Vazamento:** 5 vídeos aparecem no treino e na validação.
3. As amostras de um mesmo vídeo são quase idênticas (mesmas vacas, 1 s de distância), então
   dividir por amostra, e não por vídeo, põe quase-duplicatas no treino e no teste.

**O que fizemos:** juntamos treino e validação oficiais e redividimos **por vídeo**, em
**blocos de 10 vídeos com IDs contíguos** (vídeos vizinhos tendem a ser da mesma gravação e
ficam juntos). Limitação que continua: sem identidade no dataset, as mesmas vacas podem
aparecer no treino e no teste; o teste mede generalização para clipes novos do mesmo rebanho.

### 2.3 Protocolo de avaliação

- **Fase inicial (E01–E12):** uma divisão fixa 70/15/15, com 3 sementes por modelo.
  Percebemos que o teste dessa divisão era atípico (86% das vacas deitadas estavam ruminando,
  contra ~50–60% no treino).
- **Protocolo final (E13–E15): validação cruzada de 5 partições por blocos de vídeo.** Cada
  partição é o teste uma vez; dos blocos restantes, 15% são validação (escolha de época e de
  hiperparâmetros) e o resto é treino. **Cada vídeo é testado exatamente uma vez.** Relatamos a
  média ± desvio dos folds e o macro-F1 agregado sobre todos os vídeos.
- Só de trocar os vídeos de teste, o macro-F1 de um mesmo modelo varia de 0,645 a 0,735 entre
  os folds. **Um número de divisão única tem ±3–4 pp de ruído.**

### 2.4 Como os outros trabalhos dividem os dados

| trabalho | divisão | avaliação |
|---|---|---|
| Li et al. 2024 (artigo do CBVD-5) | aleatória por amostra, 70:20:10 (segundo o *Animals* 2026; não confirmado no original) | mAP, detecção multirrótulo |
| Li et al., *Animals* 2026 (comparável) | própria, por vídeo, estratificada pela classe dominante: 295/98/99 de 492 vídeos | divisão única, sem validação cruzada |
| este trabalho | própria, por blocos de 10 vídeos contíguos (537 vídeos) | validação cruzada de 5 partições |

- O *Animals* 2026 também divide por vídeo para evitar vazamento e reconhece que não consegue
  garantir vacas e câmeras diferentes entre os conjuntos. A comparação com ele é válida.
- Nenhum trabalho lido menciona que o teste oficial é cópia da validação nem os vídeos repetidos
  entre treino e validação. A busca não foi exaustiva, então isso vai como achado documentado,
  não como "ninguém notou".
- Diferenças a nosso favor: blocos contíguos mantêm vídeos da mesma gravação juntos (a
  estratificação por vídeo pode separá-los), e a validação cruzada mede o efeito da escolha dos
  vídeos de teste. Segundo o artigo, as sementes variam ~0,6 pp; entre folds, variamos ±3–4 pp.
- Diferença a registrar: eles usam 492 vídeos e nós 537; o conjunto não é idêntico.
- A conferir nos PDFs antes de citar: a divisão aleatória do artigo original e a frase sobre as
  sementes do *Animals* 2026 (lida de forma parcial).

### 2.5 Modelos

Entrada: recorte quadrado da caixa da vaca (224 px). Todos os modelos partem de pesos
pré-treinados (**transfer learning**), de duas formas:

| forma | o que treina | modelos |
|---|---|---|
| backbone congelado (extração de features) | só a cabeça de classificação | ResNet18 (ImageNet), CLIP ViT-B/16, DINOv2-B |
| **ajuste fino parcial** (fine-tuning) | cabeça + últimos blocos do backbone | ResNet18 (layer4), EfficientNetV2-S e ConvNeXt-T (último estágio), DINOv2-B (2 últimos blocos) |
| ajuste fino completo | rede inteira | R(2+1)D-18 (vídeo, Kinetics), só no experimento de duas etapas |

Sobre isso:

- **Suavização na trilha:** as caixas do mesmo animal são ligadas entre segundos por
  sobreposição (IoU), e as probabilidades são promediadas ao longo da trilha. Não treina nada;
  no pipeline final esse papel é do tracker.
- **Ensemble:** média das probabilidades de vários modelos.
- Treino: AdamW, perda ponderada pela frequência das classes, bf16, parada antecipada pelo
  macro-F1 da validação.

### 2.6 Resultados (validação cruzada, macro-F1 com média na trilha)

| modelo | treino | macro-F1 (média ± dp dos folds) | agregado | acurácia |
|---|---|---|---|---|
| CLIP ViT-B/16 | congelado | 0,655 ± 0,021 | 0,660 | 71,6% |
| ResNet18 | ajuste fino | 0,667 ± 0,031 | 0,672 | 73,4% |
| DINOv2-B | congelado | 0,670 ± 0,029 | 0,679 | 72,6% |
| EfficientNetV2-S | ajuste fino | 0,688 ± 0,034 | 0,696 | 73,8% |
| **DINOv2-B** | **ajuste fino** | **0,696 ± 0,018** | **0,707** | 74,0% |
| **Ensemble** (ajustados + DINOv2 congelado) | — | 0,716 ± 0,037 | **0,722** | **76,0%** |
| Li et al., *Animals* 2026 (referência) | modelo de vídeo, divisão única | — | 0,7246 | 75,5% |

Leitura:

- **Pré-treino:** com backbone congelado, DINOv2 > CLIP (CLIP sofre com as cenas de curral,
  muitas em infravermelho).
- **Ajuste fino importa mais que o pré-treino:** ajustar os 2 últimos blocos do DINOv2 dá o
  melhor modelo único e o mais estável entre folds.
- **Estado da arte:** o ensemble empata com o melhor trabalho comparável, só que em validação
  cruzada (mais exigente) e com frame único. Ressalva: a combinação do ensemble foi escolhida
  olhando o resultado agregado; o ensemble de todos os modelos (0,716) serve de limite inferior.

### 2.7 O que não funcionou (e por quê)

| tentativa | resultado |
|---|---|
| Sequência temporal (16 frames + LSTM) | não ganha do frame único, nem congelado nem ajustado |
| Duas etapas: modelo de vídeo 3D só para ruminação × deitado | sem ganho (0,680 × 0,682) |
| Correção do desvio de prior entre vídeos (EM, sem rótulos) | estima bem o prior, macro-F1 não sobe |
| Augmentation forte (luz, cinza, ruído, recorte) | mesma média, só menos variância |
| Taxa de aprendizado menor no backbone | pior na validação |

Causas encontradas para o erro ruminação ↔ deitado:

1. **Rótulo intermitente:** 19% das trilhas de vacas deitadas alternam entre as duas classes em
   poucos segundos.
2. **Prior varia entre conjuntos de vídeos:** a fração de ruminação entre vacas deitadas vai de
   47% a 71% entre as partições da validação cruzada, e chegou a 86% no teste da divisão fixa
   (contra 60% no treino). Quando a imagem não decide, o modelo segue a proporção do treino e
   erra quando ela muda.
3. **Atalho de iluminação:** o modelo associa dia/noite (infravermelho) à classe.
4. **Sinal de mastigação fraco:** um diagnóstico de movimento na caixa separa pouco as duas
   classes (AUC 0,56–0,58 no teste), com 112 ou 224 px.

## 3. Detecção e tracking (8-Calves), primeira rodada

- **Detector:** YOLO11n (pré-treinado no COCO, ajustado nos 500 frames de treino do dataset):
  mAP50:95 0,633 no vídeo (o paper do dataset reporta 0,610 para o mesmo modelo).
- **Trackers:** ByteTrack e BoT-SORT. Limiares ajustados só nos primeiros 20% do vídeo;
  avaliação nos 80% restantes (45 min).

| detecções | tracker | HOTA | MOTA | IDF1 | trocas de ID/h |
|---|---|---|---|---|---|
| YOLO11n | BoT-SORT, padrão | 0,333 | 0,952 | 0,265 | 578 |
| YOLO11n | BoT-SORT, ajustado | **0,401** | 0,944 | **0,379** | **165** |
| caixas anotadas (oráculo) | BoT-SORT, padrão | 0,695 | 1,000 | 0,594 | 58 |
| paper do 8-Calves (YOLOv8m) | BoT-SORT, padrão | — | 0,922 | 0,269 | — |

O que cada métrica mede (todas usam IoU ≥ 0,5 entre caixa prevista e anotada como acerto):

| métrica | mede | nosso valor (BoT-SORT ajustado) | leitura |
|---|---|---|---|
| mAP50 / mAP50:95 | detecção: precisão × recall do detector; a segunda exige caixas mais justas (IoU 0,5 a 0,95) | 0,985 / 0,633 | acha praticamente todas as bezerras; caixas nem sempre justas |
| MOTA | 1 − (perdidas + falsas + trocas) / total de caixas; cada troca conta uma vez só | 0,944 | dominada pela detecção; quase não vê as trocas |
| IDF1 | F1 de identidade: fração do tempo em que cada animal mantém o ID certo | 0,379 | ID certo em ~38% do tempo |
| HOTA = √(DetA × AssA) | equilíbrio entre detecção (DetA) e associação (AssA) | 0,401 (DetA 0,761, AssA 0,212) | detecção boa, associação fraca |
| trocas de ID/h | quantas vezes um animal real mudou de ID | 165 | ~1 troca a cada 20 s, somando as 8 |

**O problema não é encontrar os animais, é saber quem é quem.**

- Com a configuração padrão reproduzimos o paper (IDF1 ~0,27); o ajuste reduz as trocas de
  identidade em ~3×.
- **Mesmo com caixas perfeitas o IDF1 fica em ~0,6:** as trocas acontecem quando as bezerras
  se cruzam. O tracking serve para janelas curtas (suavizar comportamento), mas não mantém a
  identidade do animal por horas.
- Ressalvas: um vídeo só; HOTA com implementação própria (ainda não conferida com o TrackEval).

## 4. Próximos passos (para alinhar)

1. **Identificação:** classificador das 8 bezerras sobre os recortes do 8-Calves (o paper
   chega a 73% de acurácia com ConvNeXtV2), usando a divisão temporal do paper.
2. **Reancoragem do tracking pela identificação:** corrigir periodicamente o ID das trilhas
   com o classificador e medir o ganho de IDF1. Junta tracking e identificação numa
   contribuição só.
3. Conferir o HOTA com o TrackEval e rodar os trackers no vídeo inteiro.
4. Escrita: atualizar `tcc_metodos.md` com o protocolo de validação cruzada e estes resultados.

Perguntas para o professor:

- A validação cruzada por vídeo + comparação com o *Animals* 2026 é suficiente como resultado
  de comportamento, ou vale algum experimento a mais?
- Identificação + reancoragem é um bom fechamento para o TCC dentro do prazo (~março/2027)?

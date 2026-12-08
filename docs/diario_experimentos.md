# Diário de experimentos

Registro cronológico de tudo que foi testado: hipótese, comando, resultado e conclusão.
Serve de fonte para o capítulo de resultados do TCC.

**Como registrar:** cada experimento vira uma entrada `E<nn>` no fim do arquivo, a partir do
modelo no final deste documento. A entrada também vai para o quadro-resumo. Use números do test
só para relatar; decisões (melhor época, escolha de variante) usam o val. Experimento que deu
errado ou não mostrou diferença também entra.

Detalhes de cada run ficam em `results/<run>/` (`metrics.json`, `confusion_matrix.csv`,
`history.csv`, `config.yaml`, `train.jsonl`). Tabelas consolidadas em `results/comparison.md` e
`results/ablation_temporal.md`.

---

## Dataset e divisão dos dados

### CBVD-5

- **Origem:** Li et al. (2024), disponível no Kaggle; 107 vacas segundo a revisão (docs/tcc.md).
  Nos vídeos: vacas holandesas em free-stall, câmeras fixas, muita oclusão por grades e outras vacas. Baixado com `scripts/download_datasets.py cbvd5` para `data/cbvd-5/`.
- **Vídeos:** 1920x1080, 25 fps, 10 s cada. 887 arquivos mp4 (687 em `videos/videos/` e 200 em
  `videos_add/`), dos quais **537 têm anotação**. Os outros 350 não são usados.
- **Formato da anotação (AVA):** uma linha por rótulo: `video_id, segundo, x1, y1, x2, y2,
  action_id, person_id`, com a caixa normalizada entre 0 e 1. Só os segundos 2 a 7 de cada vídeo
  são anotados, uma caixa por vaca visível por segundo.
- **Rótulos:** 5 ações, em dois grupos. Postura: `stand` (1), `lying down` (2). Atividade:
  `foraging` (3), `drinking water` (4), `rumination` (5). Uma caixa costuma ter uma postura e,
  opcionalmente, uma atividade (é multirrótulo).
- **Sem identidade:** `person_id` é sempre 1. Não dá para saber qual vaca é qual, nem entre
  vídeos nem dentro do mesmo vídeo.

Combinações de rótulos por caixa (train + val oficiais):

| combinação | caixas | vira a classe |
|---|---|---|
| stand | 8.272 | `em_pe` |
| stand + foraging | 5.676 | `alimentacao` |
| lying + rumination | 4.955 | `ruminacao` |
| lying | 4.505 | `deitado` |
| stand + rumination | 1.124 | `ruminacao` |
| stand + drinking | 738 | `bebendo` |
| outras (lying + foraging, stand + lying, só atividade) | 54 | descartadas ou pela atividade |

**82% da ruminação acontece com a vaca deitada.** Por isso `ruminacao` e `deitado` são, na
maioria dos casos, a mesma imagem (vaca deitada), e a diferença é a mastigação.

### Mapeamento para 5 classes (decisão de 02/12)

Uma classe por caixa, com prioridade da atividade sobre a postura: `foraging` → `alimentacao`,
`drinking` → `bebendo`, `rumination` → `ruminacao`. Sem atividade, fica a postura: `lying` →
`deitado`, `stand` → `em_pe`. Caixas com `stand` e `lying` ao mesmo tempo (13) são descartadas.
Código: `src/cattle_monitor/behavior/cbvd5.py` (`map_label`).

### Problemas da divisão oficial e como foram tratados

A divisão oficial (`ava_train`, `ava_val`, `ava_test`) **não pode ser usada**, por três motivos
verificados nos arquivos:

1. **Não existe test independente.** O `ava_test_v2.1.csv` é cópia exata do `ava_val_v2.1.csv`:
   os mesmos 50 vídeos (IDs 341 a 394) e as mesmas 3.761 linhas. Avaliar no test oficial seria
   avaliar no conjunto usado para escolher o modelo.
2. **Vazamento entre train e val.** Os vídeos 341, 344, 345, 393 e 394 têm anotações no train e
   no val. O modelo veria no treino as mesmas cenas em que é avaliado.
3. **Amostras do mesmo vídeo são quase idênticas.** As caixas de um vídeo nos segundos 2 a 7 são
   as mesmas vacas, na mesma cena, a 1 s de distância. Dividir por amostra (e não por vídeo)
   colocaria quase-duplicatas em train e test.

**Solução adotada (02/12):** juntar train e val oficiais (descartando o test) e redividir **por
vídeo**, em **blocos de 10 IDs de vídeo contíguos**, sorteados para train/val/test na proporção
70/15/15 (semente 42). Blocos contíguos são uma precaução extra: vídeos com IDs vizinhos
provavelmente vêm da mesma gravação, com as mesmas vacas e o mesmo enquadramento, e assim ficam
juntos no mesmo split. Verificado: nenhum vídeo aparece em mais de um split.
Código: `split_by_video_blocks` em `cbvd5.py`; resumo em `data/cbvd-5-prep/split_summary.txt`.

| split | vídeos | amostras | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|---|---|
| train | 377 | 17.566 | 3.673 | 521 | 4.160 | 3.348 | 5.864 |
| val | 80 | 4.332 | 1.095 | 90 | 724 | 851 | 1.572 |
| test | 80 | 3.413 | 943 | 133 | 1.195 | 306 | 836 |

### Limitações que continuam (relatar no TCC)

- **As mesmas vacas aparecem em train e test.** Sem identidade no dataset, não há como dividir
  por animal. O test mede generalização para **clipes novos** do mesmo rebanho e da mesma
  instalação, não para outros animais ou fazendas.
- **A proporção de classes varia entre os splits.** `deitado` é 19% do train, 20% do val e só 9%
  do test; `ruminacao` é 24%, 17% e 35%. É efeito da divisão por blocos (cada bloco é uma cena) e
  ajuda a explicar diferenças entre val e test. Por isso a métrica principal é o macro-F1, e as
  comparações usam 3 sementes.
- **Números de outros trabalhos no CBVD-5 não são diretamente comparáveis** se usaram a divisão
  oficial (com o vazamento acima) ou outra formulação da tarefa (por exemplo, detecção
  multirrótulo avaliada por mAP). Conferir em cada artigo antes de comparar.

---

## Quadro-resumo

Comportamento, CBVD-5, 5 classes. Test com 3.413 clipes. "± dp" = desvio entre sementes.

| ID | data | run | o que muda | acurácia | macro-F1 | macro-F1 val | conclusão |
|---|---|---|---|---|---|---|---|
| E01 | 02/12 | `A_frozen` | baseline A: ResNet18 congelada + LSTM, 16 frames | 0,688 | 0,651 | 0,601 | referência |
| E02 | 02/12 | `B_finetune` | baseline B: layer4 descongelada | 0,774 | 0,704 | 0,676 | +5 pp sobre A; overfitting forte |
| E03 | 02/12 | `A_frozen_{lstm,center,mean}_s{1,2,3}` | A: 16 frames x frame único x média | 0,708 / **0,720** / 0,704 | 0,641 / **0,666** / 0,646 | ~0,61 nas três | sequência não ajuda no A |
| E04 | 04/12 | `B_finetune_center` | B só com o quadro anotado | 0,768 | **0,719** | 0,674 | sequência não ajuda no B |
| E05 | 04/12 | `B_finetune_aug_center` | E04 + augmentação | 0,764 | 0,689 | 0,676 | não reduz o overfitting; empate no val |
| E06 | 04/12 | `B_finetune_center_lrb1e-05` | E04 com taxa do backbone 1e-5 (era 1e-4) | 0,765 | 0,687 | 0,627 | pior no val; overfitting igual |
| E07 | 04/12 | `B_finetune_center_s{1,2,3}` | E04 com 3 sementes | 0,748 ± 0,011 | 0,692 ± 0,011 | 0,670 | B supera A (+2,6 pp test, +5,6 pp val) |
| E08 | 07/12 | `B_finetune_center_s1` + `C_chew_s1` | duas etapas: R(2+1)D-18 decide ruminação x deitado | 0,742 | 0,680 | 0,690 | sem ganho (etapa 1 sozinha: 0,682); teto 0,830 |
| E09 | 07/12 | `B_finetune_center_s{1,2,3}` + trilhas | E07 com média das probabilidades na trilha (IoU) | 0,764 | 0,708 ± 0,005 | 0,683 | +1,6 pp, ganho nas 3 sementes; limiar no val não ajuda |
| E10 | 07/12 | — | diagnóstico de movimento ruminação x deitado (112 e 224 px) | — | — | — | AUC test 0,56–0,58: sinal fraco, resolução não ajuda |
| E11 | 07/12 | `B_finetune_center_s{1,2,3}` | correção de desvio de prior por EM (sem rótulos) | — | 0,691 ± 0,011 | 0,648 | estima bem o prior, macro-F1 não sobe |
| E12 | 07/12 | `B_finetune_efficientnet_v2_s_center_s{1,2,3}` + trilhas | EfficientNetV2-S no lugar da ResNet18 | 0,784 | 0,719 ± 0,007 | 0,703 | melhor no val e no test; trilha soma pouco |
| E14 | 08/12 | `*_cv5f{0..4}_s1` | validação cruzada 5 folds por blocos de vídeo (EffNetV2-S + trilha) | 0,738 (agreg.) | 0,688 ± 0,034 (folds) | — | divisão fixa era favorável; folds variam ±3–4 pp |
| E15 | 08/12 | `F_{clip_b16,dinov2_b}`, `B_finetune_dinov2_b_center_lrb2e-05` (cv5) | modelos de fundação: CLIP/DINOv2 congelados e DINOv2 ajustado; ensembles | 0,760 (agreg.) | 0,716 ± 0,037 (folds), 0,722 agreg. | — | DINOv2 ajustado é o melhor modelo único (0,696); ensemble de 4 empata com Animals 2026 |
| E13 | 08/12 | `B_finetune_efficientnet_v2_s_augs_center_cv5f{0..4}_s1` | EffNetV2-S com augmentação forte (luz, cinza, ruído, recorte) | 0,729 (agreg.) | 0,689 ± 0,024 (folds) | — | empata com sem augmentação; menos variância; ensemble satura em 0,72 |

---

## Configuração comum (fixa até segunda ordem)

- **Dataset, classes e divisão:** ver a seção "Dataset e divisão dos dados" no início.
- **Clipe:** 16 frames (0,64 s) centrados no quadro anotado, recorte quadrado da caixa (+10% de
  margem) redimensionado para 224x224. Salvos como tiras JPEG em `data/cbvd-5-prep/`.
- **Modelo:** ResNet18 (ImageNet) por frame → LSTM (256, 1 camada, dropout 0,3) → 5 classes.
- **Treino:** AdamW (weight decay 1e-4), perda com peso 1/√(frequência da classe), bf16, early
  stopping por macro-F1 no val (paciência 6). Checkpoint escolhido pelo melhor macro-F1 no val.
- **Métrica principal:** macro-F1, porque as classes são desbalanceadas (`bebendo` tem 3% do treino).
- **Hardware:** RTX 2000 Ada Laptop (8 GB), Windows, `--num-workers 4`. Com 8 workers o processo
  morreu por falta de memória quando rodado em segundo plano.

---

## Entradas

### E01: baseline A, ResNet18 congelada + LSTM (02/12)

- **Hipótese:** features ImageNet congeladas mais uma LSTM sobre 16 frames já separam os 5
  comportamentos razoavelmente. É a referência barata.
- **Comando:** `python scripts/extract_features.py` (uma vez), depois
  `python scripts/train_behavior.py --mode frozen`
- **Resultado:** acurácia 0,688, macro-F1 0,651 (val 0,601). Melhor época 8, 12 s de treino,
  790 mil parâmetros treináveis.
- **Erros principais:** `ruminacao` com recall 0,46, a maioria confundida com `deitado`.
  `deitado` com precisão 0,26.
- **Conclusão:** serve de referência. O gargalo é ruminação contra deitado: as duas são vacas
  deitadas, e a diferença é a mastigação.

### E02: baseline B, fine-tune da layer4 (02/12)

- **Hipótese:** ajustar o último bloco da ResNet18 aos bovinos melhora sobre o A.
- **Comando:** `python scripts/train_behavior.py --mode finetune --num-workers 4`
- **Resultado:** acurácia 0,774, macro-F1 0,704 (val 0,676). Melhor época 2 de 8 (early
  stopping), 43 min, 9,2 milhões de parâmetros treináveis.
- **Ganho sobre o A:** concentrado em ruminação (F1 0,594 → 0,777).
- **Problema:** overfitting forte. O F1 de treino passa de 0,95 enquanto o val cai a partir da
  época 2.
- **Conclusão:** B é melhor, mas faltava saber se o ganho vem do ajuste da rede ou da sequência
  (ver E03 e E04).

### E03: ablação temporal no A, 3 sementes (02/12)

- **Hipótese:** se a sequência importa, a LSTM sobre 16 frames supera o frame único e a média
  dos frames (que descarta a ordem).
- **Comando:** `python scripts/train_behavior.py --mode frozen --temporal {lstm,center,mean} --seed {1,2,3}`
- **Resultado (média ± dp):**

  | entrada | acurácia | macro-F1 | macro-F1 val |
  |---|---|---|---|
  | 16 frames em ordem (LSTM) | 0,708 ± 0,011 | 0,641 ± 0,013 | 0,616 |
  | só o quadro anotado | **0,720 ± 0,006** | **0,666 ± 0,004** | 0,614 |
  | média dos 16 frames | 0,704 ± 0,027 | 0,646 ± 0,022 | 0,609 |

- **Conclusão:** com o backbone congelado, a sequência não acrescenta nada. No val as três
  empatam; no test o frame único é um pouco melhor e mais estável. A confusão entre ruminação e
  deitado é a mesma nas três. Explicação provável: as features ImageNet descrevem aparência, e
  em 0,64 s os 16 frames são quase a mesma imagem para elas.

### E04: B com frame único (04/12)

- **Hipótese:** se o B usa a sequência, o B com frame único fica bem abaixo do E02.
- **Comando:** `python scripts/train_behavior.py --mode finetune --temporal center --num-workers 4`
- **Resultado:**

  | B | acurácia | macro-F1 | macro-F1 val | F1 bebendo | F1 ruminação | F1 deitado | tempo |
  |---|---|---|---|---|---|---|---|
  | 16 frames (E02) | **0,774** | 0,704 | **0,676** | 0,620 | **0,777** | 0,412 | 43 min |
  | só o quadro anotado | 0,768 | **0,719** | 0,674 | **0,672** | 0,743 | **0,435** | 17 min |

  O frame único chegou ao melhor resultado na época 11. O macro-F1 val oscila entre 0,59 e 0,67
  de uma época para outra.

- **Conclusão:** também no B a sequência não traz ganho mensurável, e o frame único treina 2,5
  vezes mais rápido. O ganho de B sobre A vem do ajuste da ResNet18 à aparência dos bovinos. A
  vantagem da sequência em ruminação (+3 pp) está dentro da variação entre épocas, com uma
  semente só.
- **Consequência:** os próximos testes do B usam frame único, por ser mais barato. A pergunta
  temporal volta com janelas maiores (N = 20 e 30) ou features de movimento.

### E05: B com frame único + augmentação (04/12)

- **Hipótese:** o overfitting do B (F1 de treino 0,99 contra val ~0,67) cai com augmentação
  (flip horizontal, brilho ±20, contraste 0,8–1,2), e o macro-F1 val sobe.
- **Comando:** `python scripts/train_behavior.py --mode finetune --temporal center --augment --num-workers 4`
- **Comparar com:** E04 (mesma semente, 42).
- **Resultado:**

  | B, frame único | acurácia | macro-F1 | macro-F1 val | F1 bebendo | F1 ruminação | F1 deitado | melhor época | tempo |
  |---|---|---|---|---|---|---|---|---|
  | sem augmentação (E04) | **0,768** | **0,719** | 0,674 | **0,672** | 0,743 | **0,435** | 11 | 17 min |
  | com augmentação | 0,764 | 0,689 | **0,676** | 0,596 | **0,772** | 0,384 | 1 | 8 min |

  O melhor val veio já na época 1, e o early stopping parou na 7. O F1 de treino chegou a 0,97 na
  época 7, quase o mesmo ritmo do E04 (0,98).

- **Conclusão:** essa augmentação **não resolve o overfitting**. No val as duas versões empatam
  (0,676 x 0,674); no test a augmentação perde 3 pp de macro-F1, com troca entre classes: ganha em
  ruminação (recall 0,65 → 0,72) e perde em deitado e bebendo. Com uma semente e o val oscilando
  ~0,04 entre épocas, E04 e E05 são indistinguíveis.
- **Leitura:** flip e brilho/contraste são fracos demais para 9 milhões de parâmetros. O pico na
  época 1 também sugere que a taxa de aprendizado do backbone (1e-4) é alta: a rede decora o treino
  antes de generalizar.

### E06: B com frame único e taxa do backbone 10 vezes menor (04/12)

- **Hipótese:** o pico na época 1 do E05 indica taxa de aprendizado alta. Com o backbone em
  1e-5 (antes 1e-4), a rede deve demorar mais para decorar o treino e generalizar melhor.
- **Comando:** `python scripts/train_behavior.py --mode finetune --temporal center --lr-backbone 1e-5 --num-workers 4`
- **Comparar com:** E04 (mesma semente, 42).
- **Resultado:**

  | B, frame único | acurácia | macro-F1 | macro-F1 val | F1 bebendo | F1 ruminação | F1 deitado | melhor época |
  |---|---|---|---|---|---|---|---|
  | lr backbone 1e-4 (E04) | **0,768** | **0,719** | **0,674** | **0,672** | 0,743 | 0,435 | 11 |
  | lr backbone 1e-5 | 0,765 | 0,687 | 0,627 | 0,539 | **0,780** | **0,450** | 1 |

  Melhor val de novo na época 1; early stopping na 7. O F1 de treino foi a 0,98 na época 7, o
  mesmo ritmo do E04.

- **Conclusão:** baixar a taxa do backbone **não ajuda** e piora o val em 5 pp. A rede decora o
  treino no mesmo ritmo; a cabeça (LSTM, lr 1e-3) sozinha já basta para isso.
- **Leitura dos E04 a E06:** em três configurações diferentes, o macro-F1 val fica entre 0,63 e
  0,68 e o melhor ponto vem cedo. O limite parece ser a diferença entre os vídeos de treino e os
  de val/test (outras vacas, outros ângulos e iluminação), não a otimização. Ajustar
  hiperparâmetro do mesmo modelo rende pouco; o que falta medir é a variação entre sementes.

### E07: B com frame único, 3 sementes (04/12)

- **Objetivo:** barra de erro para o B, comparável à do A no E03 (mesmas sementes 1, 2 e 3).
  Configuração do E04: frame único, sem augmentação, taxa do backbone 1e-4.
- **Comando:** `python scripts/train_behavior.py --mode finetune --temporal center --seed {1,2,3} --num-workers 4`
- **Resultado por semente:**

  | semente | acurácia | macro-F1 | macro-F1 val | melhor época | tempo |
  |---|---|---|---|---|---|
  | 1 | 0,737 | 0,682 | 0,667 | 4 | 11 min |
  | 2 | 0,747 | 0,703 | 0,658 | 2 | 9 min |
  | 3 | 0,759 | 0,691 | 0,684 | 12 | 16 min |

- **A x B, ambos com frame único, média ± dp de 3 sementes:**

  | modelo | acurácia | macro-F1 | macro-F1 val | F1 alimentação | F1 bebendo | F1 ruminação | F1 deitado | F1 em pé |
  |---|---|---|---|---|---|---|---|---|
  | A: ResNet18 congelada | 0,720 ± 0,006 | 0,666 ± 0,004 | 0,614 ± 0,002 | **0,902** | 0,603 | 0,690 | 0,380 | 0,754 |
  | B: layer4 ajustada | **0,748 ± 0,011** | **0,692 ± 0,011** | **0,670 ± 0,013** | 0,887 | 0,606 | **0,737** | **0,435** | **0,795** |

- **Conclusão:** o ajuste fino ganha do backbone congelado de forma consistente: +2,6 pp de
  macro-F1 no test e +5,6 pp no val, diferenças maiores que o desvio entre sementes. O ganho está
  em ruminação, deitado e em pé; alimentação e bebendo empatam. O B varia mais entre sementes
  (bebendo, com 133 exemplos no test, oscila ±0,06).
- **Revisão de E04 a E06:** a semente 42 do E04 (0,719) foi uma semente favorável. E05 (0,689) e
  E06 (0,687) caem dentro da faixa das 3 sementes (0,682 a 0,703), então suas diferenças no test
  eram ruído. Só o val do E06 (0,627) fica abaixo da faixa (0,658 a 0,684): taxa 1e-5 é de fato pior.
- **Número para o TCC (comportamento, CBVD-5):** B com frame único, macro-F1 0,692 ± 0,011,
  acurácia 0,748 ± 0,011.

### E08: duas etapas, especialista em mastigação (04/12 a 07/12)

- **Diagnóstico que motivou:** 82% da ruminação no CBVD-5 acontece com a vaca deitada, e o
  principal erro do B é ruminação ↔ deitado. Se essa confusão sumisse (teto), o macro-F1 iria de
  0,682 para 0,830 (semente 1).
- **Hipótese:** um modelo de vídeo 3D sobre uma janela mais longa capta a mastigação que o frame
  único não vê. A etapa 1 (B frame único, E07) decide as 5 classes; quando ela diz ruminação ou
  deitado, a etapa 2 decide entre as duas.
- **Etapa 2:** R(2+1)D-18 (Kinetics-400) ajustada inteira, 32 frames com passo 2 (2,5 s), recorte
  de 112 px, batch 8, só amostras de ruminação e deitado.
- **Comando:** `python scripts/prepare_cbvd5.py --window 32 --stride 2 --crop 112` (uma vez),
  `python scripts/train_chew.py --seed 1 --num-workers 4`, depois
  `python scripts/eval_two_stage.py --seeds 1`
- **Resultado da etapa 2 sozinha (ruminação x deitado, test):** macro-F1 0,612 (val 0,720),
  F1 deitado 0,437, F1 ruminação 0,788. Melhor época 2; early stopping na 6, 52 min. O F1 de
  treino chegou a 0,94 enquanto a perda de val subia de 0,58 para 1,31.
- **Resultado do pipeline (test, semente 1):**

  | variante | acurácia | macro-F1 | F1 ruminação | F1 deitado |
  |---|---|---|---|---|
  | etapa 1 sozinha | 0,737 | **0,682** | 0,719 | **0,420** |
  | duas etapas | **0,742** | 0,680 | **0,733** | 0,400 |
  | teto (etapa 2 perfeita) | 0,874 | 0,830 | 0,938 | 0,945 |

- **Por que não funcionou (evidências):**
  - *Rótulo intermitente.* Ligando as caixas do mesmo animal entre segundos por IoU > 0,5, 19%
    das trilhas de vaca deitada (345 de 1.804) alternam entre ruminação e deitado em no máximo
    6 s, com ~1,8 trocas por trilha (padrões como `RRDRRR`, `DRDRRR`). O rótulo muda mais rápido
    que a janela de 2,5 s; parte pode ser a pausa real entre bolos, parte inconsistência de
    anotação.
  - *Sinal pequeno.* As caixas de vaca deitada têm ~150 px e o clipe é reduzido a 112 px; com a
    câmera a ~45° a mandíbula ocupa poucos pixels e muitas vezes está encoberta.
  - *Mesmo overfitting dos E04 a E07:* melhor época cedo e distância grande entre val e test
    (0,72 x 0,61), sinal de que a variação entre vídeos domina.
- **Conclusão:** resultado negativo. O modelo temporal 3D não separa ruminação de deitado melhor
  que o frame único neste dataset. Sementes 2 e 3 não foram treinadas: com ganho zero na
  semente 1, não compensam ~2 h de GPU.

### E09: suavização na trilha e limiar da etapa 2 no val (07/12)

- **Hipótese:** o comportamento persiste por vários segundos, então a média das probabilidades
  do mesmo animal ao longo da trilha reduz erros isolados. É o papel do tracking no pipeline
  final. Em paralelo: o limiar da etapa 2 (0,5) pode estar mal posicionado porque as classes são
  desbalanceadas (1.195 ruminação x 306 deitado no test).
- **Trilhas:** sem identidade no CBVD-5, as caixas do mesmo vídeo são encadeadas por IoU > 0,5
  entre segundos consecutivos (`behavior/tracks.py`). No test: 735 trilhas, 4,6 s em média.
- **Protocolo:** raio da média (sem, ±1 s, ±2 s, trilha inteira) e limiar (0,05 a 0,95) escolhidos
  **só no val**; o test aparece para todas as opções por transparência (`results/tracks*.md`).
- **Comando:** `python scripts/eval_tracks.py --seeds 1 2 3 --stage1-only` e
  `python scripts/eval_tracks.py --seeds 1` (com a etapa 2)
- **Resultado, etapa 1 (3 sementes, macro-F1 val / test):**

  | raio | val | test |
  |---|---|---|
  | sem suavização (E07) | 0,669 | 0,692 ± 0,011 |
  | ±1 s | 0,675 | 0,702 |
  | ±2 s | 0,679 | 0,704 |
  | trilha inteira (escolhido no val) | **0,683** | **0,708 ± 0,005** |

  Ganho nas três sementes: 0,682 → 0,703, 0,703 → 0,711, 0,691 → 0,709. Acurácia 0,748 → 0,764.
  Sobem todas as classes, mais ruminação (0,737 → 0,760) e deitado (0,435 → 0,466).
- **Resultado com a etapa 2 (semente 1):** o limiar escolhido no val foi 0,45 sem suavização
  (test 0,680 → 0,685) e 0,5 com suavização, ou seja, ajustar o limiar não muda nada. Com
  suavização, as duas etapas ganham da etapa 1 no val (0,708 x 0,680), mas perdem no test
  (0,692 x 0,703): a vantagem não se transfere.
- **Conclusão:** a agregação temporal por trilha é a primeira melhoria consistente depois do
  ajuste fino: +1,6 pp de macro-F1, em todas as sementes e no val e no test, sem treinar nada.
  Reforça o uso do tracking no pipeline. A etapa 2 continua sem ganho. **Novo número para o TCC
  (comportamento, CBVD-5): B frame único + média na trilha, macro-F1 0,708 ± 0,005, acurácia
  0,764.** Ressalva: as trilhas vêm das caixas anotadas; no pipeline final virão do detector e do
  tracker, com erros de associação.

### E10: a mastigação aparece nos clipes? Diagnóstico de movimento (07/12)

- **Pergunta:** antes de treinar a etapa 2 com recorte maior, medir se existe sinal de movimento
  que separe ruminação de deitado, e se ele cresce com a resolução.
- **Método:** grade 4x4 sobre o recorte em tons de cinza; por célula, energia da diferença entre
  frames, variação dessa energia e fração da potência espectral em 0,5–1,0, 1,0–1,6 e 1,6–2,5 Hz
  (mastigação ~1 Hz); células também ordenadas por energia, porque a cabeça pode estar em
  qualquer lugar. Regressão logística balanceada, treinada no train.
- **Comando:** `python scripts/diag_motion.py` (32 frames, passo 2, 112 px) e
  `python scripts/diag_motion.py --window 16 --stride 1 --crop 224`
- **Resultado (AUC ruminação x deitado):**

  | clipes | train | val | test | AUC só da energia (val / test) |
  |---|---|---|---|---|
  | 32 frames, 2,5 s, 112 px | 0,701 | 0,637 | 0,577 | 0,671 / 0,545 |
  | 16 frames, 0,64 s, 224 px | 0,676 | 0,641 | 0,561 | 0,651 / 0,540 |

  No test o macro-F1 (0,44 e 0,38) fica no nível de chutar a classe majoritária (0,44). Nos 32
  vídeos de test com as duas classes, a ruminação tem mais movimento que deitado em só 19.
  Iluminação parecida entre os splits (33% a 38% de vídeos noturnos em IR).
- **Conclusão:** o movimento separa pouco (AUC ≤ 0,65 no val) e quase nada no test, **com 112 ou
  224 px**. Resolução não é o gargalo; treinar a etapa 2 em 224 px tem pouca chance de ganho.
  Reforça a explicação do E08: sinal de mastigação fraco nesse ângulo e distância, e variação
  grande entre vídeos.

### Intervalos de confiança por bootstrap sobre os vídeos do test (07/12)

- **Método:** 2000 reamostragens de vídeos inteiros (80 no test), porque amostras do mesmo vídeo
  são correlacionadas; diferenças pareadas (mesmas reamostragens). `python scripts/bootstrap_ci.py`
- **Resultado:** o IC 95% do macro-F1 de um modelo tem ~±0,05 (ex.: 0,703, de 0,646 a 0,746).
  Média na trilha (E09) − sem média (E07): +0,021 [0,001; 0,038], +0,008 [−0,004; 0,021] e
  +0,018 [0,004; 0,032] nas sementes 1 a 3. Duas etapas (E08) − etapa 1: −0,001 [−0,016; 0,013].
- **Conclusão:** com 80 vídeos, comparar números absolutos entre modelos é ruidoso (±5 pp);
  só diferenças pareadas são informativas. O ganho do E09 é significativo em 2 de 3 sementes e
  positivo nas 3; o E08 é empate.

### Análise de erros ruminação ↔ deitado: galeria, luz e prior (07/12)

- **Galeria:** `python scripts/error_gallery.py` (B frame único, semente 1) gera 24 exemplos
  sorteados de cada sentido do erro e 24 acertos em `results/figures/gallery_*.jpg`, mais um
  CSV com coluna `causa` para classificar à mão. Impressão visual (preliminar, a confirmar):
  nos erros ruminação → deitado predominam cenas noturnas em IR, cabeça atrás das barras da
  baia ou fora do recorte e recortes com mais de uma vaca; nos erros deitado → ruminação
  predominam cenas diurnas com a vaca de cabeça erguida e visível. O modelo parece usar "cabeça
  erguida" e a iluminação como atalho para ruminação.
- **Erro por condição de luz** (IR = saturação média do quadro < 8; mesmas 3 sementes):

  | erro | dia | noite (IR) |
  |---|---|---|
  | ruminação → deitado | 0,21–0,30 | 0,36–0,37 |
  | deitado → ruminação | 0,53–0,59 | 0,21–0,26 |

- **Fração de ruminação entre vacas deitadas, por split e luz:**

  | split | dia | noite (IR) |
  |---|---|---|
  | train | 0,60 | 0,49 |
  | val | 0,51 | 0,38 |
  | test | **0,86** | **0,76** |

- **Conclusão:** há um **desvio de prior** forte entre os blocos de vídeos: no test quase toda
  vaca deitada está ruminando, ao contrário do train e do val. Isso explica a distância entre val
  e test, o limiar do E09 que não transfere e a precisão baixa de deitado no test (306 amostras,
  modelo calibrado para ~50%). O modelo também aprendeu a luz como atalho, coerente com o prior
  do train (mais ruminação de dia).

### E11: correção do desvio de prior sem rótulos (07/12)

- **Hipótese:** se o problema do test é prior, estimá-lo sem rótulos e reponderar as
  probabilidades (EM de Saerens, Latinne e Decaestecker, 2002) deve recuperar deitado e ruminação.
- **Método:** prior de treino efetivo ∝ √n (por causa do peso 1/√n na perda); EM em cada split
  separadamente, sem rótulos; variante com temperatura ajustada no val, porque o EM pressupõe
  probabilidades calibradas.
- **Comando:** `python scripts/eval_prior_shift.py`
- **Resultado (3 sementes):** o EM estima bem o prior do test (ruminação 0,34 x real 0,35;
  alimentação 0,265 x 0,276), mas o macro-F1 não melhora: EM 0,691 ± 0,011 (x 0,692), EM +
  temperatura 0,673 ± 0,040, temperatura + EM + trilha 0,681 ± 0,052 (x 0,708 só com a trilha).
  Ruminação sobe (0,737 → 0,789), bebendo cai (0,606 → 0,484).
- **Conclusão:** negativo para macro-F1. A regra de Bayes com o prior novo maximiza acurácia e
  empurra a decisão para as classes frequentes, o que pune a classe rara (bebendo) no macro-F1.
  Fica como ferramenta de diagnóstico: o desvio de prior do test é detectável sem rótulos.

### E12: backbones mais fortes na etapa 1 (07/12)

- **Hipótese:** o que funciona é a aparência no frame único (E04, E07); um backbone ImageNet
  mais forte que a ResNet18 deve ajudar, inclusive a generalizar entre vídeos.
- **Configuração:** a do E07 (frame único, sem augmentação, lr cabeça 1e-3 / backbone 1e-4,
  batch 16), descongelando o último estágio: `features.6` e `features.7` nas duas redes.
  ConvNeXt-Tiny (16,5 M parâmetros treináveis) e EfficientNetV2-S (ImageNet do torchvision).
- **Comando:** `python scripts/train_behavior.py --mode finetune --temporal center --backbone {convnext_tiny,efficientnet_v2_s} --seed {1,2,3} --num-workers 4`,
  depois `python scripts/eval_tracks.py --stage1 B_finetune_<backbone>_center --seeds 1 2 3 --stage1-only`
  e `python scripts/bootstrap_ci.py --vs B_finetune_efficientnet_v2_s_center B_finetune_convnext_tiny_center`
- **Resultado (3 sementes):**

  | etapa 1 | macro-F1 val | macro-F1 test | + média na trilha (test) | melhor época | ~tempo |
  |---|---|---|---|---|---|
  | ResNet18 (E07, E09) | 0,670 | 0,692 ± 0,011 | 0,708 ± 0,005 | 2–12 | 12 min |
  | ConvNeXt-Tiny | 0,653 | 0,705 ± 0,004 | 0,708 ± 0,005 | 1–3 | 12 min |
  | **EfficientNetV2-S** | **0,696** | **0,718 ± 0,006** | **0,719 ± 0,007** | 1–7 | 15 min |

  EfficientNetV2-S + trilha por classe (test): alimentação 0,890, bebendo 0,635, ruminação
  0,787, deitado 0,451, em pé 0,833; acurácia 0,784.
- **Bootstrap pareado (diferença no test, por semente):** EfficientNetV2-S − ResNet18:
  +0,034 [0,000; 0,069], +0,008 [−0,029; 0,044], +0,032 [0,001; 0,062]. Com média na trilha nos
  dois: +0,012, +0,004, +0,018, nenhum significativo. ConvNeXt − ResNet18: nenhum significativo.
- **Conclusão:** a EfficientNetV2-S é a melhor etapa 1: ganha no val (+2,6 pp) e no test em todas
  as sementes. A ConvNeXt melhora o test mas piora o val, então não conta como ganho. Com backbone
  mais forte, a média na trilha quase não acrescenta (+0,002); parte dos erros que a trilha
  corrigia o backbone melhor já não comete. O sobreajuste continua (melhor época cedo, F1 de
  treino > 0,95), e ruminação ↔ deitado continua o gargalo (F1 deitado ~0,45).
  **Novo número para o TCC: EfficientNetV2-S frame único + média na trilha, macro-F1
  0,719 ± 0,007, acurácia 0,784.** Ressalva: a diferença para a ResNet18 + trilha (~1 pp) não é
  significativa por semente com 80 vídeos de test.

### E14: validação cruzada por blocos de vídeo, 5 folds (07–08/12)

- **Objetivo:** protocolo da Fase 3 (validação cruzada) e resposta à pergunta "o resultado depende
  da divisão?". A divisão fixa dos E01–E13 tem um test atípico (86% de ruminação entre deitadas).
- **Protocolo:** blocos de 10 vídeos contíguos sorteados (semente 42) em 5 partições; em cada fold
  uma partição é o test (97–110 vídeos), 15% dos blocos restantes o val, o resto o train (~65%).
  Cada vídeo é testado exatamente uma vez. Configuração do E07/E12, semente 1. Raio da média na
  trilha escolhido no val de cada fold. `python scripts/train_behavior.py ... --cv-fold {0..4}` e
  `python scripts/eval_cv.py --runs B_finetune_efficientnet_v2_s_center B_finetune_center`
- **Fração de ruminação entre deitadas no test de cada fold:** 0,49 / 0,71 / 0,47 / 0,54 / 0,61.
- **Resultado (macro-F1; média ± dp dos 5 folds e agregado sobre todos os vídeos):**

  | etapa 1 | sem média | + média na trilha | agregado (trilha) | acurácia agregada |
  |---|---|---|---|---|
  | ResNet18 | 0,668 ± 0,028 | 0,667 ± 0,031 | 0,672 | 0,734 |
  | EfficientNetV2-S | 0,677 ± 0,032 | 0,688 ± 0,034 | 0,696 | 0,738 |
  | ensemble 50/50 (média das probabilidades) | — | **0,697 ± 0,041** | **0,706** | **0,751** |

  Por fold, EfficientNetV2-S + trilha: 0,645 / 0,675 / 0,709 / 0,735 / 0,678. Por classe
  (agregado, trilha): alimentação 0,815, bebendo 0,607, ruminação 0,603, deitado 0,600, em pé 0,855.
- **Conclusão:** a divisão fixa era favorável: com validação cruzada a EfficientNetV2-S + trilha
  cai de 0,719 para 0,688 ± 0,034, e os folds vão de 0,645 a 0,735, ou seja, **um número de
  divisão única varia ±3–4 pp só pela escolha dos vídeos**. A EfficientNetV2-S continua acima
  da ResNet18 (+2,1 pp com trilha) e a trilha ajuda a EfficientNet nos 5 folds. O ensemble soma
  ~1 pp. Ruminação e deitado ficam equilibrados (~0,60 cada) quando o prior não é extremo. Contra
  o trabalho comparável (Animals 2026, divisão única, 0,7246), o melhor resultado em validação
  cruzada (0,697–0,706) fica ~2–3 pp abaixo, dentro da variação entre folds.

---

### E15: modelos de fundação na validação cruzada (08/12)

- **Objetivo:** separar quanto do resultado vem do pré-treino e quanto da arquitetura/ajuste,
  sob o protocolo do E14. Isso diferencia o trabalho do Animals 2026, que compara modelos de
  vídeo numa divisão única.
- **Variantes (mesmos 5 folds, semente 1, raio da trilha escolhido no val):**
  - `F_clip_b16`: CLIP ViT-B/16 congelado (pooler, 768) + cabeça MLP, recorte 224.
  - `F_dinov2_b`: DINOv2-B congelado (CLS + média dos patches, 1536) + cabeça MLP.
  - `B_finetune_dinov2_b_center_lrb2e-05`: DINOv2-B com os 2 últimos blocos e a layernorm
    treináveis (16 M parâmetros), taxa do backbone 2e-5, resto igual ao E12.
  - `python scripts/eval_cv.py --runs ...` e `python scripts/cv_ensemble.py --runs ...`
- **Resultado (macro-F1 com trilha; média ± dp dos folds / agregado / acurácia agregada):**

  | etapa 1 | média ± dp | agregado | acurácia |
  |---|---|---|---|
  | CLIP congelado | 0,655 ± 0,021 | 0,660 | 0,716 |
  | ResNet18 ajustada | 0,667 ± 0,031 | 0,672 | 0,734 |
  | DINOv2 congelado | 0,670 ± 0,029 | 0,679 | 0,726 |
  | EfficientNetV2-S ajustada | 0,688 ± 0,034 | 0,696 | 0,738 |
  | **DINOv2 ajustado** | **0,696 ± 0,018** | **0,707** | 0,740 |
  | ens. EffNet + DINOv2 aj. | 0,705 ± 0,028 | 0,714 | 0,753 |
  | ens. EffNet + ResNet + DINOv2 aj. | 0,712 ± 0,034 | 0,718 | 0,757 |
  | **ens. EffNet + ResNet + DINOv2 aj. + DINOv2 cong.** | **0,716 ± 0,037** | **0,722** | **0,760** |
  | ens. dos 5 | 0,710 ± 0,034 | 0,716 | 0,757 |

  DINOv2 ajustado por fold: 0,699 / 0,684 / 0,711 / 0,715 / 0,671; por classe (agregado):
  alimentação 0,817, bebendo 0,644, ruminação 0,584, deitado 0,632, em pé 0,859.
  Melhor ensemble por fold: 0,713 / 0,679 / 0,738 / 0,766 / 0,685.
- **Conclusão:** congelado, o DINOv2 já empata com a ResNet18 ajustada e o CLIP fica atrás
  (pré-treino de imagem e texto ajuda menos em cenas de curral, muitas em infravermelho).
  Ajustar os 2 últimos blocos do DINOv2 dá o melhor modelo único (+0,8 pp sobre a EffNetV2-S)
  e a menor variância entre folds (dp 0,018 contra 0,034), e ajuda sobretudo em bebendo
  (+3,7 pp). Os modelos erram em lugares diferentes: o ensemble de 4 chega a 0,722 agregado e
  76,0% de acurácia, contra 0,7246 e 75,45% do Animals 2026 (divisão única, modelo de vídeo).
  Ou seja, **com frame único + trilha e validação cruzada o resultado fica no nível do estado
  da arte**, numa avaliação mais exigente. Ressalva: a combinação do ensemble foi escolhida
  olhando o test agregado; a regra "todos os modelos ajustados + DINOv2 congelado" deve ser
  fixada agora, antes de novos experimentos, e o ensemble dos 5 (0,716) serve de limite inferior.

---

### E13: augmentação forte na EfficientNetV2-S, validação cruzada (08/12)

- **Objetivo:** atacar o atalho de iluminação (dia × infravermelho) e o overfitting precoce com
  augmentação fotométrica, no espírito do reconhecimento facial.
- **Protocolo:** E14 com `--augment-strong`: recorte aleatório 0,7–1, espelhamento, tons de cinza
  (p = 0,3), gama 0,7–1,5, brilho e contraste, ruído gaussiano, desfoque (p = 0,2). Semente 1.
- **Resultado (macro-F1 com trilha; média ± dp / agregado / acurácia):**

  | etapa 1 | média ± dp | agregado | acurácia |
  |---|---|---|---|
  | EffNetV2-S | 0,688 ± 0,034 | 0,696 | 0,738 |
  | EffNetV2-S + augmentação forte | 0,689 ± 0,024 | 0,694 | 0,729 |
  | ensemble (regra fixada no E15: ajustados + DINOv2 congelado, agora 5 modelos) | 0,715 ± 0,034 | 0,722 | 0,761 |
  | ensemble dos 6 modelos | 0,717 ± 0,040 | 0,723 | 0,763 |

- **Conclusão:** a augmentação forte não muda a média, só reduz a variância entre folds (dp 0,024
  contra 0,034): ela não resolve o atalho de luz, que está no rótulo e no prior, não só na
  aparência. Acrescentá-la ao ensemble não muda o resultado (0,722–0,723): os ensembles
  **saturaram em ~0,72 agregado / 76% de acurácia**, no nível do Animals 2026 (0,7246 / 75,45%).
  Com frame único, os ganhos restantes parecem limitados pela intermitência do rótulo
  ruminação ↔ deitado (E08, análise de erros), não pelo backbone.

---

## Tracking (8-Calves)

### T01: detector YOLO11n + ByteTrack × BoT-SORT no 8-Calves (08/12)

- **Dados:** 1 vídeo de 1 h (67.760 frames, 20 fps, 800×600), 8 bezerras Holandesas num
  baia, câmera oblíqua; 537.910 caixas com identidade 1–8 (geradas com YOLOv8m + ByteTrack e
  corrigidas à mão). 94% dos frames com as 8 visíveis. Detector na divisão oficial: 500 frames
  de treino (amfeed 2–3, pmfeed 1–3), 100 de validação (amfeed 4); pmfeed 4/03 é do mesmo dia
  do vídeo e fica de fora. `python scripts/prepare_8calves.py`, `train_detector.py`,
  `detect_video.py`, `eval_tracking.py`.
- **Avaliação própria:** o script oficial numera os frames pela ordem dos arquivos de saída
  (frame sem detecção desalinha o resto) e grava "top" como o y de baixo; reescrevi com o
  índice real do frame. MOTA/IDF1/trocas via motmetrics (IoU >= 0,5); HOTA implementado
  seguindo o TrackEval (testes unitários com valor analítico; não comparei com o TrackEval
  instalado). Trackers do Ultralytics rodando offline sobre detecções em cache; BoT-SORT sem
  compensação de movimento (câmera fixa) e sem ReID.
- **Ajuste sem vazar:** limiares escolhidos só nos primeiros 20% do vídeo (frames 1–13.552);
  resultados abaixo nos 80% restantes (13.553–67.760, 45 min).
- **Detector (vídeo inteiro, 1 a cada 10 frames):** YOLO11n mAP50:95 0,633, mAP50 0,985,
  2,1 ms/imagem. O paper reporta 0,610 ± 0,027 para o YOLO11n e 0,664 para o melhor YOLO.
- **Tracking (frames 13.553–67.760):**

  | detecções | tracker | config | HOTA | AssA | MOTA | IDF1 | trocas/h |
  |---|---|---|---|---|---|---|---|
  | caixas anotadas (oráculo) | ByteTrack | padrão | 0,641 | 0,431 | 1,000 | 0,565 | 61 |
  | caixas anotadas (oráculo) | BoT-SORT | padrão | 0,695 | 0,486 | 1,000 | 0,594 | 58 |
  | YOLO11n | ByteTrack | padrão | 0,331 | 0,141 | 0,953 | 0,256 | 643 |
  | YOLO11n | BoT-SORT | padrão | 0,333 | 0,143 | 0,952 | 0,265 | 578 |
  | YOLO11n | ByteTrack | high 0,5, new 0,7, match 0,9 | 0,380 | 0,188 | 0,941 | 0,365 | 207 |
  | YOLO11n | BoT-SORT | high 0,4, new 0,7, match 0,9 | **0,401** | **0,212** | 0,944 | **0,379** | **165** |
  | paper (YOLOv8m, padrão, trecho não informado) | ByteTrack / BoT-SORT | padrão | — | — | 0,927 / 0,922 | 0,267 / 0,269 | 442 / 424 trocas |

- **Diagnósticos:** no oráculo, aumentar o `track_buffer` (30 → 3000 frames) não muda nada:
  as trocas acontecem quando as bezerras se sobrepõem e se cruzam, não quando somem. Os
  limiares padrão (abrir trilha com conf 0,25) criam trilhas espúrias com detecções fracas;
  subir o limiar de nova trilha corta as trocas em ~3×. Os primeiros 20% do vídeo são bem
  mais fáceis (IDF1 0,91 no ajuste contra 0,38 no resto).
- **Conclusão:** com as configurações padrão reproduzimos a ordem de grandeza do paper (IDF1
  ~0,26); o ajuste dos limiares sobe o IDF1 em ~45% relativos e reduz as trocas de ~600 para
  ~165 por hora. Mesmo assim, **com caixas perfeitas o IDF1 não passa de 0,6 (~50 trocas/h)**:
  associação só por movimento e IoU não mantém identidade por 1 h numa baia cheia. Isso
  motiva a reancoragem periódica por identificação (Fase 4): o 8-Calves tem as 8 identidades
  rotuladas, o que permite testar isso direto.

---

## Próximos experimentos (fila)

1. Evidências para o resultado negativo do E08: intervalo de confiança por bootstrap sobre os
   vídeos do test, galeria de erros ruminação ↔ deitado classificados por causa.
2. Diagnóstico de movimento: diferença entre frames na caixa + regressão logística, para medir
   se a mastigação aparece no vídeo nessa resolução.
3. Etapa 2 com recorte de 224 px (reextrair clipes), se o diagnóstico mostrar sinal.
4. Janelas maiores na etapa 1 (N = 20 e 30, Fase 3 do TCC): baixa prioridade, porque E03, E04 e
   E08 indicam que a sequência curta não ajuda.

---

## Modelo de entrada

```markdown
### E<nn>: <título curto> (<dd/mm>)

- **Hipótese:** o que se espera e por quê.
- **Comando:** `python scripts/...`
- **Comparar com:** E<xx>.
- **Resultado:** números (test e val) e o que mudou por classe.
- **Conclusão:** o que se aprendeu e o que muda nos próximos passos.
```

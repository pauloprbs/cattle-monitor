# E14: validação cruzada por blocos de vídeo (5 folds, semente 1)

| fold | vídeos test | amostras test | P(ruminação \| deitada) no test |
|---|---|---|---|
| 0 | 110 | 4373 | 0,488 |
| 1 | 110 | 5541 | 0,713 |
| 2 | 110 | 5457 | 0,468 |
| 3 | 110 | 5211 | 0,535 |
| 4 | 97 | 4729 | 0,606 |

## B_finetune_efficientnet_v2_s_center

Raio escolhido no val por fold: trilha, trilha, trilha, 2, trilha.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,639 | 0,663 | 0,692 | 0,723 | 0,668 | 0,677 ± 0,032 | 0,684 | 0,725 | 0,808 | 0,597 | 0,586 | 0,584 | 0,845 |
| trilha (raio do val) | 0,645 | 0,675 | 0,709 | 0,735 | 0,678 | 0,688 ± 0,034 | 0,696 | 0,738 | 0,815 | 0,607 | 0,603 | 0,600 | 0,855 |

## B_finetune_center

Raio escolhido no val por fold: trilha, trilha, 1, 1, trilha.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,683 | 0,621 | 0,687 | 0,685 | 0,664 | 0,668 ± 0,028 | 0,670 | 0,728 | 0,809 | 0,494 | 0,593 | 0,615 | 0,842 |
| trilha (raio do val) | 0,691 | 0,622 | 0,689 | 0,686 | 0,648 | 0,667 ± 0,031 | 0,672 | 0,734 | 0,810 | 0,476 | 0,603 | 0,622 | 0,847 |

## Resumo

| etapa 1 | variante | macro-F1 (média ± dp dos folds) | macro-F1 agregado | acurácia agregada |
|---|---|---|---|---|
| B_finetune_efficientnet_v2_s_center | sem | 0,677 ± 0,032 | 0,684 | 0,725 |
| B_finetune_efficientnet_v2_s_center | trilha (raio do val) | 0,688 ± 0,034 | 0,696 | 0,738 |
| B_finetune_center | sem | 0,668 ± 0,028 | 0,670 | 0,728 |
| B_finetune_center | trilha (raio do val) | 0,667 ± 0,031 | 0,672 | 0,734 |

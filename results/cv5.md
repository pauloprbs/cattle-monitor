# E14: validação cruzada por blocos de vídeo (5 folds, semente 1)

| fold | vídeos test | amostras test | P(ruminação \| deitada) no test |
|---|---|---|---|
| 0 | 110 | 4373 | 0,488 |
| 1 | 110 | 5541 | 0,713 |
| 2 | 110 | 5457 | 0,468 |
| 3 | 110 | 5211 | 0,535 |
| 4 | 97 | 4729 | 0,606 |

## F_clip_b16

Raio escolhido no val por fold: 1, trilha, 2, 0, 2.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,626 | 0,613 | 0,641 | 0,670 | 0,660 | 0,642 ± 0,024 | 0,646 | 0,702 | 0,792 | 0,474 | 0,581 | 0,574 | 0,810 |
| trilha (raio do val) | 0,637 | 0,629 | 0,668 | 0,670 | 0,672 | 0,655 ± 0,021 | 0,660 | 0,716 | 0,803 | 0,495 | 0,596 | 0,585 | 0,823 |

## F_dinov2_b

Raio escolhido no val por fold: trilha, trilha, trilha, trilha, trilha.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,620 | 0,644 | 0,669 | 0,676 | 0,669 | 0,655 ± 0,023 | 0,664 | 0,712 | 0,808 | 0,530 | 0,567 | 0,596 | 0,822 |
| trilha (raio do val) | 0,628 | 0,652 | 0,692 | 0,697 | 0,684 | 0,670 ± 0,029 | 0,679 | 0,726 | 0,813 | 0,545 | 0,583 | 0,621 | 0,832 |

## Resumo

| etapa 1 | variante | macro-F1 (média ± dp dos folds) | macro-F1 agregado | acurácia agregada |
|---|---|---|---|---|
| F_clip_b16 | sem | 0,642 ± 0,024 | 0,646 | 0,702 |
| F_clip_b16 | trilha (raio do val) | 0,655 ± 0,021 | 0,660 | 0,716 |
| F_dinov2_b | sem | 0,655 ± 0,023 | 0,664 | 0,712 |
| F_dinov2_b | trilha (raio do val) | 0,670 ± 0,029 | 0,679 | 0,726 |

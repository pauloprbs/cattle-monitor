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

## F_dinov2_b

Raio escolhido no val por fold: trilha, trilha, trilha, trilha, trilha.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,620 | 0,644 | 0,669 | 0,676 | 0,669 | 0,655 ± 0,023 | 0,664 | 0,712 | 0,808 | 0,530 | 0,567 | 0,596 | 0,822 |
| trilha (raio do val) | 0,628 | 0,652 | 0,692 | 0,697 | 0,684 | 0,670 ± 0,029 | 0,679 | 0,726 | 0,813 | 0,545 | 0,583 | 0,621 | 0,832 |

## F_clip_b16

Raio escolhido no val por fold: 1, trilha, 2, 0, 2.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,626 | 0,613 | 0,641 | 0,670 | 0,660 | 0,642 ± 0,024 | 0,646 | 0,702 | 0,792 | 0,474 | 0,581 | 0,574 | 0,810 |
| trilha (raio do val) | 0,637 | 0,629 | 0,668 | 0,670 | 0,672 | 0,655 ± 0,021 | 0,660 | 0,716 | 0,803 | 0,495 | 0,596 | 0,585 | 0,823 |

## B_finetune_dinov2_b_center_lrb2e-05

Raio escolhido no val por fold: trilha, trilha, trilha, trilha, 2.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,687 | 0,677 | 0,688 | 0,701 | 0,673 | 0,685 ± 0,011 | 0,696 | 0,729 | 0,810 | 0,626 | 0,574 | 0,619 | 0,850 |
| trilha (raio do val) | 0,699 | 0,684 | 0,711 | 0,715 | 0,671 | 0,696 ± 0,018 | 0,707 | 0,740 | 0,817 | 0,644 | 0,584 | 0,632 | 0,859 |

## B_finetune_efficientnet_v2_s_augs_center

Raio escolhido no val por fold: 1, trilha, 1, 2, 2.

| variante | fold 0 | fold 1 | fold 2 | fold 3 | fold 4 | média ± dp | agregado | acurácia agregada | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sem | 0,660 | 0,674 | 0,670 | 0,711 | 0,691 | 0,681 ± 0,020 | 0,684 | 0,720 | 0,792 | 0,607 | 0,576 | 0,604 | 0,842 |
| trilha (raio do val) | 0,665 | 0,684 | 0,679 | 0,729 | 0,690 | 0,689 ± 0,024 | 0,694 | 0,729 | 0,800 | 0,624 | 0,583 | 0,613 | 0,851 |

## Resumo

| etapa 1 | variante | macro-F1 (média ± dp dos folds) | macro-F1 agregado | acurácia agregada |
|---|---|---|---|---|
| B_finetune_efficientnet_v2_s_center | sem | 0,677 ± 0,032 | 0,684 | 0,725 |
| B_finetune_efficientnet_v2_s_center | trilha (raio do val) | 0,688 ± 0,034 | 0,696 | 0,738 |
| B_finetune_center | sem | 0,668 ± 0,028 | 0,670 | 0,728 |
| B_finetune_center | trilha (raio do val) | 0,667 ± 0,031 | 0,672 | 0,734 |
| F_dinov2_b | sem | 0,655 ± 0,023 | 0,664 | 0,712 |
| F_dinov2_b | trilha (raio do val) | 0,670 ± 0,029 | 0,679 | 0,726 |
| F_clip_b16 | sem | 0,642 ± 0,024 | 0,646 | 0,702 |
| F_clip_b16 | trilha (raio do val) | 0,655 ± 0,021 | 0,660 | 0,716 |
| B_finetune_dinov2_b_center_lrb2e-05 | sem | 0,685 ± 0,011 | 0,696 | 0,729 |
| B_finetune_dinov2_b_center_lrb2e-05 | trilha (raio do val) | 0,696 ± 0,018 | 0,707 | 0,740 |
| B_finetune_efficientnet_v2_s_augs_center | sem | 0,681 ± 0,020 | 0,684 | 0,720 |
| B_finetune_efficientnet_v2_s_augs_center | trilha (raio do val) | 0,689 ± 0,024 | 0,694 | 0,729 |

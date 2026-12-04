# Comportamento no CBVD-5: baselines

| métrica (test) | A_frozen | B_finetune | B_finetune_center | B_finetune_aug_center | B_finetune_center_lrb1e-05 |
|---|---|---|---|---|---|
| acurácia | 0.688 | 0.774 | 0.768 | 0.764 | 0.765 |
| macro-F1 | 0.651 | 0.704 | 0.719 | 0.689 | 0.687 |
| macro-F1 (val) | 0.601 | 0.676 | 0.674 | 0.676 | 0.627 |
| F1 alimentacao | 0.900 | 0.892 | 0.912 | 0.903 | 0.903 |
| F1 bebendo | 0.605 | 0.620 | 0.672 | 0.596 | 0.539 |
| F1 ruminacao | 0.594 | 0.777 | 0.743 | 0.772 | 0.780 |
| F1 deitado | 0.384 | 0.412 | 0.435 | 0.384 | 0.450 |
| F1 em_pe | 0.773 | 0.818 | 0.833 | 0.789 | 0.764 |
| melhor época | 8 | 2 | 11 | 1 | 1 |
| tempo de treino (s) | 11.9 | 2580.0 | 998.7 | 457.5 | 449.7 |
| parâmetros treináveis | 789,765 | 9,183,493 | 9,183,493 | 9,183,493 | 9,183,493 |

## A_frozen

| classe | precisão | recall | F1 | suporte |
|---|---|---|---|---|
| alimentacao | 0.905 | 0.894 | 0.900 | 943 |
| bebendo | 0.574 | 0.639 | 0.605 | 133 |
| ruminacao | 0.831 | 0.462 | 0.594 | 1195 |
| deitado | 0.263 | 0.709 | 0.384 | 306 |
| em_pe | 0.768 | 0.778 | 0.773 | 836 |

Acurácia 0.688 · macro-F1 0.651

Matriz de confusão (linhas = real):

| real \ previsto | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 843 | 3 | 27 | 1 | 69 |
| bebendo | 0 | 85 | 0 | 1 | 47 |
| ruminacao | 0 | 0 | 552 | 581 | 62 |
| deitado | 0 | 0 | 71 | 217 | 18 |
| em_pe | 88 | 60 | 14 | 24 | 650 |

## B_finetune

| classe | precisão | recall | F1 | suporte |
|---|---|---|---|---|
| alimentacao | 0.894 | 0.890 | 0.892 | 943 |
| bebendo | 0.679 | 0.571 | 0.620 | 133 |
| ruminacao | 0.818 | 0.740 | 0.777 | 1195 |
| deitado | 0.354 | 0.493 | 0.412 | 306 |
| em_pe | 0.809 | 0.828 | 0.818 | 836 |

Acurácia 0.774 · macro-F1 0.704

Matriz de confusão (linhas = real):

| real \ previsto | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 839 | 0 | 44 | 1 | 59 |
| bebendo | 0 | 76 | 0 | 0 | 57 |
| ruminacao | 3 | 2 | 884 | 272 | 34 |
| deitado | 1 | 0 | 141 | 151 | 13 |
| em_pe | 95 | 34 | 12 | 3 | 692 |

## B_finetune_center

| classe | precisão | recall | F1 | suporte |
|---|---|---|---|---|
| alimentacao | 0.914 | 0.910 | 0.912 | 943 |
| bebendo | 0.708 | 0.639 | 0.672 | 133 |
| ruminacao | 0.858 | 0.654 | 0.743 | 1195 |
| deitado | 0.329 | 0.644 | 0.435 | 306 |
| em_pe | 0.829 | 0.837 | 0.833 | 836 |

Acurácia 0.768 · macro-F1 0.719

Matriz de confusão (linhas = real):

| real \ previsto | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 858 | 1 | 19 | 1 | 64 |
| bebendo | 1 | 85 | 0 | 0 | 47 |
| ruminacao | 0 | 4 | 782 | 389 | 20 |
| deitado | 0 | 0 | 96 | 197 | 13 |
| em_pe | 80 | 30 | 14 | 12 | 700 |

## B_finetune_aug_center

| classe | precisão | recall | F1 | suporte |
|---|---|---|---|---|
| alimentacao | 0.873 | 0.936 | 0.903 | 943 |
| bebendo | 0.652 | 0.549 | 0.596 | 133 |
| ruminacao | 0.829 | 0.723 | 0.772 | 1195 |
| deitado | 0.321 | 0.477 | 0.384 | 306 |
| em_pe | 0.811 | 0.768 | 0.789 | 836 |

Acurácia 0.764 · macro-F1 0.689

Matriz de confusão (linhas = real):

| real \ previsto | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 883 | 1 | 12 | 2 | 45 |
| bebendo | 2 | 73 | 1 | 0 | 57 |
| ruminacao | 0 | 4 | 864 | 296 | 31 |
| deitado | 0 | 0 | 143 | 146 | 17 |
| em_pe | 127 | 34 | 22 | 11 | 642 |

## B_finetune_center_lrb1e-05

| classe | precisão | recall | F1 | suporte |
|---|---|---|---|---|
| alimentacao | 0.866 | 0.943 | 0.903 | 943 |
| bebendo | 0.561 | 0.519 | 0.539 | 133 |
| ruminacao | 0.833 | 0.733 | 0.780 | 1195 |
| deitado | 0.370 | 0.575 | 0.450 | 306 |
| em_pe | 0.815 | 0.719 | 0.764 | 836 |

Acurácia 0.765 · macro-F1 0.687

Matriz de confusão (linhas = real):

| real \ previsto | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 889 | 0 | 13 | 0 | 41 |
| bebendo | 1 | 69 | 1 | 0 | 62 |
| ruminacao | 1 | 3 | 876 | 289 | 26 |
| deitado | 0 | 0 | 123 | 176 | 7 |
| em_pe | 135 | 51 | 38 | 11 | 601 |

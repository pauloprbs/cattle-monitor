# Comportamento no CBVD-5: baselines

| métrica (test) | A_frozen | B_finetune | B_finetune_center |
|---|---|---|---|
| acurácia | 0.688 | 0.774 | 0.768 |
| macro-F1 | 0.651 | 0.704 | 0.719 |
| macro-F1 (val) | 0.601 | 0.676 | 0.674 |
| F1 alimentacao | 0.900 | 0.892 | 0.912 |
| F1 bebendo | 0.605 | 0.620 | 0.672 |
| F1 ruminacao | 0.594 | 0.777 | 0.743 |
| F1 deitado | 0.384 | 0.412 | 0.435 |
| F1 em_pe | 0.773 | 0.818 | 0.833 |
| melhor época | 8 | 2 | 11 |
| tempo de treino (s) | 11.9 | 2580.0 | 998.7 |
| parâmetros treináveis | 789,765 | 9,183,493 | 9,183,493 |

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

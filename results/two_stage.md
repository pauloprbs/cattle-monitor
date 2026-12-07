# Duas etapas: B_finetune_center + C_chew (test, sementes [1])

| variante | acurácia | macro-F1 | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|
| etapa 1 sozinha | 0,737 | 0,682 | 0,862 | 0,602 | 0,719 | 0,420 | 0,805 |
| duas etapas | 0,742 | 0,680 | 0,862 | 0,602 | 0,733 | 0,400 | 0,805 |
| teto (etapa 2 perfeita) | 0,874 | 0,830 | 0,862 | 0,602 | 0,938 | 0,945 | 0,805 |

Matriz de confusão das duas etapas, somada nas sementes (linhas = real):

| real \ predito | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| alimentacao | 794 | 0 | 94 | 2 | 53 |
| bebendo | 0 | 68 | 0 | 0 | 65 |
| ruminacao | 0 | 4 | 831 | 328 | 32 |
| deitado | 0 | 0 | 122 | 160 | 24 |
| em_pe | 105 | 21 | 25 | 5 | 680 |

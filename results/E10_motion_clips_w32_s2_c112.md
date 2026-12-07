# E10: diagnóstico de movimento (ruminacao x deitado, clipes clips_w32_s2_c112)

103 features por clipe; regressão logística balanceada treinada no train.

| split | n | macro-F1 | AUC | macro-F1 de chutar a classe majoritária |
|---|---|---|---|---|
| train | 7508 | 0,633 | 0,701 | 0,357 |
| val | 1575 | 0,609 | 0,637 | 0,315 |
| test | 1501 | 0,439 | 0,577 | 0,443 |

Energia média de movimento (média das células), mediana por classe e split:

| split | deitado | ruminacao | AUC só da energia |
|---|---|---|---|
| train | 1,08 | 1,35 | 0,645 |
| val | 1,13 | 1,48 | 0,671 |
| test | 1,07 | 1,12 | 0,545 |

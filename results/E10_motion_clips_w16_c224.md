# E10: diagnóstico de movimento (ruminacao x deitado, clipes clips_w16_c224)

103 features por clipe; regressão logística balanceada treinada no train.

| split | n | macro-F1 | AUC | macro-F1 de chutar a classe majoritária |
|---|---|---|---|---|
| train | 7508 | 0,623 | 0,676 | 0,357 |
| val | 1575 | 0,612 | 0,641 | 0,315 |
| test | 1501 | 0,381 | 0,561 | 0,443 |

Energia média de movimento (média das células), mediana por classe e split:

| split | deitado | ruminacao | AUC só da energia |
|---|---|---|---|
| train | 0,58 | 0,75 | 0,638 |
| val | 0,62 | 0,82 | 0,651 |
| test | 0,56 | 0,59 | 0,540 |

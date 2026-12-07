# E09: suavização na trilha + limiar no val (B_finetune_center + C_chew, sementes [1])

Trilhas no test (IoU > 0,5): 735, comprimento médio 4,6 s.

## Macro-F1 por raio de suavização (val / test)

| raio | limiar (val) | etapa 1 | duas etapas (0,5) | duas etapas (limiar val) |
|---|---|---|---|---|
| sem | 0,450 | 0,667 / 0,682 | 0,690 / 0,680 | 0,692 / 0,685 |
| ±1 s | 0,500 | 0,670 / 0,693 | 0,699 / 0,687 | 0,699 / 0,687 |
| ±2 s | 0,500 | 0,677 / 0,700 | 0,708 / 0,692 | 0,708 / 0,692 |
| trilha | 0,500 | 0,680 / 0,703 | 0,707 / 0,690 | 0,707 / 0,690 |

## Escolha pelo val, resultado no test

| variante | raio | acurácia | macro-F1 | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|
| etapa 1 (sem suavização) | sem | 0,737 | 0,682 | 0,862 | 0,602 | 0,719 | 0,420 | 0,805 |
| etapa 1 + melhor raio | trilha | 0,763 | 0,703 | 0,878 | 0,612 | 0,756 | 0,456 | 0,811 |
| duas etapas (0,5) + melhor raio | ±2 s | 0,755 | 0,692 | 0,875 | 0,613 | 0,750 | 0,412 | 0,810 |
| duas etapas (limiar val) + melhor raio | ±2 s | 0,755 | 0,692 | 0,875 | 0,613 | 0,750 | 0,412 | 0,810 |

Ganho da suavização (trilha) na etapa 1, por semente (test): s1 0,682 → 0,703.

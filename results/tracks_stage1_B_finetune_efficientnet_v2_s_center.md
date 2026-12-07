# E09: suavização na trilha + limiar no val (B_finetune_efficientnet_v2_s_center, sementes [1, 2, 3])

Trilhas no test (IoU > 0,5): 735, comprimento médio 4,6 s.

## Macro-F1 por raio de suavização (val / test)

| raio | limiar (val) | etapa 1 |
|---|---|---|
| sem | 0,500 | 0,695 / 0,717 |
| ±1 s | 0,500 | 0,698 / 0,723 |
| ±2 s | 0,500 | 0,699 / 0,721 |
| trilha | 0,500 | 0,703 / 0,719 |

## Escolha pelo val, resultado no test

| variante | raio | acurácia | macro-F1 | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|
| etapa 1 (sem suavização) | sem | 0,774 | 0,717 ± 0,006 | 0,875 | 0,663 | 0,774 | 0,442 | 0,830 |
| etapa 1 + melhor raio | trilha | 0,784 | 0,719 ± 0,007 | 0,890 | 0,635 | 0,787 | 0,451 | 0,833 |

Ganho da suavização (trilha) na etapa 1, por semente (test): s1 0,716 → 0,715, s2 0,711 → 0,715, s3 0,723 → 0,727.

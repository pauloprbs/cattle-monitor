# E09: suavização na trilha + limiar no val (B_finetune_convnext_tiny_center, sementes [1, 2, 3])

Trilhas no test (IoU > 0,5): 735, comprimento médio 4,6 s.

## Macro-F1 por raio de suavização (val / test)

| raio | limiar (val) | etapa 1 |
|---|---|---|
| sem | 0,500 | 0,652 / 0,705 |
| ±1 s | 0,500 | 0,654 / 0,709 |
| ±2 s | 0,500 | 0,658 / 0,711 |
| trilha | 0,500 | 0,659 / 0,708 |

## Escolha pelo val, resultado no test

| variante | raio | acurácia | macro-F1 | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|
| etapa 1 (sem suavização) | sem | 0,744 | 0,705 ± 0,005 | 0,880 | 0,681 | 0,711 | 0,445 | 0,807 |
| etapa 1 + melhor raio | trilha | 0,750 | 0,708 ± 0,005 | 0,883 | 0,671 | 0,715 | 0,451 | 0,820 |

Ganho da suavização (trilha) na etapa 1, por semente (test): s1 0,702 → 0,703, s2 0,710 → 0,709, s3 0,701 → 0,713.

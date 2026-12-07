# E09: suavização na trilha + limiar no val (B_finetune_center, sementes [1, 2, 3])

Trilhas no test (IoU > 0,5): 735, comprimento médio 4,6 s.

## Macro-F1 por raio de suavização (val / test)

| raio | limiar (val) | etapa 1 |
|---|---|---|
| sem | 0,500 | 0,669 / 0,692 |
| ±1 s | 0,500 | 0,675 / 0,702 |
| ±2 s | 0,500 | 0,679 / 0,704 |
| trilha | 0,500 | 0,683 / 0,708 |

## Escolha pelo val, resultado no test

| variante | raio | acurácia | macro-F1 | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|---|
| etapa 1 (sem suavização) | sem | 0,748 | 0,692 ± 0,011 | 0,886 | 0,606 | 0,737 | 0,435 | 0,795 |
| etapa 1 + melhor raio | trilha | 0,764 | 0,708 ± 0,005 | 0,895 | 0,616 | 0,760 | 0,466 | 0,801 |

Ganho da suavização (trilha) na etapa 1, por semente (test): s1 0,682 → 0,703, s2 0,703 → 0,711, s3 0,691 → 0,709.

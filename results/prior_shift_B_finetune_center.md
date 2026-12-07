# E11: correção do desvio de prior (B_finetune_center, sementes [1, 2, 3])

Temperatura ajustada no val: 2,050, 1,750, 2,900.

| prior | alimentacao | bebendo | ruminacao | deitado | em_pe |
|---|---|---|---|---|---|
| treino efetivo (peso 1/√n) | 0,215 | 0,081 | 0,228 | 0,205 | 0,271 |
| test, estimado pelo EM (média) | 0,265 | 0,030 | 0,340 | 0,142 | 0,224 |
| test, real | 0,276 | 0,039 | 0,350 | 0,090 | 0,245 |

| variante | macro-F1 val | macro-F1 test | F1 alimentacao | F1 bebendo | F1 ruminacao | F1 deitado | F1 em_pe |
|---|---|---|---|---|---|---|---|
| sem ajuste (E07) | 0,669 | 0,692 ± 0,011 | 0,886 | 0,606 | 0,737 | 0,435 | 0,795 |
| média na trilha (E09) | 0,683 | 0,708 ± 0,005 | 0,895 | 0,616 | 0,760 | 0,466 | 0,801 |
| EM | 0,648 | 0,691 ± 0,011 | 0,886 | 0,587 | 0,757 | 0,431 | 0,793 |
| EM + temperatura | 0,569 | 0,673 ± 0,040 | 0,878 | 0,484 | 0,789 | 0,430 | 0,783 |
| temperatura + EM + trilha | 0,560 | 0,681 ± 0,052 | 0,886 | 0,489 | 0,803 | 0,435 | 0,790 |

Por semente (test): sem ajuste (E07): 0,682, 0,703, 0,691; média na trilha (E09): 0,703, 0,711, 0,709; EM: 0,679, 0,701, 0,692; EM + temperatura: 0,627, 0,701, 0,690; temperatura + EM + trilha: 0,621, 0,717, 0,704.

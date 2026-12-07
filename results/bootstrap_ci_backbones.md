# IC 95% por bootstrap sobre os vídeos do test (80 vídeos, 2000 reamostragens)

| comparação | semente | macro-F1 A | IC 95% A | diferença A − B | IC 95% da diferença | P(dif > 0) |
|---|---|---|---|---|---|---|
| E09 média na trilha − E07 sem média | 1 | 0,703 | 0,646 a 0,746 | 0,021 | 0,001 a 0,038 | 0,98 |
| E08 duas etapas − E07 etapa 1 | 1 | 0,680 | 0,635 a 0,717 | -0,001 | -0,016 a 0,013 | 0,44 |
| B_finetune_efficientnet_v2_s_center − B_finetune_center | 1 | 0,716 | 0,667 a 0,753 | 0,034 | 0,000 a 0,069 | 0,98 |
| B_finetune_efficientnet_v2_s_center + trilha − B_finetune_center + trilha | 1 | 0,715 | 0,660 a 0,761 | 0,012 | -0,028 a 0,053 | 0,72 |
| B_finetune_convnext_tiny_center − B_finetune_center | 1 | 0,702 | 0,663 a 0,738 | 0,021 | -0,010 a 0,055 | 0,90 |
| B_finetune_convnext_tiny_center + trilha − B_finetune_center + trilha | 1 | 0,703 | 0,657 a 0,744 | 0,000 | -0,036 a 0,042 | 0,51 |
| E09 média na trilha − E07 sem média | 2 | 0,711 | 0,662 a 0,751 | 0,008 | -0,004 a 0,021 | 0,89 |
| B_finetune_efficientnet_v2_s_center − B_finetune_center | 2 | 0,711 | 0,664 a 0,751 | 0,008 | -0,029 a 0,044 | 0,67 |
| B_finetune_efficientnet_v2_s_center + trilha − B_finetune_center + trilha | 2 | 0,715 | 0,656 a 0,761 | 0,004 | -0,044 a 0,051 | 0,57 |
| B_finetune_convnext_tiny_center − B_finetune_center | 2 | 0,710 | 0,669 a 0,745 | 0,007 | -0,027 a 0,041 | 0,65 |
| B_finetune_convnext_tiny_center + trilha − B_finetune_center + trilha | 2 | 0,709 | 0,657 a 0,752 | -0,002 | -0,048 a 0,044 | 0,46 |
| E09 média na trilha − E07 sem média | 3 | 0,709 | 0,652 a 0,754 | 0,018 | 0,004 a 0,032 | 0,99 |
| B_finetune_efficientnet_v2_s_center − B_finetune_center | 3 | 0,723 | 0,676 a 0,758 | 0,032 | 0,001 a 0,062 | 0,98 |
| B_finetune_efficientnet_v2_s_center + trilha − B_finetune_center + trilha | 3 | 0,727 | 0,671 a 0,769 | 0,018 | -0,024 a 0,062 | 0,80 |
| B_finetune_convnext_tiny_center − B_finetune_center | 3 | 0,701 | 0,657 a 0,737 | 0,011 | -0,020 a 0,046 | 0,73 |
| B_finetune_convnext_tiny_center + trilha − B_finetune_center + trilha | 3 | 0,713 | 0,669 a 0,748 | 0,004 | -0,032 a 0,045 | 0,59 |

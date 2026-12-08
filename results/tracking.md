# Tracking no 8-Calves (vídeo de 1 h, 67.760 frames, 8 bezerras)

Casamento com a verdade por IoU >= 0,5 (MOTA, IDF1, trocas). HOTA: média em alfa 0,05–0,95 (algoritmo do TrackEval). `gt` = caixas anotadas como detecções (oráculo: só o erro de associação).

| detecções | tracker | variante | HOTA | DetA | AssA | MOTA | IDF1 | trocas de ID | trocas/h | recall | precisão | do frame | frames |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| gt | bytetrack | — | 0,641 | 0,955 | 0,431 | 1,000 | 0,565 | 46 | 61 | 1,000 | 1,000 | 13553 | 54208 |
| gt | botsort | — | 0,695 | 0,996 | 0,486 | 1,000 | 0,594 | 44 | 58 | 1,000 | 1,000 | 13553 | 54208 |
| gt | bytetrack | _ajustado | 0,672 | 0,957 | 0,471 | 1,000 | 0,612 | 43 | 57 | 1,000 | 1,000 | 13553 | 54208 |
| gt | botsort | _ajustado | 0,656 | 0,997 | 0,431 | 1,000 | 0,589 | 38 | 50 | 1,000 | 1,000 | 13553 | 54208 |
| yolo11n | bytetrack | — | 0,331 | 0,781 | 0,141 | 0,953 | 0,256 | 484 | 643 | 0,974 | 0,980 | 13553 | 54208 |
| yolo11n | botsort | — | 0,333 | 0,778 | 0,143 | 0,952 | 0,265 | 435 | 578 | 0,974 | 0,979 | 13553 | 54208 |
| yolo11n | bytetrack | _ajustado | 0,380 | 0,770 | 0,188 | 0,941 | 0,365 | 156 | 207 | 0,955 | 0,986 | 13553 | 54208 |
| yolo11n | botsort | _ajustado | 0,401 | 0,761 | 0,212 | 0,944 | 0,379 | 124 | 165 | 0,959 | 0,984 | 13553 | 54208 |

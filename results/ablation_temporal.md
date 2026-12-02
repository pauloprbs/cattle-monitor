# Frame único x sequência (baseline A, ResNet18 congelada)

Mesmas features pré-extraídas, mesma cabeça LSTM, 3 sementes (1, 2, 3). Test com 3.413 clipes.
`scripts/train_behavior.py --mode frozen --temporal {lstm,center,mean} --seed N`

| variante | entrada | acurácia | macro-F1 | macro-F1 val | F1 bebendo | F1 ruminação | F1 deitado |
|---|---|---|---|---|---|---|---|
| lstm | 16 frames em ordem | 0,708 ± 0,011 | 0,641 ± 0,013 | 0,616 | 0,489 | 0,672 | 0,405 |
| center | só o quadro-chave | **0,720 ± 0,006** | **0,666 ± 0,004** | 0,614 | 0,603 | 0,690 | 0,380 |
| mean | média dos 16 frames | 0,704 ± 0,027 | 0,646 ± 0,022 | 0,609 | 0,537 | 0,664 | 0,403 |

Conclusão: com o backbone congelado, a sequência de 16 frames (0,64 s) **não melhora** sobre o
frame único. No val as três empatam (~0,61); no test o frame único é ligeiramente melhor e mais
estável entre sementes. As features ImageNet congeladas descrevem aparência, não o movimento
sutil (mandíbula) que separa ruminação de deitado.

Consequência: o ganho do baseline B sobre o A (+5 pp de macro-F1) não pode ser atribuído à
modelagem temporal sem rodar também o B com frame único.

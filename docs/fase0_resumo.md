# Fase 0 — Posicionamento de câmeras fixas inclinadas (resumo)

Status (02/Dez/2026): **ferramenta validada, aguardando dados reais.** Não precisa ser alterada para as fases seguintes.

## O que é
Algoritmo genético (adaptado de Sourav e Peschel, 2022) que escolhe posição, yaw, pitch e tipo de câmera para cobrir o galpão de 40×15 m (pé-direito ~4 m). Usa o modelo do galpão exportado do Blender (obstáculos, ventiladores, pontos de fixação), ray casting para oclusão, ângulo mínimo de visada sobre o dorso (20°, provisório) e cobertura ponderada por zonas (comedouro, bebedouro, descanso).

Arquivos: `camera_placement/camera_placement_ga_oblique.py` (GA), `rodar_seed.py <seed>` (troca a semente), `teste_pitch.py` (varredura de pitch). Resultados em `resultados_fase0/`.

## Resultados
Cobertura total, média ± desvio de 5 sementes (1 a 5):

| N câmeras | média ± dp | faixa |
|---|---|---|
| 6 | 55,2 ± 0,4% | 54,8 a 55,9 |
| 7 | 65,0 ± 0,5% | 64,7 a 65,8 |
| 8 | 73,2 ± 1,7% | 70,4 a 74,6 |
| 9 | 78,5 ± 1,2% | 77,1 a 80,1 |
| 10 | 82,4 ± 0,7% | 81,6 a 83,2 |

- A curva é quase linear (~9 pp por câmera até N=10), sem joelho. O número de câmeras é decidido por orçamento e meta de cobertura nas zonas.
- A cobertura das zonas prioritárias varia muito entre sementes com a mesma cobertura total (N=8: bebedouro de 28% a 78%). **Escolher o layout pelo equilíbrio nas zonas, custo e viabilidade de instalação.** Para N=10, as sementes 3 e 4 são melhores candidatas que a 1.
- **Pitch 45° é o ótimo real** (sem piso no código). Varredura uniforme: 25° = 71,7%, 35° = 78,9%, 45° = **82,9%**, 55° = 70,6%, 75° = 35,1%. Nenhuma câmera ganha mudando o pitch individualmente. Platô entre 40° e 50°. Explicação provável: o ângulo mínimo de visada descarta células distantes quando o pitch é baixo.

## Pendências (não bloqueiam)
1. Conferir `CAMERA_TYPES` na página do fabricante (existência no Brasil, FOV horizontal e vertical, resolução, preço). Os dados vieram de pesquisa de um modelo de linguagem.
2. Calibrar o ângulo mínimo de visada (hoje 20°) com fotos de teste (celular 4K a ~3,5 m, visadas de ~10°, 20° e 30°). É o parâmetro que mais move o resultado: com 30° nem 16 câmeras passariam de ~57% (teste antigo com valores fictícios).
3. Opcionais: pontos de energia e rede; N=11 e 12; rodar com ângulo mínimo de 10° e pitch [25, 35, 45, 55] para mostrar que o pitch ótimo depende do ângulo.

## Como apresentar no TCC
"Método + análise de sensibilidade + faixa de câmeras plausível", não "o galpão precisa de 10 câmeras". Se citar a melhor solução, dizer que é a melhor de 5 execuções, não o ótimo global. A validação de campo (cobertura prevista versus imagens reais) está prevista na Fase 0 da Seção 6 do TCC.

## Nota de cronograma
No cronograma do TCC (Seção 7), a Fase 0 estava prevista para Jul–Ago 2026 e a Fase 3 (classificação) para Jan–Fev 2027, com entrega em fevereiro. Hoje, em dezembro, a Fase 0 está concluída em simulação mas sem validação de campo; o restante do pipeline ainda não foi implementado.

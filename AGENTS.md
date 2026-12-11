# Projeto: monitoramento de bovinos em confinamento (TCC)

Pipeline: detecção → tracking (por câmera) → identificação dorsal → classificação
de comportamento. Câmeras fixas e inclinadas (~45° de pitch). Sem associação entre
câmeras, sem plataforma móvel (cortada do escopo).

Contexto: leia docs/guia_implementacao.md e docs/tcc_metodos.md (escopo, pipeline,
experimentos, cronograma). docs/tcc.md é a revisão de literatura completa (~30 mil
tokens): NÃO carregar por padrão, consulte só uma seção específica quando precisar
de uma referência (Seção 4). docs/fase0_resumo.md é só histórico; não mexer na Fase 0.

## Prazo
Entrega do TCC: [PREENCHA com a data combinada com o orientador]. O cronograma da
Seção 7 do tcc_metodos.md está defasado; priorize pelo prazo acima, não por ele.

## Restrições
- Prazo curto. Prefira soluções simples e funcionando a arquitetura elaborada.
- Hardware de treino: RTX 2000 Ada Laptop (8 GB VRAM), i9-13900H, 32 GB RAM, Windows.
  Use AMP com bf16, batch de 16 a 32, gradient checkpointing se precisar.
  Hardware de desenvolvimento: Ryzen 7 + GTX 1650 (4 GB), Linux. O código precisa rodar
  nos dois: batch size e caminhos configuráveis (YAML ou argparse), nada hardcoded.
- Caminhos: usar pathlib, nunca barras fixas. Scripts em Python, não bash.
- Python 3.10+, venv em .venv. PyTorch.
- Dados públicos em data/ (gitignore): CBVD-5, 8-Calves, BECA. Antes de escrever
  loader, INSPECIONE a estrutura real do dataset e me mostre.
- Sempre com testes mínimos (pytest) e commits pequenos.
- Se faltar informação (formato, caminhos, métricas), pergunte em vez de inventar.

## Fora de escopo
Homografia, gêmeo digital, reidentificação entre câmeras, calibração de câmera.
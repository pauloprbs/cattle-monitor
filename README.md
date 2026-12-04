# cattle-monitor

Monitoramento por visão computacional de bovinos em confinamento (TCC).

Pipeline previsto: **detecção → tracking (por câmera) → identificação dorsal → classificação de
comportamento**, com câmeras fixas inclinadas (~45° de pitch). Não há associação entre câmeras.

## Status

| módulo | situação |
|---|---|
| Fase 0: posicionamento de câmeras (algoritmo genético) | ferramenta validada, aguardando dados reais do galpão |
| Infraestrutura (entidades, buffer, SQLite, logging) | pronta, com testes |
| Classificação de comportamento (CBVD-5) | baselines A e B treinados; ablações em andamento |
| Tracking (8-Calves) | não iniciado |
| Detecção e identificação dorsal (BECA) | não iniciado |

Melhor resultado até agora em comportamento (test do CBVD-5, 5 classes, 3 sementes):
**macro-F1 0,692 ± 0,011, acurácia 0,748 ± 0,011**. Modelo: ResNet18 com a layer4 ajustada,
usando só o quadro anotado. Com a ResNet18 congelada: macro-F1 0,666 ± 0,004. Histórico
completo em [`docs/diario_experimentos.md`](docs/diario_experimentos.md).

## Estrutura

```
cattle-monitor/
├── configs/cbvd5.yaml        # caminhos, split, janela, hiperparâmetros (A e B)
├── scripts/                  # pontos de entrada (ver "Como rodar")
├── src/cattle_monitor/
│   ├── entities.py           # dataclasses Detection, Tracklet, Clip, BehaviorLabel
│   ├── buffer.py             # buffer circular por câmera (janela deslizante)
│   ├── db.py                 # SQLite: cameras, tracklets, identifications, behaviors
│   ├── log.py                # logging estruturado (JSON)
│   └── behavior/             # classificador de comportamento
│       ├── cbvd5.py          # leitura do AVA, mapeamento de classes, split por vídeo
│       ├── clips.py          # recorte dos clipes e tiras JPEG
│       ├── data.py           # datasets PyTorch (tiras e features) e augmentação
│       ├── model.py          # ResNet18 + LSTM
│       ├── metrics.py        # acurácia, macro-F1, matriz de confusão
│       └── config.py         # leitura do YAML
├── tests/                    # pytest
├── results/<run>/            # métricas de cada treino (versionadas; checkpoints .pt não)
├── camera_placement/         # Fase 0 (Blender + algoritmo genético)
├── resultados_fase0/         # gráficos e soluções da Fase 0
├── docs/
│   ├── diario_experimentos.md   # registro de todos os experimentos
│   └── guia_implementacao.md    # plano, decisões e ambiente
└── data/                     # datasets e artefatos de preparo (gitignore)
```

## Ambiente

Python 3.11 ou 3.12 (o PyTorch cu128 não tem wheel para 3.15), venv em `.venv`.

Windows (PowerShell):
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.is_bf16_supported())"
```

Linux:
```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
```

O `environment.yml` (conda) é da Fase 0 e não cobre o PyTorch.

Testes: `python -m pytest -q`

Hardware usado: RTX 2000 Ada Laptop (8 GB) para treino; GTX 1650 (4 GB) para desenvolvimento. Na
GTX 1650, use `--batch-size 4` no fine-tune. Caminhos e tamanhos de batch ficam no YAML ou na
linha de comando, nada é fixo no código.

## Como rodar: comportamento no CBVD-5

Os comandos partem da raiz do repositório, com o venv ativo.

```bash
# 1. Baixar o dataset (requer kaggle CLI autenticado). Também: 8calves, beca, all
python scripts/download_datasets.py cbvd5

# 2. Amostras, divisão por vídeo e tiras JPEG dos clipes (~6,7 GB, idempotente)
python scripts/prepare_cbvd5.py --num-workers 4

# 3. Baseline A: extrair features da ResNet18 congelada e treinar a LSTM (segundos)
python scripts/extract_features.py
python scripts/train_behavior.py --mode frozen

# 4. Baseline B: fine-tune da layer4 (~40 min com 16 frames, ~17 min com frame único)
python scripts/train_behavior.py --mode finetune --num-workers 4

# 5. Tabela comparativa em results/comparison.md
python scripts/compare_baselines.py --runs A_frozen B_finetune
```

Opções de `train_behavior.py`:

| opção | efeito |
|---|---|
| `--temporal lstm` | padrão: 16 frames em ordem pela LSTM |
| `--temporal center` | só o quadro anotado (A ou B) |
| `--temporal mean` | média dos 16 frames, sem ordem (só A) |
| `--augment` | flip horizontal + brilho/contraste (só B) |
| `--lr-backbone X` | taxa de aprendizado do backbone (só B); sufixo `_lrbX` |
| `--seed N` | semente; o nome do run ganha o sufixo `_sN` |
| `--batch-size`, `--epochs`, `--num-workers` | sobrescrevem o YAML |
| `--run-name` | nome da pasta em `results/` |

Cada run grava em `results/<run>/`: `metrics.json`, `confusion_matrix.csv`, `history.csv`,
`config.yaml`, `train.jsonl` e `best.pt`. O checkpoint é escolhido pelo macro-F1 no val, e as
métricas finais são do test.

### Decisões sobre o CBVD-5

- **Divisão própria:** a divisão oficial não serve, porque o `ava_test` é cópia do `ava_val` e há
  vídeos em train e val ao mesmo tempo. Usamos blocos de 10 vídeos contíguos, 70/15/15.
- **5 classes de rótulo único:** atividade tem prioridade sobre postura (`alimentacao`,
  `bebendo`, `ruminacao`; senão `deitado` ou `em_pe`).
- **Janela de 16 frames:** 0,64 s a 25 fps.

Detalhes e justificativas em [`docs/diario_experimentos.md`](docs/diario_experimentos.md).

## Fase 0: posicionamento de câmeras

Algoritmo genético que escolhe posição e orientação das câmeras a partir do modelo 3D do galpão
exportado do Blender. Instruções em `docs/guia_implementacao.md` (Seção 1); resultados em
`resultados_fase0/`.

```bash
python camera_placement/camera_placement_ga_oblique.py           # lê o galpao_obstaculos.json exportado
python camera_placement/camera_placement_ga_oblique.py --quick   # execução curta, para conferir
```

## Fora de escopo

Homografia, gêmeo digital, reidentificação entre câmeras, calibração de câmera, plataforma móvel.

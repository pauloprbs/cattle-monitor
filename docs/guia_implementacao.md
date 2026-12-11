# Guia de Implementação — Monitoramento de Bovinos em Confinamento

> Documento de trabalho, não faz parte da proposta formal (TCC).
> Atualize os checkboxes conforme for avançando. Anexe este arquivo + o TCC (docx/pdf)
> no início de cada nova conversa para retomar o contexto sem gastar tokens reconstruindo tudo.
> Última atualização: 02/Dez/2026.

## Como usar isso numa nova conversa

Prompt sugerido para colar junto com os anexos:

> "Anexei o guia de implementação e a proposta de TCC. Quero continuar de onde parei —
> [descreva o que já fez ou o módulo em que quer focar agora]. Me ajude a avançar nisso."

---

## 0. Estado atual (resumo em 10 linhas)

- **Fase 0 (posicionamento de câmeras):** ferramenta validada, aguardando dados reais. Ver Seção 1 e Seção 5.
- **Próximo:** arquitetura mínima de software → classificador de comportamento (CBVD-5) → tracker (8-Calves) → detecção/identificação.
- **Prazo:** atrasado, priorizar resultado mensurável sobre arquitetura elaborada.
- **Hardware de treino:** notebook do trabalho, RTX 2000 Ada Laptop (8 GB VRAM), i9-13900H, 32 GB RAM, Windows. Confirmar com a TI se instalar Python/CUDA/PyTorch e rodar treinos longos é permitido.
- **Hardware de desenvolvimento:** Nitro 5 (AN515-44), Ryzen 7, 16 GB RAM, GTX 1650 (4 GB), Linux. O código precisa rodar nos dois (batch e caminhos configuráveis).
- **Ferramentas:** Antigravity/VS Code no dia a dia; Claude Code em casos pontuais (cota semanal renova perto de sexta). Contexto do agente em `AGENTS.md` (ver Seção 6).

---

## 1. Ordem de implementação dos módulos

Pensada para não depender da instalação física das câmeras — tudo até o item 4 roda com dado público.

- [x] **Fase 0 — Posicionamento das câmeras fixas inclinadas (algoritmo genético)** — *ferramenta validada, aguardando dados reais*
  Fluxo: (1) no Blender, nomear os objetos do modelo: `piso`, `ventilador_*` (ou `vent`/`fan`), `zona_comedouro`/`zona_bebedouro`/`zona_descanso`, empties `fix_*` para pontos de fixação possíveis (opcional); (2) salvar o .blend em `camera_placement/blender/`; (3) rodar `export_blender_obstacles.py` na aba Scripting do Blender (gera `galpao_obstaculos.json` ao lado do .blend); (4) rodar `python camera_placement/camera_placement_ga_oblique.py` — ele lê o JSON sozinho, inclusive as dimensões do galpão. Antes de rodar, `--selftest`. Conferir no log a linha *Modelo do galpão carregado de...* (se aparecer AVISO de arquivo não encontrado, rodou sem o modelo). Gráficos precisam de `pip install matplotlib`.
  Para variar a semente sem editar o script: `camera_placement/rodar_seed.py <seed>`.
  **Pendências (não bloqueiam as fases seguintes):**
  - [ ] Conferir `CAMERA_TYPES` contra a página do fabricante (modelo existe e é vendido no Brasil, FOV horizontal e vertical, resolução, preço em reais). Os dados vieram de pesquisa feita por um modelo de linguagem e podem estar errados.
  - [ ] Calibrar o **ângulo mínimo de visada** (hoje 20°, valor provisório) com fotos de teste. Dá para fazer antes de comprar câmeras (celular 4K a ~3,5 m de altura, visadas de ~10°, 20° e 30°; avaliar se o padrão do dorso ainda permite distinguir o animal).
  - [ ] Preencher `MOUNT_Z_OPTIONS` com as alturas reais de fixação, se mudarem.
  - [ ] (Opcional) Pontos de energia e rede: hoje o GA só considera onde dá para fixar.
  - [ ] (Opcional) Rodar N=11 e 12 para ver se a curva de cobertura achata.
  - [ ] (Opcional) Rodar com `MIN_VIEW_ELEVATION_DEG = 10` e pitch `[25, 35, 45, 55]` para mostrar que o pitch ótimo depende do ângulo mínimo de visada.
- [ ] **Arquitetura de software** (buffer circular, schema do banco, logging)
  Versão **mínima** (dataclasses + SQLite + buffer + logging, ~1 dia). Testável com detecções sintéticas. Só refinar quando classificador e tracker exigirem.
- [ ] **Classificador de comportamento**
  Treinar em cima do CBVD-5 (CattleBehaviours6 segue indisponível). Baseline: backbone leve + LSTM, janelas de 16 frames, crop 224×224. Primeiro com features congeladas e pré-extraídas (experimentos em minutos); depois variante com fine-tune das últimas camadas. Divisão treino/val/teste por vídeo ou animal, nunca por frame. Métricas: acurácia, F1 por classe, matriz de confusão.
- [ ] **Tracker (ByteTrack / DeepSORT)**
  Testar em cima do 8-Calves. Métricas: HOTA, IDF1, trocas de ID. Antes, levantar os papers originais de SORT, DeepSORT e OC-SORT.
- [ ] **Detecção + identificação dorsal**
  Prototipar arquitetura com dataset público; trocar por fine-tune próprio quando houver imagens do galpão. Módulo de maior risco, depende do ângulo de visada calibrado.

---

## 2. Artigos para leitura aprofundada (não só citação)

| Módulo | Artigo | Observação |
|---|---|---|
| Tracking (base) | Zhang et al. 2022 — ByteTrack | Vai implementar o algoritmo em si |
| Tracking (base) | ⚠️ SORT, DeepSORT (Wojke et al.), OC-SORT — **papers originais, ainda não levantados** | A proposta cita adaptações bovinas, não os originais — garimpar antes de codar |
| Tracking (longo prazo) | Wang et al. 2026 — tracking-by-classification | Arquitetura mais próxima do que foi proposto |
| Identificação | Menezes et al. 2025 — keypoints + SNN | Mais reproduzível; bom candidato à primeira implementação |
| Câmeras (Fase 0) | Sourav e Peschel 2022 | Algoritmo base da Fase 0 (câmeras inclinadas). Adaptações descritas no cabeçalho do script `_oblique.py` |
| Anotação | Cao et al. 2025 | Pipeline de anotação semi-automática (YOLOv8 + ByteTrack) |
| Sequência de BBs | Rao et al. 2026 | Hiperparâmetros de janela (16–32 frames, 50% overlap, crop 224×224) |
| Comportamento (baseline) | Wu et al. 2021 — CNN-LSTM | Primeiro classificador funcional, antes do TimeSformer |
| Comportamento (avançado) | Liu et al. 2025 — Cattle-CLIP | Estratégia few-shot para desbalanceamento de classes |

---

## 3. Datasets públicos para testes iniciais

| Dataset | Bom para | Limitação | Status |
|---|---|---|---|
| **8-Calves** (Fang et al. 2025) | Tracker sob oclusão | Sem anotação comportamental nem ID biométrica | ✅ Disponível — `huggingface.co/datasets/tonyFang04/8-calves` |
| **CBVD-5** (Li et al. 2024, Kaggle) | Classificador de comportamento | Sem identidade persistente (formato AVA) | ✅ Disponível — `kaggle.com/datasets/fandaoerji/cbvd-5cow-behavior-video-dataset` |
| **BECA** (Zhang et al. 2025) | Prototipar arquitetura de Re-ID e degradação por tempo | Corte, não leiteiro; snapshot periódico, não vídeo contínuo | ✅ Disponível — `doi.org/10.6084/m9.figshare.29425316` |
| **CattleBehaviours6** (Liu et al. 2025) | Classificador de comportamento (mesma raça, Holstein) | Rebanho/instalação diferentes — cuidado com generalização | ❌ **Pendente** — paper em preprint (arXiv 2510.09203), dataset só será liberado "upon acceptance". Sem link real ainda. Revisitar mais adiante ou contatar `andrew.dowsey@bristol.ac.uk`. |

Script pronto pra baixar os três disponíveis: `scripts/download_datasets.py` (Python, roda em Windows e Linux).
Uso: `python scripts/download_datasets.py` (todos), `python scripts/download_datasets.py beca` (um específico), `--data-dir <pasta>` para mudar o destino.
O `make_dataset.sh` oficial do 8-Calves ainda é bash: no Windows, o script roda com o bash do Git for Windows se ele estiver no PATH; senão, avisa para rodar à mão.

---

## 4. Notas e decisões (preencher ao longo do tempo)

### [Dez/2026] Fase 0: resultados e decisões

**Pitch 45° é o ótimo real do modelo, não artefato do código.** Não há piso de pitch no script (`PITCH_OPTIONS_DEG` só é usada em `random_pose` e `mutate`). Teste `teste_pitch.py` na melhor solução de 10 câmeras:

| Pitch (todas as câmeras) | 25 | 30 | 35 | 40 | 45 | 50 | 55 | 65 | 75 |
|---|---|---|---|---|---|---|---|---|---|
| Cobertura | 71,7% | 75,9% | 78,9% | 80,8% | **82,9%** | 81,0% | 70,6% | 47,5% | 35,1% |

Varrendo uma câmera por vez (25/35/45/55/65), nenhuma ganha mudando o pitch. Platô prático entre 40° e 50°. Explicação provável: pitch mais baixo aponta o cone para células distantes, descartadas pelo ângulo mínimo de visada (20°); pitch mais alto cobre pouco chão. **Não revisitar**, salvo se o ângulo mínimo, a altura de fixação ou o FOV mudarem.

**Variância entre sementes (n=5, sementes 1 a 5, cobertura total):**

| N câmeras | média ± dp | faixa |
|---|---|---|
| 6 | 55,2 ± 0,4% | 54,8 a 55,9 |
| 7 | 65,0 ± 0,5% | 64,7 a 65,8 |
| 8 | 73,2 ± 1,7% | 70,4 a 74,6 |
| 9 | 78,5 ± 1,2% | 77,1 a 80,1 |
| 10 | 82,4 ± 0,7% | 81,6 a 83,2 |

- A cobertura total é estável entre sementes. A rodada anterior com N=8 em 68,1% foi caso isolado (provavelmente efeito da lista de pitch ampliada, que só aumenta o espaço de busca).
- **A cobertura das zonas prioritárias varia muito mais** (ex.: N=6, bebedouro de 28% a 67%; N=8, de 28% a 78%) e o custo também (N=6: 4440 a 5400 com cobertura quase igual).
- **Escolher o layout pelo equilíbrio nas zonas, custo e viabilidade de instalação, não pela cobertura total máxima.** Para N=10, as sementes 3 e 4 (comedouro 88% e 82%, bebedouro 83%) são melhores candidatas que a semente 1.
- A curva cobertura × N é quase linear (~9 pp por câmera até N=10), sem joelho claro. Quem decide N é orçamento e meta de cobertura nas zonas.
- No TCC: apresentar como "método + análise de sensibilidade + faixa de câmeras plausível", não como "o galpão precisa de 10 câmeras". Se citar "a melhor solução", dizer que é a melhor de 5 execuções.

**Possível publicação menor** (congresso/workshop regional, ou capítulo de artigo maior). Contribuição defensável: restrição de ângulo mínimo de visada como substituto de oclusão entre animais e sua influência no número de câmeras; câmeras inclinadas com ventiladores e pontos de fixação como obstáculos num galpão tropical de Holstein; fluxo reproduzível Blender → JSON → GA. Faltaria: baselines (grade regular, aleatório, "o que um técnico instalaria"), calibração real do ângulo, e validação em campo para periódico. Combinar com o orientador; fazer busca de literatura específica antes de apostar na novidade.

### [Out/2026] Decisões da call com o orientador (40 min) — ESCOPO ATUAL

- **Câmeras fixas e INCLINADAS** (não mais overhead/nadir), para cobrir mais do galpão.
- **Plataforma móvel em trilhos: cortada do TCC** (trabalho futuro). Homografia / gêmeo digital: também futuro.
- Escopo reduzido e focado em fundamentos: **definir posições das câmeras, coletar, anotar e treinar modelos**. Rastreamento é por câmera (sem associação entre câmeras).
- **Pé-direito corrigido: ~4 m** (era 3 m). Os **ventiladores de teto** já estão no desenho/modelo do galpão usado pelo GA (confirmar no log a linha *Modelo do galpão carregado de...* e a nomenclatura dos objetos).
- Calibração de câmera **não é necessária** no escopo atual. Opcional, a combinar com o orientador na instalação: fixar rígido, sem mexer em foco/zoom, 15-20 fotos de tabuleiro por câmera e alguns marcadores no chão com posição medida.
- TCC (Word) atualizado: Seções 1, 2, 3.2, 4.1, 4.2.5, 4.5, 5, 6 e cronograma.

**Ainda a pedir ao orientador:** pontos de energia e rede, onde estão as 2 PTZ e se podem ser realocadas, tamanho do rebanho, modelo/ficha técnica das câmeras que serão de fato compradas.

**Aviso sobre o algoritmo (importante):** o número de câmeras necessário muda MUITO com o ângulo mínimo de visada sobre o dorso (com 10 graus, 4 a 6 câmeras já dão 80-92%; com 20, é preciso 14 a 16 para passar de 80%; com 30, nem 16 câmeras passam de ~57%; valores de testes antigos com obstáculos e câmeras fictícios). O GA não decide isso: **é preciso calibrar com fotos de teste** (a que ângulo a identificação ainda funciona?). Também não há modelagem de uma vaca tapando outra; o limite de ângulo de visada faz esse papel. Não tratar nenhum número de câmeras como conclusão antes de conferir ficha técnica das câmeras e esse ângulo.

**Pendências de texto:** o título e a ênfase em "identificação dorsal" (Seção 4.1) assumem vista superior; com câmeras inclinadas é vista oblíqua. Decidir com o orientador se ajusta o título.

**Arquivos obsoletos** (mover para `camera_placement/legacy/`): `camera_placement_ga_overhead.py` (nadir, Blender) e `coverage_numpy.py` (footprint de galpão inteiro).

**Nota sobre o classificador e a visão oblíqua:** para comportamento (comer, beber, deitada, em pé), a visão oblíqua/lateral é boa, em geral melhor que a vertical. O que sofre com ângulo baixo é a identificação pelo padrão do dorso e o tracking (oclusão). Conferir no paper do CBVD-5 o ângulo de câmera para saber o quanto o treino em dado público transfere.


### [Set/2026] (SUPERADA pela decisão de Out/2026) Pivot: câmeras zona-específicas

**Contexto**: a conta de cobertura overhead contínua dos 600 m² do galpão (teto de
~3m) exigia de 35 a 175+ câmeras — inviável. O orientador propôs, de forma
independente, instalar câmeras em zonas funcionais de alto tráfego (comedouro,
bebedouro, área de descanso), aproveitando cada zona para capturar simultaneamente
(a) dataset de identificação (via tracklet, sem re-confirmar ID a cada frame) e
(b) clipe de vídeo rotulável de comportamento.

**Já fundamentado na literatura revisada** (não é lacuna nova):
- Rice e Costa (2021) — já citado — usa exatamente essa estratégia (4 câmeras no
  comedouro, 10 nas baias, 4 no bebedouro).
- Yu et al. (2024) — já citado — 3 câmeras de teto com visões anguladas, identificação
  quase auto-supervisionada via tracklet (corrigido: não eram "pontos de passagem").
- Nguyen et al. (2021) — já citado — câmera única no bebedouro, captura
  identidade + comportamento de hidratação do mesmo ponto.

**Quantas câmeras os trabalhos usam, de fato** (referência pra dimensionar o
projeto):

| Trabalho | Nº câmeras | Contexto |
|---|---|---|
| Fuentes et al. (2023) | 2 | galpão fechado |
| Guzhva et al. (2018) | 3 | área de espera |
| Yu et al. (2024) | 3 | teto, visões anguladas, 90 vacas |
| Noe et al. (2025) | 4 | 55 bovinos, 23,3×20 m |
| Abbas et al. (2025) | 6 | galpão vacas leiteiras |
| Aou et al. (2024) | 7 | galpão inteiro |
| Yamamoto et al. (2025) | 10 | galpão inteiro, 31 dias |
| Rice e Costa (2021) | 18 (4+10+4 zona-específicas) | free-stall completo |

Densidade câmera:rebanho — Sourav e Peschel (2022) sugerem 8-10 vacas/câmera
(ótimo teórico); Toulemonde et al. (2026) reportam ~17-23 vacas/câmera em
implantações reais. Útil para estimar nº total de câmeras a partir do tamanho
do rebanho, quando esse número for definido.

**Pendência em aberto com o orientador**: zonas cobrem bem alimentação,
hidratação e descanso — mas locomoção e socialização acontecem nos trajetos
*entre* zonas, fora do alcance das câmeras nessa configuração. Decidir se ficam
fora do escopo ou se entra uma zona de trânsito adicional.

**Sobre inovação** (pergunta direta do orientador: "por usar câmera já usada
em outros trabalhos, o projeto continua inovador?"):
Sim — a estratégia de câmera é infraestrutura, não a contribuição. A câmera
zona-específica já é técnica estabelecida (tabela acima). A inovação do
trabalho continua na integração completa do pipeline (identificação-gatilho +
tracking + classificação de comportamento em um único sistema, coisa que
nenhum trabalho revisado faz de ponta a ponta) e no dataset resultante
(identidade + trajetória + comportamento juntos, em confinamento tropical
brasileiro com Holstein — combinação ainda inexistente nos benchmarks
públicos). Não apresentar "câmeras em múltiplas zonas" como a inovação em si
na introdução/justificativa do TCC — um avaliador da área reconheceria isso
como técnica já estabelecida.

**TCC já atualizado** com essa mudança: Seções 3.2 (objetivo de cobertura),
4.5.1 (Aou et al. 2024 adicionado, Yamamoto/Yu detalhados, densidade
câmera:rebanho), 4.5.2 (reescrita central da decisão), 4.5.3 (overlap
qualificado), 5.1, Fase 0 e Fase 2 do Capítulo 6, Tabela 5 e Tabela 7,
referências (Aou et al. 2024 adicionado).

---

## 5. Ambiente de trabalho

**Notebook do trabalho (treino):** RTX 2000 Ada Laptop, 8 GB VRAM (`nvidia-smi` confirmado), i9-13900H, 32 GB RAM, Windows. Usar AMP com bf16, batch 16 a 32, gradient checkpointing se precisar. TimeSformer é apertado em 8 GB: só depois do baseline CNN-LSTM.

**Nitro 5 (desenvolvimento):** Ryzen 7, 16 GB RAM, GTX 1650 4 GB, Linux. Backbones leves, batch pequeno.

**Antes de treinar no notebook do trabalho:**
1. Confirmar com a TI que pode instalar Python/CUDA/PyTorch, baixar datasets grandes e rodar treinos longos.
2. Manter código e dados em repositório Git privado pessoal; nada em pastas sincronizadas com a conta da empresa.
3. Treinos longos fora do expediente.

**Setup PyTorch no Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```
Se o `Activate.ps1` for bloqueado: `Set-ExecutionPolicy -Scope Process RemoteSigned`. Confirmar o índice `cu128` na página de instalação do PyTorch.

---

## 6. Estrutura do repositório e contexto para o agente

```
cattle-monitor/
├── AGENTS.md                  ← contexto para o agente (conteúdo abaixo)
├── CLAUDE.md                  ← uma linha: "Leia AGENTS.md"
├── docs/
│   ├── guia_implementacao.md  ← este arquivo
│   ├── tcc.md                 ← docx convertido (pandoc TCC_...docx -o docs/tcc.md)
│   └── fase0_resumo.md        ← resultados da Seção 4 em ~15 linhas
├── scripts/download_datasets.sh (ou .py)
├── camera_placement/          ← Fase 0, o agente não precisa mexer
├── src/  tests/  data/ (gitignore)
```

Não levar para o repo de trabalho: PDF do Sourav e Peschel, logs, PNGs e resultados por semente.

**Conteúdo do `AGENTS.md`:**

```markdown
# Projeto: monitoramento de bovinos em confinamento (TCC)

Pipeline: detecção → tracking (por câmera) → identificação dorsal → classificação
de comportamento. Câmeras fixas e inclinadas (~45° de pitch). Sem associação entre
câmeras, sem plataforma móvel (cortada do escopo).
Contexto completo em docs/tcc.md e docs/guia_implementacao.md. Leia o guia antes de começar.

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
```

**Prompt para a primeira sessão (Antigravity ou Claude Code):**

```
Leia AGENTS.md, docs/guia_implementacao.md e docs/tcc.md (seções de métodos e cronograma).
Estamos atrasados; preciso de resultado mensurável rápido.

Tarefa 0: portar scripts/download_datasets.sh para scripts/download_datasets.py (pathlib).

Tarefa 1 (no máximo ~1 dia): esqueleto mínimo em src/
- dataclasses: Detection, Tracklet, Clip, BehaviorLabel
- buffer circular por câmera
- SQLite com tabelas cameras, tracklets, identifications, behaviors
- logging estruturado
- testes com dados sintéticos
Não generalize além do necessário.

Tarefa 2: classificador de comportamento no CBVD-5
- Primeiro inspecione data/ e me diga o formato real, as classes e o desbalanceamento
  antes de escrever qualquer loader.
- Baseline A: backbone leve CONGELADO (ResNet18 ou MobileNetV3), features pré-extraídas
  e salvas em disco, cabeça LSTM treinada em cima. Janelas de 16 frames, crop 224x224.
- Baseline B: mesma arquitetura com fine-tune das últimas camadas do backbone.
- Compare A e B. Métricas: acurácia, F1 por classe, matriz de confusão. Salve em results/.
- Divida treino/val/teste sem vazamento (por vídeo ou animal, não por frame).

Comece pela Tarefa 1. Mostre o plano de arquivos antes de escrever código.
```

**Divisão de trabalho entre ferramentas:** Antigravity para o esqueleto e testes (mecânico). Claude Code (sexta, com a cota) para o loader do CBVD-5 (formato AVA) e a depuração de vazamento treino/teste, que são mais difíceis de acertar no escuro.

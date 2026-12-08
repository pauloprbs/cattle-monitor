"""Baixa os datasets públicos usados nos testes iniciais do pipeline.

Port de scripts/download_datasets.sh: só stdlib, roda em Windows e Linux.
Tudo vai para data/ (gitignore) - nada aqui deve ser versionado.

Uso:
    python scripts/download_datasets.py              # baixa os 3 disponíveis
    python scripts/download_datasets.py 8calves      # só um dataset
    python scripts/download_datasets.py cbvd5
    python scripts/download_datasets.py beca
    python scripts/download_datasets.py all --data-dir D:/datasets

Pré-requisitos por dataset (o script avisa e pula se faltar algo):
    8-Calves -> git, git-lfs
    CBVD-5   -> kaggle CLI autenticado (~/.kaggle/kaggle.json)
    BECA     -> nada além do Python
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = REPO_ROOT / "data"

CALVES_URL = "https://huggingface.co/datasets/tonyFang04/8-calves"
CBVD5_SLUG = "fandaoerji/cbvd-5cow-behavior-video-dataset"
BECA_ARTICLE_ID = 32070171
BECA_API = f"https://api.figshare.com/v2/articles/{BECA_ARTICLE_ID}/files"
BECA_MANUAL_URL = (
    "https://figshare.com/articles/dataset/"
    "BECA_A_Computer_Vision_Dataset_for_Long-Term_Recognition_In_Beef_Cattle/"
    f"{BECA_ARTICLE_ID}?file=63928608"
)

OK, SKIPPED, FAILED = "ok", "pulado", "falhou"


def _is_nonempty_dir(path: Path) -> bool:
    return path.is_dir() and any(path.iterdir())


# ------------------------------------------------------------------
# 8-Calves (Fang et al., 2025) - HuggingFace, via git-lfs
# ------------------------------------------------------------------
def make_8calves(dest: Path) -> None:
    """Equivalente em Python do make_dataset.sh oficial (sem depender de bash):
    extrai amfeed/pmfeed em hand_labelled_frames/, video.tar na raiz e renomeia o pkl."""
    frames = dest / "hand_labelled_frames"
    for name, out in (("amfeed.tar", frames), ("pmfeed.tar", frames), ("video.tar", dest)):
        tar_path = dest / "data" / name
        if not tar_path.is_file():
            print(f"AVISO: {tar_path} não encontrado; pulei.")
            continue
        out.mkdir(parents=True, exist_ok=True)
        print(f"extraindo {name} -> {out}")
        with tarfile.open(tar_path) as tf:
            tf.extractall(out, filter="data")
    pkl = dest / "pmfeed_4_3_16.pkl"
    if pkl.is_file():
        pkl.rename(dest / "pmfeed_4_3_16_bboxes_and_labels.pkl")


def download_8calves(data_dir: Path) -> str:
    print("=== 8-Calves ===")
    if shutil.which("git") is None or shutil.which("git-lfs") is None:
        print("AVISO: git e/ou git-lfs não encontrados.")
        print("  Linux:   sudo apt-get install git-lfs && git lfs install")
        print("  Windows: git-lfs já vem com o Git for Windows; rode 'git lfs install'")
        print("Pulando 8-Calves.")
        return SKIPPED

    dest = data_dir / "8-calves"
    if dest.exists():
        print(f"já existe: {dest} (pulei o clone; apague a pasta se quiser refazer)")
    else:
        # --depth 1: só o conteúdo atual, sem histórico. HTTPS para não depender
        # de chave SSH cadastrada no Hugging Face.
        subprocess.run(["git", "clone", "--depth", "1", CALVES_URL, str(dest)], check=True)

    make_8calves(dest)

    print(f"8-Calves pronto em {dest}")
    print("(O ambiente de benchmark deles - conda/pip_requirements.txt dentro da pasta -")
    print(" é OPCIONAL: só precisa para reproduzir o benchmark original.)")
    return OK


# ------------------------------------------------------------------
# CBVD-5 (Li et al., 2024) - Kaggle
# ------------------------------------------------------------------
def download_cbvd5(data_dir: Path) -> str:
    print("=== CBVD-5 ===")
    # Procura no PATH e também ao lado do Python em uso (venv não ativado).
    kaggle = shutil.which("kaggle") or shutil.which("kaggle", path=str(Path(sys.executable).parent))
    if kaggle is None:
        print("AVISO: kaggle CLI não encontrado. Instale com: pip install kaggle")
        print("Autenticação: token KGAT_... (kaggle.com/settings) em ~/.kaggle/access_token")
        print("ou na variável KAGGLE_API_TOKEN (o antigo ~/.kaggle/kaggle.json também serve).")
        print("Pulando CBVD-5.")
        return SKIPPED

    dest = data_dir / "cbvd-5"
    if _is_nonempty_dir(dest):
        print(f"já existe e não está vazio: {dest} (pulei; apague se quiser refazer)")
    else:
        dest.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [kaggle, "datasets", "download", "-d", CBVD5_SLUG, "-p", str(dest), "--unzip"],
            check=True,
        )
    print(f"CBVD-5 pronto em {dest}")
    return OK


# ------------------------------------------------------------------
# BECA (Zhang et al., 2025) - Figshare, via API
# ------------------------------------------------------------------
def parse_figshare_files(payload: object) -> list[tuple[str, str]]:
    """Extrai (nome, download_url) da resposta da API. Lista vazia se o formato
    não for o esperado (array não vazio de objetos com name/download_url)."""
    if not isinstance(payload, list):
        return []
    files = []
    for item in payload:
        if isinstance(item, dict) and item.get("name") and item.get("download_url"):
            # Path(...).name evita que um nome com barras escape de dest.
            files.append((Path(str(item["name"])).name, str(item["download_url"])))
    return files


def _download_file(url: str, out: Path) -> None:
    tmp = out.with_name(out.name + ".part")
    with urllib.request.urlopen(url) as resp, tmp.open("wb") as fh:
        shutil.copyfileobj(resp, fh, length=1 << 20)
    tmp.replace(out)


def download_beca(data_dir: Path) -> str:
    print("=== BECA ===")
    dest = data_dir / "beca"
    dest.mkdir(parents=True, exist_ok=True)

    print(f"Consultando API do Figshare (artigo {BECA_ARTICLE_ID})...")
    try:
        with urllib.request.urlopen(BECA_API, timeout=30) as resp:
            payload = json.load(resp)
    except (OSError, ValueError) as exc:
        print(f"AVISO: falha ao consultar a API: {exc}")
        payload = None

    files = parse_figshare_files(payload)
    if not files:
        print("AVISO: não consegui listar arquivos automaticamente via API.")
        print(f"Baixe manualmente: {BECA_MANUAL_URL}")
        print(f"Depois de baixar, extraia o conteúdo para: {dest}")
        return SKIPPED

    for name, url in files:
        out = dest / name
        if out.is_file():
            print(f"já existe: {out}")
            continue
        print(f"baixando: {name}")
        _download_file(url, out)

    print(f"BECA pronto em {dest} (subpastas BECA-D e BECA-L, ou um arquivo")
    print("compactado com elas dentro - confira e extraia se necessário)")
    return OK


# ------------------------------------------------------------------
# CattleBehaviours6 (Liu et al., 2025) - AINDA NÃO DISPONÍVEL
# ------------------------------------------------------------------
def note_cattlebehaviours6() -> None:
    print("=== CattleBehaviours6 ===")
    print("PENDENTE: o paper (arXiv 2510.09203) diz que o dataset será liberado")
    print("'upon acceptance of the paper' - ainda em preprint, sem link real.")
    print("Verifique de novo mais adiante, ou contate o autor correspondente.")


DOWNLOADERS = {
    "8calves": download_8calves,
    "cbvd5": download_cbvd5,
    "beca": download_beca,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", nargs="?", default="all", choices=[*DOWNLOADERS, "all"])
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR,
                        help=f"pasta de destino (padrão: {DEFAULT_DATA_DIR})")
    args = parser.parse_args(argv)

    data_dir: Path = args.data_dir.expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    names = list(DOWNLOADERS) if args.dataset == "all" else [args.dataset]
    results: dict[str, str] = {}
    for name in names:
        try:
            results[name] = DOWNLOADERS[name](data_dir)
        except (subprocess.CalledProcessError, OSError) as exc:
            print(f"ERRO em {name}: {exc}")
            results[name] = FAILED
        print()
    if args.dataset == "all":
        note_cattlebehaviours6()
        print()

    print("Resumo: " + ", ".join(f"{k}={v}" for k, v in results.items()))
    return 1 if FAILED in results.values() else 0


if __name__ == "__main__":
    sys.exit(main())

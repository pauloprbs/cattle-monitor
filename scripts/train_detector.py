"""Treina o detector YOLO no 8-Calves (500 treino / 100 val) e mede o mAP no vídeo de teste.

    python scripts/train_detector.py                       # yolo11n, config padrão
    python scripts/train_detector.py --model yolo11s.pt --batch 8
    python scripts/train_detector.py --eval-only results/detector/yolo11n/weights/best.pt

Pesos e curvas em results/detector/<nome>/; métricas do teste em results/detector/<nome>/test_metrics.json.
Rode antes scripts/prepare_8calves.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cattle_monitor.tracking.calves import load_config  # noqa: E402


def evaluate(weights: Path, test_yaml: Path, imgsz: int, batch: int, out: Path) -> dict:
    from ultralytics import YOLO

    m = YOLO(str(weights)).val(data=str(test_yaml), split="test", imgsz=imgsz, batch=batch,
                               single_cls=True, project=str(out.parent), name=out.name + "_test",
                               exist_ok=True, plots=False)
    res = {"map50_95": float(m.box.map), "map50": float(m.box.map50), "map75": float(m.box.map75),
           "precision": float(m.box.mp), "recall": float(m.box.mr),
           "ms_per_img": float(m.speed["inference"]), "test_yaml": str(test_yaml)}
    (out / "test_metrics.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--config", default="configs/8calves.yaml")
    ap.add_argument("--model", default=None, help="ex.: yolo11n.pt, yolo11s.pt")
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--batch", type=int, default=None)
    ap.add_argument("--imgsz", type=int, default=None)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--device", default="0")
    ap.add_argument("--name", default=None, help="nome do run (padrão: nome do modelo)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--eval-only", type=Path, default=None, help="só avalia estes pesos no teste")
    args = ap.parse_args(argv)

    cfg = load_config(args.config)
    det, prep = cfg["detector"], cfg["data"]["prep_dir"]
    model = args.model or det["model"]
    name = args.name or Path(model).stem + (f"_s{args.seed}" if args.seed else "")
    imgsz = args.imgsz or det["imgsz"]
    batch = args.batch or det["batch"]
    project = cfg["results_dir"] / "detector"
    test_yaml = prep / f"data_test_s{det['test_stride']}.yaml"

    if args.eval_only:
        weights, out = args.eval_only, args.eval_only.parents[1]
    else:
        from ultralytics import YOLO

        YOLO(model).train(
            data=str(prep / "yolo" / "data.yaml"), epochs=args.epochs or det["epochs"],
            patience=det["patience"], imgsz=imgsz, batch=batch,
            workers=args.workers if args.workers is not None else det["workers"],
            device=args.device, single_cls=True, project=str(project), name=name,
            exist_ok=True, seed=args.seed, deterministic=False,
        )
        out = project / name
        weights = out / "weights" / "best.pt"

    res = evaluate(weights, test_yaml, imgsz, batch, out)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

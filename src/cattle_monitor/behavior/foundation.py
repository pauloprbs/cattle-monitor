"""E15: backbones de modelos fundacionais (CLIP, DINOv2) congelados, via Hugging Face transformers.

Features por imagem (recorte 224 px do quadro anotado):
- clip_b16: pooler_output do encoder visual do CLIP ViT-B/16 (768).
- dinov2_b: token CLS concatenado à média dos tokens de patch do DINOv2 ViT-B/14 (1536), a
  receita de linear probe do artigo do DINOv2.
"""

from __future__ import annotations

import torch

FOUNDATION = {
    # nome: (id no Hugging Face, média, desvio, dimensão da feature)
    "clip_b16": ("openai/clip-vit-base-patch16", (0.48145466, 0.4578275, 0.40821073),
                 (0.26862954, 0.26130258, 0.27577711), 768),
    "dinov2_b": ("facebook/dinov2-base", (0.485, 0.456, 0.406), (0.229, 0.224, 0.225), 1536),
}


def load_foundation(name: str):
    """Retorna (modelo em eval, função imagens uint8 (N, H, W, 3) -> tensor normalizado)."""
    if name not in FOUNDATION:
        raise ValueError(f"backbone desconhecido: {name} (opções: {list(FOUNDATION)})")
    from transformers import AutoModel, CLIPVisionModel

    hf_id, mean, std, _ = FOUNDATION[name]
    model = CLIPVisionModel.from_pretrained(hf_id) if name.startswith("clip") else AutoModel.from_pretrained(hf_id)
    model.eval()
    m = torch.tensor(mean).view(1, 3, 1, 1)
    s = torch.tensor(std).view(1, 3, 1, 1)

    def prep(images) -> torch.Tensor:
        x = torch.as_tensor(images).permute(0, 3, 1, 2).float().div_(255)
        return (x - m) / s

    return model, prep


@torch.no_grad()
def embed(name: str, model, pixels: torch.Tensor) -> torch.Tensor:
    out = model(pixel_values=pixels)
    if name.startswith("clip"):
        return out.pooler_output
    tokens = out.last_hidden_state
    return torch.cat([tokens[:, 0], tokens[:, 1:].mean(dim=1)], dim=1)

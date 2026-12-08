"""CNN por frame (ResNet18, ConvNeXt-Tiny ou EfficientNetV2-S) + LSTM sobre a sequência
-> classe de comportamento."""

from __future__ import annotations

import torch
from torch import nn
from torchvision.models import (ConvNeXt_Tiny_Weights, EfficientNet_V2_S_Weights, ResNet18_Weights,
                                convnext_tiny, efficientnet_v2_s, resnet18)
from torchvision.models.video import R2Plus1D_18_Weights, r2plus1d_18

FEATURE_DIM = 512  # ResNet18 (baseline A usa features pré-extraídas dela)

# nome -> (dimensão da feature, blocos descongelados por padrão no fine-tune = último estágio)
BACKBONES = {
    "resnet18": (512, ["layer4"]),
    "convnext_tiny": (768, ["features.6", "features.7"]),
    "efficientnet_v2_s": (1280, ["features.6", "features.7"]),
    # DINOv2 ViT-B/14 (Hugging Face): CLS + média dos patches; ajusta os 2 últimos blocos + norma final
    "dinov2_b": (1536, ["net.encoder.layer.10", "net.encoder.layer.11", "net.layernorm"]),
}


class DINOv2Backbone(nn.Module):
    """DINOv2 (transformers) como backbone de imagem: (N, 3, H, W) normalizado ImageNet -> (N, 1536)."""

    def __init__(self, pretrained: bool = True, hf_id: str = "facebook/dinov2-base") -> None:
        super().__init__()
        from transformers import AutoConfig, AutoModel

        self.net = AutoModel.from_pretrained(hf_id) if pretrained else AutoModel.from_config(AutoConfig.from_pretrained(hf_id))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        tokens = self.net(pixel_values=x).last_hidden_state
        return torch.cat([tokens[:, 0], tokens[:, 1:].mean(dim=1)], dim=1)


def build_backbone(name: str = "resnet18", pretrained: bool = True) -> nn.Module:
    """Backbone ImageNet sem a camada de classificação: (N, 3, H, W) -> (N, BACKBONES[name][0])."""
    if name == "resnet18":
        net = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
        net.fc = nn.Identity()
    elif name == "convnext_tiny":
        net = convnext_tiny(weights=ConvNeXt_Tiny_Weights.IMAGENET1K_V1 if pretrained else None)
        net.classifier[2] = nn.Identity()  # mantém LayerNorm + Flatten
    elif name == "efficientnet_v2_s":
        net = efficientnet_v2_s(weights=EfficientNet_V2_S_Weights.IMAGENET1K_V1 if pretrained else None)
        net.classifier = nn.Identity()
    elif name == "dinov2_b":
        net = DINOv2Backbone(pretrained)
    else:
        raise ValueError(f"backbone desconhecido: {name} (opções: {list(BACKBONES)})")
    return net


def _under(name: str, prefixes: list[str]) -> bool:
    return any(name == p or name.startswith(p + ".") for p in prefixes)


class LSTMHead(nn.Module):
    def __init__(self, in_dim: int, hidden: int, num_layers: int, num_classes: int, dropout: float) -> None:
        super().__init__()
        self.lstm = nn.LSTM(in_dim, hidden, num_layers=num_layers, batch_first=True,
                            dropout=dropout if num_layers > 1 else 0.0)
        self.drop = nn.Dropout(dropout)
        self.fc = nn.Linear(hidden, num_classes)

    def forward(self, feats: torch.Tensor) -> torch.Tensor:  # (B, T, D) -> (B, C)
        _, (h, _) = self.lstm(feats)
        return self.fc(self.drop(h[-1]))


class CNNLSTM(nn.Module):
    """Backbone por frame + cabeça LSTM. `trainable_layers` = prefixos dos módulos do
    backbone a descongelar (ex.: ["layer4"] na ResNet, ["features.6", "features.7"] na
    ConvNeXt); vazio = backbone congelado."""

    def __init__(self, num_classes: int, hidden: int, num_layers: int, dropout: float,
                 trainable_layers: list[str] | None = None, pretrained: bool = True,
                 backbone: str = "resnet18") -> None:
        super().__init__()
        self.backbone = build_backbone(backbone, pretrained)
        self.head = LSTMHead(BACKBONES[backbone][0], hidden, num_layers, num_classes, dropout)
        self.trainable_layers = list(trainable_layers or [])
        for name, p in self.backbone.named_parameters():
            p.requires_grad = _under(name, self.trainable_layers)

    def train(self, mode: bool = True) -> "CNNLSTM":
        super().train(mode)
        # Módulos congelados ficam em eval (BatchNorm não atualiza estatísticas, stochastic
        # depth e dropout desligados). Ancestrais de um bloco treinável não contam.
        for name, m in self.backbone.named_modules():
            if name and not _under(name, self.trainable_layers) and \
                    not any(t.startswith(name + ".") for t in self.trainable_layers):
                m.eval()
        return self

    def forward(self, clips: torch.Tensor) -> torch.Tensor:  # (B, T, 3, H, W) -> (B, C)
        b, t = clips.shape[:2]
        feats = self.backbone(clips.flatten(0, 1)).view(b, t, -1)
        return self.head(feats.float())


def build_video_classifier(num_classes: int, dropout: float, pretrained: bool = True) -> nn.Module:
    """R(2+1)D-18 (Kinetics-400) com cabeça nova: (B, 3, T, H, W) -> (B, C).
    Convoluções espaço-temporais captam movimento (ex.: mastigação) direto nos frames."""
    net = r2plus1d_18(weights=R2Plus1D_18_Weights.KINETICS400_V1 if pretrained else None)
    net.fc = nn.Sequential(nn.Dropout(dropout), nn.Linear(net.fc.in_features, num_classes))
    return net

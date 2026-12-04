"""CNN (ResNet18) por frame + LSTM sobre a sequência -> classe de comportamento."""

from __future__ import annotations

import torch
from torch import nn
from torchvision.models import ResNet18_Weights, resnet18
from torchvision.models.video import R2Plus1D_18_Weights, r2plus1d_18

FEATURE_DIM = 512


def build_backbone(pretrained: bool = True) -> nn.Module:
    """ResNet18 sem a camada fc: (N, 3, H, W) -> (N, 512)."""
    net = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
    net.fc = nn.Identity()
    return net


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
    """Backbone por frame + cabeça LSTM. `trainable_layers` = nomes de blocos da
    ResNet a descongelar (ex.: ["layer4"]); vazio = backbone congelado."""

    def __init__(self, num_classes: int, hidden: int, num_layers: int, dropout: float,
                 trainable_layers: list[str] | None = None, pretrained: bool = True) -> None:
        super().__init__()
        self.backbone = build_backbone(pretrained)
        self.head = LSTMHead(FEATURE_DIM, hidden, num_layers, num_classes, dropout)
        self.trainable_layers = list(trainable_layers or [])
        for name, p in self.backbone.named_parameters():
            p.requires_grad = name.split(".")[0] in self.trainable_layers

    def train(self, mode: bool = True) -> "CNNLSTM":
        super().train(mode)
        # Blocos congelados ficam em eval (BatchNorm não atualiza estatísticas).
        for name, child in self.backbone.named_children():
            if name not in self.trainable_layers:
                child.eval()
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

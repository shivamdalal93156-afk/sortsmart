import torch
from torch import nn
import torchvision as tv


def classifier():
    return nn.Sequential(
        nn.BatchNorm1d(2304),
        nn.Dropout(0.25),
        nn.Linear(2304, 512),
        nn.BatchNorm1d(512),
        nn.GELU(),
        nn.Dropout(0.3),
        nn.Linear(512, 10),
    )


class Dual(nn.Module):
    def __init__(self):
        super().__init__()
        self.small = tv.models.mobilenet_v3_small()
        self.large = tv.models.mobilenet_v3_large()
        for net in (self.small, self.large):
            net.classifier[-1] = nn.Identity()
        self.head = classifier()
        self.register_buffer("temperature", torch.ones(1))

    def forward(self, x):
        pair = torch.cat([x, x.flip(-1)])
        logits = self.head(torch.cat([self.small(pair), self.large(pair)], 1))
        return torch.stack(logits.chunk(2)).mean(0) / self.temperature

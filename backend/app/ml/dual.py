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


class Retrieval(nn.Module):
    def __init__(self, model, gallery_path):
        super().__init__()
        import numpy as np

        self.model = model
        bank = np.load(gallery_path)
        for key in ("center", "basis", "gallery", "labels"):
            self.register_buffer(key, torch.from_numpy(bank[key]))
        self.width, self.alpha = map(float, bank["params"])

    def score(self, features):
        logits = self.model.head(features.flatten(0, 1)).view(-1, 2, 10).mean(1)
        base = (logits / self.model.temperature).softmax(1)
        q = nn.functional.normalize(features.mean(1))
        q = nn.functional.normalize((q - self.center) @ self.basis)
        sim, index = (q @ self.gallery.float().T).topk(48)
        votes = nn.functional.one_hot(self.labels[index], 10).float()
        votes = (votes * (sim / self.width).softmax(1).unsqueeze(2)).sum(1)
        return (base * (1 - self.alpha) + votes * self.alpha).clamp_min(1e-15)

    def extract(self, x):
        pair = torch.cat([x, x.flip(-1)])
        feats = torch.cat([self.model.small(pair), self.model.large(pair)], 1)
        return torch.stack(feats.chunk(2), 1)

    def forward(self, x):
        return self.score(self.extract(x)).log()

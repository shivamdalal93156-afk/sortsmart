"""Train a small box head on real IURWDD train annotations. Run from backend."""

import torch, torchvision, sys, io, zipfile, random, tarfile
from pathlib import Path
from PIL import Image
from torch import nn
import torch.nn.functional as F

root = Path(sys.argv[1])
torch.manual_seed(21)
torch.set_num_threads(5)
random.seed(21)
backbone = torchvision.models.mobilenet_v3_large()
backbone.load_state_dict(
    torch.load(root / "large.pth", map_location="cpu", weights_only=True)
)
backbone = backbone.features[:16].eval()
tf = torchvision.transforms.Compose(
    [
        torchvision.transforms.Resize((320, 320)),
        torchvision.transforms.ToTensor(),
        torchvision.transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


def features(x):
    a = backbone[:13](x)
    b = backbone[13:](a)
    return torch.cat([a, F.interpolate(b, scale_factor=2)], 1)


def images():
    with zipfile.ZipFile(root / "india.archive") as z:
        names = [
            n for n in z.namelist() if n.startswith("train/") and n.endswith(".jpg")
        ]
        random.shuffle(names)
        for name in names:
            boxes = [
                list(map(float, s.split()[1:]))
                for s in z.read(name[:-4] + ".txt").decode().splitlines()
                if s.strip()
            ]
            yield z.read(name), boxes
    counts = {}
    with tarfile.open(root / "neg.tgz", "r|gz") as z:
        for m in z:
            if "/train/" in m.name and m.name.endswith(".JPEG") and "/._" not in m.name:
                k = m.name.split("/")[2]
                counts[k] = counts.get(k, 0) + 1
                if counts[k] <= 45:
                    yield z.extractfile(m).read(), []


@torch.no_grad()
def cache():
    inputs = []
    targets = []
    feats = []
    y, x = torch.meshgrid(torch.arange(20) + 0.5, torch.arange(20) + 0.5, indexing="ij")

    def flush():
        feats.append(features(torch.stack(inputs)).half())
        inputs.clear()

    for raw, boxes in images():
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        inputs.append(tf(im))
        target = torch.zeros(5, 20, 20)
        for cx, cy, w, h in sorted(boxes, key=lambda b: -b[2] * b[3]):
            if min(w, h) < 0.055:
                continue
            dx, dy = x - 20 * cx, y - 20 * cy
            mask = (dx.abs() < min(1.35, w * 9)) & (dy.abs() < min(1.35, h * 9))
            edges = torch.stack((dx + 10 * w, dy + 10 * h, 10 * w - dx, 10 * h - dy))
            target[0, mask] = 1
            target[1:, mask] = edges[:, mask]
        targets.append(target)
        if len(inputs) == 16:
            flush()
        if len(targets) % 400 == 0:
            print("encoded", len(targets), flush=True)
    if inputs:
        flush()
    return torch.cat(feats), torch.stack(targets)


path = root / "locate.pt"
if not path.exists():
    torch.save(cache(), path)
X, Y = torch.load(path, weights_only=True)
head = nn.Sequential(
    nn.BatchNorm2d(272),
    nn.Conv2d(272, 48, 1),
    nn.BatchNorm2d(48),
    nn.SiLU(),
    nn.Conv2d(48, 48, 3, padding=1),
    nn.BatchNorm2d(48),
    nn.SiLU(),
    nn.Conv2d(48, 5, 1),
)
head[-1].bias.data[0] = -3
opt = torch.optim.AdamW(head.parameters(), lr=0.004)
for epoch in range(12):
    if epoch == 9:
        opt.param_groups[0]["lr"] = 0.001
    for idx in torch.randperm(len(X)).split(32):
        a, b = X[idx].float(), Y[idx]
        if random.random() < 0.5:
            a, b = a.flip(3), b[:, [0, 3, 2, 1, 4]].flip(3)
        out = head(a)
        z = out[:, 0]
        p = z.sigmoid()
        gt = b[:, 0]
        loss = (
            F.binary_cross_entropy_with_logits(z, gt, reduction="none") * (p - gt) ** 2
        ).sum() / gt.sum().clamp(min=1)
        mask = gt.bool()
        r = out[:, 1:].permute(0, 2, 3, 1)[mask].clamp(-5, 4).exp()
        t = b[:, 1:].permute(0, 2, 3, 1)[mask]

        def area(q):
            return (q[:, 0] + q[:, 2]) * (q[:, 1] + q[:, 3])

        inter = area(torch.minimum(r, t))
        iou = inter / (area(r) + area(t) - inter + 1e-6)
        total = loss + 1.5 * (1 - iou.mean())
        opt.zero_grad()
        total.backward()
        opt.step()
    print(epoch, float(loss.detach()), float(iou.mean().detach()), flush=True)
    torch.save(head.state_dict(), root / "head.pt")


class Locator(nn.Module):
    def __init__(self):
        super().__init__()
        self.body = backbone
        self.detector = head

    def forward(self, x):
        return self.detector(features(x))


torch.onnx.export(
    Locator().eval(),
    torch.zeros(1, 3, 320, 320),
    "app/ml/locate.onnx",
    opset_version=17,
    dynamo=False,
    input_names=["pixels"],
)

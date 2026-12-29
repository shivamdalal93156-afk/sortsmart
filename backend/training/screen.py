"""From backend: python -m training.screen ../../../work/data
neg.tgz = https://s3.amazonaws.com/fast-ai-imageclas/imagenette2-160.tgz
"""

from .fixed_split import root, train, test, x
from app.ml.predictor import portable
from PIL import Image
import io, tarfile, numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits

threadpool_limits(2)
weights = torch.load(root / "large.pth", map_location="cpu", weights_only=True)
np.savez(
    "app/ml/objects.npz",
    coef=weights["classifier.3.weight"].numpy().astype("f2"),
    bias=weights["classifier.3.bias"].numpy(),
)
cache = root / "neg-balanced.npy"
if not cache.exists():
    model, _ = portable()
    data = []
    counts = {}
    with tarfile.open(root / "neg.tgz", "r|gz") as f:
        for member in f:
            if (
                "/train/" not in member.name
                or not member.name.endswith(".JPEG")
                or "/._" in member.name
            ):
                continue
            cls = member.name.split(chr(47))[2]
            counts[cls] = counts.get(cls, 0) + 1
            if counts[cls] > 250:
                continue
            im = Image.open(io.BytesIO(f.extractfile(member).read())).convert("RGB")
            a = (
                np.asarray(im.resize((224, 224), Image.Resampling.BILINEAR), np.float32)
                / 255
            )
            a = (a - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
            data.append(
                model.run(None, {"pixels": a.transpose(2, 0, 1)[None].astype("f")})[1][
                    0
                ]
            )
            if len(data) % 500 == 0:
                print(len(data), flush=True)
            if len(data) == 2500:
                break
    np.save(cache, np.array(data))
neg = normalize(np.load(cache))
pos = normalize(x.mean(1).numpy())
aux = normalize(np.load(root / "india-train.npz")["features"].mean(1))
X = np.vstack([pos[train], aux, neg])
y = np.arange(len(X)) < len(X) - len(neg)
clf = LogisticRegression(C=20, class_weight="balanced", max_iter=400).fit(X, y)
np.savez(
    "app/ml/screen.npz",
    coef=clf.coef_[0].astype("f"),
    bias=clf.intercept_[0].astype("f"),
)
for title, v in [
    ("train negatives", neg),
    ("pooled test", pos[test]),
    ("India valid", normalize(np.load(root / "india-valid.npz")["features"].mean(1))),
]:
    print(title, np.percentile(clf.decision_function(v), [1, 5, 10, 25, 50, 90, 99]))

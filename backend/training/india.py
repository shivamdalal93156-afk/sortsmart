"""Evaluate IURWDD crops separately from the pooled benchmark. No images redistributed."""

import numpy as np, sys, json, torch, csv
from pathlib import Path
from collections import Counter
from sklearn.metrics import f1_score, confusion_matrix
from sklearn.linear_model import LogisticRegression
from app.ml.model_loader import load
from threadpoolctl import threadpool_limits

root = Path(sys.argv[1])
torch.set_num_threads(4)
model, labels = load()
names = ["Cardboard", "Glass", "Metal", "Paper", "Plastic"]
idx = [labels.index(k) for k in names]
seen = set()
manifest = json.loads(Path("../research/split.json").read_text())
prior = [int(r[-1], 16) for part in manifest.values() for r in part]


def split(part):
    d = np.load(root / f"india-{part}.npz")
    rows = d["rows"]
    hashes = [int(h, 16) for h in rows[:, 3]]
    keep = []
    for i, h in enumerate(hashes):
        key = rows[i, 4]
        if key not in seen and not any((h ^ k).bit_count() <= 4 for k in prior):
            keep.append(i)
        seen.add(key)
    prior.extend(hashes)
    print(part, len(rows), len(keep), Counter(rows[keep, 0]), flush=True)
    return (
        d["features"][keep],
        np.array([names.index(k) for k in rows[keep, 0]]),
        rows[keep],
    )


def norm(x):
    x = x.mean(1)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-10)


def score(y, p):
    return dict(
        n=len(y),
        correct=int((p == y).sum()),
        accuracy=float((p == y).mean()),
        macro_f1=float(
            f1_score(y, p, average="macro", labels=range(5), zero_division=0)
        ),
    )


a, y, ar = split("train")
b, v, br = split("valid")
with threadpool_limits(limits=3):
    candidates = []
    for C in [1, 10, 100, 1000]:
        for weight in [None, "balanced"]:
            lr = LogisticRegression(C=C, class_weight=weight, max_iter=500, tol=1e-6)
            lr.fit(norm(a), y)
            quality = score(v, lr.predict(norm(b)))
            candidates.append((quality, lr))
    quality, lr = max(candidates, key=lambda k: (k[0]["macro_f1"], k[0]["accuracy"]))
    print("validation", quality, lr.C, lr.class_weight, flush=True)
    x, t, rows = split("test")
    with torch.inference_mode():
        feat = torch.tensor(x)
        pred = model.score(feat).numpy()
        previous = (
            (
                model.model.head(feat.flatten(0, 1)).view(-1, 2, 10).mean(1)
                / model.model.temperature
            )
            .softmax(1)
            .numpy()
        )

    def map_full(out):
        return np.array(
            [
                names.index(labels[k]) if labels[k] in names else -1
                for k in out.argmax(1)
            ]
        )

    original = map_full(previous)
    full = map_full(pred)
    restricted = pred[:, idx].argmax(1)
    dry = lr.predict(norm(x))
    report = dict(
        classes=names,
        train=len(y),
        validation=quality,
        C=lr.C,
        weight=lr.class_weight,
        previous=score(t, original),
        general=score(t, full),
        restricted=score(t, restricted),
        specialist=score(t, dry),
        matrix=confusion_matrix(t, dry, labels=range(5)).tolist(),
    )
    print(report, flush=True)
    np.savez(
        root / "dry-model.npz",
        coef=lr.coef_.astype("float32"),
        bias=lr.intercept_.astype("float32"),
        names=np.array(names),
    )
    Path("../research/india.json").write_text(json.dumps(report, indent=2))
    with Path("../research/india-test.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "frame",
                "annotation_index",
                "label",
                "old_general",
                "new_general",
                "restricted_general",
                "specialist",
            ]
        )
        for i, r in enumerate(rows):
            w.writerow(
                [
                    r[1],
                    r[2],
                    r[0],
                    labels[previous[i].argmax()],
                    labels[pred[i].argmax()],
                    names[restricted[i]],
                    names[dry[i]],
                ]
            )

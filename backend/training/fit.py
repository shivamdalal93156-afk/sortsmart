"""From backend run python -m training.fit PATH_TO_FEATURES. All crops and flips of a photograph stay together."""

from pathlib import Path
from collections import defaultdict, Counter
import sys, json, torch, numpy as np, torchvision
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from torch import nn

root = Path(sys.argv[1])
torch.manual_seed(91)
torch.set_num_threads(5)
rows = []
features = []
for key in ["trashnet", "household", "electronic", "taco", "eswid"]:
    d = np.load(root / (key + ".npz"))
    rows.extend([[key] + list(r) for r in d["rows"]])
    features.append(d["features"])
labels = sorted(set(r[1] for r in rows))
# connected components of shared sources and near duplicates (64-bit difference hash)
parent = list(range(len(rows)))


def find(i):
    while i != parent[i]:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


buckets = defaultdict(list)
sources = {}
hashes = []
for i, (k, l, g, f, h) in enumerate(rows):
    n = int(h, 16)
    hashes.append(n)
    parent[i] = find(sources.setdefault((k, g), i))
    for shift in [0, 13, 26, 39, 52]:
        block = buckets[shift, (n >> shift) & 8191]
        for j in block:
            if (n ^ hashes[j]).bit_count() <= 4:
                parent[find(i)] = find(j)
        block.append(i)
groups = np.array([find(i) for i in range(len(rows))])
x = torch.tensor(np.concatenate(features))
y = torch.tensor([labels.index(r[1]) for r in rows])


def split(ix, n):
    t, e = next(
        StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=79).split(
            ix, y[ix].numpy(), groups[ix]
        )
    )
    return ix[t], ix[e]


trainval, test = split(np.arange(len(rows)), 7)
train, val = split(trainval, 6)
assert not (
    set(groups[train]) & set(groups[val]) or set(groups[trainval]) & set(groups[test])
)
print(
    "examples",
    len(rows),
    "groups",
    len(set(groups)),
    len(train),
    len(val),
    len(test),
    flush=True,
)
head = nn.Linear(x.shape[2], len(labels))
opt = torch.optim.AdamW(head.parameters(), lr=0.003, weight_decay=0.03)
loss = nn.CrossEntropyLoss(label_smoothing=0.025)
features = x[train].flatten(0, 1)
targets = y[train].repeat_interleave(2)
best = -1
for epoch in range(22):
    for ix in torch.randperm(len(targets)).split(256):
        opt.zero_grad()
        value = loss(head(features[ix]), targets[ix])
        value.backward()
        opt.step()
    with torch.no_grad():
        score = f1_score(y[val], head(x[val, 0]).argmax(1), average="macro")
        if score > best:
            best = score
            chosen = epoch + 1
            params = {k: v.clone() for k, v in head.state_dict().items()}
head.load_state_dict(params)
with torch.no_grad():
    logits = head(x[val, 0])
    temp = min(
        [0.6, 0.75, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0],
        key=lambda t: nn.functional.cross_entropy(logits / t, y[val]).item(),
    )
    head.weight.div_(temp)
    head.bias.div_(temp)
    confidence, pred = head(x[test, 0]).softmax(1).max(1)
truth = y[test].numpy()
pred = pred.numpy()
confidence = confidence.numpy()
report = classification_report(
    truth, pred, target_names=labels, output_dict=True, zero_division=0
)
indices = np.array([r[0] for r in rows])[test]
by_source = {}
for source in sorted(set(indices)):
    mask = indices == source
    by_source[str(source)] = {
        "n": int(mask.sum()),
        "accuracy": float(np.mean(pred[mask] == truth[mask])),
    }
high = confidence >= 0.8
review = (np.round(confidence, 6) < 0.8) | np.isin(
    np.array(labels)[pred],
    ["Hazardous Waste", "Sanitary Waste", "Electronic Waste", "Mixed / Residual Waste"],
)
error = pred != truth
result = dict(
    triage=dict(
        total=len(test),
        flagged=int(review.sum()),
        raw_errors=int(error.sum()),
        flagged_errors=int((review & error).sum()),
        unflagged_errors=int((~review & error).sum()),
    ),
    classes=labels,
    report=report,
    confusion=confusion_matrix(truth, pred).tolist(),
    confidence_histogram_10_bins=np.histogram(confidence, bins=10, range=(0, 1))[
        0
    ].tolist(),
    partitions={"train": len(train), "validation": len(val), "test": len(test)},
    groups=len(set(groups)),
    validation_macro_f1=float(best),
    epoch=chosen,
    temperature=temp,
    by_source=by_source,
    high_score_count=int(high.sum()),
    high_score_accuracy=float(np.mean(pred[high] == truth[high])),
)
model = torchvision.models.mobilenet_v3_small()
model.load_state_dict(
    torch.load(root / "small.pth", map_location="cpu", weights_only=True)
)
model.classifier[-1] = head
torch.save(dict(classes=list(map(str, labels)), state=model.state_dict()), "waste.pt")
Path("evaluation.json").write_text(json.dumps(result, indent=2))
with (root / "split.json").open("w") as f:
    json.dump(
        {
            k: [rows[i] for i in ids]
            for k, ids in [("train", train), ("validation", val), ("test", test)]
        },
        f,
    )
print(report["accuracy"], report["macro avg"], by_source, flush=True)

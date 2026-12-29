"""Check the exact archived partitions before comparing classifier variants."""

from pathlib import Path
from collections import defaultdict
import sys, json, torch, numpy as np
from sklearn.model_selection import StratifiedGroupKFold

root = Path(sys.argv[1])
torch.manual_seed(91)
torch.set_num_threads(5)
rows = []
features = []
for key in ["trashnet", "household", "electronic", "taco", "eswid"]:
    d = np.load(root / (key + ".npz"))
    rows.extend([[key] + list(r) for r in d["rows"]])
    large = np.load(root / (key + "-large.npz"))
    assert np.array_equal(large["rows"], d["rows"])
    features.append(np.concatenate((d["features"], large["features"]), axis=2))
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

manifest = json.loads(Path("../research/split.json").read_text())
for key, idx in [("train", train), ("validation", val), ("test", test)]:
    assert manifest[key] == [rows[i] for i in idx]

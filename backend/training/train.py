"""Run as python -m training.train DATA from backend. Never run by the API."""

from pathlib import Path
import csv, sys, json, copy, hashlib, random
import torch, numpy as np
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms as T
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit
from app.ml.class_mapping import classes, trashnet
from app.ml.model_loader import network
from app.ml.preprocessing import transform


def manifest(root):
    rows = []
    for label, name in trashnet.items():
        for file in sorted((root / "trashnet" / label).glob("*")):
            if file.suffix.lower() in (".jpg", ".jpeg", ".png"):
                rows.append((file, name, None, file.stem))
    annotations = root / "taco" / "annotations.json"
    if annotations.exists():
        data = json.loads(annotations.read_text())
        names = {c["id"]: c["name"] for c in data["categories"]}
        files = {im["id"]: im["file_name"] for im in data["images"]}
        mapping = json.loads((root / "taco-map.json").read_text())
        for row in data["annotations"]:
            label = mapping.get(names[row["category_id"]])
            if label in classes:
                x, y, w, h = row["bbox"]
                if min(w, h) >= 32:
                    f = files[row["image_id"]]
                    rows.append((root / "taco" / f, label, (x, y, x + w, y + h), f))
    if (root / "local.csv").exists():
        for r in csv.DictReader((root / "local.csv").open(encoding="utf8")):
            assert r["label"] in classes and r["group"]
            rows.append((root / r["file"], r["label"], None, r["group"]))
    aliases = {}
    if (root / "groups.csv").exists():
        aliases = {
            r["file"]: r["group"] for r in csv.DictReader((root / "groups.csv").open())
        }
    hashes = {}
    output = []
    for file, label, box, g in rows:
        group = aliases.get(file.relative_to(root).as_posix(), g)
        digest = hashlib.sha256(file.read_bytes()).digest()
        if hashes.setdefault(digest, group) != group:
            raise ValueError("Group duplicate images together in groups.csv")
        output.append((file, label, box, group))
    return output


class Images(Dataset):
    def __init__(self, rows, labels, train=False):
        self.rows, self.labels = rows, labels
        self.transform = (
            T.Compose(
                [
                    T.RandomHorizontalFlip(),
                    T.RandomRotation(12),
                    T.ColorJitter(0.15, 0.15, 0.1),
                    transform(),
                ]
            )
            if train
            else transform()
        )

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, i):
        file, label, box, _ = self.rows[i]
        with Image.open(file) as im:
            x = im.convert("RGB")
            return self.transform(x.crop(box) if box else x), self.labels.index(label)


def split(rows, fraction, seed):
    train, test = next(
        GroupShuffleSplit(1, test_size=fraction, random_state=seed).split(
            rows, groups=[r[3] for r in rows]
        )
    )
    return [rows[i] for i in train], [rows[i] for i in test]


def train(root, epochs):
    random.seed(31)
    torch.manual_seed(31)
    np.random.seed(31)
    rows = manifest(root)
    labels = sorted(set(x[1] for x in rows))
    if len(labels) < 2:
        raise ValueError("Supply labelled photos for at least two classes")
    other, test = split(rows, 0.15, 31)
    fit, val = split(other, 0.15 / 0.85, 32)
    for part in (fit, val, test):
        if set(r[1] for r in part) != set(labels):
            raise ValueError(
                "Each split needs all labels. Supply more independent groups."
            )
    loader = DataLoader(Images(fit, labels, True), batch_size=24, shuffle=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    net = network(len(labels), True).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=0.0003)

    @torch.no_grad()
    def evaluate(data):
        net.eval()
        truth = []
        pred = []
        scores = []
        for x, y in DataLoader(Images(data, labels), batch_size=32):
            confidence, idx = net(x.to(device)).softmax(1).max(1)
            truth.extend(y.tolist())
            pred.extend(idx.tolist())
            scores.extend(confidence.tolist())
        return dict(
            classes=labels,
            report=classification_report(
                truth, pred, target_names=labels, output_dict=True, zero_division=0
            ),
            confusion=confusion_matrix(truth, pred).tolist(),
            confidence_histogram_10_bins=np.histogram(scores, bins=10, range=(0, 1))[
                0
            ].tolist(),
        )

    best = -1
    for epoch in range(epochs):
        net.train()
        for x, y in loader:
            opt.zero_grad()
            loss = torch.nn.functional.cross_entropy(net(x.to(device)), y.to(device))
            loss.backward()
            opt.step()
        score = evaluate(val)["report"]["macro avg"]["f1-score"]
        print(epoch + 1, score)
        if score > best:
            best, state = score, copy.deepcopy(net.state_dict())
    net.load_state_dict(state)
    result = evaluate(test)
    torch.save(dict(classes=labels, state=net.cpu().state_dict()), "waste.pt")
    Path("evaluation.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    train(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 8)

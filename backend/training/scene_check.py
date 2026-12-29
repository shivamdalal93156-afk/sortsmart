"""Replay a fixed, small scene check. No images are redistributed.
From backend run python -m training.scene_check ../../../work/data
"""

import io, zipfile, sys, tarfile, json
from pathlib import Path
from PIL import Image
from app.ml.scene import analyse
from collections import Counter

root = Path(sys.argv[1])


def overlap(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))

    def area(q):
        return (q[2] - q[0]) * (q[3] - q[1])

    return w * h / (area(a) + area(b) - w * h)


mapping = {
    1: "Metal",
    5: "Glass",
    6: "Glass",
    8: "Metal",
    9: "Paper",
    11: "Paper",
    12: "Cardboard",
    14: "Plastic",
    15: "Plastic",
    16: "Plastic",
    17: "Plastic",
    18: "Plastic",
}
with zipfile.ZipFile(root / "india.archive") as z:
    count = Counter()
    for name in z.namelist():
        if not name.startswith("test/") or not name.endswith(".jpg"):
            continue
        labels = z.read(name[:-4] + ".txt").decode().strip().splitlines()
        if not 2 <= len(labels) <= 5:
            continue
        count["eligible"] += 1
        if count["eligible"] <= 75:
            continue  # skip development examples
        gt = []
        for row in labels:
            k, x, y, w, h = map(float, row.split())
            gt.append(
                ([x - w / 2, y - h / 2, x + w / 2, y + h / 2], mapping.get(int(k)))
            )
        im = Image.open(io.BytesIO(z.read(name))).convert("RGB")
        result = analyse(im)
        count["photos"] += 1
        count["annotations"] += len(gt)
        count["suggestions"] += len(result)
        count["multiple"] += len(result) >= 2
        taken = set()
        for iou, i, j in sorted(
            (
                (overlap(a, b), i, j)
                for i, (a, r) in enumerate(result)
                for j, (b, k) in enumerate(gt)
            ),
            reverse=True,
        ):
            if iou < 0.5 or ("p", i) in taken or ("g", j) in taken:
                continue
            taken.update({("p", i), ("g", j)})
            count["matched"] += 1
            if gt[j][1]:
                count["mapped_matches"] += 1
                count["correct_material"] += result[i][1][0]["name"] == gt[j][1]
        if count["photos"] == 50:
            break
    print("IURWDD", dict(count), flush=True)
with tarfile.open(root / "neg.tgz", "r|gz") as z:
    counts = Counter()
    rejected = 0
    for m in z:
        if "/val/" not in m.name or not m.name.endswith(".JPEG") or "/._" in m.name:
            continue
        cls = m.name.split("/")[2]
        if counts[cls] >= 5:
            continue
        counts[cls] += 1
        im = Image.open(io.BytesIO(z.extractfile(m).read())).convert("RGB")
        rejected += not analyse(im)
        if sum(counts.values()) == 50:
            break
    print(
        "Imagenette validation rejected",
        rejected,
        "of",
        sum(counts.values()),
        flush=True,
    )
with zipfile.ZipFile(root / "trashnet.zip") as z:
    rows = [
        r
        for r in json.loads((root / "split.json").read_text())["test"]
        if r[0] == "trashnet"
    ][6::10][:40]
    correct = accepted = multiple = 0
    for row in rows:
        im = Image.open(io.BytesIO(z.read(row[3]))).convert("RGB")
        r = analyse(im)
        accepted += bool(r)
        multiple += len(r) > 1
        correct += len(r) == 1 and r[0][1][0]["name"] == row[1]
    print(
        "TrashNet",
        len(rows),
        "accepted",
        accepted,
        "multiple",
        multiple,
        "single correct",
        correct,
    )

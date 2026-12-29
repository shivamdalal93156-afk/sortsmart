"""Replay every published Indian test crop through the portable runtime."""

from pathlib import Path
from PIL import Image
import csv, io, sys, zipfile, os

os.environ["SORTSMART_RUNTIME"] = "onnx"
from app.ml.predictor import portable, material
import numpy as np
from app.ml.preprocessing import transform

model, names = portable()
z = zipfile.ZipFile(Path(sys.argv[1]) / "india.archive")
n = 0
preprocess = transform()
for r in csv.DictReader(open("../research/india-test.csv")):
    frame = r["frame"]
    box = z.read(frame[:-4] + ".txt").decode().splitlines()[int(r["annotation_index"])]
    _, x, y, w, h = map(float, box.split())
    rect = tuple(
        min(1024, max(0, round(v * 1024)))
        for v in (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    )
    item = Image.open(io.BytesIO(z.read(frame))).convert("RGB").crop(rect)
    l, e = model.run(None, {"pixels": preprocess(item).unsqueeze(0).numpy()})
    keys, p = material(e[0])
    assert (
        keys[np.argmax(p)] == r["specialist"]
        and names[l[0].argmax()] == r["new_general"]
    ), frame
    n += 1
print(n, "crops verified")

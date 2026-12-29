"""Run in the dataset directory. Save two views, grouped by original photograph."""

import json, hashlib, zipfile, io, sys
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np, torch, torchvision as tv

torch.set_num_threads(6)
large = "--large" in sys.argv
if large:
    sys.argv.remove("--large")
p = Path("large.pth" if large else "small.pth")
assert (
    hashlib.sha256(p.read_bytes())
    .hexdigest()
    .startswith("5c1a4163" if large else "047dcff4")
)
net = tv.models.mobilenet_v3_large() if large else tv.models.mobilenet_v3_small()
net.load_state_dict(torch.load(p, map_location="cpu", weights_only=True))
net.classifier[-1] = torch.nn.Identity()
net.eval()
transform = tv.transforms.Compose(
    [
        tv.transforms.Resize((224, 224)),
        tv.transforms.ToTensor(),
        tv.transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]
)


def extract(rows, key):
    table = []
    batch = []
    vec = []

    def flush():
        with torch.inference_mode():
            vec.append(net(torch.stack(batch)).numpy())
        batch.clear()

    for img, label, group, path in rows:
        img = img.convert("RGB")
        tiny = np.array(img.resize((9, 8)).convert("L"), dtype=int)
        h = np.packbits(tiny[:, 1:] > tiny[:, :-1]).tobytes().hex()
        table.append([label, group, path, h])
        v = transform(img)
        batch.extend([v, v.flip(-1)])
        if len(batch) >= 64:
            flush()
        if len(table) % 500 == 0:
            print(key, len(table), flush=True)
    if batch:
        flush()
    np.savez(
        key + ("-large.npz" if large else ".npz"),
        features=np.concatenate(vec).reshape(len(table), 2, -1),
        rows=np.array(table),
    )
    print(key, len(table), "finished")


def archive(key):
    z = zipfile.ZipFile(key + ".zip")
    names = {
        "plastic": "Plastic",
        "glass": "Glass",
        "paper": "Paper",
        "metal": "Metal",
        "cardboard": "Cardboard",
        "trash": "Mixed / Residual Waste",
        "brown-glass": "Glass",
        "white-glass": "Glass",
        "green-glass": "Glass",
        "battery": "Hazardous Waste",
        "biological": "Organic / Biodegradable",
    }
    if key == "electronic":
        names = {
            k: ("Hazardous Waste" if k == "Battery" else "Electronic Waste")
            for k in [
                "Battery",
                "Keyboard",
                "Microwave",
                "Mobile",
                "Mouse",
                "PCB",
                "Player",
                "Printer",
                "Television",
                "Washing Machine",
            ]
        }
    if key == "eswid":
        names = {"Sanitary": "Sanitary Waste"}
    for path in sorted(z.namelist()):
        parts = path.split("/")
        if (
            not path.lower().endswith((".jpg", ".jpeg", ".png"))
            or "__MACOSX" in path
            or parts[-2] not in names
        ):
            continue
        try:
            image = Image.open(io.BytesIO(z.read(path))).convert("RGB")
        except (OSError, ValueError):
            print("Unreadable", path)
            continue
        yield image, names[parts[-2]], path, path


def taco():
    for a in json.loads(Path("boxes.json").read_text()):
        p = "crops/" + str(a["image_id"]) + ".jpg"
        x, y, w, h = a["bbox"]
        yield (
            Image.open(p).crop((x, y, x + w, y + h)),
            a["label"],
            p,
            p + "#" + str(a["id"]),
        )


for key in sys.argv[1:]:
    extract(taco() if key == "taco" else archive(key), key)

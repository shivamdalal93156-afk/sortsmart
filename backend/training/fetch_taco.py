"""Run in data folder containing taco/annotations.json. Keep bounding boxes in the resized image frame."""

import json, requests, concurrent.futures, io
from PIL import Image
from pathlib import Path

d = json.loads(Path("taco/annotations.json").read_text())
groups = {
    "Plastic": [
        "Other plastic bottle",
        "Clear plastic bottle",
        "Other plastic cup",
        "Plastic film",
        "Plastic bottle cap",
        "Plastic lid",
        "Other plastic container",
        "Plastic utensils",
    ],
    "Paper": ["Normal paper", "Magazine paper", "Paper bag", "Wrapping paper"],
    "Metal": [
        "Drink can",
        "Food Can",
        "Aluminium foil",
        "Metal bottle cap",
        "Scrap metal",
    ],
    "Glass": ["Glass bottle", "Glass jar", "Glass cup", "Broken glass"],
    "Cardboard": ["Corrugated carton", "Other carton", "Egg carton", "Toilet tube"],
    "Organic / Biodegradable": ["Food waste"],
}
names = {x["id"]: x["name"] for x in d["categories"]}
mapping = {v: k for k, values in groups.items() for v in values}
imgs = {x["id"]: x for x in d["images"]}
valid = {}
for a in d["annotations"]:
    im = imgs[a["image_id"]]
    if (
        names[a["category_id"]] in mapping
        and min(a["bbox"][2:]) * 640 / max(im["width"], im["height"]) >= 58
    ):
        valid.setdefault(im["id"], []).append(a)
dest = Path("crops")
dest.mkdir(exist_ok=True)


def download(i):
    im = imgs[i]
    p = dest / (str(i) + ".jpg")
    try:
        if not p.exists():
            url = im["flickr_640_url"]
            assert url.startswith("https://img.tacodataset.org/thumb/")
            resp = requests.get(url, timeout=12)
            resp.raise_for_status()
            image = Image.open(io.BytesIO(resp.content)).convert("RGB")
            image.save(p, quality=95)
        image = Image.open(p)
        for a in valid[i]:
            a["bbox"] = [
                round(
                    v
                    * (
                        image.width / im["width"]
                        if j % 2 == 0
                        else image.height / im["height"]
                    ),
                    2,
                )
                for j, v in enumerate(a["bbox"])
            ]
            a["label"] = mapping[names[a["category_id"]]]
        return valid[i]
    except Exception as exc:
        if i == min(valid):
            print(str(exc)[:240], flush=True)
        return []


items = []
print(len(valid), "source frames", flush=True)
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    for j, rows in enumerate(pool.map(download, valid)):
        items.extend(rows)
        if j % 50 == 0:
            print(j, len(items), flush=True)
            Path("boxes.json").write_text(json.dumps(items))
        if j >= 30 and not items:
            break
Path("boxes.json").write_text(json.dumps(items))
print(len(items), "objects")

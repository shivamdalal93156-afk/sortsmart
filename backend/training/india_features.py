"""Stream IURWDD YOLO v5 (CC BY 4.0) without unpacking source images on disk.
Run from backend with python -m training.india_features PATH_TO_DATA
"""

from pathlib import Path
import sys, struct, time, io, zlib, zipfile, hashlib
import numpy as np, torch
from PIL import Image
from app.ml.dual import Dual
from app.ml.preprocessing import transform

root = Path(sys.argv[1])
path = root / "india.archive"
model = Dual()
torch.set_num_threads(4)
model.load_state_dict(
    torch.load("waste.pt", map_location="cpu", weights_only=True)["state"]
)
model.eval()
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
tf = transform()


def entries():
    # This publisher stores uncompressed files with local sizes, no data descriptors.
    with path.open("rb") as f:

        def get(n):
            buff = f.read(n)
            for _ in range(180):
                if len(buff) == n:
                    return buff
                time.sleep(1)
                buff += f.read(n - len(buff))
            raise EOFError()

        while True:
            h = struct.unpack("<4s5H3I2H", get(30))
            if h[0] == b"PK\x01\x02":
                break
            assert h[0] == b"PK\x03\x04" and not h[3] and not h[2] & 8
            name = get(h[-2]).decode()
            get(h[-1])
            data = get(h[7])
            assert zlib.crc32(data) == h[6]
            yield name, data


def run():
    rows = []
    batch = []
    vec = []
    images = {}
    count = 0

    @torch.inference_mode()
    def flush():
        if not batch:
            return
        v = torch.stack(batch)
        vec.append(torch.cat([model.small(v), model.large(v)], 1).numpy())
        batch.clear()

    for name, data in entries():
        split = name.split("/")[0]
        if name.endswith(".jpg"):
            images[name[:-4]] = data
            count += 1
        elif name.endswith("_darknet.labels"):
            assert data.decode().splitlines() == [
                "Match_Box",
                "aluminium_foil",
                "cigarette_packet",
                "cloth",
                "cotton",
                "glass",
                "glass_bottle",
                "medicine_wrapper",
                "metal",
                "newspaper",
                "nylon",
                "paper",
                "paper_cardboard",
                "paper_cup",
                "plastic",
                "plastic carry",
                "plastic_bottle",
                "plastic_container",
                "plastic_sack",
                "rubber",
                "thermocol",
            ]
            flush()
            np.savez(
                root / ("india-" + split + ".npz"),
                rows=np.array(rows),
                features=np.concatenate(vec).reshape(len(rows), 2, -1),
            )
            print(split, count, len(rows), len(images), flush=True)
            rows = []
            vec = []
            images = {}
            count = 0
        elif name.endswith(".txt") and "/" in name:
            raw = images.pop(name[:-4])
            picks = []
            for i, line in enumerate(data.decode().splitlines()):
                if not line.strip():
                    continue
                k, x, y, w, h = map(float, line.split())
                if int(k) not in mapping:
                    continue
                box = tuple(
                    min(1024, max(0, round(v * 1024)))
                    for v in (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                )
                if min(box[2] - box[0], box[3] - box[1]) >= 64:
                    picks.append((w * h, i, int(k), box))
            if not picks:
                continue
            _, i, k, box = max(picks)
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            assert im.size == (1024, 1024)
            crop = im.crop(box)
            tiny = np.array(crop.resize((9, 8)).convert("L"), dtype=int)
            dh = np.packbits(tiny[:, 1:] > tiny[:, :-1]).tobytes().hex()
            rows.append(
                [
                    mapping[k],
                    name[:-4] + ".jpg",
                    str(i),
                    dh,
                    hashlib.sha256(raw).hexdigest(),
                ]
            )
            v = tf(crop)
            batch.extend([v, v.flip(-1)])
            if len(batch) >= 32:
                flush()
            if len(rows) % 500 == 0:
                print(split, len(rows), flush=True)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None


if __name__ == "__main__":
    run()

"""Conservative foreground proposals, followed by independent waste screening."""

from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from .predictor import portable, material

ROOT = Path(__file__).parent


@lru_cache(maxsize=3)
def session(name):
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.enable_cpu_mem_arena = False
    return ort.InferenceSession(
        str(ROOT / name), sess_options=opts, providers=["CPUExecutionProvider"]
    )


@lru_cache(maxsize=1)
def screen():
    with np.load(ROOT / "screen.npz") as data:
        return data["coef"], data["bias"]


def face(im):
    # YuNet scores only. No face descriptors or identity recognition.
    scale = 640 / max(im.size)
    scaled = im.resize(tuple(max(1, round(v * scale)) for v in im.size))
    canvas = Image.new("RGB", (640, 640))
    canvas.paste(scaled)
    x = np.asarray(canvas, np.float32)[:, :, ::-1].transpose(2, 0, 1)[None]
    out = session("face.onnx").run(None, {"input": x})
    return any(np.max(a * b) > 0.75**2 for a, b in zip(out[:3], out[3:6]))


def pixels(im, n):
    a = np.asarray(im.resize((n, n), Image.Resampling.BILINEAR), np.float32)
    a /= 255
    a -= np.array([0.485, 0.456, 0.406], "f")
    a /= np.array([0.229, 0.224, 0.225], "f")
    return a.transpose(2, 0, 1)[None]


def regions(im):
    mask = session("u2netp.onnx").run(None, {"input.1": pixels(im, 320)})[0][0, 0]
    tile = Image.fromarray((mask > 0.47).astype("uint8") * 255)
    a = np.array(tile.resize((160, 160)).filter(ImageFilter.MinFilter(3))) > 127
    boxes = []
    for j, i in zip(*np.nonzero(a)):
        if not a[j, i]:
            continue
        stack = [(int(i), int(j))]
        a[j, i] = False
        l = r = int(i)
        t = b = int(j)
        size = 0
        while stack:
            x, y = stack.pop()
            size += 1
            l, r, t, b = min(l, x), max(r, x), min(t, y), max(b, y)
            for u, v in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= u < 160 and 0 <= v < 160 and a[v, u]:
                    stack.append((u, v))
                    a[v, u] = False
        if size >= 190 and min(r - l, b - t) >= 8:
            boxes.append((size, l, t, r, b))
    result = []
    for size, l, t, r, b in sorted(boxes, reverse=True):
        if any(
            max(0, min(r, z) - max(l, x)) * max(0, min(b, w) - max(t, y))
            > 0.45 * (r - l) * (b - t)
            for x, y, z, w in result
        ):
            continue
        result.append((l, t, r, b))
    return [
        [
            max(0, l - 3) / 160,
            max(0, t - 3) / 160,
            min(160, r + 4) / 160,
            min(160, b + 4) / 160,
        ]
        for l, t, r, b in result
    ]


@lru_cache(maxsize=1)
def objects():
    with np.load(ROOT / "objects.npz") as data:
        return data["coef"].astype("f"), data["bias"]


def semantic_veto(emb, label):
    # Original MobileNetV3 ImageNet head, sharing the existing backbone.
    w, b = objects()
    z = np.einsum("ij,j->i", w, emb[-1280:]) + b
    p = np.exp(z - z.max())
    p /= p.sum()
    k = int(p.argmax())
    if k < 398 or 970 <= k <= 980:
        return p[k] > 0.09 or p[:398].sum() > 0.55
    if k in (504, 967, 968) and p[k] > 0.25:
        return True
    if (
        k
        in (
            412,
            440,
            441,
            446,
            455,
            463,
            478,
            519,
            529,
            533,
            549,
            647,
            653,
            692,
            700,
            709,
            720,
            728,
            737,
            868,
            898,
            899,
            901,
            907,
            999,
        )
        or 923 <= k <= 969
    ):
        return False
    if label == "Electronic Waste" and 398 <= k <= 922:
        return False
    return p[k] > 0.32


def classify(im, dry, localized=False):
    net, names = portable()
    logits, features = net.run(None, {"pixels": pixels(im, 224)})
    emb = features[0]
    coef, bias = screen()
    score = float(coef @ (emb / max(np.linalg.norm(emb), 1e-10)) + bias)
    if dry:
        names, prob = material(emb)
    else:
        prob = np.exp(logits[0] - logits[0].max())
        prob /= prob.sum()
        if localized:
            # Preserve the probability assigned to the dry stream, refining
            # only the relative weights of materials within that stream.
            labels, p = material(emb)
            indices = [names.index(k) for k in labels]
            stream = prob[indices].sum()
            prob[indices] = 0.4 * prob[indices] + 0.6 * stream * np.array(p)
    rank = sorted(
        [dict(name=k, confidence=round(float(v), 6)) for k, v in zip(names, prob)],
        key=lambda d: -d["confidence"],
    )
    if semantic_veto(emb, rank[0]["name"]):
        score = -100.0
    return score, rank


def conflict(a, b):
    w = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    area = lambda q: (q[2] - q[0]) * (q[3] - q[1])
    return w * h > 0.45 * min(area(a), area(b))


def locate(im, threshold=0.44):
    raw = session("locate.onnx").run(None, {"pixels": pixels(im, 320)})[0][0]
    probs = 1 / (1 + np.exp(-np.clip(raw[0], -20, 20)))
    boxes = []
    for idx in np.argsort(-probs.ravel())[:60]:
        y, x = divmod(int(idx), 20)
        if probs[y, x] < threshold:
            break
        l, t, r, b = np.exp(np.clip(raw[1:, y, x], -5, 4))
        box = np.clip(
            [
                (x + 0.5 - l) / 20,
                (y + 0.5 - t) / 20,
                (x + 0.5 + r) / 20,
                (y + 0.5 + b) / 20,
            ],
            0,
            1,
        ).tolist()
        if min(box[2] - box[0], box[3] - box[1]) < 0.06:
            continue
        if not any(conflict(q, box) for q in boxes):
            boxes.append(box)
    return boxes


def analyse(im, dry=False):
    if min(im.size) < 48 or max(b - a for a, b in im.getextrema()) < 18 or face(im):
        return []
    score, rank = classify(im, dry)
    if score < 0:
        return []
    boxes = locate(im)
    if len(boxes) < 2:
        masks = regions(im)
        if len(masks) > 1:
            boxes = masks
    if not boxes or (
        len(boxes) == 1
        and (boxes[0][2] - boxes[0][0]) * (boxes[0][3] - boxes[0][1]) > 0.4
    ):
        if score < 2 or rank[0]["confidence"] < (0.50 if boxes else 0.72):
            return []
        return [([0, 0, 1, 1], rank)]
    found = []
    for box in boxes[:8]:
        l, t, r, b = box
        w, h = im.size
        if min((r - l) * w, (b - t) * h) < 40:
            continue
        crop = im.crop((round(l * w), round(t * h), round(r * w), round(b * h)))
        score, rank = classify(crop, dry, localized=True)
        if score >= 1 and rank[0]["confidence"] >= 0.35:
            found.append((box, rank))
    return sorted(found, key=lambda p: p[0][0])

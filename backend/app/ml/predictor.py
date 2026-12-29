from .model_loader import load
from .preprocessing import transform
from functools import lru_cache
from pathlib import Path
import json, os

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def portable():
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    model = ort.InferenceSession(
        str(ROOT / "waste.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    return model, json.loads((ROOT / "evaluation.json").read_text())["classes"]


def infer(image, dry=False):
    if os.getenv("SORTSMART_RUNTIME") == "onnx":
        import numpy as np
        from PIL import Image

        model, names = portable()
        x = (
            np.asarray(
                image.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR),
                dtype=np.float32,
            )
            / 255
        )
        x = (x - np.array([0.485, 0.456, 0.406], dtype=np.float32)) / np.array(
            [0.229, 0.224, 0.225], dtype=np.float32
        )
        outputs = model.run(None, {"pixels": x.transpose((2, 0, 1))[None]})
        if dry:
            return material(outputs[1][0])
        logits = outputs[0][0]
        probs = np.exp(logits - logits.max())
        return names, (probs / probs.sum()).tolist()
    bundle = load()
    if not bundle:
        return [], []
    import torch

    model, names = bundle
    with torch.inference_mode():
        pixels = transform()(image).unsqueeze(0)
        if dry:
            return material(model.extract(pixels).mean(1)[0].numpy())
        return names, model(pixels).softmax(1)[0].tolist()


@lru_cache(maxsize=1)
def specialist():
    import numpy as np

    with np.load(ROOT / "dry-model.npz") as data:
        return data["coef"], data["bias"], data["names"].tolist()


def material(x):
    import numpy as np

    coef, bias, names = specialist()
    logit = coef @ (x / max(np.linalg.norm(x), 1.0e-10)) + bias
    probs = np.exp(logit - logit.max())
    return names, (probs / probs.sum()).tolist()


def predict(image, full=False, dry=False):
    names, probs = infer(image, dry)
    return sorted(
        [dict(name=k, confidence=round(v, 6)) for k, v in zip(names, probs)],
        key=lambda p: -p["confidence"],
    )[: None if full else 3]

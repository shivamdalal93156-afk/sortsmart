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
    model = ort.InferenceSession(str(ROOT / "waste.onnx"), sess_options=options, providers=["CPUExecutionProvider"])
    return model,json.loads((ROOT / "evaluation.json").read_text())["classes"]

def infer(image):
    if os.getenv("SORTSMART_RUNTIME")=="onnx":
        import numpy as np
        from PIL import Image
        model,names=portable()
        x=np.asarray(image.convert("RGB").resize((224,224),Image.Resampling.BILINEAR),dtype=np.float32)/255
        x=(x-np.array([.485,.456,.406],dtype=np.float32))/np.array([.229,.224,.225],dtype=np.float32)
        logits=model.run(None,{"pixels":x.transpose((2,0,1))[None]})[0][0]
        probs=np.exp(logits-logits.max())
        return names,(probs/probs.sum()).tolist()
    bundle=load()
    if not bundle:
        return [],[]
    import torch
    model,names=bundle
    with torch.inference_mode():
        return names,model(transform()(image).unsqueeze(0)).softmax(1)[0].tolist()


def predict(image, full=False):
    names,probs=infer(image)
    return sorted(
        [dict(name=k, confidence=round(v, 6)) for k, v in zip(names, probs)],
        key=lambda p: -p["confidence"],
    )[: None if full else 3]

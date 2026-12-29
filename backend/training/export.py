"""Export a fixed, single-item graph for serverless inference."""

from pathlib import Path
import json
import torch
from app.ml.model_loader import load
from PIL import Image
import io, zipfile
from app.ml.preprocessing import transform
import sys

if __name__ == "__main__":
    model, labels = load()
    root = Path(sys.argv[1])
    row = next(
        x
        for x in json.loads(Path("../research/split.json").read_text())["test"]
        if x[0] == "trashnet"
    )
    with zipfile.ZipFile(root / "trashnet.zip") as z:
        sample = transform()(Image.open(io.BytesIO(z.read(row[3]))).convert("RGB"))[
            None
        ]
    model.eval()

    class Export(torch.nn.Module):
        def __init__(self, net):
            super().__init__()
            self.net = net

        def forward(self, pixels):
            x = self.net.extract(pixels)
            return self.net.score(x).log(), x.mean(1)

    torch.onnx.export(
        Export(model).eval(),
        (sample,),
        "waste.onnx",
        opset_version=17,
        dynamo=False,
        input_names=["pixels"],
        output_names=["logits", "embedding"],
    )
    import onnxruntime as ort

    session = ort.InferenceSession("waste.onnx", providers=["CPUExecutionProvider"])
    predicted = session.run(None, {"pixels": sample.numpy()})[0]
    torch.testing.assert_close(
        torch.tensor(predicted), model(sample), atol=0.0001, rtol=0.0001
    )
    print("Validated", Path("waste.onnx").stat().st_size)

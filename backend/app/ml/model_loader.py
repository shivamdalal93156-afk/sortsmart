from pathlib import Path
from functools import lru_cache


def network(count: int, pretrained=False):
    import torch
    from torchvision.models import mobilenet_v3_small

    model = mobilenet_v3_small(weights="DEFAULT" if pretrained else None)
    model.classifier[-1] = torch.nn.Linear(model.classifier[-1].in_features, count)
    return model


@lru_cache
def load():
    if not Path("waste.pt").is_file():
        return None
    import torch

    data = torch.load("waste.pt", map_location="cpu", weights_only=True)
    if data.get("dual"):
        from .dual import Dual

        net = Dual()
    else:
        net = network(len(data["classes"]))
    net.load_state_dict(data["state"])
    if data.get("dual") and Path("neighbors.npz").exists():
        from .dual import Retrieval

        net = Retrieval(net, "neighbors.npz")
    return net.eval(), data["classes"]

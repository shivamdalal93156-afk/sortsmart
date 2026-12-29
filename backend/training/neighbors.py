from .fixed_split import root, x, y, train, val, test
import torch, numpy as np, json
from torch import nn
from sklearn.metrics import f1_score
from app.ml.dual import Dual

net = Dual()
net.load_state_dict(
    torch.load("waste.pt", map_location="cpu", weights_only=True)["state"]
)
net.eval()
with torch.no_grad():
    norm = nn.functional.normalize
    emb = norm(x.mean(1))
    mu = emb[train].mean(0)
    _, _, v = torch.pca_lowrank(emb[train] - mu, q=320, center=False, niter=4)
    basis = v[:, :256].contiguous()
    gallery = norm((emb - mu) @ basis)
    trainvec = gallery[train].half().float()

    def score(ids):
        p = (
            net.head(x[ids].flatten(0, 1)).view(len(ids), 2, -1).mean(1)
            / net.temperature
        ).softmax(1)
        sim, idx = (gallery[ids] @ trainvec.T).topk(48)
        oh = nn.functional.one_hot(y[train][idx], 10).float()
        results = {}
        for width in [0.03, 0.07, 0.12]:
            knn = (oh * (sim / width).softmax(1)[:, :, None]).sum(1)
            for alpha in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]:
                f = p * (1 - alpha) + alpha * knn
                pred = f.argmax(1)
                results[width, alpha] = (
                    float((y[ids] == pred).float().mean()),
                    f1_score(y[ids], pred, average="macro"),
                    f,
                )
        return results

    valid = score(val)
    best = max(valid, key=lambda k: valid[k][:2])
    print("base vs selected", valid[0.03, 0.0][:2], best, valid[best][:2], flush=True)
    if valid[best][0] > valid[0.03, 0.0][0] and valid[best][1] >= valid[0.03, 0.0][1]:
        a, b, out = score(test)[best]
        print("test", a, b, int((y[test] == out.argmax(1)).sum()))
        np.savez(
            root / "neighbors.npz",
            center=mu.numpy(),
            basis=basis.numpy(),
            gallery=trainvec.half().numpy(),
            labels=y[train].numpy(),
            params=np.array(best),
        )
        np.save(root / "neighbors-test.npy", out.numpy())
        (root / "selection.json").write_text(
            json.dumps(
                dict(validation_macro_f1=valid[best][1], width=best[0], alpha=best[1])
            )
        )

from .fixed_split import root, x, y, train, val, test
import torch, numpy as np
from torch import nn
from sklearn.metrics import f1_score
from app.ml.dual import classifier, Dual
from itertools import product

# Do not change the original partition. Use only validation to select an ensemble.
first = Dual()
first.load_state_dict(
    torch.load("waste.pt", map_location="cpu", weights_only=True)["state"]
)
heads = [first.eval().head]
epochs = [18]
for seed, dropout in [(523, 0.15), (830, 0.4)]:
    torch.manual_seed(seed)
    head = classifier()
    head[1].p = dropout
    opt = torch.optim.AdamW(head.parameters(), lr=0.002, weight_decay=0.025)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 24)
    loss = nn.CrossEntropyLoss()

    def both(ids):
        return head(x[ids].flatten(0, 1)).view(len(ids), 2, -1).mean(1)

    features = x[train].flatten(0, 1)
    targets = y[train].repeat_interleave(2)
    best = -1
    for epoch in range(24):
        head.train()
        for ix in torch.randperm(len(targets)).split(256):
            opt.zero_grad()
            value = loss(head(features[ix]), targets[ix])
            value.backward()
            opt.step()
        sched.step()
        head.eval()
        with torch.no_grad():
            score = f1_score(y[val], both(val).argmax(1), average="macro")

            if score > best:
                best = score
                chosen = epoch + 1
                params = {k: v.clone() for k, v in head.state_dict().items()}
    head.load_state_dict(params)
    print(seed, chosen, best, flush=True)
    epochs.append(chosen)
    heads.append(head.eval())
with torch.no_grad():

    def outputs(ids):
        return torch.stack(
            [h(x[ids].flatten(0, 1)).view(len(ids), 2, -1).mean(1) for h in heads]
        )

    v = outputs(val)

    def evaluate(weights):
        raw = sum(w * z for w, z in zip(weights, v)) / sum(weights)
        preds = raw.argmax(1)
        return (
            float(f1_score(y[val], preds, average="macro")),
            float((preds == y[val]).float().mean()),
            -sum(weights),
        )

    weights = max([w for w in product(range(4), repeat=3) if sum(w)], key=evaluate)
    best = evaluate(weights)[0]
    print("selected", weights, evaluate(weights), flush=True)

    def blend(logits):
        return sum(w * z for w, z in zip(weights, logits)) / sum(weights)

    logits = blend(v)
    temp = min(
        np.arange(0.7, 4, 0.05),
        key=lambda t: nn.functional.cross_entropy(logits / t, y[val]).item(),
    )
    probs = (blend(outputs(test)) / temp).softmax(1)
    confidence, pred = probs.max(1)
    torch.save(
        dict(
            heads=[h.state_dict() for h in heads],
            weights=weights,
            temp=float(temp),
            epochs=epochs,
        ),
        root / "candidate.pt",
    )
    np.save(root / "candidate.npy", probs.numpy())
    print(
        "test", int((pred == y[test]).sum()), f1_score(y[test], pred, average="macro")
    )

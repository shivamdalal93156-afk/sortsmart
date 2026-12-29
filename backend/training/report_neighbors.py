from .fixed_split import root, rows, labels, y, train, val, test, groups
import torch, numpy as np, json
from pathlib import Path
from sklearn.metrics import classification_report, confusion_matrix
from app.ml.routes import ROUTES, routing

base = json.loads(Path("../research/dual.json").read_text())
chosen, temp = base["epoch"], base["temperature"]
best = json.loads((root / "selection.json").read_text())["validation_macro_f1"]
probs = torch.from_numpy(np.load(root / "neighbors-test.npy"))
confidence, pred = probs.max(1)
truth = y[test].numpy()
pred = pred.numpy()
confidence = confidence.numpy()
report = classification_report(
    truth, pred, target_names=labels, output_dict=True, zero_division=0
)
indices = np.array([r[0] for r in rows])[test]
by_source = {}
for source in sorted(set(indices)):
    mask = indices == source
    by_source[str(source)] = {
        "n": int(mask.sum()),
        "accuracy": float(np.mean(pred[mask] == truth[mask])),
    }
high = confidence >= 0.8
review = (np.round(confidence, 6) < 0.8) | np.isin(
    np.array(labels)[pred],
    ["Hazardous Waste", "Sanitary Waste", "Electronic Waste", "Mixed / Residual Waste"],
)
error = pred != truth
result = dict(
    triage=dict(
        total=len(test),
        flagged=int(review.sum()),
        raw_errors=int(error.sum()),
        flagged_errors=int((review & error).sum()),
        unflagged_errors=int((~review & error).sum()),
    ),
    classes=labels,
    report=report,
    confusion=confusion_matrix(truth, pred).tolist(),
    confidence_histogram_10_bins=np.histogram(confidence, bins=10, range=(0, 1))[
        0
    ].tolist(),
    partitions={"train": len(train), "validation": len(val), "test": len(test)},
    groups=len(set(groups)),
    validation_macro_f1=float(best),
    epoch=chosen,
    temperature=temp,
    by_source=by_source,
    high_score_count=int(high.sum()),
    high_score_accuracy=float(np.mean(pred[high] == truth[high])),
)

risk = np.array([routing(labels, p)["risk"] for p in probs.tolist()])
routes = np.array([ROUTES[x] for x in labels])
wrong = routes[pred] != routes[truth]
result["route_errors"] = int(wrong.sum())
result["budgets"] = []
for pct in [5, 10, 20, 30, 40, 50]:
    k = len(test) * pct // 100

    def hits(values):
        return int(wrong[np.argsort(-values, kind="stable")[:k]].sum())

    result["budgets"].append(
        dict(percent=pct, n=k, confidence=hits(1 - confidence), route=hits(risk))
    )
result["previous"] = json.loads(Path("../research/baseline.json").read_text())[
    "report"
]["accuracy"]
result["architecture"] = "Dual MobileNetV3"
import csv

with open("../research/replay.csv", "w", newline="") as out:
    w = csv.writer(out)
    w.writerow(
        [
            "test_index",
            "source",
            "truth",
            "suggestion",
            "confidence",
            "route_risk",
            "wrong_route",
        ]
    )
    for j in range(len(test)):
        w.writerow(
            [
                j,
                indices[j],
                labels[truth[j]],
                labels[pred[j]],
                float(confidence[j]),
                risk[j],
                int(wrong[j]),
            ]
        )

result.update(
    architecture="Dual MobileNetV3 with 48-neighbor voting",
    comparison_accuracy=json.loads(Path("../research/dual.json").read_text())["report"][
        "accuracy"
    ],
)
result["india"] = json.loads(Path("../research/india.json").read_text())
Path("evaluation.json").write_text(json.dumps(result, indent=2))
print(
    result["report"]["accuracy"],
    result["triage"],
    result["by_source"],
    result["budgets"],
)

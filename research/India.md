# Indian outdoor waste benchmark and household review

## Scope

[Asfak Ali et al., IURWDD, 2023](https://github.com/asfakali/IURWDD) describe photographs taken mostly in West Bengal. We used the linked YOLO archive exported by Roboflow, marked [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) in README.dataset.txt. We mapped labels, cropped objects, filtered near duplicates and trained a separate classifier. The source authors do not endorse SortSmart. Raw images stay outside Git. The archive identifies 6,005 images. Its SHA-256 is 0211a493e66e4b4ae9b6ec6272f376393bdb2eee77f1c8e7caf4347feeaf2b4e.

Other sources considered include [DataCluster's Indian household sample](https://huggingface.co/datasets/Dataclusterlabspvtltd/Domestic-Trash-Garbage-Dataset), which restricts sample use to evaluation. [Dal Lake imagery](https://data.mendeley.com/datasets/znxjncgjkc/1) concerns floating plastic from above, a different task. Neither entered training.

## How to read the evidence

Use one eligible object per frame, taking the largest annotated area with both clipped dimensions at least 64 pixels. The 12 mapped source classes include glass and glass bottles, metal and foil, paper and newspaper, cardboard, and five plastic labels. Ambiguous materials such as medicine wrappers and paper cups are excluded. Keep the source splits. Exclude full frame duplicates and crop difference hashes within four bits of the pooled data or earlier partitions. Similar scenes and repeated objects can still cross partitions. No local validation is implied.

|Source partition|Frames|Eligible crops|After overlap checks|
|---|---:|---:|---:|
|Train|4,490|3,900|3,899|
|Validation|1,010|852|850|
|Test|505|433|433|

Class-balanced logistic regression on averaged, normalised dual-network features was chosen on validation macro F1 from four regularisation settings and two weighting options. The 433 test items did not select these settings. The camera does not automatically crop the items for users.

|Method|Correct|Accuracy|Macro F1 over five target materials|
|---|---:|---:|---:|
|Original ten-way model|253|58.43%|0.332|
|Updated ten-way model|253|58.43%|0.356|
|Updated model restricted to five choices|272|62.82%|0.365|
|Always predict plastic|336|77.60%|0.175|
|Indian five-material model|353|81.52%|0.627|

Only 4 metal and 7 glass examples were present. The specialist correctly labelled 17/32 cardboard, 3/7 glass, 4/4 metal, 30/54 paper and 299/336 plastic items. Always guessing plastic is strong on accuracy alone. All five classes share the same broad Dry route, so this set cannot demonstrate safer routing. The separate specialist is opt-in and must never determine whether a potentially hazardous item is safe. See [predictions](india-test.csv) and [metrics](india.json).

## Reproduction

From backend, install the training dependencies and follow MODEL.md through the two feature extraction commands. Use the included waste.pt and research/dual.json. Save the publisher's YOLO ZIP in DATA as india.archive. The project uses the author's original archive layout. Reproduce in a working copy so the release stays intact.

```powershell
python -m training.neighbors DATA
Copy-Item DATA/neighbors.npz .
python -m training.india_features DATA
python -m training.india DATA
Copy-Item DATA/dry-model.npz .
python -m training.report_neighbors DATA
python -m training.export DATA
python -m training.verify_india DATA
```

## A practical test during judging

Open Photo check and select Before & after. Have a participant choose routes for real objects before seeing any predictions. Reveal the suggestions and let them decide again. Hand the device to a separate reviewer with the answers hidden. A local collector is preferable. Export the result, including cases where the participant was originally right but moved away from the reviewer. An unresolved reviewer label is excluded and counted. Participant uncertainty is a non-match. The reviewer is not authenticated and participants can remember previous advice. This is a small decision exercise, not a randomized trial, weighed waste audit or proof of local impact.

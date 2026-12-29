# Local inference and training record

The current ten-category classifier uses backend/waste.pt and backend/neighbors.npz. The portable graph includes the neighbor bank. The separate five-class Indian classifier uses dry-model.npz. Its evaluation is in backend/evaluation.json. Backend dependencies include CPU-capable PyTorch and torchvision. No external inference account is necessary. Restart the API after replacing either model. The local assistant uses an extractive approach with topic matching and a quantized [MiniLM encoder](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) to retrieve guidance for questions that do not match explicit keywords. It returns the stored instruction or a role-scoped calculation. It cannot verify government policies or receipts. Schedules and guidance in the demo are examples.

## Training inputs

|Source|Examples used|Scope|
|---|---:|---|
|[TrashNet](https://github.com/garythung/trashnet)|2,527|Six categories from the resized archive|
|[Garbage Classification](https://www.kaggle.com/datasets/mostafaabla/garbage-classification)|8,213|Biological, batteries, cardboard, glass colours, metal, paper, plastic, trash. Clothes and shoes excluded.|
|[E-Waste](https://www.kaggle.com/datasets/akshat103/e-waste-image-dataset)|3,000|Batteries mapped to hazardous, other device labels to electronic|
|[TACO](https://github.com/pedropro/TACO)|429|Object crops from 302 successfully retrieved frames out of 516 targeted, selected classes and crop size at least 58 pixels in a nominal 640-pixel frame|
|[ESWID-8](https://www.kaggle.com/datasets/vishwasrathi/eight-class-solid-waste-image-dataset-eswid-8)|586|Sanitary class only|

No locally collected household photos were available. No raw images are distributed. Check source licenses and any underlying image terms before publication. The labels describe visual appearance and do not establish eligibility for any local recycling stream.

## Method and boundaries

Two frozen ImageNet MobileNetV3 networks (Small and Large) produce 2,304 combined features per view. A 512-unit neural head with batch normalization, GELU and dropout predicts ten labels. Inference averages logits across the image and its horizontal mirror. The original Small linear classifier is the reference in research/baseline.json. RGB images resized to 224 × 224, ImageNet normalization. Train views include horizontal flips. Connected groups combine crops of one image and 64-bit difference hashes within four bits, including across data sources. This reduces near duplication but cannot guarantee that all photos of one object or all related web images were recognized. We pooled the archives and created a fresh grouped split. Metrics are internal and cannot be compared directly to official dataset leaderboards.

10,538 training examples, 2,108 validation and 2,109 test. Each count excludes augmented views. Training uses AdamW with cosine decay for 24 epochs, selecting by validation macro F1 and tuning score temperature on validation. The upgrade asserts identical membership and ordering in all three partitions. The test set has been used to report both generations, so the comparison is internal. Cached benchmark preprocessing directly resizes source RGB pixels. The upload path also handles EXIF and limits very large images to 1280 pixels before the model resize. Individual upload results can differ. A preliminary nine-class experiment was run before the final class became available. Local or independent external evaluation remains necessary.

The review rule flags top scores below 0.8 as well as residual and special material suggestions, including batteries, electronic and sanitary waste. It flags some correct suggestions too. An error flagged for review is not an error corrected. Users must confirm the category. The model has no explicit unknown-object class. Hazardous training data represent batteries only. A single-object crop is preferred. Scores are not proof of safety, contamination, chemical composition or weight. Local feedback does not automatically retrain the model.

## Reproduce the included CPU run

Run in backend with the runtime requirements and training/requirements.txt plus requests installed. Use a clean data directory. The developer workspace already holds archives and feature caches at ../../../work/data. Check download terms if re-running. File availability can change. The reference split manifest in research identifies the exact samples. To reproduce the TACO retrieval subset keep only the annotations listed in research/taco-boxes.json with their matching retrieved images.

```powershell
$backend=(Get-Location).Path
New-Item -ItemType Directory -Force DATA/taco | Out-Null
Set-Location DATA
curl.exe -fL -o large.pth https://download.pytorch.org/models/mobilenet_v3_large-5c1a4163.pth
curl.exe -fL -o small.pth https://download.pytorch.org/models/mobilenet_v3_small-047dcff4.pth
curl.exe -fL -o trashnet.zip https://raw.githubusercontent.com/garythung/trashnet/master/data/dataset-resized.zip
curl.exe -fL -o taco/annotations.json https://raw.githubusercontent.com/pedropro/TACO/master/data/annotations.json
curl.exe -fL -o household.zip https://www.kaggle.com/api/v1/datasets/download/mostafaabla/garbage-classification
curl.exe -fL -o electronic.zip https://www.kaggle.com/api/v1/datasets/download/akshat103/e-waste-image-dataset
curl.exe -fL -o eswid.zip https://www.kaggle.com/api/v1/datasets/download/vishwasrathi/eight-class-solid-waste-image-dataset-eswid-8
python ../training/fetch_taco.py
python ../training/features.py trashnet household electronic taco eswid
python ../training/features.py --large trashnet household electronic taco eswid
Set-Location $backend
python -m training.upgrade DATA
```

Keep a copy of the bundled checkpoint before re-training. The original training/train.py is an alternative fine-tuning experiment and does not reproduce the shipped metrics. The assistant assets come from the sentence-transformers/all-MiniLM-L6-v2 repository, files tokenizer.json and onnx/model_quint8_avx2.onnx. The latter is stored as semantic/encoder.onnx. The bundled variant targets x86 CPUs with AVX2 support.

## Earlier dual-network results, preserved in research/dual.json

Selected epoch 18, temperature 2.0. Validation macro F1 was 0.9298. Test macro F1 moved from 0.8880 to 0.9333. Correct labels rose from 1,894 to 1,989 out of 2,109. The fixed manual review rule flagged 960 examples including 105 of the 120 wrong materials. Fifteen label mistakes went unflagged. The independent review-budget experiment in research/Innovation.md uses six routes and counts 61 route errors. On TACO both models got 29/42 correct. No municipal photographs or synthetic waste weights were used in this comparison.


## Current general model

Frozen dual features from each image and flip are averaged, normalised, centred and projected to 256 components. Neighbour voting uses cosine similarity against 10,538 training vectors. The nearest 48 vote with softmax width 0.03. Validation selected 40% neighbour vote and 60% original dual probabilities from three widths and six mixing weights. No test vectors are in the index. The separate head ensemble trial yielded 1,988 correct, so it was not adopted. Reusing the benchmark for development limits the strength of any comparison.

The current test result is 2,016/2,109 (95.59%), macro F1 0.9471. The manual screen flagged 986 items including 83 of 93 material errors. Ten escaped that screen. The separate route replay uses a different metric and is documented in research/Round-1.md. See [Indian evaluation and reproduction](research/India.md) for the remaining training commands. Run the earlier training steps in a scratch checkout since training.upgrade writes earlier results.

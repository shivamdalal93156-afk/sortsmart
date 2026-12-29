# Reading a SortSmart scene check

The camera workflow can abstain. “No waste detected” means the app could not confidently suggest a material, or the image failed a face or quality check. It cannot establish whether a usable object has been thrown away. Never rely on it to clear a bag of hazards.

## Results from this build

- **Indian litter scenes.** We took the next 50 IURWDD test photos with 2–5 annotations in archive order after reserving the first 75 for development. Quick check returned multiple suggestions in 25 of 50. Of 92 suggestions, 61 matched distinct annotations at a box intersection over union of at least 0.5. This is 66.3% box precision and 42.1% recall across 145 labelled items. Of those 61 matched boxes, 49 have a comparable five-material label and 35 have the correct material. These figures include missed items, whole-photo fallbacks in the box counts and the screening step. They are a small diagnostic, with no independent household validation. No claim of Kerala-specific performance.
- **Other subjects.** The scanner declined all 50 Imagenette validation images sampled in archive order, five per class. This narrow set shares categories with negative training data and was checked during development. It cannot predict rejection of all unrelated uploads. A public astronaut portrait and a cat photo from scikit-image are browser regression cases. No selfie accuracy estimate is available.
- **Single items.** On a repeated spot check of 28 TrashNet test images, 20 received suggestions, 17 got a single correct material, and eight were rejected. The earlier classifier-only benchmark excludes the screen and box detector and must not be quoted as end-to-end scanner accuracy.

## How to use it

Separate items with visible gaps. Quick check can show numbered suggestions from up to eight candidate regions per photo. Crop a missed object and submit that close-up. The before/after assessment uses a single route per image, so multi-result photos must be removed and checked individually. A single result can still hide missed items. Public checks do not create database photos. Signed-in scans save accepted regions or the full photo for a whole-image result. Do not photograph faces, documents or addresses.

## Training and sources

From backend, with the same feature caches described in the project model notes, run `python -m training.screen DATA_DIR`, `python -m training.locate DATA_DIR` and `python -m training.scene_check DATA_DIR`. Use an empty feature cache for a fresh detector run. See `check_scene.py` for the mobile regression using Playwright and scikit-image.

- [Asfak Ali et al., IURWDD](https://github.com/asfakali/IURWDD), CC BY 4.0 as distributed in the v5 archive. See [India.md](India.md). 4,490 training images and their original boxes train a class-agnostic convolutional head over frozen MobileNetV3 features. Small annotations under 5.5% on either side are excluded from head targets. The detection head also uses 450 non-target examples. No raw dataset images shipped.
- [fast.ai Imagenette](https://github.com/fastai/imagenette), imagenette2-160.tgz, supplies 2,500 training images as non-target examples for the logistic screen, including the 450 above. They are proxy negatives. Research use only. Review dataset rights before commercial reuse.
- [Torchvision MobileNetV3](https://pytorch.org/vision/stable/models/mobilenetv3.html) provides features and ImageNet scores for filtering unrelated subjects. The original ten-class classifier and the dry specialist are reused. For detected crops the specialist refines 60% of the within-dry material distribution, preserving total dry probability.
- [OpenCV Zoo YuNet](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) supplies face presence scores. No identity matching. MIT terms in backend/app/ml/face.txt.
- [U²-Net](https://github.com/xuebinqin/U-2-Net) via [rembg's lightweight ONNX release](https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx) supplies separated foreground regions when the detector finds fewer than two candidates. Apache 2.0 terms in backend/app/ml/saliency.txt.

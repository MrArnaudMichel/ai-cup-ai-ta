# AI CUP 2026 — Solar Panel Defect Detection and Root-Cause Analysis (English summary)

This file summarises the official documents (evaluation kit `author-kit_1012`, released 2026/10/12, and the
dataset supplement). When this summary and the official Chinese documents disagree, the official documents win.
Chinese terms are given in brackets so that retrieval also works for Chinese questions.

## Task overview (競賽任務)
The competition asks for two things on every test image of a photovoltaic (PV) plant taken by a drone:
1. Localisation: one polygon per solar module (太陽能模組), labelled `solar_panel` (normal), `crack` (裂紋) or `hotspot` (熱斑).
2. Root-cause text (根因說明): for every `crack` and `hotspot` polygon, a `reason` string in Chinese (preferably Traditional Chinese) that explains the likely cause of the anomaly.
Final score = 0.7 × F1_TIoU (localisation) + 0.3 × F1_TEXT (root-cause text).
The task is graded on AIdea; there is a Public and a Private leaderboard subset.

## Modalities: EO (RGB) and IR (thermal) (可見光與熱紅外)
- EO = visible-light image. The competition rules page calls it "RGB". EO training images are 1920×1080.
- IR = thermal infrared image (熱影像). IR training images are 640×512.
- EO and IR images with the same file name were taken at the same moment (paired, 配對影像), but resolution and viewpoint differ. Labels use each image's own coordinate system; the pair is NOT pixel-aligned.
- During scoring, an EO image and the IR image with the same name are two independent images. Predictions are never matched across modalities.
- `crack` appears only in EO images. `hotspot` appears only in IR images.

## Dataset layout and size (資料集結構)
```
train/EO/image/*.jpg   train/EO/label/*.json   (visible-light training images + labels)
train/IR/image/*.jpg   train/IR/label/*.json   (thermal training images + labels)
test/EO/image/*.jpg    test/IR/image/*.jpg     (test images, no labels)
```
- Training set: 1,046 EO images and 1,046 IR images (same file names).
- Test set: 696 EO + 696 IR = 1,392 test images, listed in `test_images.csv` of the evaluation kit.
- Images are de-identified: everything outside the labelled regions is filled with black. Train and test are the same in this respect.
- File names are anonymous numbers with no time or source information.

## Label statistics of the training set (訓練集標註統計)
- EO: 29,553 `solar_panel` and 352 `crack` polygons; 258 of 1,046 EO images contain at least one crack.
- IR: 26,257 `solar_panel` and 444 `hotspot` polygons; 428 of 1,046 IR images contain at least one hotspot.
- A typical image has about 9–10 modules (range 2 to 128 objects per image).
- The anomaly classes are therefore strongly imbalanced: roughly 1 anomaly for every 60–85 normal modules.
- Almost all polygons have 4 points (a quadrilateral around the module); a few have 3, 5 or 6 points.

## Label format: polygon labels (標註格式, labelme JSON)
Training labels are labelme JSON files. Each object in `shapes` has:
- `label`: `solar_panel`, `crack` or `hotspot`
- `points`: list of `[x, y]` pixel coordinates, origin at the top-left corner
- `shape_type`: always `"polygon"`
- `reason`: the root-cause text for anomalies; `null` for `solar_panel`
Annotation conventions (標註慣例):
- An anomaly is labelled over the WHOLE module, not only the local defect area. A crack box covers the entire module.
- A module gets only one label: an anomalous module is labelled `crack` or `hotspot`, never also `solar_panel`.
- Boxing only the local defect region usually gives IoU < 0.5 with the ground truth, so it will not be matched and its reason is not scored.

## Validation split and train_groups.csv (驗證集切分)
- `train_groups.csv` has two columns: `frame_id` (training file name without extension) and `group`.
- There are 12 groups. Frames in the same group come from one continuous drone flight and look almost identical.
- Split train/validation BY GROUP (e.g. GroupKFold). A random split leaks near-duplicate frames and makes validation scores too optimistic.
- The test set has no group information.

## Submission format (提交格式)
One UTF-8 JSON file (without BOM). The top level is an object: key = test image path exactly as in `test_images.csv` (e.g. `test/EO/image/test_001.jpg`), value = list of predicted objects.
Each object: `label` (`solar_panel`/`hotspot`/`crack`, lower case), `points` (2–100 vertices; 2 points = axis-aligned rectangle), and `reason` for `hotspot`/`crack`.
- The field names `image_id`, `modality`, `predictions`, `polygon`, `root_cause` on the rules page do NOT apply. Text in `root_cause` is ignored: use `reason`.
- `Normal` → `solar_panel`, `Crack` → `crack`, `Hot Spot` → `hotspot`. "String Offline" has no label; any other label value rejects the whole file.
- There is no confidence field: every submitted box counts in the precision denominator, so choose your own output threshold.
- Images not listed (or with `[]`) mean "no detection".
- Self-intersecting polygons are repaired with shapely `buffer(0)` and may lose area; send simple polygons. Zero-area polygons are "invalid": they score 0 but still count in the denominator.
- Coordinates are not clipped to the image.

## Limits and rejection rules (退件條件)
The whole submission is rejected (no score at all) if any of these is violated:
- File larger than 50 MB; not UTF-8; UTF-8 BOM present; not standard JSON (single quotes, trailing comma, comments).
- `NaN`, `Infinity` or `-Infinity` anywhere in the file. Write with `json.dump(..., allow_nan=False)` and convert numpy types with `float()` / `.tolist()`.
- Unknown image key, value not a list, more than 500 objects per image, more than 400,000 objects in total.
- Invalid label, 2–100 points rule broken, vertex not `[x, y]`, non-numeric or non-finite coordinate, |coordinate| > 1,000,000.
- `reason` not a string or null, or longer than 500 characters.
Always run `python make_submission.py --check my_submission.json` before uploading; `--template` creates an empty template that covers all 1,392 test images.

## Localisation metric F1_TIoU (定位分數)
Computed separately for each class (`solar_panel`, `hotspot`, `crack`), then averaged over the classes that have ground truth or predictions in the subset.
- Recall score of a ground-truth polygon g: take the prediction p with the LARGEST INTERSECTION AREA with g; r(g) = IoU(g, p) × (intersection / area of g). 0 if nothing overlaps.
- Precision score of a prediction p: take the GT g with the largest intersection; s(p) = IoU(p, g) × (1 − o), where o is the fraction of p lying inside OTHER GTs of the same class. A box spanning several modules is penalised.
- Duplicates: if several predictions map to the same GT, only the best one keeps its s(p); the others score 0 but stay in the denominator.
- R_c = Σ r(g) / number of GT of class c; P_c = Σ s(p) / number of predictions of class c (including invalid and duplicate ones); F1_c = 2·R·P/(R+P).
- The denominators are over the whole subset, not averaged per image.
- A class with GT but no predictions (or predictions but no GT) gets F1_c = 0 and is still averaged in. Never skip the `crack` or `hotspot` class entirely.
- Leaderboard columns: `F1_TIoU`, `F1_TEXT`, `TIoU_solar_panel`, `TIoU_hotspot`, `TIoU_crack`.

## Instance matching for the root-cause text (實例配對)
Only anomaly predictions that are MATCHED to a GT get their `reason` scored:
- same image, same class (`hotspot` with `hotspot`, `crack` with `crack`), IoU ≥ 0.5, one-to-one, greedy by decreasing IoU.
- `solar_panel` never takes part in matching.
- TIoU > 0 does not mean the box was matched: a box with IoU 0.3 earns partial TIoU but its reason is never scored.

## Root-cause text metric F1_TEXT (根因文字分數)
- Every anomaly GT belongs to a hidden root-cause category (成因類別); each category has several hidden Traditional Chinese reference descriptions.
- Single-sentence score s = best BERTScore F1 between the stripped `reason` and the references of that category, using `bert-base-chinese`, layer 8, `lang="zh"`, no IDF, rescaled with the built-in baseline (b ≈ 0.5476). s can be negative.
- Empty or missing reason → s = 0. A reason made only of zero-width characters → s ≈ −1.21.
- m_k = mean s of the matched GTs of category k. raw = harmonic mean of all m_k. If any category has no matched GT, or any m_k ≤ 0, raw = 0.
- F1_TEXT = clip((raw − 0.30) / 0.40, 0, 1): raw ≤ 0.30 gives 0; raw ≥ 0.70 gives 1.
- Write the reason in Chinese, preferably Traditional Chinese. English or Simplified Chinese reasons score much lower; English can push a category mean below 0 and make F1_TEXT = 0.
- Irrelevant extra content in the reason usually lowers s.
- The training set has 49 distinct crack reasons and 80 distinct hotspot reasons. Typical themes: crack → the module board is broken and the conductive structure / current path is damaged; hotspot → board breakage or cell micro-crack raising local resistance, or electrical anomalies.

## Course rules for the AI CUP project (課程規定)
- Stage 1 (15%): build an AI TA (this tutor) with RAG on the AI CUP task, data, labels, metric and rules, and benchmark it against GPT / Claude on the same questions.
- Stage 2 (10%): use the AI TA and GPT / Claude during AI CUP in all five stages (task, data, modeling, submission, review); upload both conversation logs and an analysis.
- Stage 3 (5%): graded by the team's AI CUP leaderboard rank.
- AI may help you learn and debug, but competition predictions must come from your own model: no manual labelling or editing of test results.

## Typical methods (常見方法)
These are common approaches, not official requirements:
- Module localisation as instance segmentation or oriented detection (e.g. YOLO-seg, Mask R-CNN), one model per modality or one shared model. Convert the predicted mask to a 4-point polygon (e.g. `cv2.minAreaRect` or polygon simplification).
- Anomaly recognition as a second stage: crop every detected module and classify normal vs anomaly with a CNN (e.g. ResNet, ConvNeXt). This handles the heavy class imbalance better than a 3-class detector.
- Handle class imbalance with class weights, focal loss, oversampling anomaly crops, and threshold tuning on a group-based validation split.
- Thermal cues for hotspots: compare a module's temperature statistics with the other modules of the same image (relative, not absolute, brightness).
- Check the test IR images for colour palettes: some IR images may be rendered differently from the training ones; inspect the test distribution before training.
- EO/IR are taken simultaneously, so evidence from one modality can support the other (e.g. a crack in EO and a hotspot on the same module in IR), but coordinates must be mapped between the two views.
- Root-cause text: cluster the training reasons into cause categories, pick a representative Traditional Chinese sentence per category, and choose the category from visual cues. Score candidate sentences offline with the same BERTScore setting.
- Re-implement F1_TIoU locally with shapely and verify it on the worked example of the evaluation kit before tuning thresholds.

## Common pitfalls (常見錯誤)
- Boxing only the defect area instead of the whole module (IoU < 0.5, so no text score).
- Sending both `solar_panel` and `crack` for the same module (extra false positive for solar_panel).
- Writing the reason in English or in the `root_cause` field.
- Random train/validation split across groups (leakage).
- Using numpy types or NaN in the JSON, or saving with a BOM (`utf-8-sig`).
- Predicting zero boxes of a class: that class F1 becomes 0 and is still averaged.

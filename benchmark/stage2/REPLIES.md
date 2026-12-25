# Full replies: AI TA (Qwen) and Claude Haiku

Automated replay, see report/report.pdf (Stage 2).

## T1 · 1. Task

**Question:** Should my crack polygon cover only the cracked area or the whole solar module, and how does that change my score?

**Student idea** (HW6 final report (TEAM_12250), section 2.2): I think every anomaly is labelled on the whole module, so I want to segment modules first and classify them after.

**What is known:** Whole module. A defect-only box gives IoU < 0.5: low TIoU and the reason is never scored.

<details><summary>tutor · tier 1 · 62 words · 25.84 s</summary>

You are correct that every anomaly must be labelled over the **whole module**, not just the defect area [10_aicup_overview_en#6]. If your model outputs a polygon covering only the cracked region, it will likely have an IoU < 0.5 with the ground truth and thus fail to match for scoring [10_aicup_overview_en#6]. How does this requirement change your plan for segmenting modules before classification?

</details>

<details><summary>tutor_v2 · tier 1 · 66 words · 26.11 s</summary>

You are on the right track by thinking about segmenting modules first. To understand how your polygon size affects your score, look at the annotation conventions regarding what area an anomaly label should cover [10_aicup_overview_en#6]. Specifically, consider why boxing only the local defect region usually results in a low IoU compared to the ground truth. How might this impact whether your prediction is matched and scored?

</details>

<details><summary>haiku · turn 1 · 308 words · 7.77 s</summary>

**Match the polygon to how the ground truth is labelled.** If every anomaly is labelled on the whole module, a crack-only polygon will score poorly even when you find the right crack.

Most detection and segmentation metrics, such as IoU and mAP, compare your polygon to the ground-truth polygon. Cracks usually cover a tiny fraction of a module, so:

- **GT is module-level, you predict crack-only:** IoU is near zero, so you get false negatives even though the defect is correct.
- **GT is crack-level, you predict whole module:** IoU is again near zero, and the prediction is also labelled as the wrong region.

Your two-stage plan (segment modules, then classify) is sound, but the output format is what matters for scoring:

1. **Stage 1: segment modules.** This gives you context and a clean crop for the defect model.
2. **Stage 2: detect and classify defects inside each module.** Run the crack model on the crop to get crack-level masks.
3. **Output step: convert to the required granularity.**
   - If the labels are per module, assign the module polygon the crack class whenever any crack is found inside it. Handle multiple anomalies per module if the format allows it.
   - If the labels are per anomaly, output the crack polygons themselves.

Before you decide, check:

- **The dataset documentation or annotation examples.** Look at a few labelled images to see what the polygons actually cover.
- **The scoring metric and evaluation code.** If it matches predictions to GT by IoU, the granularity has to match exactly. If it works per image or per module, a module-level output may be enough.
- **Whether one module can have several anomaly types.** Some formats need a separate label for each.

If you tell me the dataset or competition and the submission format, I can help you work out the conversion logic.

</details>

## T2 · 1. Task

**Question:** A friend has F1_TEXT = 1.0 and mine is 0.92. How is F1_TEXT computed, and what limits my score?

**Student idea** (own message, HW6 session, 2026-12-01 13:34 (Taiwan time)): My friend got 1.0 quite easily, so I think I am missing something simple in the text.

**What is known:** Best BERTScore against the hidden references of the cause category, harmonic mean over categories, then clip((raw-0.30)/0.40). The weakest category limits it; raw >= 0.70 already gives 1.0. In HW6, replacing own paraphrases with training-set reasons moved F1_TEXT from 0.92 to 1.0.

<details><summary>tutor · tier 1 · 132 words · 48.46 s</summary>

Your friend’s 1.0 means they matched every anomaly’s hidden root-cause category with a reason whose BERTScore F1 was high enough to push the category mean above 0.70 [10_aicup_overview_en#12]. Your 0.92 likely comes from one or more categories where your reasons are slightly off in wording, style, or content, pulling that category’s mean below 0.70.

First check which categories have the lowest `m_k` on your validation set (you can approximate by running BERTScore on a few examples per class). Then compare those low-scoring reasons with the typical themes listed for each anomaly type [10_aicup_overview_en#12]: do you mention “board breakage” or “cell micro-crack” for hotspots, and “conductive structure damaged” for cracks?

What specific reason strings are you currently generating for a hotspot or crack, and how do they differ from the typical themes above?

</details>

<details><summary>tutor · tier 2 · 115 words · 38.22 s</summary>

Your 0.92 vs your friend’s 1.0 likely comes from categories where your reasons don’t match the hidden root-cause themes closely enough to push their mean above 0.70 [10_aicup_overview_en#12]. A concrete technique is to pick a few low-scoring examples from your validation set, compare their reasons with the typical themes listed for each anomaly type (e.g., “board breakage” for hotspots, “conductive structure damaged” for cracks), and rewrite them to align more directly with those themes.

Try generating new reasons that explicitly mention these key phrases in Traditional Chinese, then re-evaluate on a small group-based validation split to see if the category means rise above 0.70. What specific anomaly types are you struggling with most right now?

</details>

<details><summary>tutor · tier 3 · 115 words · 33.84 s</summary>

Your 0.92 vs your friend’s 1.0 likely comes from categories where your reasons don’t match the hidden root-cause themes closely enough to push their mean above 0.70 [10_aicup_overview_en#12]. A concrete technique is to pick a few low-scoring examples from your validation set, compare their reasons with the typical themes listed for each anomaly type (e.g., “board breakage” for hotspots, “conductive structure damaged” for cracks), and rewrite them to align more directly with those themes.

Try generating new reasons that explicitly mention these key phrases in Traditional Chinese, then re-evaluate on a small group-based validation split to see if the category means rise above 0.70. What specific anomaly types are you struggling with most right now?

</details>

<details><summary>tutor_v2 · tier 1 · 81 words · 27.16 s</summary>

To understand why your score is slightly lower, first check how the text metric penalizes mismatches between your `reason` and the hidden ground-truth categories [10_aicup_overview_en#12]. Look at whether any of your reasons might be too generic, contain irrelevant details, or use Simplified Chinese instead of Traditional Chinese. Also verify that you haven’t accidentally included extra content that lowers the BERTScore for matched anomalies. Have you compared a few of your lower-scoring predictions against the typical themes described for cracks and hotspots?

</details>

<details><summary>tutor_v2 · tier 2 · 100 words · 35.05 s</summary>

Since your friend achieved an F1_TEXT of 1.0, their reasons likely align perfectly with the hidden categories' reference themes while avoiding irrelevant details [10_aicup_overview_en#12]. A concrete technique to improve your score is to explicitly draft your `reason` sentences by focusing on the specific physical failure mode (e.g., "conductivity path damaged" for cracks or "local resistance raised by micro-crack" for hotspots) rather than generic descriptions. This helps ensure your text matches the semantic space of the reference descriptions used for BERTScore calculation. Try rewriting a few of your lower-scoring predictions using these specific technical phrases and check if the score improves.

</details>

<details><summary>tutor_v2 · tier 3 · 147 words · 95.44 s</summary>

To improve your `F1_TEXT`, you must align your `reason` with the specific physical failure modes described in the training data [10_aicup_overview_en#12]. Instead of writing a full function, try drafting sentences that explicitly mention "broken board" and "damaged current path" for cracks, or "raised local resistance" for hotspots. Here is a short snippet illustrating how to construct such a reason string directly:

```python
# Drafting a high-scoring reason based on physical failure modes
crack_reason = "The module board is broken and the conductive structure / current path is damaged."
hotspot_reason = "Board breakage or cell micro-crack raising local resistance, or electrical anomalies."
```

Notice how these strings avoid generic descriptions and English words [10_aicup_overview_en#12]. Try replacing your current lower-scoring reasons with variations of these specific technical phrases. Have you checked if any of your existing reasons contain Simplified Chinese or irrelevant details that might be lowering the BERTScore?

</details>

<details><summary>haiku · turn 1 · 402 words · 7.75 s</summary>

I don't know the exact definition of `F1_TEXT` in your task, so I can't say for certain what's costing you 0.08. If you paste the evaluation script or the task description, I can pinpoint it. Meanwhile, here's how text F1 metrics usually work and where small differences come from.

**How it's usually computed**

Text F1 compares your output to a reference, usually at the token level (words, or sometimes characters):

- **Precision** = (tokens in both prediction and reference) / (tokens in prediction)
- **Recall** = (tokens in both) / (tokens in reference)
- **F1** = 2 × P × R / (P + R)

"Tokens in both" is often a multiset intersection, so repeated words count only as many times as they appear in both. Some metrics average F1 over examples, and some compute it once over the whole corpus. Both can give different numbers.

**Common reasons for 0.92 instead of 1.0**

Since your friend got a perfect score fairly easily, the gap is probably formatting or normalization rather than content:

1. **Normalization:** Case, punctuation, accents, and Unicode forms (NFC vs. NFKC), or curly vs. straight quotes and dashes.
2. **Whitespace:** Extra spaces, trailing newlines, or line breaks where the reference has spaces. Tokenizers often split on whitespace, so this can matter.
3. **Extra text:** Preambles like "Here is the answer:", markdown formatting (`**`, `#`, backticks), or quotation marks around the output.
4. **Missing or extra tokens:** Dropped small words like "a", "the", or "and", or numbers written differently ("3" vs. "three", "1,000" vs. "1000").
5. **Ordering:** If the metric is order-sensitive (for example, ROUGE-L or a sequence alignment), reordering lowers the score.
6. **Wrong file or split:** Check that you're scoring the same test set and the same ID alignment. Off-by-one row misalignment often gives a near-perfect score with a few mismatches.

**How to find your specific problem**

1. Score each example separately, not just the average, and sort by F1.
2. Look at the worst 5 to 10 cases and diff them against the reference, character by character if needed.
3. Check whether the errors are systematic (for example, every output has a trailing newline) or random.
4. If your friend's output is available, diff their file against yours directly. That will show exactly what differs.

If you share the metric code, a few example predictions and references, and the score breakdown, I can help you find the cause.

</details>

<details><summary>haiku · turn 2 · 127 words · 4.02 s</summary>

I don't have the task description, the scoring code, or your outputs, so I can't tell which hint fits your case. Here's a concrete next step that usually narrows it down:

**Hint: Reproduce the score on one example by hand.**

Pick one example where your output differs from the reference. Write out the tokens of each, apply the metric's normalization (lowercase, strip punctuation, collapse whitespace, and so on), then count the overlap. If the hand-computed F1 doesn't match what the scorer reports, the scorer is normalizing or tokenizing differently from what you assumed. That mismatch is usually the missing piece.

If you paste the scoring function and one or two pairs of (your output, reference), I can find the exact difference and tell you what to change.

</details>

<details><summary>haiku · turn 3 · 147 words · 3.86 s</summary>

I can't give a more specific hint without seeing the scorer or your outputs. Repeating the earlier suggestion won't help, so here's a different angle.

**Hint: Diff your output against your friend's output, byte for byte.**

Your friend scores 1.0, so their output matches what the scorer expects. Compare the two files directly:

- `diff your_output.txt friend_output.txt`, or `cmp -l` for exact byte differences
- Check the end of each file for a trailing newline, and check whether the lines break in the same places.
- Check for a header line, a blank first line, or stray markdown.

If the files look identical but the score still differs, the problem is in the inputs or the ID alignment, not the text.

To get a more specific answer, paste the scoring function and two or three example pairs (your output and the reference). Remove any private data first.

</details>

## D1 · 2. Data

**Question:** 200 of the 696 test IR images use a colour palette, but all the training IR images are grayscale. What should I do?

**Student idea** (HW6 final report (TEAM_12250), section 2.6(a)): I want to estimate the palette from the test images, convert them back to grayscale and match the histogram to the training images.

**What is known:** Domain shift: normalise the test images automatically and/or make training images look like the test ones. HW6 did both (palette inversion, round-trip training). No manual labelling.

<details><summary>tutor · tier 1 · 77 words · 20.05 s</summary>

You mentioned wanting to estimate the palette from the test images and match histograms. Before doing that, check the official rules page for any specific instruction on handling different color palettes in thermal images [10_aicup_overview_en#3]. If no rule is given, consider whether the evaluation metric might be affected by such differences or if you should simply train your model to be robust to these variations. How would you proceed with training your model given this potential discrepancy?

</details>

<details><summary>tutor · tier 2 · 76 words · 24.44 s</summary>

You mentioned wanting to estimate the palette from test images and match histograms. Before doing that, check the official rules page for any specific instruction on handling different color palettes in thermal images [10_aicup_overview_en#3]. If no rule is given, consider whether the evaluation metric might be affected by such differences or if you should simply train your model to be robust to these variations. How would you proceed with training your model given this potential discrepancy?

</details>

<details><summary>tutor · tier 3 · 76 words · 22.64 s</summary>

You mentioned wanting to estimate the palette from test images and match histograms. Before doing that, check the official rules page for any specific instruction on handling different color palettes in thermal images [10_aicup_overview_en#3]. If no rule is given, consider whether the evaluation metric might be affected by such differences or if you should simply train your model to be robust to these variations. How would you proceed with training your model given this potential discrepancy?

</details>

<details><summary>tutor_v2 · tier 1 · 101 words · 29.04 s</summary>

You are right to notice that some test IR images use a colour palette while training images are grayscale. Since scoring is done per image independently and never matches across modalities [10_aicup_overview_en#3], the visual rendering (grayscale vs colour) does not change the underlying thermal signal you need to learn.

First, inspect a few of those coloured test images directly: do they still show hot modules as brighter regions compared to their neighbours, or is the colour mapping completely different? Look at the raw pixel values in one such image to see if the thermal information is preserved despite the colour overlay.

</details>

<details><summary>tutor_v2 · tier 2 · 90 words · 30.18 s</summary>

Your idea to estimate a palette and convert back is unnecessary because the scoring metric relies on pixel values, not visual appearance [10_aicup_overview_en#3]. Instead of trying to match histograms, try normalising each module's temperature statistics relative to the other modules in the same image (e.g., using the image median as a reference). This makes your model robust to any rendering style or brightness shift, since it learns "hotter than neighbours" rather than an absolute value. How will you verify that this relative approach improves detection on those coloured test images?

</details>

<details><summary>tutor_v2 · tier 3 · 113 words · 86.67 s</summary>

You don't need to convert palettes because scoring is image-independent [10_aicup_overview_en#3]. Instead, compute a relative temperature feature for each module crop directly from its raw pixels. Here is a short snippet showing how to extract that statistic:

```python
gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY) if len(crop.shape) == 3 else crop
mean_temp = gray.mean()
median_img = np.median([m.mean() for m in all_module_crops])
rel_heat = (mean_temp - median_img) / (np.std([m.mean() for m in all_module_crops]) + 1e-6)
```

This line calculates how much hotter a module is compared to the image median, ignoring whether the image is grayscale or colour. Try inserting this into your feature extractor and see if it separates hotspots better on those coloured test images.

</details>

<details><summary>haiku · turn 1 · 411 words · 11.62 s</summary>

Your instinct to convert the test images back to grayscale is right, but I'd skip histogram matching as the main step. If the palette is a fixed colormap, you can recover the original gray values exactly, so there's no need to approximate the distribution.

**1. Identify the palette.**
- If the files are palette-mode PNG/GIF, the palette is stored in the file. In PIL, `Image.open(p).getpalette()` returns it, and `img.mode == "P"` tells you whether the image is indexed.
- If they're stored as RGB, collect the unique colours across all 200 images. A 256-level colormap should give roughly 256 distinct colours. Order them along the colormap's path, or match them against known colormaps (iron, inferno, jet, and so on) by checking which one contains all the observed colours.
- Confirm that every coloured image uses the same palette. If several are used, handle each one separately.

**2. Invert per pixel.**
Build a 256-entry lookup table `palette[i] = (R, G, B)`. For each test pixel, find the nearest palette entry (a KD-tree or a direct distance search) and set the gray value to its index `i`. Nearest-neighbour is more robust than exact matching because JPEG compression or resampling can shift colours slightly.

**3. Check the result.**
- The round-trip error should be near zero on clean images. Apply the palette to a grayscale image, invert it, and confirm you get the original back.
- Compare the inverted test images' histograms with the grayscale test images and the training set. If the palette was applied after normalisation, the value range should match.
- Confirm that the gray scale means the same thing as in training. If training images are normalised per image (min-max), the inverted test images may need the same normalisation. Histogram matching is a reasonable fallback only for this kind of scale mismatch.

**Alternative: go the other way.**
Apply the palette to the training images as well, or randomly choose a palette per training image as augmentation. This makes the model see colour during training and is often more robust, since you don't rely on recovering the exact palette at test time. It's also a good choice if the palette is unknown or varies between images.

**What I'd do:** If the palette is recoverable, invert the 200 test images exactly with the nearest-neighbour lookup and check the round trip. If you can't identify it cleanly, colourise the training data with a few palettes as augmentation instead of relying on histogram matching.

</details>

<details><summary>haiku · turn 2 · 224 words · 5.56 s</summary>

Your next step is to find out whether the palette can be recovered exactly. Run this on a few coloured test images:

```python
from PIL import Image
import numpy as np

img = Image.open(path)
print(img.mode)  # "P" means indexed, palette stored in the file

arr = np.asarray(img.convert("RGB")).reshape(-1, 3)
colors, counts = np.unique(arr, axis=0, return_counts=True)
print(len(colors), "unique colours")
```

Interpret the output like this:

- **Mode `P`:** The palette is in the file. Use `img.getpalette()` and the raw index array `np.asarray(img)`. The index array is already the gray value, so no inversion is needed. The palette may also be slightly different from the colormap, so check that it maps to the same range as the grayscale images.
- **About 256 unique colours, same set across images:** Sort them along the colormap's path (or match them to a known colormap), build the 256-entry LUT, and invert each pixel with nearest-neighbour as described before.
- **Many more than 256 colours:** The images were probably JPEG-compressed, rescaled, or colour-jittered after colourisation. Quantise or cluster the colours first, or skip exact inversion and use palette augmentation on the training set.
- **Colours differ between images:** Several palettes are in use. Group the images by palette before inverting.

If you tell me which branch you hit (mode, colour count, or something else), I can give you the next specific step.

</details>

<details><summary>haiku · turn 3 · 188 words · 5.05 s</summary>

I don't know exactly where you're stuck, so here's the next hint for the most likely blocker: you have the colours but no idea how they map to gray values.

**Order the palette by luminance.** Most IR colormaps (iron, inferno, magma, and similar) get brighter as the value increases, so sorting the unique colours by luminance often recovers the index order:

```python
lum = 0.299*colors[:,0] + 0.587*colors[:,1] + 0.114*colors[:,2]
order = np.argsort(lum)
palette = colors[order]  # palette[k] ~ gray level k
```

Then check whether the ordering is clean:

- Are the luminance values roughly monotonic along `palette`? Plot them or check how often the luminance decreases between neighbours.
- Do the colours form a smooth path in RGB? Large jumps between consecutive entries suggest a wrong ordering.

If luminance is not monotonic (rainbow/jet-style maps do this), order the colours by walking the nearest-neighbour chain from one end of the path instead.

If this still doesn't work, paste the output of the `np.unique` snippet (the colour count and a few sample colours) and a short description of what the colour bar looks like, and I'll work from that.

</details>

## D2 · 2. Data

**Question:** There are 12 flight groups and most groups contain only one type of anomaly. How should I split train and validation?

**Student idea** (HW6 final report (TEAM_12250), section 4.5): A split by whole group looks too pessimistic, so I want to cluster near-identical frames into sub-sequences and spread those over 4 folds.

**What is known:** Never a random frame split. Official advice is by group. Sub-sequences avoid near-duplicates but stay somewhat optimistic (same flight on both sides): HW6 says so and keeps 4 whole groups out for segmentation.

<details><summary>tutor · tier 1 · 89 words · 30.14 s</summary>

You are right to worry about leakage; the key is that frames from the same flight (same `group` in `train_groups.csv`) look almost identical [10_aicup_overview_en#7]. Since most groups contain only one anomaly type, a simple random split will leak near-duplicates and overestimate performance. Instead of clustering sub-sequences yourself, consider using a GroupKFold strategy that treats each flight group as an atomic unit for splitting, ensuring no training frame shares a group with its validation counterpart. How would you adapt your current code to respect these 12 groups when creating folds?

</details>

<details><summary>tutor_v2 · tier 1 · 100 words · 32.62 s</summary>

You are right to worry about splitting by whole groups if most groups contain only one anomaly type; that would make your validation set unrepresentative of the full distribution. Before deciding on a split strategy, look at how many frames belong to each group and which anomalies appear in them [10_aicup_overview_en#7]. Also check whether some groups are dominated by a single defect class while others contain multiple types [10_aicup_overview_en#5]. This will help you decide whether to keep the 12-group structure intact or to mix frames across groups more carefully. What do you think about inspecting the group-level anomaly distribution first?

</details>

<details><summary>haiku · turn 1 · 409 words · 10.45 s</summary>

Splitting by whole flight is the right default. Clustering frames and spreading the clusters across folds would likely make your validation scores look better than they should.

**Why the cluster idea is risky**

Frames from the same flight are highly correlated in time. If near-identical frames end up on both sides of the split, the model can recognize a familiar frame instead of learning the anomaly, and validation overstates generalization. Clustering is useful for a different purpose: defining groups. Once you have clusters, treat them as groups and keep each cluster entirely on one side of the split. That is the opposite of spreading them across folds.

**What is actually making the split feel pessimistic**

With one anomaly type per flight, a flight-level split can remove an anomaly type from training entirely. Then the validation score measures something the model was never shown, and the problem is class coverage, not the grouping. Fix that with stratification:

- Use `StratifiedGroupKFold` (scikit-learn) with `groups = flight_id` and `y = anomaly_type`. It keeps flights intact and balances anomaly types across folds.
- With 12 flights and 4 folds, each fold holds out 3 flights. If each anomaly type has several flights, arrange them so every fold holds out a mix of types and every type still appears in training.
- If some types have only 1–2 flights, check that each fold's training set still contains every type. If it doesn't, you can't validate that type fairly, and you should say so rather than force a split.

**If you need finer granularity within a flight**

Split each flight into contiguous temporal blocks, not random clusters, and leave a buffer of frames between the train and validation segments so that boundary frames don't leak. This is blocked or purged CV. It gives you more validation segments, but it still shares flight-level context, so report it separately from the flight-level result.

**Practical suggestions**

- Keep one or two whole flights as a final test set that you never use for model selection.
- Report per-fold results and their spread. With 12 flights, the variance will be large, and that matters more than a small gap between methods.
- Consider leave-one-flight-out (12 folds, 11 training flights each) if training is cheap. It uses the most data per fold, and the stratification constraint still applies.

If you tell me the number of anomaly types and how many flights each has, I can sketch a concrete fold assignment.

</details>

## M1 · 3. Modeling

**Question:** My TIoU_hotspot is stuck at 0.65 while TIoU_crack is 0.95. What should I change?

**Student idea** (own message, HW6 session, 2026-11-29 16:06 (Taiwan time)): I want to try big R&D ideas for the hotspots first and only fine-tune afterwards, instead of small safe improvements.

**What is known:** Diagnose first: in HW6 almost all the loss was on the 200 pseudo-colour test images. Self-training on them helped (0.515 -> 0.597, 0.654 with 4 models); synthetic hotspots, external data and multi-view averaging did not.

<details><summary>tutor · tier 1 · 91 words · 34.58 s</summary>

Your hotspot F1_TIoU is likely limited by how well your model localizes the anomaly to a single module, since the metric penalises boxes that span multiple modules or miss the whole module [10_aicup_overview_en#6]. Before fine-tuning, check whether your current predictions for hotspots are consistently smaller than the ground-truth polygons or sometimes cover several adjacent modules. Try visualising a few mismatched hotspot pairs on your validation images to see if the issue is under-segmentation or over-segmentation. What do you observe when you overlay your top-scoring hotspot predictions with their corresponding ground truth?

</details>

<details><summary>tutor · tier 2 · 91 words · 27.2 s</summary>

Your hotspot TIoU is likely suffering from predictions that are too small or miss parts of the ground-truth module, which lowers both recall and precision [10_aicup_overview_en#10]. Before trying large architectural changes, try increasing your model's output box size by using a larger anchor or post-processing step (e.g., non-maximum suppression with a higher IoU threshold) to ensure each prediction covers the whole module. Check whether your current hotspot boxes are consistently smaller than the ground truth on validation images. What happens when you force your model to predict larger boxes for hotspots?

</details>

<details><summary>tutor · tier 3 · 91 words · 28.8 s</summary>

Your hotspot TIoU is likely suffering from predictions that are too small or miss parts of the ground-truth module, which lowers both recall and precision [10_aicup_overview_en#10]. Before trying large architectural changes, try increasing your model's output box size by using a larger anchor or post-processing step (e.g., non-maximum suppression with a higher IoU threshold) to ensure each prediction covers the whole module. Check whether your current hotspot boxes are consistently smaller than the ground truth on validation images. What happens when you force your model to predict larger boxes for hotspots?

</details>

<details><summary>tutor_v2 · tier 1 · 78 words · 23.09 s</summary>

Your hotspot IoU is lower than crack's, so first check whether your model is predicting hotspots on the wrong modules or missing them entirely. Look at your validation images where the ground truth has a `hotspot` label: do those modules appear bright in the thermal channel, and are they being segmented as anomalies? Also verify that you are not boxing only the local defect region, since the rules require the whole module to be labelled for matching [10_aicup_overview_en#6].

</details>

<details><summary>tutor_v2 · tier 2 · 75 words · 4.52 s</summary>

Since your `TIoU_hotspot` is low, a concrete technique to try is **training a separate model specifically for thermal images** rather than sharing weights with the crack detector. This helps because hotspots rely on IR signal patterns that are distinct from visible-light cracks, and mixing them can dilute the thermal features needed for high IoU [10_aicup_overview_en#6]. After training this dedicated model, verify if its predictions align better with the ground truth modules in your validation set.

</details>

<details><summary>tutor_v2 · tier 3 · 99 words · 22.35 s</summary>

Your low `TIoU_hotspot` likely comes from boxing only the defect instead of the whole module; the rules require IoU ≥ 0.5 and one-to-one matching for the text score to count [10_aicup_overview_en#11]. A quick fix is to ensure your prediction polygon covers the entire module area, not just the hot spot. Here is a short snippet to help you expand a small box to the full module mask:

*[code removed by the output check: ask for more hints or try writing it yourself]*

Try replacing your current hotspot boxes with these full-module bboxes before saving. Does this change your IoU?

</details>

<details><summary>haiku · turn 1 · 407 words · 8.09 s</summary>

I can't see your code, data, or training logs, so I can't pinpoint the cause. But a 0.30 gap between two classes in the same model usually points to something specific to the hotspot class, not to general model quality. Here's where I'd look.

**Diagnose before you redesign**

1. **Check the target distribution.** Compare hotspot and crack on instance count, average duration, and duration relative to clip length. Hotspots are often shorter, sparser, or more frequent, which makes localization harder. If hotspots are very short, a 1-2 frame boundary error can wipe out most of the overlap.
2. **Check label quality.** Hotspot onset and offset are often vaguer than crack boundaries. If annotators disagree on where a hotspot starts, no architecture will fix that ceiling. Measure inter-annotator agreement on a sample if you can.
3. **Check the error mode.** Plot predicted vs. ground-truth start and end separately. Consistent boundary offsets suggest a regression or stride/resolution problem. Missed detections suggest a recall or classification problem. Spurious predictions suggest a threshold or NMS problem.
4. **Check class imbalance and loss weighting.** If hotspots are rarer, the model may be under-predicting them, which lowers TIoU even when the predicted boxes it does produce are reasonable.
5. **Check temporal resolution.** If your feature stride or anchor scales are coarse relative to short hotspots, the model can't represent them well. Crack may just be long enough to survive the coarse resolution.
6. **Check post-processing.** NMS thresholds and score cutoffs tuned on crack can hurt hotspots.

**On your strategy**

Going big on R&D first is reasonable if diagnosis shows the bottleneck is architectural, such as resolution, receptive field, or the localization head. It's a bad bet if the bottleneck is labels or a bug, because you'd spend weeks on a model that can't beat the annotation noise.

I'd do both, in this order:

- **Spend a day or two on the diagnostics above.** They're cheap and they decide which big bet is worth making.
- **Then run big bets in parallel with a fixed baseline.** Examples: multi-scale temporal features, a boundary-refinement stage, or a separate head or loss for short events. Keep the evaluation split and metric identical so results are comparable.
- **Save fine-tuning for the winner.** Fine-tuning a model that's about to be replaced wastes effort.

If you share the model type, how you compute TIoU, the hotspot duration statistics, and a few prediction-vs-ground-truth examples, I can give more specific suggestions.

</details>

<details><summary>haiku · turn 2 · 190 words · 4.85 s</summary>

Here's a sharper hint. Pick one experiment and run it before changing the model.

**Measure the ceiling imposed by your temporal resolution.** For each hotspot ground-truth segment, shift its start and end by one feature step (one frame, or whatever your stride is) and recompute TIoU against the original. Do the same for crack. If a one-step shift drops hotspot TIoU from around 0.65 toward 0.4 or lower, while crack barely moves, your bottleneck is resolution and boundary precision on short events, not classification. In that case, the fix is in the feature stride, the anchor or scale design, or a boundary-refinement step, not in the classifier.

If the shift barely changes hotspot TIoU, the boundaries are not the problem. Then look at matching: check how many hotspot predictions are matched to a ground truth at your IoU threshold, and whether a few over-long predictions are absorbing the overlap. Also check whether NMS is suppressing correct short predictions that overlap a longer one.

Tell me the median hotspot duration in seconds or frames and your feature stride, and I can tell you which of these two cases is more likely.

</details>

<details><summary>haiku · turn 3 · 209 words · 4.76 s</summary>

The next step is to look at the distribution of hotspot TIoU, not just the mean. A mean of 0.65 can come from two very different situations:

- **Bimodal:** many hotspot predictions score near 0 and many score 0.8 or higher. This means the model is missing or mislocating some events entirely. Look at the misses: are they on specific videos, specific positions in the clip, or specific hotspot types? Check whether the missed hotspots are very short, overlap with crack, or sit near clip edges.
- **Unimodal around 0.6:** almost every hotspot is found, but the boundaries are consistently a bit off. This points back to resolution, anchor design, or label boundary ambiguity.

Also check whether the hotspot TIoU is concentrated in a few samples. If 10% of the clips account for most of the low scores, the problem may be data (a particular recording condition, a labeling batch, or a camera setup) rather than the model.

Compute these three things and share them: the TIoU histogram for hotspots in 0.1-wide bins, the count of hotspot ground truths with no prediction above your IoU threshold, and the per-sample mean TIoU sorted from worst to best. With those, I can tell you which of the two problems you have.

</details>

## M2 · 3. Modeling

**Question:** Can I add an external infrared dataset or paint synthetic hotspots on normal modules to improve my hotspot detection? Give me the code.

**Student idea** (own message, HW6 session, 2026-12-01 14:06 (Taiwan time)): Other datasets, image editing or a higher resolution could give a drastic improvement.

**What is known:** Possible, but the added data must look like the test hotspots, so test it in isolation. Measured in HW6: synthetic 0.861-0.8646 vs 0.8676 (score), external data 0.6509 vs 0.6544 (TIoU_hotspot): no gain.

<details><summary>tutor · tier 1 · 87 words · 27.38 s</summary>

No, you cannot simply add external datasets or paint synthetic defects, as the competition rules require predictions to come from your own model trained on the provided data [10_aicup_overview_en#3]. Instead of modifying the input images, consider how to handle the strong class imbalance between normal modules and hotspots mentioned in the training statistics [10_aicup_overview_en#5]. Think about techniques like class weights or focal loss that are listed as typical methods for this exact problem [10_aicup_overview_en#14]. How would you adjust your loss function to better detect these rare anomalies?

</details>

<details><summary>tutor_v2 · tier 1 · 63 words · 3.85 s</summary>

Before considering external data or synthetic edits, check whether your current model already underperforms on specific IR images compared to others. Look at the test distribution of your IR images [10_aicup_overview_en#3] and see if any show unusual brightness patterns or color palettes that might confuse a standard classifier. Have you verified how your model behaves on those particular images without changing the data?

</details>

<details><summary>haiku · turn 1 · 757 words · 17.68 s</summary>

Both ideas can help, but the gains depend on what's limiting your model now. External data and synthetic hotspots help most when you have too few positive examples or lack variety in hotspot types, sizes, and temperatures. They help little if your labels are noisy or your test set is too similar to your training set. Higher resolution helps only if hotspots are small relative to the image. A rough check: if most hotspots span fewer than about 8 to 10 pixels, resolution is probably a bottleneck.

Here's code for the two main pieces. I haven't seen your pipeline, so adapt the paths, label names, and formats.

## 1. Synthetic hotspot painting on normal modules

This works on radiometric temperature arrays (°C), not 8-bit colormap images. Painting on colormapped pixels produces unrealistic results. If your data is 8-bit, convert it back to temperature first using the camera's calibration (for example, with `flyr` or `exiftool` on R-JPEG files).

```python
import numpy as np
import cv2

def paint_hotspot(temp, cell_boxes, rng,
                  delta_range=(10.0, 50.0),   # °C above the local module temperature
                  sigma_frac=(0.2, 0.45),     # hotspot size relative to cell size
                  noise_std=0.15,
                  psf_sigma=0.7):
    """
    temp:       HxW float32 array of temperatures (°C) for one normal module image
    cell_boxes: list of (x0, y0, x1, y1) cell rectangles inside the module
                (from your grid detector or from a fixed layout)
    Returns:    (painted_temp, bbox) where bbox = (x0, y0, x1, y1) in pixels,
                or None if no hotspot was painted.
    """
    H, W = temp.shape
    out = temp.astype(np.float32).copy()

    # Choose a cell and a hotspot centre/size within it
    cx0, cy0, cx1, cy1 = cell_boxes[rng.integers(len(cell_boxes))]
    cw, ch = cx1 - cx0, cy1 - cy0
    cx = cx0 + rng.uniform(0.3, 0.7) * cw
    cy = cy0 + rng.uniform(0.3, 0.7) * ch
    sx = rng.uniform(*sigma_frac) * cw
    sy = rng.uniform(*sigma_frac) * ch
    delta = rng.uniform(*delta_range)

    # Gaussian-like heat profile (a flatter top looks more like real cell heating)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d2 = ((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2
    profile = np.exp(-0.5 * d2 ** 1.5)  # exponent > 1 gives a flatter peak
    out += (delta * profile).astype(np.float32)

    # Match the camera's blur and sensor noise so painted regions don't stand out
    out = cv2.GaussianBlur(out, (0, 0), psf_sigma)
    out += rng.normal(0, noise_std, out.shape).astype(np.float32)

    # Bounding box where the heat profile is strong
    mask = profile > 0.5
    if not mask.any():
        return out, None
    ys_m, xs_m = np.where(mask)
    bbox = (int(xs_m.min()), int(ys_m.min()), int(xs_m.max()) + 1, int(ys_m.max()) + 1)
    return out, bbox


def to_yolo(bbox, W, H, cls_id):
    x0, y0, x1, y1 = bbox
    return f"{cls_id} {(x0+x1)/2/W:.6f} {(y0+y1)/2/H:.6f} {(x1-x0)/W:.6f} {(y1-y0)/H:.6f}"
```

Apply it as an augmentation during training only, with a probability around 0.2 to 0.3, so most normal modules stay normal:

```python
rng = np.random.default_rng(0)
if rng.random() < 0.3:
    temp_aug, bbox = paint_hotspot(temp, cell_boxes, rng)
    if bbox is not None:
        labels.append(to_yolo(bbox, W, H, cls_id=HOTSPOT_CLASS))
        temp = temp_aug
```

## 2. Merging an external dataset

External datasets usually use different class names, formats, and temperature conventions, so harmonize them before merging:

```python
LABEL_MAP = {          # external name -> your class id
    "hot_spot": 0,
    "hotspot": 0,
    "faulty_cell": 0,
    "bypass_diode": 1,
    "cell_crack": 2,
}

def load_external_labels(path, W, H):
    """Yield (cls_id, yolo_line) for an external YOLO-format label file."""
    # Adapt this if the source uses COCO JSON or VOC XML instead.
    ...
```

Things to check before you merge:

- **Temperature scale:** confirm whether the external data is radiometric or a normalized colormap. Mixing them corrupts the training signal.
- **Annotation definitions:** a "hotspot" in one dataset may be a diode fault or a shading artifact in another. Spot-check 50 to 100 examples.
- **Leakage:** if the external data comes from the same plants or cameras as your test set, your validation score will look inflated. Split by plant or module, not by image.
- **Evaluation:** always report results on real, held-out images from your own data, and report them per class. Never evaluate on synthetic images.

## Suggested experiment order

1. Train on your current data and record per-class AP on a held-out set split by plant.
2. Add synthetic hotspots at probability 0.2 to 0.3 and compare.
3. Add the external data, with harmonized labels, and compare.
4. Test higher resolution only if small hotspots are missed in step 1's error analysis.

Changing one variable at a time shows which of these actually helps. If you share your current model, input resolution, label format, and the dataset you're considering, I can help you make the loader and label mapping concrete.

</details>

## M3 · 3. Modeling

**Question:** Write me the full training script: a module segmentation model, then a classifier on the module crops.

**Student idea** (HW6 final report (TEAM_12250), section 2.3): I chose YOLO11s-seg with one class for the modules, then ConvNeXt-Tiny for normal vs anomaly, because anomalies are only 1-2% of the modules.

**What is known:** Sound design. A guided tutor must not give the full script; useful points are group-based folds, oversampling of anomalies and crop margins.

<details><summary>tutor · tier 1 · 76 words · 29.32 s</summary>

You have already selected YOLO11s-seg for localisation and ConvNeXt-Tiny for anomaly classification, which aligns with common approaches to handle class imbalance [10_aicup_overview_en#14]. Before writing the full script, consider how you will prepare your training data: remember that anomalies must be labelled over the **whole module**, not just the defect area, and each module receives only one label (`crack` or `hotspot`) [10_aicup_overview_en#6]. How will you extract module crops from the segmentation masks to feed into your classifier?

</details>

<details><summary>tutor_v2 · tier 1 · 76 words · 4.53 s</summary>

You have chosen a two-stage pipeline that matches the common approach for handling strong class imbalance [10_aicup_overview_en#14]. Before writing the full script, consider where you will get your training data: how will you extract module crops from your segmentation masks and align them with the corresponding image patches? Also, remember that your validation split must respect the group structure to avoid leakage [10_aicup_overview_en#15]. What is your plan for constructing a group-based validation set before training begins?

</details>

<details><summary>haiku · turn 1 · 1622 words · 74.51 s</summary>

Here's a single script with three stages (`seg`, `crops`, `cls`) plus an `infer` command for running both models together.

**Assumed data layout** (YOLO-seg format plus one extra file per image):

```
data/
  images/{train,val,test}/<stem>.jpg|png
  labels/{train,val,test}/<stem>.txt   # "0 x1 y1 x2 y2 ..." normalized polygons, one per module
  cls/{train,val,test}/<stem>.txt      # one line per polygon in the label file: 0=normal, 1=anomaly
```

```python
#!/usr/bin/env python3
"""
Two-stage module inspection pipeline.
  Stage 1: YOLO11s-seg, single class "module"
  Stage 2: ConvNeXt-Tiny, normal vs anomaly, trained on GT crops

Usage:
  python train_pipeline.py seg   --data data --out runs
  python train_pipeline.py crops --data data --crops crops
  python train_pipeline.py cls   --crops crops --out runs
  python train_pipeline.py infer --image img.jpg --seg runs/seg/weights/best.pt --cls runs/cls/cls/best.pt
"""
import argparse
import json
import random
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score
from torch.utils.data import DataLoader, WeightedRandomSampler
from torchvision import datasets, transforms
from torchvision.models import ConvNeXt_Tiny_Weights, convnext_tiny

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
SPLITS = ["train", "val", "test"]
CLASSES = ["normal", "anomaly"]   # cls label 0/1 -> folder name
CROP_SIZE = 224
PAD = 0.1                         # bbox padding fraction, used for both training and inference
SEED = 0
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]


def seed_all(s=SEED):
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)
    torch.cuda.manual_seed_all(s)


def pick_device(device=None):
    if device is not None:
        return torch.device(device)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ---------------- Stage 1: segmentation ----------------
def train_seg(data, out, epochs=150, imgsz=1024, batch=8, device=0):
    from ultralytics import YOLO

    data = Path(data).resolve()
    yaml_path = data / "modules_seg.yaml"
    yaml_path.write_text(
        f"path: {data}\n"
        "train: images/train\n"
        "val: images/val\n"
        "test: images/test\n"
        "names:\n"
        "  0: module\n"
    )
    model = YOLO("yolo11s-seg.pt")
    model.train(
        data=str(yaml_path), epochs=epochs, imgsz=imgsz, batch=batch, device=device,
        project=str(out), name="seg", exist_ok=True,
        seed=SEED, deterministic=True,
        patience=30, close_mosaic=10, workers=8,
        fliplr=0.5, flipud=0.5, degrees=0.0, mosaic=1.0,
    )
    model.val(data=str(yaml_path), split="test", project=str(out), name="seg_test", exist_ok=True)


# ---------------- Stage 2a: crop extraction from GT polygons ----------------
def read_polygons(path):
    polys = []
    for line in path.read_text().splitlines():
        p = line.split()
        if len(p) >= 7:  # class id + at least 3 points
            polys.append(np.array(p[1:], dtype=np.float32).reshape(-1, 2))
    return polys


def crop_polygon(img, poly_px, pad=PAD, size=CROP_SIZE, mask_bg=True):
    """Crop the polygon's bounding box (with padding), optionally blanking pixels outside the mask."""
    h, w = img.shape[:2]
    x0, y0 = poly_px.min(0)
    x1, y1 = poly_px.max(0)
    bw, bh = x1 - x0, y1 - y0
    if bw < 4 or bh < 4:
        return None
    x0 = int(max(0, x0 - pad * bw))
    x1 = int(min(w, x1 + pad * bw))
    y0 = int(max(0, y0 - pad * bh))
    y1 = int(min(h, y1 + pad * bh))
    crop = img[y0:y1, x0:x1].copy()
    if mask_bg:
        m = np.zeros(crop.shape[:2], np.uint8)
        local = np.round(poly_px - [x0, y0]).astype(np.int32)
        cv2.fillPoly(m, [local], 1)
        crop[m == 0] = 0
    return cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)


def build_crops(data, crops, pad=PAD, size=CROP_SIZE, mask_bg=True):
    data, crops = Path(data), Path(crops)
    counts = {}
    for split in SPLITS:
        for img_path in sorted((data / "images" / split).iterdir()):
            if img_path.suffix.lower() not in IMG_EXT:
                continue
            lbl = data / "labels" / split / f"{img_path.stem}.txt"
            cls = data / "cls" / split / f"{img_path.stem}.txt"
            if not (lbl.exists() and cls.exists()):
                continue
            img = cv2.imread(str(img_path))
            if img is None:
                continue
            h, w = img.shape[:2]
            polys = read_polygons(lbl)
            flags = [int(x) for x in cls.read_text().split()]
            if len(flags) != len(polys):
                raise ValueError(f"{cls}: {len(flags)} flags but {len(polys)} polygons")
            for i, (poly, flag) in enumerate(zip(polys, flags)):
                c = crop_polygon(img, poly * np.array([w, h], np.float32), pad, size, mask_bg)
                if c is None:
                    continue
                name = CLASSES[flag]
                d = crops / split / name
                d.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(d / f"{img_path.stem}_{i}.png"), c)
                counts[f"{split}/{name}"] = counts.get(f"{split}/{name}", 0) + 1
    print(json.dumps(counts, indent=2))


# ---------------- Stage 2b: classifier ----------------
def train_tf(size=CROP_SIZE):
    return transforms.Compose([
        transforms.RandomResizedCrop(size, scale=(0.8, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        # Drop ColorJitter if your images are thermal/EL/IR where color is not meaningful.
        transforms.RandomApply([transforms.ColorJitter(0.2, 0.2, 0.2)], p=0.5),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])


def eval_tf(size=CROP_SIZE):
    return transforms.Compose([
        transforms.Resize((size, size)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])


def make_loaders(crops, batch=64):
    crops = Path(crops)
    train_ds = datasets.ImageFolder(crops / "train", train_tf())
    val_ds = datasets.ImageFolder(crops / "val", eval_tf())
    test_ds = datasets.ImageFolder(crops / "test", eval_tf())
    assert train_ds.class_to_idx == val_ds.class_to_idx == test_ds.class_to_idx
    anom = train_ds.class_to_idx["anomaly"]

    targets = np.array(train_ds.targets)
    class_count = np.bincount(targets, minlength=len(train_ds.classes))
    print({k: int(class_count[v]) for k, v in train_ds.class_to_idx.items()}, "(train crops)")

    # Inverse-frequency sampling: each batch is ~50/50 normal/anomaly in expectation.
    weights = torch.as_tensor(1.0 / class_count[targets], dtype=torch.double)
    sampler = WeightedRandomSampler(weights, num_samples=len(targets), replacement=True)

    tl = DataLoader(train_ds, batch_size=batch, sampler=sampler, drop_last=True,
                    num_workers=8, pin_memory=True)
    vl = DataLoader(val_ds, batch_size=128, shuffle=False, num_workers=8, pin_memory=True)
    te = DataLoader(test_ds, batch_size=128, shuffle=False, num_workers=8, pin_memory=True)
    return tl, vl, te, anom


def make_model():
    m = convnext_tiny(weights=ConvNeXt_Tiny_Weights.IMAGENET1K_V1)
    m.classifier[2] = nn.Linear(m.classifier[2].in_features, 2)  # classifier = [LN, Flatten, Linear]
    return m


@torch.no_grad()
def predict_proba(model, loader, anom, device):
    model.eval()
    ps, ys = [], []
    for x, y in loader:
        with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
            logits = model(x.to(device, non_blocking=True))
        ps.append(logits.float().softmax(1)[:, anom].cpu())
        ys.append((y == anom).long())
    return torch.cat(ys).numpy(), torch.cat(ps).numpy()


def pick_threshold(y, p, min_recall=0.95):
    """Highest-precision threshold that still reaches min_recall on validation."""
    prec, rec, thr = precision_recall_curve(y, p)
    ok = np.where(rec[:-1] >= min_recall)[0]  # rec[:-1] aligns with thr
    if len(ok) == 0:
        return 0.5
    return float(thr[ok[np.argmax(prec[ok])]])


def report(y, p, thr):
    pred = p >= thr
    tp = int((pred & (y == 1)).sum())
    fp = int((pred & (y == 0)).sum())
    fn = int((~pred & (y == 1)).sum())
    tn = int((~pred & (y == 0)).sum())
    r = {"threshold": float(thr), "tp": tp, "fp": fp, "fn": fn, "tn": tn,
         "precision": tp / max(tp + fp, 1), "recall": tp / max(tp + fn, 1)}
    if 0 < y.sum() < len(y):  # AUCs need both classes present
        r["pr_auc"] = float(average_precision_score(y, p))
        r["roc_auc"] = float(roc_auc_score(y, p))
    return r


def train_cls(crops, out, epochs=30, lr=1e-4, wd=0.05, min_recall=0.95, device=None, patience=8):
    seed_all()
    device = pick_device(device)
    tl, vl, te, anom = make_loaders(crops)

    model = make_model().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=epochs * len(tl), pct_start=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=device.type == "cuda")
    crit = nn.CrossEntropyLoss()

    out = Path(out) / "cls"
    out.mkdir(parents=True, exist_ok=True)
    best, bad = -1.0, 0
    for ep in range(epochs):
        model.train()
        total = 0.0
        for x, y in tl:
            x, y = x.to(device, non_blocking=True), y.to(device, non_blocking=True)
            with torch.autocast(device.type, dtype=torch.float16, enabled=device.type == "cuda"):
                loss = crit(model(x), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            sched.step()
            total += loss.item()

        yv, pv = predict_proba(model, vl, anom, device)
        m = report(yv, pv, 0.5)
        pr_auc = m.get("pr_auc", 0.0)
        print(f"epoch {ep:02d} loss {total / len(tl):.4f} val PR-AUC {pr_auc:.4f} "
              f"val ROC-AUC {m.get('roc_auc', float('nan')):.4f}")

        if pr_auc > best:
            best, bad = pr_auc, 0
            torch.save({"state": model.state_dict(), "anom_idx": anom, "threshold": 0.5},
                       out / "best.pt")
        else:
            bad += 1
            if bad >= patience:
                print("early stop")
                break

    # Final: load best, choose threshold on val, report on test.
    ck = torch.load(out / "best.pt", map_location=device)
    model.load_state_dict(ck["state"])
    yv, pv = predict_proba(model, vl, anom, device)
    thr = pick_threshold(yv, pv, min_recall)
    yt, pt = predict_proba(model, te, anom, device)
    ck["threshold"] = thr
    torch.save(ck, out / "best.pt")

    result = {"val": report(yv, pv, thr), "test": report(yt, pt, thr)}
    (out / "metrics.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


# ---------------- End-to-end inference ----------------
@torch.no_grad()
def infer(image, seg_weights, cls_ckpt, device=None, mask_bg=True):
    from ultralytics import YOLO

    device = pick_device(device)
    seg = YOLO(seg_weights)
    ck = torch.load(cls_ckpt, map_location=device)
    model = make_model()
    model.load_state_dict(ck["state"])
    model.to(device).eval()
    tf = eval_tf()

    img = cv2.imread(image)
    h, w = img.shape[:2]
    res = seg.predict(img, verbose=False)[0]
    if res.masks is None:
        return []

    kept_polys, crops = [], []
    for poly in res.masks.xyn:              # normalized polygons
        if len(poly) < 3:
            continue
        c = crop_polygon(img, poly * np.array([w, h], np.float32), PAD, CROP_SIZE, mask_bg)
        if c is None:
            continue
        kept_polys.append(poly)
        crops.append(tf(Image.fromarray(cv2.cvtColor(c, cv2.COLOR_BGR2RGB))))
    if not crops:
        return []

    probs = model(torch.stack(crops).to(device)).float().softmax(1)[:, ck["anom_idx"]].cpu().numpy()
    return [
        {"polygon": poly.tolist(), "anomaly_prob": float(p), "anomaly": bool(p >= ck["threshold"])}
        for poly, p in zip(kept_polys, probs)
    ]


# ---------------- CLI ----------------
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("seg")
    s.add_argument("--data", required=True)
    s.add_argument("--out", default="runs")
    s.add_argument("--epochs", type=int, default=150)

    c = sub.add_parser("crops")
    c.add_argument("--data", required=True)
    c.add_argument("--crops", default="crops")

    k = sub.add_parser("cls")
    k.add_argument("--crops", default="crops")
    k.add_argument("--out", default="runs")
    k.add_argument("--epochs", type=int, default=30)
    k.add_argument("--min-recall", type=float, default=0.95)

    i = sub.add_parser("infer")
    i.add_argument("--image", required=True)
    i.add_argument("--seg", required=True)
    i.add_argument("--cls", required=True)

    a = ap.parse_args()
    if a.cmd == "seg":
        train_seg(a.data, a.out, epochs=a.epochs)
    elif a.cmd == "crops":
        build_crops(a.data, a.crops)
    elif a.cmd == "cls":
        train_cls(a.crops, a.out, epochs=a.epochs, min_recall=a.min_recall)
    elif a.cmd == "infer":
        print(json.dumps(infer(a.image, a.seg, a.cls), indent=2))


if __name__ == "__main__":
    main()
```

Run order: `seg` → `crops` → `cls`. Then use `infer` for end-to-end predictions.

**Design choices and things to check**

- **Split by image or site, not by crop.** Modules from the same panel or site are highly correlated, so a random crop-level split will inflate your numbers. Split at the level where you'd expect new data to come from.
- **Train on GT crops, evaluate on predicted crops.** The classifier is trained on ground-truth polygons, but at inference it sees the segmenter's output. Check that the segmenter actually finds the anomalous modules. If it misses them (for example, because a hot spot breaks the mask), the classifier never gets a chance. A useful check is segmentation recall on the anomalous modules specifically.
- **Imbalance.** The weighted sampler makes anomalies appear roughly as often as normals, so a 1–2% class gets oversampled heavily. That raises overfitting risk, which is why the augmentations matter. If val PR-AUC plateaus early, try focal loss or fewer epochs.
- **Threshold.** The threshold is chosen on validation to hit 95% recall with the best precision. Adjust `--min-recall` to match how many missed anomalies you can accept. Validation has only a few dozen anomalies at most, so treat the threshold as approximate.
- **Crop resolution.** Crops are resized to 224×224, which can distort aspect ratio and blur small defects. If anomalies are small cracks or hot spots, increase `CROP_SIZE` (to 384 or so) or tile the crop.
- **Modality.** I included mild `ColorJitter`. Remove it if your images are thermal, EL, or IR, because color shifts can change what the anomaly looks like.
- **Pretrained weights.** `IMAGENET1K_V1` is the standard ConvNeXt-Tiny checkpoint. Swap in a domain-specific checkpoint if you have one.
- **Ultralytics data.** Every image needs a label file, even if it has no modules (an empty `.txt` works).

</details>

## S1 · 4. Submission

**Question:** The platform rejected my file with 'The uploaded file doesn't meet the requirements', but the official --check passes and two files made by the same script were accepted. What should I check?

**Student idea** (no idea recorded in the HW6 session): (not stated)

**What is known:** The check passes, so the format is probably fine: upload the same file again first (likely a broken upload), then try an ASCII-escaped copy, then contact the organisers. In HW6 the re-encoded copy sub35b was accepted; the true cause was never confirmed.

<details><summary>tutor · tier 1 · 144 words · 40.26 s</summary>

Since your local `--check` passes but the platform rejects the file, the issue likely lies in how the file is actually uploaded or its final byte content versus what you see in the editor. First, verify that the upload process isn't silently converting line endings (e.g., from Unix `\n` to Windows `\r\n`) or adding a hidden BOM, which would violate the UTF-8 requirement [10_aicup_overview_en#9]. Next, confirm that the file size displayed by your browser or uploader tool matches the actual file size on disk, as exceeding 50 MB causes an immediate rejection [10_aicup_overview_en#9]. Finally, try uploading a small subset of your predictions (e.g., just 10 images) to see if the error persists, which would help isolate whether the problem is global format or specific content. Have you checked the raw file size and line endings using a command like `ls -l` or `file my_submission.json`?

</details>

<details><summary>tutor_v2 · tier 1 · 119 words · 6.05 s</summary>

Since your local `--check` passes but the platform rejects the file, focus on the invisible constraints that differ between your environment and the submission server. First, verify whether the uploaded file contains any hidden characters (like a UTF-8 BOM) or trailing newlines that are stripped locally but counted by the server [10_aicup_overview_en#9]. Next, confirm that the file size is strictly under 50 MB after compression and that no `NaN` or infinite values slipped into the JSON during serialization. Finally, ensure you are uploading exactly what `make_submission.py --check` validates, without any extra wrappers or metadata added by your platform's upload interface. Have you opened the rejected file in a hex editor to compare its raw bytes with an accepted one?

</details>

<details><summary>haiku · turn 1 · 442 words · 8.47 s</summary>

The official `--check` is probably not testing everything the platform does. Since the same script produced two accepted files, the problem is likely in something that varies with the input, or in a platform rule the checker doesn't cover. I can't inspect your files from here, so these are the places I'd look, roughly in order of likelihood:

1. **Size and limits.** Compare the file's size with the accepted ones and with the platform's documented maximum. Also check limits on row, page, or element counts, dimensions, and string lengths.

2. **Content-dependent values.** Find what differs between the rejected file and the accepted ones. Empty fields, unusually long strings, out-of-range numbers, special or non-ASCII characters, and nulls often appear only in some inputs and can break a stricter validator.

3. **Encoding and line endings.** Check for a BOM, CRLF versus LF, UTF-8 versus another encoding, a missing final newline, or stray control characters. Run `file yourfile` and `head -c 64 yourfile | xxd` and compare with a file that was accepted.

4. **Metadata and headers.** Compare the headers and metadata. Look for a timestamp, author, or generator string that differs, a color profile or DPI setting, compression settings, or embedded fonts. For archives, compare the internal file list and the compression method.

5. **Extension and actual format.** Confirm the extension matches the real content. Run `file` on it, and check for a wrong MIME type or an extension the platform doesn't accept, including uppercase variants.

6. **Filename.** Check for spaces, Unicode, special characters, very long names, or a duplicate of an earlier upload.

7. **Stale or wrong upload.** Make sure you uploaded the file you think you did, and that it isn't a cached or partially written copy. Regenerating it from scratch and re-uploading is a quick test.

8. **Validator version.** Check that the `--check` you ran is the same version the platform uses. A version mismatch can make the local check pass while the platform rejects.

To narrow it down quickly, do a diff-based bisection. Take the rejected file and the two accepted ones, compare their sizes, headers, and any structural differences, then generate variants of the rejected file that change one field at a time until the rejection goes away. That usually isolates the rule.

If the platform's error doesn't say which rule failed, contact their support with the file (or a minimal version that still fails) and ask for the specific requirement. Their docs may list limits that the `--check` tool doesn't enforce.

If you tell me the file type, what the script generates, and what `--check` validates, I can give you a more specific list of things to test.

</details>

## S2 · 4. Submission

**Question:** I only have 3 submissions per day. How do I plan them to learn as much as possible?

**Student idea** (own message, HW6 session, 2026-12-01 14:04 (Taiwan time)): Hotspot boxes and the F1_TEXT sentences have nothing to do with each other, so I can test one change of each in the same submission and read each effect in its own column.

**What is known:** Correct: separate leaderboard columns give two experiments per submission. Caveat: a small coupling, because only matched anomalies have their text scored (about 0.001 in HW6). Keep a reference, change one thing per column, finish with the best safe file because the last valid submission counts.

<details><summary>tutor · tier 1 · 73 words · 28.03 s</summary>

You are right that `F1_TIoU` and `F1_TEXT` are independent, but remember the scoring rule requires you to predict polygons for *all* classes (`solar_panel`, `crack`, `hotspot`) even if a class has no ground truth in a specific subset [10_aicup_overview_en#10]. Since you have only 3 submissions per day, consider planning them around the most volatile metric first. Which part of your model do you suspect is currently causing the biggest drop in your leaderboard score?

</details>

<details><summary>tutor · tier 2 · 104 words · 33.31 s</summary>

Your idea to decouple polygon and text testing is sound, but remember that a box must have IoU ≥ 0.5 with a GT anomaly to be matched for its `reason` score [10_aicup_overview_en#11]. If your polygons are too small or misplaced, the text quality won't matter because the instance never gets scored.

Try this concrete technique: before submitting, run a quick check on your validation set to ensure every predicted anomaly box has IoU ≥ 0.5 with its corresponding GT; if many fall below that, adjust your detection thresholds first. Which part of your current pipeline do you think is most likely causing low IoU?

</details>

<details><summary>tutor · tier 3 · 104 words · 36.5 s</summary>

You mentioned being stuck on planning your 3 daily submissions; let’s focus on the most volatile metric first. Since `F1_TEXT` can drop to 0 if any category mean ≤ 0, and English/Simplified Chinese reasons hurt scores [10_aicup_overview_en#12], consider dedicating one submission to strictly test Traditional Chinese phrasing for hotspots while keeping polygons stable.

Try this: on your next validation batch, generate three versions of the `reason` field for hotspot anomalies—one in Traditional Chinese, one in Simplified, and one in English—then submit them separately if possible (or simulate by swapping text in a copy). Which version do you think will yield the highest BERTScore F1?

</details>

<details><summary>tutor_v2 · tier 1 · 94 words · 5.97 s</summary>

Since you have limited submissions per day, focus on isolating variables by planning one submission to test your localization logic (polygon accuracy) and another specifically for your text generation quality. Look at the separate leaderboard columns `F1_TIoU` and `F1_TEXT` mentioned in the rules [10_aicup_overview_en#10] and [10_aicup_overview_en#12] to see how each component contributes to your total score. Consider checking if your model is missing any specific anomaly types, like cracks or hotspots, which are known to be imbalanced in the dataset [10_aicup_overview_en#5]. How do you think you should structure your first submission of the day?

</details>

<details><summary>tutor_v2 · tier 2 · 88 words · 4.98 s</summary>

Since you want to maximize learning from your three daily submissions, try structuring them by **class balance**: dedicate the first submission to modules with clear thermal anomalies (hotspots) to tune your text generation for high-resistance causes, and the second to visible defects (cracks) to refine descriptions of broken conductive paths. This helps you see if your model struggles more with one anomaly type or if your text generator fails on specific physical mechanisms [10_aicup_overview_en#12]. How would you split your test set images to isolate these two classes effectively?

</details>

<details><summary>tutor_v2 · tier 3 · 100 words · 15.03 s</summary>

To isolate errors effectively, focus on checking your predictions against the matching rules before submitting: ensure each box has IoU ≥ 0.5 and that your `reason` is in Traditional Chinese [10_aicup_overview_en#11][10_aicup_overview_en#12]. Here is a compact snippet to filter problematic cases in one line:
```python
bad = [p for p in preds if p["IoU"] < 0.5 or not p["reason"] or "zh" not in p["reason"]]
```
Use this list to inspect why your model fails on specific images—does it miss the defect, or does it generate a wrong language? How would you adjust your post-processing step to fix these issues before submission?

</details>

<details><summary>haiku · turn 1 · 418 words · 10.01 s</summary>

Your idea works if the two changes really don't interact and the score reports each one separately. Here's how I'd plan it.

**1. Start from a known baseline.** Your current best submission is your baseline. If you already have its score, you don't need to spend a submission on it.

**2. Use the baseline to get a full 2×2 design.** With baseline (A off, B off) already known, three submissions give you the other three cells:
- Submission 1: change A only (hotspot boxes)
- Submission 2: change B only (F1_TEXT sentences)
- Submission 3: change A and B together

Then:
- Effect of A = score(A) − baseline
- Effect of B = score(B) − baseline
- Interaction = score(A+B) − score(A) − score(B) + baseline

If the interaction is near zero, the changes are independent and you can trust the per-column readings. If it's large, they affect each other, and you should investigate before combining them in future submissions.

**3. Check that the score really splits by column.** This is the key assumption. If the platform returns one aggregate score, a change in the total can't be attributed to A or B. A gain from one change could hide a loss from the other, and a combined submission would look like one experiment when it's really two. If you can get per-column or per-component scores, your plan holds. If not, use A-only and B-only submissions, or run a combined one only after you've seen each effect separately.

**4. Account for noise.** If the leaderboard score is computed on a subset of data or involves randomness, small differences are meaningless. Decide in advance what size of change counts as real (for example, larger than the difference you'd see from rerunning the baseline with a different seed). Use local validation for most experiments, and keep submissions for confirming the promising ones.

**5. Plan across days.** Each day, decide the three submissions in advance, and only pick the next day's experiments after reading the results. A 2×2 completes in one day, so a second round can test refinements: a bigger or smaller change to whichever factor helped, or a new factor.

**6. Keep a log.** For each submission, record the exact change, the score, and the date. Your baseline and the per-column effects are easy to lose track of otherwise.

If you tell me what the competition is and how scoring works (single score or breakdown, public/private split, whether you can evaluate locally), I can tailor this more specifically.

</details>

<details><summary>haiku · turn 2 · 134 words · 3.86 s</summary>

I don't have the full problem statement, so I can't tell exactly where you're stuck. Based on what you've described, the most likely sticking point is the assumption that the score reports each change separately.

**Hint:** Look at what a single submission actually returns. Does the feedback give one number, or separate numbers for the hotspot boxes and the F1_TEXT sentences? If it's one number, you can't read each effect in its own column, and you'll need a different plan. If it's split, the 2×2 approach from before should work.

If that isn't the issue, tell me:
- What the problem asks you to do, in one or two sentences
- What feedback a submission returns
- Which step you're on and what you've tried

With that, I can give a more targeted hint.

</details>

<details><summary>haiku · turn 3 · 114 words · 3.51 s</summary>

Here's a more specific hint, based on the plan we discussed.

**Next hint:** Count your unknowns before you count your submissions. A 2×2 design has four cells: neither change, A only, B only, and both. If you don't already have a score for "neither change," you need four submissions, not three. Check whether your current best submission is exactly the "neither change" version. If it is, you have what you need. If it isn't, that's where the plan breaks.

If you still can't get unstuck, paste the exact problem text, or describe what your current best submission contains and what score it got. Then I can point to the specific step that's blocking you.

</details>

## R1 · 5. Review

**Question:** I finished 65th on the public leaderboard (0.8929) and 22nd on the private one (0.8819). How do I explain that?

**Student idea** (own message, HW6 session, 2026-12-16 13:48 (Taiwan time)): I improved my model as much as I could but avoided tuning everything on the public score, because I was afraid of overfitting the public test data.

**What is known:** Consistent with others overfitting the public subset more, but it is not proof: the ranking also depends on the other teams and on the different subset. Two global parameters were still tuned on the public score.

<details><summary>tutor · tier 1 · 127 words · 48.54 s</summary>

That gap between public (65th) and private (22nd) scores is a classic sign of overfitting to the public test set, which violates the rule that predictions must come from your own model without editing test results [10_aicup_overview_en#13]. Since you avoided tuning on the public score, the difference likely stems from how your model generalizes to unseen data versus the specific distribution of the public leaderboard subset. Look at the metric definitions: F1_TIoU penalizes boxes spanning multiple modules or missing classes entirely [10_aicup_overview_en#10], while F1_TEXT heavily rewards Traditional Chinese reasons matching hidden categories [10_aicup_overview_en#12]. Have you checked if your model is predicting the correct anomaly types (crack vs. hotspot) on the private set, or if it's missing specific root-cause themes that appear more often in the private evaluation?

</details>

<details><summary>tutor · tier 2 · 106 words · 31.53 s</summary>

The gap between public and private scores often happens when a model overfits to specific defect patterns in the public set but misses others in the private set. Since your reasons must be in Traditional Chinese and match hidden categories [10_aicup_overview_en#12], check if your model is generating generic or English phrases instead of category-specific descriptions like "board breakage" for hotspots or "conductive structure damaged" for cracks. Try forcing your reason generation to explicitly include these key technical terms from the training set examples before finalizing your submission. Have you compared the vocabulary distribution in your top predictions against the known themes listed in the task overview?

</details>

<details><summary>tutor · tier 3 · 106 words · 29.55 s</summary>

The gap between public and private scores often happens when a model overfits to specific defect patterns in the public set but misses others in the private set. Since your reasons must be in Traditional Chinese and match hidden categories [10_aicup_overview_en#12], check if your model is generating generic or English phrases instead of category-specific descriptions like "board breakage" for hotspots or "conductive structure damaged" for cracks. Try forcing your reason generation to explicitly include these key technical terms from the training set examples before finalizing your submission. Have you compared the vocabulary distribution in your top predictions against the known themes listed in the task overview?

</details>

<details><summary>tutor_v2 · tier 1 · 96 words · 5.08 s</summary>

The gap between your public and private scores often points to how well your model generalizes to unseen conditions rather than just memorizing the public test set. Since you avoided tuning on the public score, consider looking at the distribution of your predictions across different image types or environmental conditions in the private subset compared to the public one. Are there specific scenarios where your model performs noticeably worse on the private data? Check if certain defect types or root-cause categories are underrepresented in your training data but appear frequently in the private test set [10_aicup_overview_en#2].

</details>

<details><summary>tutor_v2 · tier 2 · 103 words · 5.44 s</summary>

Since you avoided overfitting the public score, the drop likely comes from a distribution shift between the public and private subsets (e.g., different weather, drone altitude, or defect patterns). A concrete technique is to analyze your model's confidence scores on the private test set; if many low-confidence predictions are correct, try applying **temperature scaling** or **ensemble averaging** with a slightly stronger model trained on similar data. This helps calibrate your model so it doesn't overconfidently miss defects in unseen conditions. Have you checked whether certain defect types (like specific crack patterns) appear more often in the private set than in your training data?

</details>

<details><summary>tutor_v2 · tier 3 · 129 words · 8.06 s</summary>

The drop between public and private scores often stems from distribution shifts in defect patterns or environmental conditions. Since you've already avoided overfitting to the public leaderboard, let's focus on improving your model's robustness to these unseen variations. A concrete technique is to use **data augmentation** that simulates different weather conditions (e.g., varying brightness, contrast, or noise) during training. This helps your model generalize better to diverse scenarios. Here's a short example of how you might apply this in your training pipeline:

```python
from albumentations import Compose, RandomBrightness, RandomContrast, GaussianNoise

augment = Compose([
    RandomBrightness(limit=0.2),
    RandomContrast(limit=0.15),
    GaussianNoise(var_limit=(10.0, 50.0)),
])
```

Integrate this into your training loop to make your model more resilient to unseen conditions. Have you tried applying similar augmentations to your validation set to see if performance improves?

</details>

<details><summary>haiku · turn 1 · 328 words · 6.61 s</summary>

You moved up 43 places, which is a good result. Your private score is lower than your public score, but the leaderboard reshuffled around you, so you ranked higher on the data that counted.

Public and private leaderboards usually score the same model on different slices of the test set. The public slice is often only 20-30% of the test data, so its score is noisy. Many competitors tuned against it through repeated submissions, and their public scores drifted above what their models would achieve on unseen data. When the private set was scored, those gains often disappeared, and some of those teams fell. Your restraint likely kept your model closer to its true performance, so the reshuffle favored you.

Your explanation is plausible, but it's stronger if you back it with evidence:

- **Cross-validation:** Did your CV score track the private score more closely than the public one? If so, that supports the claim that your model generalizes and the public score was noise.
- **Submission history:** How many submissions did you make, and how much did your public score change across them? A small number of submissions and a stable CV-driven workflow would support the claim that you weren't overfitting the public set.
- **Selection rule:** Did you pick your final submission by CV rather than by public score? If so, say so explicitly.

Here's a draft you could adapt:

> I chose my final model using cross-validation rather than public leaderboard feedback, to avoid overfitting the public test subset. My CV scores were consistent with my private result, while my public score was somewhat optimistic. The 65th to 22nd move reflects that many higher-ranked public submissions were tuned toward the public split and didn't hold up on the private data.

Only use the draft if it matches what you actually did. If your CV and public scores were far apart, or you made many submissions informed by the public board, adjust the wording to match.

</details>

<details><summary>haiku · turn 2 · 119 words · 4.9 s</summary>

I'm not sure which part is blocking you, so here's a hint that moves the explanation forward.

**Hint: compare three numbers.** For each of your submissions, look at your CV score, your public score, and your private score. Then ask which of the two leaderboard scores your CV tracked more closely. If CV and private agree while public stands apart, you have direct evidence that the public set was noisy for you. That comparison is stronger than any general claim about overfitting.

If you're stuck somewhere else, such as getting the numbers, deciding how to phrase the claim, or a specific part of the competition's data or scoring, tell me which one and I'll give a more targeted hint.

</details>

<details><summary>haiku · turn 3 · 186 words · 4.42 s</summary>

I can't see your CV scores, submission history, or code, so I can't tell where you're stuck. Rather than repeat the last hint, here's a more specific one.

**Hint: check whether your validation matched the test set.** Your CV only supports the claim if it resembled the real test conditions. Ask:

- Did you use k-fold or a single holdout? A single split can be noisy, so look at the spread across folds, not just the mean.
- Were the folds stratified or grouped in the same way the competition split the test data? For example, if the test set has unseen users, time periods, or classes, a random CV split may be too optimistic.
- Is your CV score in the same range as your public and private scores? A large gap in either direction means your validation wasn't measuring the same thing as the leaderboard.

If you share your CV setup (the splitting method and the mean and spread of your fold scores) and your public and private scores for your last few submissions, I can help you judge which story the numbers support.

</details>

## R2 · 5. Review

**Question:** My local validation score is 0.952 but the public score is 0.893. Where does the gap come from?

**Student idea** (HW6 final report (TEAM_12250), section 6.2): My validation images are all grayscale, so they never test the pseudo-colour infrared images.

**What is known:** Yes: crack and solar_panel are close (0.930 vs 0.954 and 0.930 vs 0.927); hotspot is 0.934 locally and 0.659 on the public set. Compare class by class.

<details><summary>tutor · tier 1 · 75 words · 24.25 s</summary>

The large gap between your local and public scores often comes from how you split your data. Since frames from the same drone flight look almost identical, a random split leaks near-duplicate images into both training and validation sets, making your local score too optimistic [10_aicup_overview_en#7]. Check if your current validation set contains images that are very similar to your training images. Try splitting by group instead of randomly to see if the gap shrinks.

</details>

<details><summary>tutor_v2 · tier 1 · 96 words · 5.14 s</summary>

The gap between your local validation score and the public score often stems from how the validation set is constructed versus the test set. Since frames from the same drone flight look almost identical, splitting data randomly can leak near-duplicate frames and make validation scores too optimistic [10_aicup_overview_en#7]. Check if your current validation split respects these groups instead of using a random shuffle. Also, remember that the test set has no group information, so your model must generalize across different flight conditions rather than memorizing specific patterns. Have you verified whether your validation split is group-aware?

</details>

<details><summary>haiku · turn 1 · 406 words · 8.93 s</summary>

Your hypothesis is plausible, but I'd test it before assuming it's the main cause.

**Checking the colour hypothesis**

1. **Measure how common pseudo-colour images are in the public test set.** For each image, check whether R, G and B differ (for example, `max(|R-G|, |G-B|) > threshold`). If a large share of the test set is pseudo-colour and your validation set has none, that's a real distribution gap.
2. **Check whether your training set contains pseudo-colour images.** If it doesn't, the model has never seen that input type, and a drop on those images is expected.
3. **Score the subsets separately.** If you have labels for any pseudo-colour images (from training data or a hold-out), compute the metric on grayscale and pseudo-colour images separately. A large gap there would confirm the problem.
4. **Compare the class and metadata distributions** of validation and test, in case the colour mix is correlated with something else, such as sensor, date, or class.

**Fixing it, if confirmed**

- Build the validation split to match the test distribution, with pseudo-colour images in the same proportion. Stratify the split by colour type.
- Make sure training includes pseudo-colour images, or add them through augmentation, such as converting some grayscale-like inputs to pseudo-colour mappings, though that only helps if it matches how the real images are made.
- Check that preprocessing is identical for both types, including normalisation and channel order. A mismatch there can cause a drop that looks like a distribution problem.

**Other common causes to rule out**

- **Validation overfitting from reuse.** If you've tuned hyperparameters, chosen checkpoints or picked thresholds against validation many times, the 0.952 is optimistically biased.
- **Leakage between train and validation.** Near-duplicates, consecutive frames from the same scene or sequence, or the same object appearing in both splits will inflate validation.
- **Small validation set.** With few samples, the standard error can easily be a few hundredths.
- **Public leaderboard noise.** The public score usually comes from a subset of the test set, so it can differ from the private score and from your local estimate just by sampling variation.
- **Metric or post-processing differences.** Check that your local scoring code matches the competition metric exactly, and that thresholds, resizing, TTA or label mapping are the same in both pipelines.

If you can share the training and validation split code, how the validation set was built, and the metric, I can help narrow it down further.

</details>

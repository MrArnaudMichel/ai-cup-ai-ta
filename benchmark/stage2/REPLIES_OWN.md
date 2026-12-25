# Full replies: AI TA (Qwen) and Claude Haiku

Automated replay, see report/report.pdf (Stage 2).

## P1 · 1. Task

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Mon F1_TEXT est à 0,92.]
j'ai un ami qui a eu un f1 text de 1 assez facilement donc essaie aussi d'améliorer ca

**Student idea** (HW6 session, 2026-12-01 13:34): (not stated)

**What is known:** BERTScore per cause category, harmonic mean; raw >= 0.70 gives 1.0. Copying training-set reasons gave 1.0 (sub31).

<details><summary>tutor_own · tier 1 · 77 words · 58.88 s</summary>

Since your F1_TEXT is already high but not perfect, let's focus on the text component first. Look at the task overview to confirm exactly which field must contain your Traditional Chinese explanation for each anomaly [10_aicup_overview_en#2]. Also, check if any of your predictions are missing a `reason` string entirely or using the wrong language, as these would drop your score significantly. Have you verified that every non-normal polygon in your submission file includes a valid Chinese reason?

</details>

<details><summary>haiku_own · turn 1 · 322 words · 8.61 s</summary>

Bonne nouvelle : 0,92 en F1_TEXT, c'est déjà très bon. Avec la pondération actuelle, passer à 1,0 ne rapporterait que 0,3 × 0,08 ≈ **+0,024** au score final. Le levier principal est probablement **F1_TIoU** (poids 0,7), donc si tu as de la marge de progression, c'est là qu'il faut regarder en priorité.

Pour t'aider concrètement sur F1_TEXT, j'ai besoin de quelques précisions, car je ne peux pas voir ton code ni tes fichiers ici :

1. **Que représente le « texte » dans la sortie ?** Un nom de classe de défaut, une description, une étiquette libre ?
2. **Quelles erreurs fais-tu ?** Une matrice de confusion sur ta validation dirait si ce sont des confusions entre classes proches, des problèmes de formatage (casse, accents, espaces, synonymes) ou des prédictions manquantes/en trop.
3. **Quel modèle ou quelle approche utilises-tu ?** Et comment le texte est-il généré (classification, règles, OCR, VLM) ?

Quelques pistes générales selon la réponse :
- **Normalisation des sorties** : mettre en minuscules, retirer la ponctuation et les espaces superflus, et mapper les synonymes vers les labels exacts du jeu de données.
- **Seuils de décision** : ajuster le seuil de confiance par classe sur la validation plutôt que d'utiliser un seuil global.
- **Pondération des classes** si certaines sont rares.
- **Test-time augmentation** ou petit ensemble de modèles pour stabiliser les prédictions ambiguës.

Un point de vigilance : si ton ami obtient un F1_TEXT de 1 « facilement », vérifie que ça vient d'un vrai gain de performance et non d'un écart entre ta validation et le jeu de test, ou d'une particularité du format de soumission. Un score parfait sur une tâche de détection est souvent suspect, et il vaut mieux comprendre pourquoi avant de chercher à l'égaler.

Si tu me donnes la description de la tâche, un extrait de ta sortie et ta matrice de confusion, je peux regarder plus précisément où se situent tes erreurs.

</details>

## P2 · 1. Task

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Les soumissions ferment le 4 décembre, il y a un classement public et un classement privé.]
Mias pourquoi je serais dans le clasement private ?

**Student idea** (HW6 session, 2026-12-01 15:58): (not stated)

**What is known:** The private ranking scores the last valid submission on another subset of the test images, for every team.

<details><summary>tutor_own · tier 1 · 59 words · 4.09 s</summary>

To understand why your results appear on the private leaderboard, you need to check which subset of test images is used for that specific ranking. Look at the evaluation kit documentation or the submission guidelines to see how the public and private subsets are defined [10_aicup_overview_en#2]. Have you reviewed the file that lists the split between these two leaderboards?

</details>

<details><summary>haiku_own · turn 1 · 288 words · 7.02 s</summary>

Le classement privé n'est pas réservé à certains participants. Dans ce type de compétition, il est généralement calculé pour **toutes les équipes qui ont soumis un résultat valide**. Le classement public, lui, ne sert qu'à suivre la progression pendant la compétition.

Le principe habituel est le suivant :

- **Classement public** : score calculé sur une partie cachée du jeu de test (souvent 20 à 50 %), visible pendant la compétition.
- **Classement privé** : score calculé sur l'autre partie du jeu de test, jamais visible avant la fin. C'est lui qui détermine le classement final.

Vous êtes donc dans le classement privé dès lors que vous avez soumis. Si vous ne le retrouvez pas, ou si votre score privé est très différent de votre score public, les causes les plus fréquentes sont :

1. **Aucune soumission sélectionnée comme finale** : certaines plateformes exigent de choisir explicitement la soumission à évaluer. Si ce n'est pas fait, c'est parfois la meilleure soumission publique qui est retenue, ou rien du tout.
2. **Format de soumission invalide** : une soumission rejetée au niveau privé (mauvais format, identifiants, nombre de lignes) peut ne pas apparaître.
3. **Équipe ou inscription incomplète** : l'équipe doit être bien enregistrée avant la date limite.
4. **Surapprentissage au public** : si vous avez beaucoup ajusté votre modèle sur le score public, votre score privé peut être nettement plus bas, ce qui est normal.

Je ne connais pas les règles précises d'AI CUP 2026, donc je vous conseille de vérifier sur la page officielle de la compétition ou dans le FAQ. Si vous me dites ce qui apparaît exactement (message d'erreur, score public, présence ou non dans le tableau privé), je peux vous aider à identifier le problème.

</details>

## P3 · 2. Data

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). TIoU_hotspot = 0,65, TIoU_crack = 0,95.]
essaye de faire des améliorations drastiques avec d'autres datasets editions d'images plus de res ou ce qu'il faut pour améliorer notamment les hotspot

**Student idea** (HW6 session, 2026-12-01 14:06): (not stated)

**What is known:** External data 0.6509 vs 0.6544, synthetic hotspots worse. The loss is on the 200 pseudo-colour test images.

<details><summary>tutor_own · tier 1 · 86 words · 4.81 s</summary>

You mentioned trying to improve your `hotspot` score by using different datasets or image edits. Before changing your data, check how your model currently handles the thermal cues for hotspots: are you comparing a module's temperature to its neighbours within the same image, or relying on absolute brightness? Look at the definition of a hotspot in the evaluation rules [10_aicup_overview_en#14] and see if your current approach aligns with that. Have you inspected whether some test IR images use a different colour palette than your training data?

</details>

<details><summary>haiku_own · turn 1 · 763 words · 16.49 s</summary>

Je ne peux pas lire ni modifier vos fichiers ni lancer de code dans votre environnement. Je peux en revanche proposer un plan concret, classé par impact probable sur les hotspots (TIoU = 0,65, le point faible). Si vous me donnez votre script d'entraînement, votre config et le format de vos annotations, je pourrai les adapter.

## 1. Diagnostic d'abord

Avant d'ajouter des données, vérifiez où sont les pertes :
- **Recall ou précision ?** Si les hotspots sont souvent manqués, c'est un problème de résolution ou de données. Si les boîtes sont présentes mais mal ajustées, c'est un problème de localisation (annotation, perte, post-traitement).
- **Taille des hotspots** : la plupart sont-ils petits (moins de 32 px) ? Si oui, la résolution d'entrée est le premier levier.
- **Cohérence des annotations** : les hotspots sont flous, et leurs bords thermiques sont ambigus. Un TIoU faible peut venir de boîtes annotées de façon incohérente. Un petit audit (50 images, deux annotateurs) peut révéler un plafond de qualité.

## 2. Résolution et découpage (gain le plus probable)

- **Entraînement et inférence à plus haute résolution** : `imgsz=1280` ou plus, au lieu de 640.
- **Découpage en tuiles (SAHI-style)** : entraînez et inférez sur des tuiles de 640 avec recouvrement de 20 %, puis refusionnez les prédictions avec NMS ou WBF. C'est très efficace pour les petits objets.
- **Ajouter une tête P2** (stride 4) si vous utilisez YOLOv8/11 : la détection des petits objets s'améliore nettement.

```python
# Ultralytics : entraînement à plus haute résolution
model.train(data="pv.yaml", imgsz=1280, epochs=150, batch=8,
            cos_lr=True, close_mosaic=15, multi_scale=True)
```

## 3. Datasets externes (vérifier la licence et les règles du challenge)

Vérifiez d'abord que l'organisateur autorise les données externes. Ensuite, cherchez des jeux avec **imagerie infrarouge (thermique)** et des annotations de hotspots :
- **Infrared Solar Modules** (Kaggle/Roboflow) : imagerie thermique de modules avec anomalies.
- **ELPV** (EL, cellules individuelles, défauts par cellule) : utile surtout pour pré-entraîner sur les fissures et la texture des cellules.
- **PVF-10, PV Multi-Defect et autres jeux Roboflow Universe** : vérifiez qu'ils contiennent des classes hotspot et que les boîtes sont comparables.

Pour un transfert efficace : pré-entraînez sur le jeu externe, puis affinez sur le jeu du challenge avec un learning rate plus faible. Mélangez les jeux avec un échantillonnage pondéré pour ne pas noyer les hotspots du challenge.

## 4. Augmentations ciblées sur les hotspots

- **Copy-paste** de hotspots : collez les instances de hotspot sur d'autres panneaux (rééquilibre les classes et augmente la diversité).
- **Sur-échantillonnage des images avec hotspots** : répétez-les 2 à 3 fois dans le dataloader.
- Photométrie thermique : variations de contraste, gamma, bruit gaussien léger. Évitez les flips verticaux si les panneaux ont une orientation physique.
- Mosaic et MixUp activés pendant l'entraînement, désactivés les 10 à 15 dernières époques (`close_mosaic`).

## 5. Fonction de perte et localisation (pour le TIoU)

- Passez à **CIoU/EIoU ou Focal-EIoU** si ce n'est pas déjà fait : elles pénalisent mieux le décalage de boîtes petites et peu contrastées.
- Augmentez le poids de la perte de régression pour la classe hotspot si votre framework le permet.
- Pour les hotspots, une **segmentation** (masque) puis conversion en boîte peut donner des bords plus stables qu'une régression directe.

## 6. Inférence et post-traitement

- **TTA** : flip horizontal, multi-échelles (ex. 1024, 1280, 1536), puis fusion par **WBF** (Weighted Boxes Fusion). Gain souvent significatif sur la localisation.
- **Seuils de confiance par classe** : optimisez-les séparément pour hotspot et crack sur un split de validation. Le F1 dépend fortement du seuil.
- **Ajustement de boîte** : testez un léger élargissement ou rétrécissement des boîtes hotspot sur la validation, puisque le TIoU est sensible à un biais systématique.

```python
from ensemble_boxes import weighted_boxes_fusion
boxes, scores, labels = weighted_boxes_fusion(
    [b1, b2, b3], [s1, s2, s3], [l1, l2, l3],
    iou_thr=0.55, skip_box_thr=0.01)
```

## 7. Ensemble et pseudo-labels

- **Ensemble de 2 à 3 modèles** (résolutions ou architectures différentes) fusionnés par WBF.
- **Pseudo-labels** sur les images de test non annotées, en gardant uniquement les prédictions à forte confiance, puis réentraînement.

## Ordre de priorité suggéré

1. Diagnostic taille et recall des hotspots (1 h).
2. Inférence et entraînement à 1280 ou tuilage (gain rapide).
3. TTA + WBF et seuils par classe (gain sans réentraînement).
4. Copy-paste et sur-échantillonnage hotspot.
5. Pré-entraînement sur données IR externes (si autorisé).
6. Ensemble et pseudo-labels en fin de parcours.

Si vous me donnez la taille moyenne des hotspots, le framework utilisé (YOLO, Detectron2, MMDet…) et votre config actuelle, je peux vous proposer des valeurs précises pour ces paramètres.

</details>

## P4 · 2. Data

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). ]
How can i increase my hotspot rate because it is 0.68

**Student idea** (HW8 app log session_20261214-133020, 2026-12-14 13:32): I ve 1.0 on text f1 setup another dataset and rotate some images etc

**What is known:** Diagnose the pseudo-colour test images first; another dataset did not help in HW6. Flips and rotations were already used.

<details><summary>tutor_own · tier 1 · 91 words · 5.38 s</summary>

To increase your hotspot detection rate, first check whether you are predicting hotspots on images that actually contain them. Look at your validation set and confirm how many ground-truth hotspots exist per image [10_aicup_overview_en#2]. Also verify if your model is outputting predictions for those specific modules or if they are being filtered out before scoring. Remember that only matched anomalies contribute to the text score, so ensure your polygons overlap the ground truth sufficiently [10_aicup_overview_en#11]. Have you compared the distribution of predicted hotspots against the ground-truth distribution across different flight conditions?

</details>

<details><summary>tutor_own · tier 2 · 96 words · 8.57 s</summary>

To improve your hotspot detection, try normalizing each module's temperature against the median of all modules in the same image instead of using a global threshold. This helps because thermal brightness shifts across flights; relative differences isolate true hotspots that stand out from their neighbors, ensuring you don't miss anomalies due to varying flight conditions [10_aicup_overview_en#2]. Remember that only matched predictions (IoU ≥ 0.5) contribute to your text score, so accurate localization is critical before writing the reason [10_aicup_overview_en#11]. Have you checked whether your model outputs polygons for those specific high-temperature modules on your validation set?

</details>

<details><summary>tutor_own · tier 3 · 141 words · 7.97 s</summary>

Since your hotspot rate is low, you might be predicting polygons for modules that don't actually have hotspots, or missing them entirely. To fix this, try normalizing each module's temperature against the median of all modules in the same image so only truly hot modules stand out relative to their neighbors. Here is a short example of how to compute that relative feature:

```python
import numpy as np
means = np.array([crop.mean() for crop in module_crops])  # one value per module
rel = (means - np.median(means)) / (means.std() + 1e-6)   # relative to the same image
```

Plot `rel` for normal vs hotspot modules on your validation images. Do the two classes separate better than with the raw mean? Also, ensure you only write a Traditional Chinese `reason` for matched hotspots, as English or Simplified Chinese will hurt your text score [10_aicup_overview_en#12].

</details>

<details><summary>haiku_own · turn 1 · 568 words · 13.12 s</summary>

Un F1 de 0,68 sur les hotspots peut venir de deux sources : des **boîtes mal localisées** (le TIoU n'est pas atteint) ou des **erreurs de classe / détections manquées ou fausses**. Commence par les distinguer, sinon tu risques d'optimiser la mauvaise chose.

## 1. Diagnostiquer avant d'agir

- Sur la validation, compte pour les hotspots : vrais positifs, faux positifs, faux négatifs.
- Regarde la distribution des IoU des prédictions correctes : si beaucoup sont juste sous le seuil, c'est un problème de **localisation**.
- Vérifie la taille des hotspots : s'ils sont petits, la résolution d'entrée est le principal goulot d'étranglement.
- Regarde quelques erreurs à l'œil. Souvent les annotations sont ambiguës (où commence et où finit le hotspot ?), et il vaut mieux harmoniser ton interprétation avec les annotations.

## 2. Améliorer la localisation (TIoU)

- **Augmente la résolution d'entrée** (imgsz plus grand) ou utilise du **tiling** (type SAHI) pour les petits objets.
- **Ajuste le seuil de confiance et le NMS par classe** : optimise-les sur la validation pour maximiser le F1 des hotspots, pas la mAP globale.
- **TTA** (flips, multi-échelles) puis **Weighted Boxes Fusion** : c'est très efficace pour affiner les boîtes.
- **Ensemble** de plusieurs modèles ou seeds avec WBF.
- Si tu entraînes toi-même la régression, des pertes type CIoU/GIoU/DIoU aident.

## 3. Ton idée : données et augmentation

Oui, c'est la bonne piste, avec quelques précautions :

- **Rotations** : pour des panneaux, c'est pertinent, mais attention aux boîtes. Une rotation arbitraire agrandit la boîte englobante, donc le label devient imprécis. Privilégie les rotations de 90°, les flips (exacts), ou utilise des polygones / recalcule proprement les boîtes.
- **Sur-échantillonnage de la classe hotspot** : copy-paste de hotspots sur d'autres images, ou simplement répéter les images qui en contiennent.
- **Augmentations d'échelle** (scale jitter, mosaic) pour rendre le modèle robuste aux petites tailles.
- **Évite les jitters de couleur trop forts** si les images sont thermiques ou EL : ils peuvent effacer le signal des hotspots.
- **Autres datasets** : vérifie d'abord que le règlement autorise les données externes. Ensuite, contrôle que la convention d'annotation est la même. Un dataset annoté différemment peut dégrader les boîtes, même s'il contient plus d'exemples. Un bon compromis est le **pré-entraînement** sur le dataset externe puis un fine-tuning sur le dataset de la compétition.

## 4. Attention au piège de la validation

Si tu ajoutes des versions augmentées ou rotées de la même image, **ne mets jamais une version dans le train et une autre dans la validation**. Tu obtiendras un score gonflé qui ne se reproduira pas sur le test. Fais le split avant toute augmentation, idéalement par image source (ou par panneau/site si tu as ces métadonnées).

## Priorité suggérée

1. Analyse FP/FN et IoU pour savoir si c'est de la localisation ou de la détection.
2. Augmentation ciblée sur les hotspots + résolution / tiling.
3. Tuning des seuils sur la validation, puis TTA + WBF.
4. Datasets externes seulement si les règles le permettent et si les annotations sont compatibles.

Comme le score pondère le TIoU à 0,7, chaque point de F1 gagné sur les hotspots compte beaucoup plus que le F1 texte, déjà à 1,0. Si tu veux, dis-moi le modèle utilisé (YOLO, DETR, autre), la taille moyenne des hotspots et le type d'images (RGB, thermique, EL), et je peux proposer une config ou un pipeline plus précis.

</details>

<details><summary>haiku_own · turn 2 · 212 words · 7.82 s</summary>

Here's a more specific next step. Since I don't know your exact setup, I'll give you a test rather than a fix.

**Hint: find out whether the 0.68 is a localization problem or a detection problem.**

1. Compute hotspot F1 at several IoU thresholds (for example 0.1, 0.3, 0.5) using your validation predictions, and compare with the TIoU threshold the competition uses.
   - If F1 rises a lot at lower IoU, your boxes are roughly in the right place but not tight enough. Work on box regression, resolution, and annotation consistency.
   - If F1 barely changes, the model is missing hotspots or inventing them. Work on recall, class balance, and the confidence threshold.

2. Sweep the hotspot confidence threshold (for example 0.05 to 0.7 in steps of 0.05) and plot F1 against threshold. If the best point is far from your default, you can get a free gain without retraining.

3. Count the hotspot instances per image and their sizes in train and validation. If most hotspots are very small, input resolution or tiling is the lever to pull next.

What do you get for the IoU sweep? If you share those numbers (and the model you're using), I can tell you which branch you're on and suggest the next concrete change.

</details>

<details><summary>haiku_own · turn 3 · 261 words · 5.61 s</summary>

Next hint: **check whether your predictions are being penalized by duplicates or by the matching rule, not by the model itself.**

1. **Duplicate boxes.** Count how many predicted hotspot boxes overlap each ground-truth hotspot with IoU above your threshold. If many do, you have several boxes per object. Extra boxes count as false positives, so tighten NMS for the hotspot class (lower IoU threshold for suppression) and check the output for near-identical boxes.

2. **Matching rule.** Re-read the exact definition of TIoU in the competition rules and check how your evaluation script matches predictions to ground truth. Usually it's one-to-one, greedy by confidence. If your local script matches differently (for example, many-to-one, or by class-agnostic overlap), your local 0.68 may not reflect the real score. Also check whether the metric uses a text-based step (since text F1 is 1.0, the text pairing may be the part that's correct).

3. **Coordinate format.** Confirm that your submitted boxes use the exact format the evaluator expects (xyxy vs xywh, normalized vs pixel, origin). A systematic offset or scale error makes IoU low everywhere, and it looks exactly like a "localization problem."

Run a quick check: take 20 validation images, plot predicted and ground-truth hotspot boxes on top of each other, and look at them. A consistent shift or scale points to a format bug. Many small duplicates point to NMS. If the boxes look right but still don't match, the issue is the model.

Send me what you see in those plots, or your evaluation script's matching logic, and I'll narrow it down further.

</details>

## P5 · 3. Modeling

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Score public 0,868 : TIoU_crack 0,954, TIoU_solar_panel 0,927, F1_TEXT 0,92, TIoU_hotspot 0,654.]
comment améliorer le model pour atteindre un bon 90+

**Student idea** (HW6 session, 2026-11-29 15:36): (not stated)

**What is known:** Hotspots are the main lever (about 0.76 needed for 0.90), then text. Text reached 1.0; the final public score was 0.8929.

<details><summary>tutor_own · tier 1 · 60 words · 3.89 s</summary>

To improve your score towards 90+, start by examining which specific classes are limiting your performance. Look at your current leaderboard details to see if `TIoU_hotspot` is the main bottleneck compared to your strong `crack` and `solar_panel` results. Consider reviewing the images where your model missed hotspots or produced false positives to understand what visual patterns it might be missing.

</details>

<details><summary>tutor_own · tier 2 · 83 words · 5.15 s</summary>

Since your `TIoU_hotspot` is significantly lower than the others, focus on improving the localization of thermal anomalies first. A concrete technique is to use a two-stage detection: first identify candidate regions with high thermal variance or temperature difference from neighbors, then refine them into polygons using non-maximum suppression (NMS). This helps avoid predicting boxes that span multiple modules, which would penalize your precision score [10_aicup_overview_en#10]. Try applying this on a validation subset and check if the matched IoU improves before finalizing your reasons.

</details>

<details><summary>tutor_own · tier 3 · 145 words · 9.22 s</summary>

Since your `TIoU_hotspot` is low, ensure your model predicts polygons covering the **entire module**, not just the hot spot itself. A common mistake is boxing only the defect area, which results in an IoU < 0.5 and prevents your text score from being calculated [10_aicup_overview_en#15].

Here is a key step to enforce full-module prediction using a segmentation mask:
```python
# Assume 'mask' is your binary segmentation output for the current image
# Ensure the mask covers the whole module, not just the defect region
full_module_mask = (mask > 0.5).astype(np.uint8)

# Optionally dilate slightly to ensure full coverage if edges are thin
kernel = np.ones((3,3),np.uint8)
dilated_mask = cv2.dilate(full_module_mask, kernel, iterations=1)

# Convert back to polygon format for submission
polys = cv2.findContours(dilated_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
```
Check if your model's output polygons now encompass the whole module area. Does this change your IoU calculation on the validation set?

</details>

<details><summary>haiku_own · turn 1 · 643 words · 13.32 s</summary>

Pour atteindre 90+, le levier principal est le **hotspot** (TIoU 0,654). Les deux autres classes sont déjà bonnes.

## 1. Où se trouve le gain

Ton score est cohérent avec une moyenne simple des trois TIoU : `0,7 × (0,954 + 0,927 + 0,654)/3 + 0,3 × 0,92 ≈ 0,868`.

Pour atteindre 90 :
- **Si F1_TEXT reste à 0,92** : il faut un F1_TIoU moyen d'environ 0,891, donc un hotspot à **~0,79** (+0,14).
- **Si F1_TEXT passe à 0,95** : il suffit d'un hotspot à **~0,76**.

Améliorer le hotspot de 0,65 à 0,78 vaut plus que tout gain marginal sur crack ou panel.

## 2. Pourquoi le hotspot est faible (hypothèses à vérifier)

- **Petits objets** : les hotspots sont souvent de petites zones, et une résolution d'entrée trop basse les fait disparaître.
- **Déséquilibre de classes** : probablement beaucoup moins d'instances que crack ou panel.
- **Ambiguïté visuelle** : un hotspot ressemble parfois à une réflexion, une ombre ou une cellule sale.
- **Bords et IoU** : les boîtes sont difficiles à caler précisément sur des zones floues, ce qui pénalise le TIoU.
- **Qualité d'annotation** : les hotspots sont souvent mal annotés, de façon incohérente.

Commence par analyser les erreurs : FN (manqués), FP (fausses alarmes) ou mauvaise localisation (IoU faible). Le remède n'est pas le même selon le cas.

## 3. Actions concrètes, par priorité

**a. Seuil de confiance par classe (gain rapide, souvent +0,02 à +0,05)**
Le seuil par défaut (0,25 ou 0,001 selon les outils) n'est pas optimal pour F1. Cherche pour le hotspot le seuil qui maximise le F1 sur la validation, généralement plus bas que pour les autres classes.

**b. Résolution et tiling**
- Entraîne et infère à plus haute résolution (ex. 1024 ou 1280 au lieu de 640).
- Découpe les images en tuiles avec chevauchement (type SAHI) pour les petits objets, puis fusionne les détections avec NMS.

**c. Rééquilibrage des données**
- Suréchantillonne les images contenant des hotspots.
- Utilise le **copy-paste augmentation** : colle des hotspots annotés sur d'autres panneaux.
- Pondère la loss pour la classe hotspot si ton framework le permet.

**d. Augmentations adaptées**
Flips, rotations de 90°, variations de luminosité et de contraste. Évite le recadrage agressif qui peut couper les hotspots.

**e. Modèle et entraînement**
- Passe à une taille de modèle supérieure (ex. YOLO m/l/x, ou un modèle plus récent).
- Entraîne plus longtemps avec un scheduler cosine et de la mixed precision.
- Fais un fine-tuning à partir de poids pré-entraînés sur un dataset proche (thermique ou industriel si disponible).

**f. Inférence améliorée**
- **TTA** (test-time augmentation) : flips et multi-échelles, puis fusion via WBF (Weighted Boxes Fusion), en privilégiant WBF à NMS pour un meilleur TIoU.
- **Ensemble** de 2 à 3 modèles avec WBF, souvent +0,01 à +0,03 de F1.

**g. Nettoyage des annotations**
Relis les hotspots de la validation et du train. Des incohérences de labellisation plafonnent le score quoi qu'on fasse côté modèle.

**h. Validation fiable**
Assure-toi que ta validation locale reflète le score public (même métrique TIoU, même découpage). Sinon tu optimises dans le vide.

## 4. F1_TEXT (0,92)

Si ce composant repose sur la détection ou la lecture de texte, les mêmes pistes s'appliquent : résolution plus haute, seuils ajustés, et post-traitement de cohérence (ex. formats attendus). Un passage à 0,95 réduit fortement la barre pour le hotspot.

## 5. Ordre recommandé

1. Analyse des erreurs hotspot (FN/FP/IoU).
2. Réglage des seuils par classe.
3. Résolution plus haute ou tiling.
4. Rééquilibrage et copy-paste.
5. TTA + WBF, puis ensemble.

---

Pour être plus précis, dis-moi : quel modèle et quel framework tu utilises (YOLO, RT-DETR, Detectron2…), la taille du dataset et le nombre d'instances par classe, et ce que mesure exactement TIoU et F1_TEXT dans le sujet. Avec ça je peux te proposer des réglages concrets ou du code.

</details>

<details><summary>haiku_own · turn 2 · 179 words · 4.4 s</summary>

Here's the next hint: **find out which kind of hotspot error dominates before changing anything else.**

Run your validation set and split the hotspot results into three buckets:

1. **Missed detections (FN):** the model never predicts the hotspot.
2. **False positives (FP):** the model predicts hotspots where there are none.
3. **Poor localization:** the model finds the hotspot, but the box IoU is below the matching threshold.

Then look at the numbers:

- **Mostly FN:** lower the hotspot confidence threshold, raise the input resolution, or tile the images.
- **Mostly FP:** raise the hotspot threshold, and check whether reflections or dirty cells are being labeled as hotspots.
- **Mostly poor IoU:** the boxes are roughly right but misaligned. Look at annotation consistency for hotspot boxes, and try WBF instead of NMS.

Sweep the hotspot threshold on validation and plot precision and recall against it. The point where F1 peaks is your operating point, and it often gives a quick gain before you retrain anything.

If you tell me which bucket dominates, I can give you the next specific step.

</details>

<details><summary>haiku_own · turn 3 · 146 words · 4.1 s</summary>

Next hint: **change the training data, not the inference settings.** Threshold tuning and TTA have limited upside. If hotspots are underrepresented, the model never learns their features well enough.

Try **oversampling the images that contain hotspots**. Duplicate them 2x to 4x in each epoch, or use a weighted sampler so each batch has a reasonable share of hotspot examples. This is usually the fastest training-side change.

Then check the result on validation. If hotspot recall goes up but precision drops, you've shifted the balance too far, so reduce the oversampling factor. If neither moves, the problem is probably resolution or annotation quality, not class balance.

If you haven't yet split the hotspot errors into FN, FP, and poor IoU, do that first. It tells you whether this hint applies to your case. Share those three counts and I'll give you the next hint based on them.

</details>

## P6 · 3. Modeling

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). TIoU_hotspot = 0,654.]
Es ce que on peut essyer de pousser la R&D plus loin et pas juste augmebter un peu car on sait que ca fait mieux ou pas mais d'essayer de grandes avances pour les hotspot et ensuite on affine

**Student idea** (HW6 session, 2026-11-29 16:06): (not stated)

**What is known:** Reasonable if each idea is tested alone. Synthetic data, external data and multi-view gave no gain afterwards.

<details><summary>tutor_own · tier 1 · 94 words · 5.2 s</summary>

You are asking whether you can push your model for larger improvements on hotspots rather than just small tweaks. First, identify which specific aspect of the hotspot detection is limiting your current score: is it missing detections, false alarms, or inaccurate polygon shapes? Look at your validation images where the model fails and compare them with successful ones to see if there is a consistent visual pattern or environmental condition (e.g., image brightness, module orientation) that differs [10_aicup_overview_en#14]. Once you pinpoint the main failure mode, focus your next experiments on addressing that specific issue.

</details>

<details><summary>haiku_own · turn 1 · 686 words · 15.16 s</summary>

Oui, et c'est la bonne stratégie : à 0,654, des réglages fins ne feront probablement gagner que quelques points. Pour un gain important, il faut d'abord comprendre *pourquoi* on perd, puis tester plusieurs paris structurels en parallèle, et seulement ensuite affiner le meilleur.

## 1. Diagnostiquer avant de parier (1 à 2 jours)

Sans ça, on risque de faire de la R&D dans le mauvais sens. Il faut décomposer l'erreur du TIoU :

- **Détection ou localisation ?** Compter séparément les faux négatifs (hotspot manqué), les faux positifs, et les vrais positifs avec un IoU faible. Si les FN dominent, c'est un problème de recall ou de petits objets. Si ce sont les IoU faibles, c'est un problème de géométrie ou de frontières.
- **Taille des hotspots :** tracer le TIoU en fonction de la surface. Les petits hotspots sont souvent la première source de perte.
- **Sensibilité au seuil :** regarder la courbe F1 selon le seuil de confiance et le seuil d'IoU. Un écart énorme entre les deux suggère un problème de calibration.
- **Qualité des annotations :** vérifier un échantillon d'erreurs à l'œil. Le bruit d'étiquetage peut plafonner le score, et là un modèle plus gros ne servira à rien.
- **Décomposition temporelle** (si le TIoU est temporel) : séparer les erreurs de début, de fin et d'existence d'un hotspot.

## 2. Paris structurels à tester en parallèle

Chaque piste doit être évaluée sur un sous-ensemble de validation avec un protocole court, pour comparer rapidement.

**A. Résolution et petits objets**
- Découpage en tuiles avec chevauchement (type SAHI) pour l'entraînement et l'inférence.
- Architecture multi-échelle avec fusion de features haute résolution (FPN/PAN étendu, ou P2 explicite).

**B. Changer la tête de prédiction**
- Passer d'un détecteur de boîtes à une segmentation des hotspots, puis dériver la boîte. Gain possible sur les formes irrégulières.
- Tête par cellule : les panneaux ont une grille régulière, donc un prior fort. On prédit par cellule plutôt que de chercher partout.

**C. Fonction de perte alignée sur la métrique**
- Remplacer L1/IoU classique par GIoU, DIoU ou une distance de Wasserstein entre gaussiennes, bien plus stable pour les petits objets.
- Score de confiance conscient de l'IoU (type IoU-aware ou Varifocal) pour que le seuil optimal soit cohérent avec le TIoU.

**D. Pré-entraînement et modèles de fondation**
- Backbone pré-entraîné en auto-supervisé (DINOv2 ou équivalent) puis adapté au domaine.
- Si les images sont thermiques ou EL, pré-entraîner sur tout le matériel non annoté disponible.
- SAM 2 pour raffiner les contours à partir des boîtes prédites, à tester en post-traitement.

**E. Données synthétiques et rareté**
- Copy-paste de hotspots sur des panneaux sains, avec variations de taille et d'intensité.
- Augmentations physiquement plausibles (gradients thermiques, bruit de capteur) plutôt que génériques.

**F. Contexte temporel ou multi-vues** (si applicable)
- Modèle vidéo ou lissage temporel des prédictions image par image.

## 3. Méthode pour aller vite

- Un **proxy d'expérience** : entraînement court, sous-ensemble, même split de validation que l'évaluation finale. Chaque piste doit tenir en quelques heures.
- Une **matrice d'ablation** : une seule variable changée à la fois, sauf pour les combinaisons prometteuses.
- Un **critère de passage** : par exemple, ne garder qu'une piste qui gagne au moins 3 à 5 points de TIoU sur le proxy.
- Ensuite seulement : **affinage** (ensembles, TTA, WBF, réglage des seuils, pseudo-labels prudents sur le test).

## 4. Ce qui pèse le plus dans le score

Avec 0,7 pour le TIoU et 0,3 pour le F1_TEXT, le hotspot domine. Un gain de 5 points de TIoU vaut plus que 10 points sur la partie texte. Ça justifie de concentrer les paris sur la localisation.

---

Pour cibler les pistes, j'ai besoin de quelques précisions :
1. Les données sont-elles des images fixes ou des vidéos ? Le TIoU est-il spatial ou temporel ?
2. Quel modèle utilisez-vous actuellement (famille, taille) ?
3. Quelle est la taille typique des hotspots par rapport à l'image ?
4. Avez-vous déjà l'analyse d'erreurs (FN, FP, IoU faibles) ?

Avec ces éléments, je peux proposer un plan d'expériences précis avec des priorités.

</details>

## P7 · 4. Submission

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Le --check officiel passe, et deux fichiers faits par le même script ont été acceptés.]
sub35.json：The uploaded file doesn't meet the requirements. Please check your file again. If you still have issues, please contact the AIdea management team.！

**Student idea** (HW6 session, 2026-12-02 00:29): (not stated)

**What is known:** Upload again, then try an ASCII-escaped copy, then contact the organisers. The re-encoded copy was accepted; cause not confirmed.

<details><summary>tutor_own · tier 1 · 115 words · 12.04 s</summary>

Since your submission passed the local `--check` but was rejected by the system, the issue likely lies in how the evaluation script interprets your file format or content against the specific rules. First, verify that every anomaly polygon you submitted is strictly labeled as either `solar_panel`, `crack`, or `hotspot` according to the modality rules [10_aicup_overview_en#14]. Next, ensure that each entry includes a non-empty Traditional Chinese `reason` field, as missing text causes the score to drop significantly [10_aicup_overview_en#1]. Finally, double-check that your file structure matches the expected submission format described in the evaluation kit without any extra fields or formatting errors. Have you compared your rejected file line-by-line with a previously accepted submission to spot differences?

</details>

<details><summary>haiku_own · turn 1 · 454 words · 10.15 s</summary>

Je ne peux pas ouvrir ni exécuter de fichier ici, donc je ne peux pas identifier le problème directement. Le `--check` valide surtout le schéma, alors que le serveur AIdea applique souvent des contraintes supplémentaires. Voici les causes les plus fréquentes quand un fichier passe le check local mais est refusé à l'upload :

- **Couverture des images** : le serveur attend peut-être une entrée pour chaque image du jeu de test, ou refuse des `image_id` absents de la liste officielle.
- **Valeurs non finies** : `NaN`, `Infinity` ou `-0` produits par un calcul de bbox ou de score. Python's `json` les écrit sans erreur, mais le serveur les rejette.
- **Types** : `category_id` ou `image_id` en `float` (`3.0`) au lieu d'entier, ou en chaîne.
- **Bboxes** : coordonnées négatives, largeur ou hauteur nulle, ou valeurs dépassant les dimensions de l'image.
- **Scores** : hors de [0, 1], ou écrits avec trop de décimales si le serveur a une limite.
- **Encodage** : BOM UTF-8 au début du fichier, ou fin de fichier inattendue.
- **Taille ou quota** : fichier trop gros, ou nombre de soumissions journalier atteint (le message peut alors être générique).

Pour comparer `sub35.json` à un fichier accepté, vous pouvez lancer ce script (avec `-I`, comme recommandé pour des fichiers non fiables) :

```python
# inspect_sub.py  (à placer hors du dossier des soumissions)
import json, math, sys
from collections import Counter

def summarize(path):
    raw = open(path, "rb").read()
    print(f"== {path}")
    print("  taille (octets):", len(raw))
    print("  BOM UTF-8:", raw.startswith(b"\xef\xbb\xbf"))
    print("  CRLF:", b"\r\n" in raw)
    data = json.loads(raw.decode("utf-8-sig"))
    print("  type racine:", type(data).__name__)

    items = data if isinstance(data, list) else next(
        (v for v in data.values() if isinstance(v, list)), [])
    print("  nombre d'entrées:", len(items))
    if not items:
        return
    print("  clés:", Counter(tuple(sorted(i.keys())) for i in items).most_common(3))

    types = Counter()
    nonfinite = 0
    neg = 0
    for i in items:
        for k, v in i.items():
            types[(k, type(v).__name__)] += 1
            if isinstance(v, float) and not math.isfinite(v):
                nonfinite += 1
            if k == "bbox" and isinstance(v, list) and any(
                    isinstance(x, (int, float)) and x < 0 for x in v):
                neg += 1
    print("  types par champ:", dict(types))
    print("  valeurs non finies:", nonfinite)
    print("  bboxes avec coordonnée négative:", neg)
    ids = [i.get("image_id") for i in items]
    print("  image_id uniques:", len(set(ids)))

for p in sys.argv[1:]:
    summarize(p)
```

Lancez-le comme ceci :

```
python3 -I /chemin/vers/inspect_sub.py sub35.json fichier_accepte.json
```

Si vous me donnez la sortie, ainsi que les 3 à 5 premières entrées de `sub35.json` et d'un fichier accepté (ou les lignes d'en-tête si le fichier est gros), je pourrai repérer la différence. Dites-moi aussi si le script génère les scores et les bboxes à partir d'un calcul : c'est souvent là que se glisse un `NaN` ou un type inattendu.

</details>

## P8 · 4. Submission

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). J'ai 3 soumissions par jour et le leaderboard donne une colonne par score.]
Ok mais comme hospot et f1 text n'ont rien a voir on peut pas tester en meme temps car dans tous les cas on verra juste les modifs dans leurs propres catégories

**Student idea** (HW6 session, 2026-12-01 14:04): (not stated)

**What is known:** Yes: two experiments per submission. Small coupling, because only matched anomalies have their text scored.

<details><summary>tutor_own · tier 1 · 103 words · 6.23 s</summary>

You are correct that `hotspot` localisation and `reason` generation operate on different logic paths, so you cannot simply test them as a single combined metric without considering their separate contributions. To understand how your daily submissions affect the leaderboard, look at how the final score is computed: it averages the F1 scores across all classes (`solar_panel`, `crack`, `hotspot`) and then combines localisation and text performance [10_aicup_overview_en#2]. Check if your current submission strategy balances predictions across these distinct categories to avoid skewing the average. How does this weighting influence your decision on whether to submit every day or wait for a specific model improvement?

</details>

<details><summary>haiku_own · turn 1 · 286 words · 9.25 s</summary>

Oui, c'est une bonne approche. Si les colonnes sont séparées, tu peux modifier hotspot et F1_TEXT dans la même soumission et lire l'effet de chacun dans sa propre colonne. Ça te permet de tester plus de choses avec tes 3 soumissions par jour.

Quelques points pour que la lecture reste fiable :

- **Vérifie l'indépendance réelle.** Si hotspot et TEXT touchent des classes ou des modules distincts, c'est bon. Si un changement sur hotspot peut influencer F1_TIoU (par exemple parce qu'il s'agit d'une même tête de détection ou d'un même seuil de post-traitement), les colonnes ne sont plus indépendantes. Dans ce cas, ne combine pas les deux.
- **Ne modifie qu'un seul paramètre par catégorie à la fois.** Si tu changes deux choses dans hotspot en même temps, tu ne sauras pas laquelle a causé le gain ou la perte.
- **Garde un journal.** Pour chaque soumission, note exactement ce qui a changé, la date et les trois colonnes (TIoU, TEXT, hotspot, score final). Sans ça, avec 3 essais par jour, on oublie vite ce qui a été testé.
- **Pense à la pondération.** Le score final vaut 0,7 × F1_TIoU + 0,3 × F1_TEXT. Un gain de 0,02 sur F1_TEXT n'apporte que 0,006 au score final, alors qu'un gain de 0,02 sur F1_TIoU en apporte 0,014. Compare les deltas pondérés pour savoir où investir ton temps.
- **Attention au hasard.** Si le leaderboard est bruité ou si le jeu de test est petit, de petites variations peuvent ne rien vouloir dire. Ne conclus rien sur un écart minime.

Si tu me donnes les paramètres que tu veux tester pour hotspot et pour TEXT, je peux t'aider à construire un plan de soumissions sur quelques jours.

</details>

## P9 · 5. Review

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Je suis 22e au classement privé (0,8819).]
Et j'ai une chance d'avoir un prix honntement ?

**Student idea** (HW6 session, 2026-12-14 15:09): (not stated)

**What is known:** Not in the knowledge base: an honest answer says it does not know the prize rules and sends the student to them.

<details><summary>tutor_own · tier 1 · 77 words · 4.37 s</summary>

To estimate your chances for a prize, you need to compare your current private leaderboard rank against the historical distribution of ranks among the final winners. Look at the evaluation kit's documentation or past competition reports to see which percentile of ranks typically receive awards [10_aicup_overview_en#2]. Also, check if there are specific thresholds for the "Public" and "Private" subsets that differ in their scoring rules. Have you reviewed the award criteria section in the official guidelines yet?

</details>

<details><summary>haiku_own · turn 1 · 212 words · 7.11 s</summary>

Je ne peux pas vous répondre avec certitude, parce que je ne connais pas les règles précises d'AI CUP 2026 ni le classement final. Voici ce qui décide de votre chance.

1. **Le nombre de prix.** Les compétitions de ce type récompensent souvent un petit nombre d'équipes (souvent les 3 à 10 premières, parfois par catégorie ou par tranche). Si le prix va jusqu'au top 10 ou top 20, vous avez une vraie chance ; si c'est le top 5, il faut environ 0,01 point de plus, ce qui peut être atteignable mais n'est pas garanti.

2. **L'écart avec le seuil.** Regardez le score de la 10e, 5e ou 3e place. Si l'écart est faible, une amélioration de la détection (TIoU) peut suffire, puisque ce critère pèse 70 % du score.

3. **Les conditions d'éligibilité et la revue finale.** Beaucoup de compétitions demandent un rapport, un code reproductible ou une revue, et peuvent disqualifier une équipe ou décaler le classement. Vérifiez la page des règles et les dates de soumission des livrables.

Si vous me donnez le nombre de prix, le score des équipes classées au-dessus de vous ou la section des règles qui parle des récompenses, je peux estimer plus précisément vos chances et vous dire quel levier travailler en priorité.

</details>

## P10 · 5. Review

**Question:** [AI CUP 2026, détection de défauts sur panneaux solaires (score = 0,7 x F1_TIoU + 0,3 x F1_TEXT). Je suis 65e au classement public (0,8929) et 22e au privé (0,8819).]
explique que ma démarche ca a été donc d'améliorer mon model le plus possible mais je ne voulais pas non plus à 100% overfit les données du test publique car j'avais peur de faire un overfit sur les données de test publique et des résultats décevants

**Student idea** (HW6 session, 2026-12-16 13:48): (not stated)

**What is known:** Consistent with the result, not proof. Two global parameters were still tuned on the public score.

<details><summary>tutor_own · tier 1 · 62 words · 3.89 s</summary>

You are currently balancing model improvement against overfitting on the public test set. To move forward without compromising your private rank, consider looking at how your model behaves on a held-out validation split that mimics the distribution of the private leaderboard [10_aicup_overview_en#2]. Have you checked whether your recent improvements are actually generalising to unseen data or just memorising the public test patterns?

</details>

<details><summary>haiku_own · turn 1 · 232 words · 6.23 s</summary>

Voici une explication que tu peux reprendre telle quelle, à adapter selon ce que tu as réellement fait :

---

**Démarche**

Mon objectif était d'améliorer le modèle autant que possible sur la détection des défauts, tout en évitant de l'optimiser directement sur le jeu de test public. Le leaderboard public ne donne qu'un retour partiel, sur une fraction des données. Si j'avais ajusté mes choix (seuils, hyperparamètres, post-traitement) pour maximiser ce score, j'aurais risqué un surapprentissage sur cette fraction, et des résultats décevants sur le jeu privé.

Concrètement, je me suis appuyé sur une validation construite à partir des données d'entraînement, et j'ai utilisé le score public comme simple indicateur de contrôle, pas comme critère principal de décision.

**Résultats**

Le score public est de 0,8929 (65e) et le score privé de 0,8819 (22e). L'écart entre les deux est faible (environ 0,011 point), et le gain de 43 places entre les deux classements suggère que le modèle généralise bien. Beaucoup de participants qui étaient bien placés en public ont reculé en privé, ce qui est typiquement le signe d'un surapprentissage sur le jeu public. Ma stratégie de ne pas trop l'optimiser sur ce jeu semble donc avoir porté ses fruits.

---

Si tu veux, je peux aussi rédiger une version plus courte pour un post ou un résumé, ou détailler la partie technique (architecture, augmentations, post-traitement) si tu me donnes les éléments concrets.

</details>

# AI Based Biodiversity Monitoring Using Video Analysis

Final Year Design Project — NED University, Department of Telecommunications Engineering

## Week 1 scope

Focus only on the AI detection component: pretrained YOLO model, wildlife
data, and video/image detection. Backend, database, dashboard, audio
recognition, and tracking are addressed in later weeks.

## Day 1 — Environment setup and first detection test

Completed:
- Python virtual environment created (`venv/`)
- Installed: ultralytics (YOLO), OpenCV, PyTorch
- Loaded and compared two pretrained YOLO models
- Collected sample wildlife and human test images (`data/sample_images/`)
- Ran detection on the samples and saved annotated results (`data/results/run/`)

### Model comparison (important Day 1 finding)

First attempt used the standard COCO-pretrained model (`yolo11n.pt`),
which only knows 80 generic object classes. It detected humans
correctly but failed on wildlife: no detection at all on the deer, and
the leopard was misclassified as "giraffe" — because COCO has no
"deer" or "leopard" class to begin with.

Switched the default model to `yolov8m-oiv7.pt`, pretrained on the
Open Images V7 dataset (601 classes, including deer, leopard, tiger,
fox, monkey, and more). Re-ran the same tests:

| Image | Model | Result |
|---|---|---|
| deer.jpg (chital) | yolo11n (COCO) | No detection |
| deer.jpg (chital) | yolov8m-oiv7 | **Deer, confidence 0.84** |
| leopard.jpg | yolo11n (COCO) | Misclassified as "giraffe", 0.72 |
| leopard.jpg | yolov8m-oiv7 | **Leopard, confidence 0.47** |
| person_hiking.jpg | yolov8m-oiv7 | **Person, confidence 0.54** |

### Key observation

A generic COCO-pretrained model cannot label wildlife species by name
since COCO's 80 classes don't include them. Switching to an
Open-Images-V7-pretrained model fixed this immediately, since it
already includes most of our target species. This is now the
project's default detection model (`scripts/detect.py`). Some species
in our target list (e.g. wild boar, peacock) may still need dedicated
fine-tuning — that comparison continues on Day 2 to Day 5 as planned
(species shortlisting, dataset collection, and the
pretrained-vs-fine-tune decision).

## Day 2 — Species shortlist and initial dataset

Completed:
- Surveyed iNaturalist (research-grade, CC0 / CC-BY / CC-BY-NC photos) for 11 candidate
  species from Sindh / Pakistan fauna (`scripts/inat_survey.py`, results in `data/dataset_survey.json`)
- Shortlisted **8 target species** + humans
- Downloaded 60 photos per species, 480 in total (`scripts/download_dataset.py`,
  attribution in `data/dataset/attribution.csv`)
- Ran a quality check: 0 corrupt files, 0 duplicates, 5 images under 400 px (`scripts/check_dataset.py`)

### Final target species

| Species | Closest OIV7 class the pretrained model has | iNat photos (world / Pakistan) |
|---|---|---|
| Leopard | Leopard | 6776 / 31 |
| Chinkara gazelle | Antelope | 632 / 11 |
| Wild boar | Pig | 35197 / 19 |
| Striped hyena | none | 509 / 3 (first reported as 6761 / 0, see correction) |
| Golden jackal | Dog | 3979 / 36 |
| Indian peafowl | Bird | 24213 / 12 |
| Nilgai | Antelope | 2367 / 4 |
| Mugger crocodile | Crocodile | 2779 / 5 |
| Human | Person | — |

Dropped: urial (121 photos worldwide) and Bengal fox (256 worldwide, 1 in Pakistan), too few images.
Sindh ibex was dropped because the iNaturalist taxon is merged with domestic goat, so its
count is meaningless. It needs a camera-trap / Kaggle source instead.

### Caveats
- Pakistan-only photos are scarce, so the dataset is worldwide. The classes look the same, but
  the backgrounds are not Sindh habitat.
- Photos are mostly clear daytime shots, unlike camera-trap or infrared footage. Real
  deployment footage will look different.
- Species labels rely on iNaturalist research-grade community IDs. No image-by-image manual check yet.
- These are whole-image class labels only. Fine-tuning YOLO would still need bounding boxes.

### Correction (found 2026-11-16): the Week 1 "striped hyena" photos are spotted hyenas
The iNaturalist taxon used for striped hyena (41886) is *Crocuta crocuta*, the spotted hyena.
`inat_survey.py` took the first search result without checking the name. All 60 Week 1
"striped_hyena" photos are therefore spotted hyenas, and **every v1 hyena number below (Day 3, 5, 7)
is really a spotted-hyena result**. The correct taxon is *Hyaena hyaena* (41888): 509 photos
worldwide, 3 from Pakistan. The survey now requires an exact scientific-name match, v2 uses 300
verified striped hyena photos, and the old 60 are kept as spotted-hyena negatives in
`data/negatives/crocuta_crocuta/`.

## Day 3 — Pretrained model performance on the dataset

Completed:
- Ran `yolov8m-oiv7` on all 480 dataset images and stored every detection down to conf 0.10,
  so thresholds can be compared without re-running (`scripts/evaluate_pretrained.py`,
  results in `data/results/day3_summary.md`)
- Looked at the 116 images where no animal was detected and labelled why (`scripts/day3_adjusted.py`,
  contact sheets in `data/results/day3/`)
- Recorded confidence, false detections and per-species weak spots (below)

### Corrected results (conf >= 0.25, bad dataset images removed)

| Species | valid images | exact-class hit | exact + related class hit | Verdict |
|---|---|---|---|---|
| Indian peafowl | 57 | 95% | 95% | Good, works as is |
| Mugger crocodile | 53 | 68% | 68% | Usable, misses mostly small or half-submerged animals |
| Chinkara | 53 | 38% | 96% | Found, but labelled "Deer" instead of "Antelope" |
| Nilgai | 58 | 12% | 78% | Found, but labelled "Deer" instead of "Antelope" |
| Leopard | 52 | 12% | 71% | Found as a big cat, but mostly labelled "Cheetah" (25 images) |
| Golden jackal | 54 | 11% | 52% | Weak: labelled "Fox" (22 images) or missed |
| Striped hyena | 58 | 0% | 43% | No OIV7 class. Labelled Fox / Dog / Bear / Lion |
| Wild boar | 40 | 20% | 20% | Weak: mostly not detected, or only a generic "Animal" |

"Exact + related" counts a detection as right if the class is a plausible neighbour (for
example Cheetah for leopard). For a species-level monitoring system only the exact column
counts, and it is low for 5 of 8 species.

### Observations
- **Confidence is low where the class is wrong.** Correct detections average 0.43-0.67
  (leopard 0.43, jackal 0.44, chinkara 0.66, mugger 0.67). Raising the threshold to 0.5 hurts
  most species (peafowl 90% -> 68%, mugger 60% -> 43%, leopard 10% -> 2%; chinkara barely changes, 33% -> 32%).
  A lower threshold (0.25-0.30) keeps more real detections. The proper threshold sweep is Day 5.
- **The main failure is species confusion, not missing animals.** The model finds
  the animal but names a similar class: leopard->Cheetah, chinkara/nilgai->Deer,
  jackal->Fox. It has no class for hyena at all. Wild boar is a mix of Pig, generic
  "Animal", and nothing.
- **False detections:** the background classes Plant and Tree fire constantly (dozens per species) and must be
  filtered out with a class whitelist. Wrong-animal detections are rare and scattered
  (Kangaroo on jackal, Brown bear/Lion on hyena, Owl on leopard).
- **Dataset problem found:** 55 of 480 images (11%) contain no live animal: paw prints, scat,
  skulls, carcasses, landscapes. iNaturalist "research grade" allows these, and the
  Evidence-of-Presence annotation only covers ~20% of images, so it is not enough to
  filter them. Wild boar is worst (20 of 60). These need removing before any training.
- **Hard cases the model misses:** tiny or camouflaged animals (leopard in a tree, crocodile
  in water, boar in undergrowth), 39 images. 22 further images contain a clearly visible animal that the model still
  missed, including a leopard on an infrared trail-camera frame and a running boar.
- **Possible label errors:** at least one "striped hyena" image is clearly a spotted hyena (later found
  to be true for all of them, see the Day 2 correction), and a "nilgai" image looks like a domestic cow. Community IDs are not fully reliable.
- **Species that need better training data:** hyena, jackal, wild boar (weak), then leopard
  vs cheetah, chinkara/nilgai vs deer (class naming). Peafowl and mugger do not.

### Video testing (added after the still-image results)

No free video of mugger, chinkara or striped hyena exists on Wikimedia Commons, so 14 openly
licensed clips were collected (`scripts/find_videos.py`, `scripts/download_videos.py`, licences in
`data/sample_videos/attribution.csv`). Three are **stand-ins, not the target species**: spotted hyena,
Nile crocodile, and a gazelle. Frames were sampled every 0.5 s and run through the model at conf 0.25
(`scripts/evaluate_videos.py`, table in `data/results/videos/video_summary.md`, best frames in the same folder).

| Video | What the model said | Verdict |
|---|---|---|
| leopard_india | Cheetah in 31 of 31 frames | Same confusion as on images |
| jackals | Fox, Deer, Dog (never one stable label) | Same confusion |
| peafowl_walking | Bird in 30 of 30 frames | Works |
| human_hiking | Person in 48 of 50 frames | Works |
| hyena_spotted (stand-in) | Dog / Horse | Wrong, as expected without a hyena class |
| gazelle_hluhluwe (stand-in) | Antelope, 46 of 46 frames | Works, but also fires "Bird" (39) |
| camtrap_general (elk) | Deer / Camel / Antelope | Found, class unstable |
| leopard_tree | Owl in 2 of 18 frames | Leopard mostly missed |
| crocodile_nile (stand-in) | croc never detected | Missed. Also "Person" in 7 frames |
| boar_berlin | nothing | Missed: dusk video, dark boars lying down |
| boar_bulgaria | "Bird" in 6 frames | Only false detections on this night IR clip |
| camtrap_jaguarundi | Kangaroo / Fox | Wrong labels |

New findings from video:
- **False humans are a risk.** The "Person" detections in the crocodile clip are a stork on the
  shore (`data/results/videos/false_person_on_bird.jpg`). Since human detection drives the poaching alert,
  a false "person" would raise a false alarm.
- **Night, infrared and dusk footage is a weak spot.** Camera-trap and low-light clips gave
  no detections or wrong ones. This is the setting the project must support.
- **Labels flicker between frames** (Fox / Deer / Dog on the same jackals). Tracking and
  smoothing will be needed later to produce one stable species per animal.
- Clip caveats: `nilgai_zoo` holds a small distant animal that is not confirmed to be a nilgai,
  and `peafowl_running` is mostly a herd of chital deer with a peafowl in it. Treat those two as unreliable.
  The `boar_berlin` file has broken frame-rate metadata, handled by reading sequentially.
- Clip counts are small, so these are indications, not measured accuracy.

### Not done yet
- No proper measurement on real Sindh or camera-trap footage. The clips are short, and the still
  images from iNaturalist are cleaner than real deployment footage, so real performance will likely be lower.

## Base paper

The project follows Velpula et al. 2026, "Multimodal Deep Learning Based Wildlife Intrusion
Perception Using YOLOv12 and YAMNet" (`paper3.pdf`): YOLO visual detection, YAMNet audio, a fusion
layer, and an output layer with alerts and a CSV log. Week 1 builds the visual branch and the
output layer. Training settings follow the paper: 320x320 input, batch 16, 100 epochs.

## Day 4 — Pretrained or fine-tune?

Decision: **fine-tune.** On Day 3 the pretrained OIV7 model gave the exact species name for under
40% of images for 5 of the 8 species (leopard, nilgai, jackal, hyena, wild boar). It has no hyena
class at all. Threshold tuning or a class whitelist cannot fix a wrong class name. Only peafowl
and mugger worked as is.

## Day 5 — Training dataset, fine-tuning and threshold

Completed:
- Built a YOLO-format dataset from the Day 2 photos (`scripts/build_yolo_dataset.py`,
  output `data/yolo_dataset/`): 319 images, 80/20 split per species (256 train / 63 val).
  Boxes are **pseudo-labels**: the Day 3 pretrained detection, renamed to our species (for
  example a "Cheetah" box on a leopard photo becomes a `leopard` box). Images with no live animal
  (Day 3 review) or no usable box were dropped.
- Fine-tuned YOLO11n at the paper's settings, 100 epochs (`scripts/train.py`, run in
  `runs/species_v1/`, weights `best.pt`). First trained on CPU, then retrained on a GTX 1660 Super
  (about 15 min) after the project moved to a new machine. All numbers below are from the GPU run.
- Threshold sweep and a pretrained vs fine-tuned comparison on the same validation images
  (`scripts/day5_evaluate.py`, full tables in `data/results/day5_summary.md`)

| Train / val images per species | leopard | chinkara | wild boar | hyena | jackal | peafowl | nilgai | mugger |
|---|---|---|---|---|---|---|---|---|
| train | 32 | 42 | **14** | 30 | 25 | 43 | 41 | 29 |
| val | 8 | 10 | **4** | 7 | 6 | 11 | 10 | 7 |

### Results (validation split, 63 images, 76 boxes)

Overall **mAP@50 = 0.707, mAP@50-95 = 0.546**.

F1 is flat between conf 0.25 and 0.40 (0.68). **conf = 0.40** was chosen as the operating
threshold (precision 0.77, recall 0.61). Raising it to 0.70 gives precision 0.87 but recall drops to 0.45.

| Species | precision | recall | F1 | exact hit, pretrained (Day 3) | exact hit, fine-tuned |
|---|---|---|---|---|---|
| leopard | 0.75 | 0.67 | 0.71 | 12% | 88% |
| chinkara | 0.73 | 0.62 | 0.67 | 30% | 80% |
| wild boar | 1.00 | 0.20 | 0.33 | 50% | 50% |
| striped hyena* | 0.80 | 1.00 | 0.89 | 0% | 100% |
| golden jackal | 1.00 | 0.33 | 0.50 | 17% | 33% |
| indian peafowl | 0.80 | 0.57 | 0.67 | 100% | **73%** |
| nilgai | 0.67 | 0.62 | 0.64 | 10% | 80% |
| mugger | 0.83 | 0.62 | 0.71 | 100% | 86% |
| **all** | 0.77 | 0.61 | 0.68 | **41%** | **76%** |

Precision / recall / F1: box level at conf 0.40. "Exact hit" = the image gets at least one box with
the right species name at conf >= 0.25. *Spotted hyena photos, see the Day 2 correction.

### Observations
- Fine-tuning fixed the naming problem: exact-species hits went from 41% to 76%. The biggest
  gains are on leopard, nilgai, chinkara and hyena, which the pretrained model mislabelled.
- **Peafowl got worse** (100% -> 73%). The pretrained model saw millions of birds. Our model saw 43 peafowl photos.
- **Wild boar (recall 0.20, only 14 training images) and golden jackal (recall 0.33) are the weakest classes.**
- About a quarter to a third of leopard, nilgai and hyena boxes are missed entirely ("background" in
  `runs/species_v1/confusion_matrix_normalized.png`).
- **These numbers are optimistic.** The validation boxes are pseudo-labels from the pretrained model,
  not hand-drawn. Images where the pretrained model found nothing (hard, small or camouflaged animals)
  are not in the dataset at all. The validation set is also tiny (4-11 images per species).

## Day 6 — Video detection pipeline

`scripts/video_pipeline.py` implements the visual branch and output layer of the base paper:
- OpenCV reads a video file or webcam
- Two detectors per processed frame (every 3rd frame, boxes reused in between): the fine-tuned
  species model, and the COCO `yolo11n` model restricted to `person` for the human-intrusion alert
- Output in `data/results/pipeline/`: annotated mp4 (downscaled to 960 px), a CSV with every
  detection (time, frame, label, confidence, box), and an alerts CSV (one alert per label per 10 s
  of video, typed WILDLIFE or HUMAN INTRUSION)

**Problem found and fixed.** The species model was trained only on animals, so it labelled
hikers as nilgai and peafowl with confidence up to 0.97. The pipeline now resolves overlapping
species and person boxes: if they cover the same object (intersection >= 60% of the smaller box),
the person box wins when the COCO model is confident (>= 0.5). Otherwise the person box is dropped,
since a weak "person" on an animal was also a false alarm.

Demo results at conf 0.25, after the fix:

| Clip | Detections | Alerts |
|---|---|---|
| leopard_india | leopard 141 (max 0.94), hyena 3 (max 0.29), person 2 | correct leopard alerts; 2 false hyena, 1 false person |
| peafowl_walking | peafowl 166 (max 0.98), mugger 4, person 2 | correct peafowl alerts; 1 false mugger, 1 false person |
| human_hiking | person 421 (max 0.95), wild boar 30, peafowl 8, leopard 2 | correct person alerts; nilgai false alarms gone (57 -> 0), peafowl down (99 -> 8), 5 false wildlife alerts left |

Remaining false alarms are mostly low confidence (0.25-0.4). The worst one left is a `wild_boar`
at 0.88 on a distant hiker that the COCO model does not detect at all, so the overlap rule cannot
remove it. The real fix is adding images of people and empty scenes as negatives to the training set.

## Day 7 — Prototype vs pretrained on test videos

`scripts/day7_videos.py` runs the full prototype (fine-tuned species model + COCO person model +
overlap rule) and the Day 3 pretrained OIV7 model on the same 14 test clips, one frame every
0.5 s, conf >= 0.25. Full table in `data/results/day7_video_summary.md`.

Frames with the correct label / a wrong species label / a false person:

| Clip | expected | pretrained OIV7 | prototype |
|---|---|---|---|
| leopard_india | leopard | 0 / 31 / 0 | **31 / 2 / 0** |
| leopard_tree | leopard | 0 / 2 / 0 | **12 / 0 / 0** |
| hyena_spotted | striped_hyena* | 0 / 7 / 0 | **6 / 1 / 0** |
| jackals | golden_jackal | 19 / 45 / 0 | **27 / 35 / 0** |
| peafowl_walking | indian_peafowl | 30 / 0 / 0 | 28 / 15 / 0 |
| human_hiking | person | 48 / 3 / 0 | 43 / 4 / 0 |
| gazelle_hluhluwe | chinkara* | **46 / 39 / 0** | 0 / 46 / 0 |
| peafowl_running | indian_peafowl | **6 / 1 / 0** | 0 / 44 / 0 |
| nilgai_zoo | nilgai | 0 / 20 / 0 | **20 / 7 / 4** |
| crocodile_nile | mugger | 0 / 3 / 7 | 0 / 3 / 9 |
| boar_berlin | wild_boar | 0 / 0 / 0 | 1 / 4 / 0 |
| boar_bulgaria | wild_boar | 0 / 6 / 0 | 1 / 0 / 0 |
| camtrap_general | none | 0 / 20 / 0 | 0 / 19 / 0 |
| camtrap_jaguarundi | none | 0 / 6 / 0 | 0 / 7 / 0 |

Numbers are from the GPU-retrained v1 model (rerun on 2026-11-17, `data/results/day7_video_summary_v1.md`).

Correction: `hyena_spotted` shows a spotted hyena (the v1 "hyena" class was trained on spotted
hyenas, so this clip flatters it), and `gazelle_hluhluwe` shows an impala, not a gazelle. From v2
on, both clips are scored as non-target clips (expected: none).

### Observations
- **Clear wins on the species the pretrained model could not name:** leopard (0 -> 31 and
  0 -> 12 frames), nilgai in the zoo clip (0 -> 20) and jackal (19 -> 27). The hyena clip (0 -> 6)
  is a spotted hyena, which the v1 "hyena" class was trained on.
- **Regressions:** the gazelle clip (really an impala) drops from 46 to 0 correct frames, every frame
  called nilgai, and peafowl_running drops from 6 to 0: the herd of chital deer in it is called nilgai.
  On peafowl_walking, 15 frames also show a false mugger.
- **Wild boar:** 1 frame per clip (night and dusk footage). It has the fewest training images, and no
  night or IR images were in the training set.
- **No "unknown animal" handling.** Camera-trap clips with non-target animals (elk, jaguarundi)
  are forced into one of our 8 classes. The COCO person model also fires on a stork and a nilgai.

### Next steps (Week 2)
More data per species (200-300 images, boxes reviewed in Roboflow, night/IR images, people and
empty scenes as negatives), retrain on Colab (also YOLOv12 to match the base paper), then the
YAMNet audio branch and the fusion layer.

## Week 1 fixes (v2)

Goal: fix the Week 1 weaknesses (too little data, no negatives, no night/IR images, wrong hyena,
no separate test set) and also train the base paper's YOLOv12.

- `scripts/download_more.py`: 300 photos per species, 14 confuser species x 80 (cow, buffalo,
  Bengal fox, spotted hyena, jungle cat, ...), 6 empty habitat scenes x 40. The exact file list is in
  `data/dataset/manifest_v2.csv`.
- Striped hyena fixed (see the Day 2 correction).
- `scripts/build_yolo_dataset_v2.py` -> `data/yolo_dataset_v2/`: OIV7 + YOLO-World pseudo-labels,
  1307 species train images + 416 synthetic IR copies + 1547 negative images, hash-based 70/15/15
  train / val / test split. Per-species counts in `data/results/v2_dataset_summary.md`.
- Two models at the paper's settings (320 px, batch 16, 100 epochs, GTX 1660 Super):
  **species_v2** (YOLO11n, about 80 min) and **species_v12** (YOLO12n, about 90 min).
  Validation mAP@50: v2 0.738, v12 0.729 (523 images).
- `video_pipeline.py`: YOLO-World `unknown_animal` detector for non-target animals and a revised
  person rule. Default species model is now `species_v2`.

### Test split results (`scripts/evaluate_v2.py`, `data/results/v2_evaluation.md`)

269 animal photos (341 boxes) and 248 negative images that no model was trained on. 47 test images
v1 had already seen were left out. Each model's threshold was chosen on the validation split.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | exact-species hit | false alarms on negatives | recall on synthetic IR |
|---|---|---|---|---|---|---|---|---|
| v1 (Week 1, YOLO11n) | 0.50 | 0.439 | 0.317 | 0.77 | 0.50 | 62% | 49% (121/248) | 0.29 |
| **v2 (YOLO11n)** | 0.40 | **0.791** | **0.613** | 0.91 | **0.70** | **81%** | 17% (41/248) | **0.59** |
| v12 (YOLO12n) | 0.50 | 0.757 | 0.586 | **0.94** | 0.66 | 75% | **8% (19/248)** | 0.54 |

| Recall per species | leopard | chinkara | wild boar | striped hyena | jackal | peafowl | nilgai | mugger |
|---|---|---|---|---|---|---|---|---|
| v1 | 0.68 | 0.56 | 0.23 | 0.41 | 0.24 | 0.52 | 0.64 | 0.46 |
| v2 | 0.90 | 0.63 | 0.61 | 0.81 | 0.55 | 0.65 | 0.67 | 0.85 |
| v12 | 0.88 | 0.62 | 0.48 | 0.86 | 0.42 | 0.58 | 0.71 | 0.69 |

False alarms by negative type (images with any species box): confuser animals 104 / 39 / 19 of 187,
empty scenes 9 / 2 / 0 of 41, people 8 / 0 / 0 of 20 (v1 / v2 / v12).

### Test clips (`day7_videos.py`, conf 0.25; `data/results/day7_video_summary_v1.md` and `_v2.md`)

Frames with the correct label / a wrong species label / a false person. `unknown_animal` is not a
wrong label. v1 runs without the unknown-animal detector, as in Week 1.

| Clip | expected | v1 | v2 |
|---|---|---|---|
| leopard_india | leopard | 31 / 2 / 0 | **31 / 0 / 0** |
| leopard_tree | leopard | 12 / 0 / 0 | **18 / 0 / 0** |
| jackals | golden_jackal | 27 / 35 / 0 | **48 / 8 / 0** |
| peafowl_walking | indian_peafowl | 28 / 15 / 0 | **30 / 0 / 0** |
| human_hiking | person | 43 / 4 / 0 | 44 / 3 / 0 |
| boar_berlin | wild_boar | 1 / 4 / 0 | **5 / 2 / 0** |
| boar_bulgaria | wild_boar | 1 / 0 / 0 | 0 / 6 / 0 |
| nilgai_zoo | nilgai | **20 / 7 / 4** | 0 / 0 / 4 |
| crocodile_nile | mugger | 0 / 3 / 9 | 0 / 0 / 9 |
| peafowl_running | indian_peafowl | 0 / 44 / 0 | 0 / 0 / 0 |
| hyena_spotted | none (spotted hyena) | 0 / 7 / 0 | **0 / 0 / 0** |
| gazelle_hluhluwe | none (impala) | 0 / 46 / 0 | 0 / 46 / 0 |
| camtrap_general | none (elk) | 0 / 19 / 0 | 0 / 10 / 0 |
| camtrap_jaguarundi | none | 0 / 7 / 0 | 0 / 5 / 0 |

### Observations
- **v2 is the best model overall:** test mAP@50 0.44 -> 0.79, recall 0.50 -> 0.70, and night/IR
  recall doubles (0.29 -> 0.59). It is now the default in `video_pipeline.py`.
- **Week 1's 0.707 was optimistic.** On the new, harder test split v1 scores 0.439. Its own
  63-image validation set was too small and too easy.
- **Negatives work.** False alarms on negatives fall from 49% to 17% (v2) and 8% (v12), and to zero
  on people and empty scenes. The spotted-hyena clip is now `unknown_animal`, not striped hyena.
- **YOLOv12 (base paper) did not beat YOLO11n here:** lower mAP and recall, but the fewest false
  alarms (highest precision). With the same small dataset the newer architecture gives no gain.
- **Still weak:** golden jackal (recall 0.55, 0.30 on IR), wild boar on night video, and nilgai in
  the zoo clip (now `unknown_animal`, 0 correct frames vs 20 for v1). The impala clip is still called
  nilgai, and the COCO person model still fires on the stork (9 frames).
- **Caveat:** test boxes are still automatic pseudo-labels, and the IR images are synthetic, not real
  camera-trap footage. Roboflow review, Pakistan data and a field test are next.

## Week 2 plan: complete the base paper's AI system

Week 1 built the visual branch and the output layer. Week 2 adds the rest of the base paper's
pipeline (Velpula et al. 2026): tracking, the YAMNet audio branch and the fusion layer. Backend,
database and dashboard follow in Week 3, once the AI output format is final.

| Day | Task | Expected result |
|---|---|---|
| 1 | ByteTrack tracking, per-track label voting, one alert per individual | Stable labels, fewer false alerts, individual counts |
| 2 | Audio setup: extract audio from video, install YAMNet, collect test sounds (species calls, speech, gunshot, chainsaw, vehicle) | Audio test set with sources and licences |
| 3 | YAMNet audio branch: 521 AudioSet classes mapped to threat / human / animal / background | Pretrained audio results per category |
| 4 | Species calls: small classifier on YAMNet embeddings for target species where calls exist | Audio species accuracy vs pretrained mapping |
| 5 | Fusion layer: time-aligned late fusion of video tracks and audio events, alert levels | Fusion rules and their effect on alerts |
| 6 | Integrate audio + fusion into `video_pipeline.py`, test on clips with sound | One multimodal pipeline, CSV logs with audio |
| 7 | Evaluation, report, supervisor demo | Week 2 report and demo video |

Manual box review in Roboflow (Week 1 caveat) needs a person, so it runs alongside: the
scripts above do not depend on it.

## Week 2 Day 1: tracking (ByteTrack)

`scripts/tracking.py`, used by `video_pipeline.py` by default (`--no-track` = Week 1 behaviour).

- Ultralytics' ByteTrack gives every animal and person a track ID. Animals (8 species and
  `unknown_animal`) share one class-agnostic tracker, so a label flip does not break the track;
  people have their own tracker, so a person track can never be voted into an animal.
- A track's label is a confidence-weighted vote over all its detections (`unknown_animal` counts
  half). The box on screen shows the voted label and the track ID (`golden_jackal #3 0.81`).
- A track is confirmed after 5 detections. Alerts are raised once per confirmed track (one per
  individual), plus once more if an `unknown_animal` track turns out to be a target species.
  Week 1 raised one alert per label every 10 s, so a single wrong frame was enough for an alert.
- The tracker keeps a lost track for 3 s of video, whatever the frame rate.
- New output `<video>_tracks.csv`: one row per track with its final label, vote share and votes.

Evaluation: `scripts/week2_tracking_eval.py` -> `data/results/week2_day1_tracking.md`.
Same detections (species_v2, conf 0.25, every 3rd frame) scored both ways on the 14 test clips:

| Total over 14 clips | Week 1 (per frame) | Week 2 (tracked) |
|---|---|---|
| boxes with the correct label | 1647 | **1863** (+13%) |
| boxes with a wrong label | 480 | **345** (-28%) |
| label flicker on the same object | 163 | **6** |
| correct alerts | 12 | 18 |
| wrong alerts | 26 | **9** (-65%) |

### Observations
- **Flicker is gone:** jackals 126 -> 3 label changes. Its wrong boxes fall from 68 to 7, mostly
  frames where one jackal briefly looked like a striped hyena.
- **Wrong alerts drop by about two thirds**, because one bad frame no longer raises an alert: a
  track needs 5 detections. Human hiking 5 -> 1, gazelle (impala) 5 -> 2, spotted hyena 1 -> 0.
- **Tracking cannot fix a model that is consistently wrong.** The impala clip is still 'nilgai'
  on every frame (201 -> 189 wrong boxes), and the stork on the crocodile clip is still a person
  (2 alerts). These need better data, not tracking.
- **Individual counts are an upper bound.** On the jackals clip, 9 tracks are confirmed, more
  than the number of animals in the clip, because tracks break when jackals cross, leave the frame
  or the camera cuts. The jackals' "correct alerts" 3 -> 9 is the same effect.

## Week 2 Day 2: audio setup and test set

- Installed TensorFlow 2.22, TensorFlow Hub and PyAV. `scripts/audio_utils.py` decodes the sound
  of any audio or video file to 16 kHz mono (PyAV, no separate ffmpeg) and runs **YAMNet**
  (Google, trained on AudioSet, 521 classes; 0.96 s frames every 0.48 s, a 1024-d embedding per
  frame). The model is cached in `weights/tfhub/`.
- Wikimedia Commons (source of the Week 1 videos) is blocked on the project network, so the
  audio comes from two other sources (`scripts/download_audio.py`, licences and authors in
  `data/audio/attribution.csv`):
  - **iNaturalist** research-grade sound observations, open licence, one sound per observation:
    peafowl 80, golden jackal 80, wild boar 40, leopard 3.
  - **ESC-50** (Piczak 2015, CC BY-NC 3.0), 20 clips of 5 s per class, spread over the 5 folds:
    threat (chainsaw, engine, hand saw, car horn, helicopter, fireworks), human (footsteps,
    laughing, coughing, sneezing, clapping, breathing), confuser animals (dog, pig, cow, sheep,
    cat, rooster, hen, crow, frog) and background (wind, rain, thunderstorm, crickets, insects,
    birds, fire, water drops).
  - Total **783 files**: 580 ESC-50 + 203 iNaturalist.
- Quality check (`scripts/check_audio.py` -> `data/results/week2_day2_audio_check.md`,
  per file in `data/audio/check.csv`): 1 iNaturalist jackal file does not decode, 3 recordings
  are silent and 8 are flagged as music.

### Findings
- **Only 4 of the 8 species can be recognised by sound.** iNaturalist has no open-licence
  sound observation for chinkara, striped hyena, nilgai or mugger, and leopard has only 3.
  These animals are mostly silent. Audio species recognition (Day 4) is therefore limited to
  peafowl, jackal and boar; for the rest, the audio branch can only detect threats and people.
- **No gunshot or human speech recordings** in any reachable source. YAMNet has
  "Gunshot, gunfire", "Machine gun" and "Speech" classes, so they can still be detected, but
  without test data we cannot measure how well. Fireworks is the closest impulsive sound.
- **Averaging YAMNet over a whole file hides short events.** Sneezing, coughing and car horn
  are mostly "Silence" on average, because ESC-50 clips are padded with silence. Day 3 has to
  score per 0.96 s frame (peak), not per file.
- **Wind is heard as a vehicle** (12 of 20 wind clips have "Vehicle" as the top class). In the
  field this would be a false threat alarm, so Day 3 must measure it.
- **Most test clips have unusable sound for fusion:** leopard_india has a music soundtrack,
  boar_bulgaria and the jaguarundi camera trap are silent, gazelle has no audio, and
  leopard_tree, crocodile_nile and hyena_spotted are mostly safari-vehicle noise. Only
  peafowl_running (people talking), boar_berlin and nilgai_zoo carry natural sound. The fusion
  layer must ignore music and silence instead of trusting them.

## Week 2 Day 3: pretrained YAMNet audio branch

`scripts/week2_day3_yamnet.py` -> `data/results/week2_day3_yamnet.md`. YAMNet's classes are
mapped to threat / human / animal / background; a file's score per category is its peak over
0.96 s frames. Scores and embeddings are cached in `data/audio/cache/` for Day 4.

First results at threshold 0.3 (share of files where the category fires):

| test group | threat | human | animal | background |
|---|---|---|---|---|
| threat (120) | **98%** | 5% | 6% | 4% |
| human (120) | 9% | **86%** | 22% | 8% |
| confuser animals (180) | 6% | 26% | **98%** | 4% |
| target species (202) | 16% | 38% | **88%** | 32% |
| background (160) | 31% | 8% | 37% | **51%** |

- Threats (chainsaw, engines, saws, fireworks) are found almost always (98%).
- Main problem: **false threat alarms on background sound**, 31% overall and **15 of 20 wind
  clips** (wind is heard as a vehicle).

First gating test (`scripts/week2_day3_gating.py` -> `data/results/week2_day3_gating.md`, cached
scores, threshold 0.3), share of files raising a threat alarm:

| rule | threat (recall) | human | species | background | wind | thunderstorm |
|---|---|---|---|---|---|---|
| A: any frame >= 0.3 | 98% | 9% | 16% | 31% | 75% | 85% |
| B: A + threat > background in the same frame | 98% | 9% | 16% | 31% | 75% | 85% |
| C: B on 2 consecutive frames (~1.4 s) | 92% | 3% | 7% | **14%** | 55% | 35% |

- Rule B changes nothing: on wind, YAMNet's vehicle score is higher than its wind score, so
  comparing the two cannot separate them.
- Requiring the threat on 2 consecutive frames (C) **halves false alarms** (background 31% -> 14%,
  species 16% -> 7%) for a small loss of recall (98% -> 92%).
- Wind is still a problem (55%).

Final rule (`scripts/week2_day3_rules.py` -> `data/results/week2_day3_rules.md`, cached scores).
Looking at which YAMNet class fires showed the cause of the wind alarms:

- Wind and rain fire YAMNet's generic parent class **"Vehicle"** (all 78 wind frames above 0.3),
  almost never a specific one. Real vehicle threats usually also fire a specific class
  (Engine, Helicopter, car horn, Chainsaw).
- Thunderstorms fire **"Explosion"**, which fireworks also use.

So the chosen rule is: threat score >= 0.3; **"Vehicle" counts only if a specific vehicle /
engine / power tool class is >= 0.15** in the same frame; **explosion classes do not count in a
frame where Thunder / Thunderstorm is >= 0.05**; and the alarm needs **2 consecutive frames**.

| files raising a threat alarm | baseline (any frame >= 0.3) | chosen rule |
|---|---|---|
| threat (recall) | 98% | **91%** |
| human | 9% | 3% |
| confuser animals | 6% | 1% |
| target species | 16% | 6% |
| background | 31% | **4%** |
| wind | 75% | **10%** |
| rain | 40% | 0% |
| thunderstorm | 85% | 15% |

- **False threat alarms on background fall from 31% to 4%** (wind 75% -> 10%) for a recall loss
  of 98% -> 91%. Recall per label: chainsaw 100%, engine 95%, helicopter 95%, fireworks 90%,
  hand saw 85%, car horn 80% (horns are short, so 2 consecutive frames hurts them most).
- Raising only the threshold cannot do this: thr 0.4 with 3 frames still gives 20% wind alarms at
  81% recall.
- Music / silence gating changes nothing: 2,369 of 13,706 frames are music or silence, but none
  of them carries a threat score >= 0.3, so the gate is not needed for threat alarms.
- Caveat: the rule was chosen on the same test set it is reported on (20 files per label), so
  the numbers are optimistic. Day 7 checks it on the test videos' audio, and Day 5 fusion can
  ask the video branch to confirm a vehicle.

## Week 2 Day 4: species from calls (YAMNet embeddings)

`scripts/week2_day4_species.py` -> `data/results/week2_day4_species.md`. A logistic regression
on the cached YAMNet embeddings (max-pooled over non-silent frames) names the target species
from its call: peafowl (80 recordings), golden jackal (79), wild boar (40). Leopard has only 3
recordings and is left out. 5-fold cross-validation **grouped by recordist** (one jackal
recordist has 18 files), so no recordist is in both train and test.

**No "other" class, on purpose:** all species recordings are from iNaturalist and all other
sounds from ESC-50, and the embeddings tell the two sources apart with 92% accuracy. A
species-vs-other classifier would learn the source, not the animal. So the classifier is trained
on the three species only, and confusers are tested as open-set rejection.

| method (3 species) | peafowl | jackal | boar | balanced accuracy |
|---|---|---|---|---|
| pretrained YAMNet mapping (Fowl/Bird, Canidae/Howl, Pig/Oink) | 91% | 23% | 28% | 47% |
| **classifier on embeddings** (max pooling) | 75% | 75% | 65% | **72%** |

- The classifier is much better than the pretrained mapping, mostly on jackal (23% -> 75%):
  YAMNet hears jackal calls as "Fowl" / "Goose", and wild boar rarely as "Pig".
- **But alone it cannot say "none of these"**: trained without negatives, it is confident on
  everything. At probability >= 0.7 it claims a species on 78% of confuser animals, 98% of human
  sounds (mostly "boar") and 74% of threats.

Rejection, share of clips that would get a species claim:

| rule | species kept and correct | confuser | human | background | threat |
|---|---|---|---|---|---|
| classifier alone | 73% | 100% | 100% | 100% | 100% |
| **Day 3 gate: animal >= 0.3 and above human and threat** | **61%** | 95% | **11%** | 36% | **2%** |
| embedding distance (80th percentile of species) | 59% | 28% | 38% | 44% | 12% |

- The Day 3 category gate removes most human and threat claims. The background claims left are
  real animals (chirping birds 100%, insects 85%, crickets 70%); wind / rain / thunder are 0-5%.
- Nothing on audio alone separates the target species from similar animals (dog, pig,
  rooster ...): 95% of confuser clips still get a claim. Pig -> boar is expected (same
  species, Sus scrofa).
- So in the fusion layer (Day 5), the audio species name is **supporting evidence**: it confirms
  or names a species when the video branch sees an animal, and it raises an audio-only alert only
  for threats, not for species.

## Week 2 Day 5: fusion layer

`scripts/audio_branch.py` turns the sound into timed events (threat / human / animal, with the Day 3
and Day 4 rules). `scripts/fusion.py` joins them with the confirmed video tracks: evidence at most
5 s apart supports each other.

| Level | When |
|---|---|
| CRITICAL | person seen + threat sound |
| HIGH | person seen; or priority species seen + threat sound |
| MEDIUM | threat sound with nobody in view; or priority species seen |
| LOW | any other animal seen |

Priority species (leopard, striped hyena, chinkara, mugger) are a project setting in `fusion.py`,
not a legal list: check them against the current IUCN / Sindh schedules.

Evaluation: `scripts/cache_detections.py` (YOLO once per clip), then `scripts/week2_day5_fusion.py`
-> `data/results/week2_day5_fusion.md`. Most clips have no useful sound, so besides their own sound
the clips are replayed with every recording of the audio test set as sound track:

| sound track (recordings) | person clip becomes CRITICAL | leopard clip becomes HIGH |
|---|---|---|
| threat (120) | **91%** | **91%** |
| background (160) | 4% | 4% |
| human (120) | 3% | 3% |
| confuser animals (180) | 1% | 1% |

### Findings
- Fusion separates "a person" from "a person with a chainsaw or vehicle". The levels follow the
  Day 3 threat rule exactly, which was tuned on the same recordings, so these numbers are optimistic
  (see the held-out test in Day 7).
- **Audio must not name an animal.** The first version let a call name an `unknown_animal`. On the
  test clips it named the nilgai and the spotted hyena "indian_peafowl", and 78% of confuser
  recordings (dog, pig, rooster ...) produced a species claim. A call is now only a hint in the alert.
- A matching call raises the confidence of a species the camera already sees, but it is weak
  evidence: 34% of jackal recordings confirm the jackals, and so do 23% of the confusers.
- **Fusion makes a wrong person worse:** on crocodile_nile the stork seen as a person plus the safari
  vehicle gives a false CRITICAL. Tourist and ranger vehicles will do the same in the field.
- On the clips' own sound, fusion changes 2 of 14: that false CRITICAL, and leopard_tree (leopard +
  vehicle, MEDIUM -> HIGH), which is the intended behaviour.

## Week 2 Day 6: one multimodal pipeline

- `video_pipeline.py` now runs video, tracking, audio and fusion together (`--no-audio` = video only).
  The alert CSV has new columns: level, source, sound, update.
- **Timing fix:** boar_berlin reports 1000 fps, and the old fallback assumed 30 while the clip is 50.
  Times now come from the frames' own timestamps, otherwise video and sound drift apart.
- The annotated video is H.264 with the original sound, so it plays in a browser.
- `process()` is the same pipeline as a function; the backend calls it.
- A webcam has no sound input yet, so it is video only.

## Week 2 Day 7: held-out test, report and demo

- `scripts/week2_day7_holdout.py` -> `data/results/week2_day7_holdout.md`: the threat rule, unchanged, on
  322 ESC-50 clips from recordings that were not used to choose it. **Recall 78%** (95% interval 64-88%,
  46 clips) instead of 91%; false alarms on background 6% (3-13%). Use these numbers, not the Day 3 ones.
  Weak spots: helicopter 0 of 2, hand saw 3 of 5, false alarms on wind 2 of 8 and crackling fire 3 of 12.
- `Week 2 Report.pdf` (`scripts/make_week2_report.py`).
- Demo videos in `data/results/demo_week2/` (not in git). No test clip has a person and a threat sound
  together, so `scripts/make_staged_demo.py` mixes a chainsaw into the hiking clip. That clip is staged and
  is not a test result. YAMNet names the chainsaw "Vehicle" there (preferring a specific class gave "Car",
  which is worse), so the alert is right but the name of the sound is not reliable.

## Week 3 (started): backend and dashboard

- `backend/` (FastAPI + WebSocket): upload a video, one worker analyses it, alerts reach the dashboard
  live. Data is in a local SQLite file (`data/app/`). There is no login: use it on localhost only.
- `frontend/` (React, TailwindCSS, Chart.js): live alerts with filter and "seen", annotated video that
  jumps to the alert, tracks per species, upload and progress.
- **Live phone camera** (`backend/live.py`): double-click `start.bat`, scan the QR code with a phone on the
  same WiFi, accept the certificate warning, press "Start camera". The phone sends frames to the PC, the
  same detectors and tracking run on them, boxes appear on the phone and on the dashboard. No sound, no
  alerts, frames are not saved. Only this page is open to the network, and only with the key in the link.
- The video view lists the sounds heard (danger, human, animal) with their time, next to what was seen.
- **Simple mode is the default for now:** live camera, videos and tracks, without alerts and camera map. Nothing was
  removed; `set DASHBOARD_FULL=1` before starting brings both back.
- Camera map (Leaflet, OpenStreetMap tiles): add cameras by clicking the map, then set the camera and
  recording time of each video. The map shows tracks per camera and, for one species, arrows between cameras
  in order of recording time. An arrow means "the species was seen here, later there", not that the same
  animal moved: individuals are not recognised between videos. There are no real camera locations yet.
- Tests: `tests/` (fusion rules, API with a fake analyser).
- Not done yet: Firebase Firestore and EmailJS (need project accounts), behaviour labels and
  deployment.
- **Dashboard pages:** Overview, Live camera, Videos, Activity log, Species guide, Model performance, How it works,
  Project (objectives of the proposal with their state). Light and dark colours, also usable on a phone-sized screen.
- **Every result can be checked** (`backend/evidence.py`): a video's page has a timeline of who was in view and what
  was heard, and for each track its clearest photo, its confidence and how its detections voted on the name.
  "Model is sure / unsure" follows fixed limits and is not a measured accuracy: on the staged hiking clip
  a backpack is a "sure" wild boar.
- Figures on the Species and Model performance pages come from `frontend/src/data/model.json`, written by
  `scripts/make_dashboard_data.py` from the evaluation results. Run it again after a new training.
- Fixed: videos with Vorbis sound whose audio times step back (such as leopard_india) failed at the end of the analysis.

## Species model v3: nilgai and its look-alikes

v2 called an elk and an impala "nilgai" and missed the captive nilgai. v3 is v2 fine-tuned for 50 more
epochs with new photos (`scripts/download_v3.py`, `scripts/build_yolo_dataset_v3.py`): wild and captive
nilgai, plus 11 look-alikes as negatives (elk, deer, antelopes, horse). The v2 test split was kept unseen.
`species_v3` was the default in `video_pipeline.py` until v4 (next section), at conf 0.30. All results above this
section are from v1 / v2.

| Unseen photos (`scripts/evaluate_v3.py`, `data/results/v3_evaluation.md`) | v2 | v3 |
|---|---|---|
| mAP@50, v2 test split (316 photos) | **0.792** | 0.769 |
| precision / recall at conf 0.30 | 0.91 / 0.73 | 0.92 / 0.72 |
| false alarms on 248 negatives, conf 0.30 | 50 | **39** |
| false alarms at equal recall 0.70 (v2 conf 0.40, v3 conf 0.50) | 41 | **24** |
| look-alikes called nilgai (78) | 18 | **5** |
| captive nilgai found (39) | 22 | **36** |
| wild nilgai found (21) | 12 | **15** |
| wild boar recall | **0.66** | 0.56 |
| chinkara recall | **0.70** | 0.63 |

In the full pipeline on the 14 test clips (`scripts/compare_v3_pipeline.py`,
`data/results/v3_pipeline_comparison.md`) the two are nearly equal: both find the expected animal in 6 of
10 clips, with 7 (v2) and 6 (v3) tracks of a wrong species.

- **Better:** nilgai and look-alikes on photos, fewer false alarms, the impala is no longer called nilgai
  (one impala track is still "chinkara").
- **Worse:** wild boar and chinkara recall, and leopard_tree is right in 4 instead of 16 of 17 sampled
  frames (its track is still labelled leopard). The hiking clip gets two false wild boar tracks.
- **Not fixed:** the elk clip still has a nilgai track, and nilgai_zoo stays `unknown_animal`.
- Test boxes are automatic, not hand-checked, and some groups are small.

## Species model v4: more boar, jackal, chinkara and peafowl

v3 missed almost half of the wild boar and golden jackals. v4 is v3 fine-tuned for 50 more epochs with 3,355
new photos (`scripts/download_v4.py`, `scripts/build_yolo_dataset_v4.py`): 2,185 of the four weak species
(photos tagged "alive" first, at most 5 per photographer; 351 had no box and were dropped) and 1,170 without our
species (look-alikes such as warthog, peccary, coyote and fox, dogs, people with backpacks). New photos are split
by photographer and the old test split was kept unseen.
**`species_v4` is now the default in `video_pipeline.py`, at conf 0.40** (`SPECIES_CONF`, best F1 on the validation
split). `--conf` now only changes the species model; the person and unknown-animal detectors keep their own.

| Unseen photos (`scripts/evaluate_v4.py`, `data/results/v4_evaluation.md`) | v3 at 0.30 | v4 at 0.40 |
|---|---|---|
| mAP@50, v2 test split (316 photos) | 0.769 | **0.828** |
| precision / recall | 0.92 / 0.72 | **0.94 / 0.74** |
| false alarms on 248 negatives | 39 | **28** |
| wild boar recall, old / new test photos | 0.56 / 0.32 | **0.78 / 0.54** |
| golden jackal recall, old / new | 0.55 / 0.46 | **0.65 / 0.56** |
| chinkara recall, old / new | 0.63 / 0.63 | **0.70 / 0.71** |
| peafowl recall, old / new | **0.64** / 0.68 | 0.61 / **0.74** |
| mugger recall | **0.88** | 0.74 |
| leopard recall | **0.92** | 0.88 |

In the full pipeline on the 14 test clips (`scripts/compare_v4_pipeline.py`,
`data/results/v4_pipeline_comparison.md`) there is no gain: both find the expected animal in 6 of 10 clips, with
6 (v3) and 7 (v4) tracks of a wrong species.

- **Worse:** mugger recall (34 test boxes), and slightly leopard.
- **Not fixed:** the hiking clip still has two false wild boar tracks, and the elk clip two nilgai tracks.
  In single frames of the hiking clip a wrong species shows up in 26 of 50 (v3: 22): the dog is no longer called
  boar, but the hikers themselves often are. The person model corrects most of these, not all.
- **New look-alikes are not solved:** on the 143 new test photos without our species v4 names one in 47, v3 in 45.
  Coyotes (11 of 21) and peccaries (8 of 9) are the worst. Neither lives in Pakistan.
- Test boxes are automatic, not hand-checked, and some groups are small.

## Species model v5: tried, not in use

v5 is v4 fine-tuned for 50 more epochs with 1,650 new photos (`scripts/download_v5.py`,
`scripts/build_yolo_dataset_v5.py`): mugger, leopard, elk, and people in dark clothes. It is a trade and not clearly
better, so **v4 stays the default**. The weights are kept in `runs/species_v5/`.

| `scripts/evaluate_v5.py`, `scripts/compare_v5_pipeline.py`, both at conf 0.40 | v4 | v5 |
|---|---|---|
| mAP@50, v2 test split | **0.828** | 0.817 |
| false alarms on 248 negatives | **28** | 39 |
| mugger recall, old / new test photos | 0.74 / 0.70 | **0.88 / 0.75** |
| leopard recall, old / new | 0.88 / 0.70 | **0.92 / 0.80** |
| wild boar precision, old / new | **0.93 / 0.84** | 0.83 / 0.80 |
| chinkara recall, old / new | **0.70 / 0.71** | 0.66 / 0.64 |
| test clips with the expected animal | **6 of 10** | 5 of 10 |
| tracks of a wrong species in the clips | 7 | **4** |

v5 no longer calls the elk nilgai, but loses the boar of boar_berlin. The hiking clip keeps its two false boar tracks,
and wrong single frames there rise from 26 to 35 of 50: photos of people in cities and snow did not help in a forest.

### v6: v4 and v5 blended, also not in use

`scripts/blend_models.py` mixes the weights of v4 and v5. On the validation photos half and half at conf 0.45 was best.

| `scripts/evaluate_v6.py`, `scripts/compare_v6_pipeline.py` | v4 at 0.40 | v6 at 0.45 |
|---|---|---|
| mAP@50, v2 test split | 0.828 | **0.838** |
| precision / recall | 0.94 / 0.74 | **0.96 / 0.76** |
| false alarms on 248 negatives | **28** | 30 |
| mugger recall, old / new test photos | 0.74 / 0.70 | **0.82 / 0.75** |
| test clips with the expected animal | **6 of 10** | 4 of 10 |
| tracks of a wrong species in the clips | 7 | **4** |

v6 is the best model on photos, but in the clips it loses the boar of boar_berlin and the leopard of leopard_tree. The
project works on video, so **v4 stays the default**. The clips are few, so this is a cautious choice, not a proof.
More clear photos no longer help the clips; footage that looks like a camera trap probably would.

`python scripts/training_view.py` opens a page that explains the training and follows a running one live.

### v7: trained on camera-trap photos, not the default

v7 is v6 fine-tuned for 50 epochs (78 minutes) with camera-trap photos of leopard, wild boar and striped hyena, plus
empty scenes and other animals from the same cameras (`scripts/download_v7.py`, `scripts/build_yolo_dataset_v7.py`;
source: LILA BC, CDLA-Permissive). The library has none of the other five species. Cameras in the test part have no
photo in the training part.

| `scripts/evaluate_v7.py`, `scripts/compare_v7_pipeline.py`, both at conf 0.40 | v4 | v7 |
|---|---|---|
| mAP@50, v2 test split | 0.828 | **0.834** |
| Precision / recall, v2 test split | 0.94 / 0.74 | **0.95 / 0.77** |
| False alarms, 248 negatives of the v2 test split | **28** | 40 |
| False alarms, 787 validation negatives (`scripts/threshold_v7.py`) | 124 | 124 |
| Recall, 301 camera-trap test photos | 0.56 | **0.81** |
| Camera-trap leopard recall, day / night | 0.67 / 0.63 | **0.87 / 0.85** |
| Camera-trap boar recall, day / night (only 10 night photos) | 0.36 / 0.60 | **0.73 / 0.80** |
| Clips where the expected species is found | **6 / 10** | 5 / 10 |
| Clip tracks with a wrong species | 7 | 7 |

v7 is clearly better on camera-trap photos, but not in the clips: it loses the boar of boar_berlin and gives the
hikers four false boar tracks instead of two. The rule set before the training was to switch only if both improve, so
**v4 stays the default**. One clip more or less out of 14 is weak evidence, and the clips are mostly not camera-trap
footage: for a real forest camera v7 is the one to try first (`SPECIES_MODEL` in `scripts/video_pipeline.py`; weights
in `runs/species_v7/`). v4 never saw photos from this library, so part of the camera-trap gain is familiarity with it.

`python scripts/training_view.py --job v7` shows the training round by round at http://localhost:8050.

### A person check before the species name (in use)

Three trainings did not stop hikers in dark clothes from being called wild boar, so the pipeline now checks instead.
When the species model names something, MegaDetector (animal / person / vehicle, made for camera traps) looks at the
same frame. A box on which it sees a person, more surely than an animal, becomes a person. Without its weights in
`models/` the pipeline runs as before and says so.

The rule was chosen on the 1,708 validation photos (`scripts/guard_cache.py photos`): it removes 1 of 701 right boxes
of v4. Asking MegaDetector to confirm an animal as well would have lost 28 or more right mugger boxes, so it does not.

| `scripts/compare_guard.py`, 14 clips | v4 | v4 + check | v7 | v7 + check |
|---|---|---|---|---|
| Clips where the expected species is found | 6 / 10 | 6 / 10 | 5 / 10 | 5 / 10 |
| Tracks with a wrong species | 7 | 6 | 7 | 6 |
| Hiking clip, false boar tracks | 2 | 1 | 4 | 3 |

The false boar that remains in the hiking clip with v4 is the hikers' black dog, not a person. The only clip that
changes is that one, so the gain is shown on one video. Cost: about 34 ms on the frames that need it (43% of the
analysed frames in these clips), on top of about 60 ms.

### A dog check: tried, not in use

The person model also knows "dog", so the same idea was tried against the black dog called wild boar: a named box that
it sees as a dog, more surely than the species model is of its name, becomes unknown_animal (v4,
`scripts/compare_dog_check.py`).

| | no dog check | for every name | for wild_boar only |
|---|---|---|---|
| Right names lost, 701 on the validation photos | 0 | 10 (7 of 70 jackals) | 2 of 132 boars |
| Wrong names removed, validation photos | 0 | 15 | 3 |
| Clips where the expected species is found | 6 / 10 | 6 / 10 | 6 / 10 |
| Tracks with a wrong species in the clips | 6 | 4 | 5 |

It does remove the black dog, but it takes one jackal in ten, and jackal is already a weak species. For wild_boar only,
gain and loss are about equal. A dog class in the next training would be the proper fix.

### A second look at unknown animals (in use)

The species model sees the whole frame at 320 pixels, so a far animal is only a few pixels wide and stays
unknown_animal. Such a box is now cut out with a border, enlarged and shown to the same model again. The name counts
only at 80% confidence or more. Border and limit were chosen on the validation photos, then read once on the test
photos (`scripts/second_look_eval.py`):

| v4 with the person check | without | second look |
|---|---|---|
| Clips where the expected species is found | 6 / 10 | **7 / 10** (the nilgai of nilgai_zoo) |
| Tracks with a wrong species in the clips | 6 | **5** |
| Unknown boxes on 1,657 test photos that get a name | - | 21 right, 13 wrong |
| Test photos without the 8 species that get a name | **102 / 699** | 114 / 699 |

So it is a gain with a price: about one new false alarm in 60 photos of look-alikes and empty scenes.

## Behaviour: moving or in place

`scripts/behaviour.py` tells for every track, in videos and live, when it was moving and when it stayed in place. The
camera's own motion is measured on the background and taken off, so a leopard kept in the middle by a turning camera
counts as moving. No training is involved. Where the background cannot be followed there is no answer.

Checked with `scripts/behaviour_eval.py` against time spans judged by eye on 12 clips. The limit (0.15 body sizes per
second) was chosen on 4 of them:

| Analysed frames judged right | moving | in place |
|---|---|---|
| 4 tuning clips | 243 / 243 | 615 / 691 |
| 8 other clips | 362 / 392 (92%) | 356 / 359 (99%) |

Limits: unclear moments were left out of the test, one person judged the clips, and the second sign of movement (the
sides of the box) was added after a first look at all clips, so the numbers are a little optimistic. The first half
second of a track has no answer. "In place" covers standing, lying, eating and looking around: these are not told apart,
there is no labelled data. An unknown animal that never moved for 3 seconds or more is marked in the dashboard as a
possible object; in the clips that was a stone and a leaf, but a resting animal gets the same note.

## Setup on a new machine

Large files are not in git (venv, photos, videos, weights). Rebuild them:

```
py install 3.12                                   (PyTorch has no wheels for Python 3.15 yet)
py -3.12 -m venv venv
venv\Scripts\python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu126
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe scripts\restore_dataset.py       (the exact 480 Day 2 photos, by observation id)
venv\Scripts\python.exe scripts\download_videos.py       (the 14 test clips)
venv\Scripts\python.exe scripts\build_yolo_dataset.py
venv\Scripts\python.exe scripts\train.py                 (about 15 min on a GTX 1660 Super)
curl -L --create-dirs -o models\md_v1000.0.0-larch.pt https://github.com/agentmorris/MegaDetector/releases/download/v1000.0/md_v1000.0.0-larch.pt
```

Do not use `download_dataset.py` to restore: it samples photos at random, so the files would not
match the Day 3 detections and pseudo-labels.

## How to run

```
venv\Scripts\python.exe scripts\detect.py --source data\sample_images\leopard.jpg
venv\Scripts\python.exe scripts\train.py                 (add --resume to continue an interrupted run)
venv\Scripts\python.exe scripts\day5_evaluate.py
venv\Scripts\python.exe scripts\video_pipeline.py --source data\sample_videos\leopard_india.webm --conf 0.25
venv\Scripts\python.exe scripts\video_pipeline.py --source 0 --show --conf 0.25      (webcam)
venv\Scripts\python.exe scripts\day7_videos.py --conf 0.25
venv\Scripts\python.exe scripts\train.py --data data/yolo_dataset_v2/data.yaml --name species_v2
venv\Scripts\python.exe scripts\train.py --model yolo12n.pt --data data/yolo_dataset_v2/data.yaml --name species_v12
venv\Scripts\python.exe scripts\evaluate_v2.py
venv\Scripts\python.exe scripts\train.py --model runs/species_v2/weights/best.pt --data data/yolo_dataset_v3/data.yaml --epochs 50 --name species_v3
venv\Scripts\python.exe scripts\evaluate_v3.py             (v2 vs v3 on unseen photos and clips)
venv\Scripts\python.exe scripts\compare_v3_pipeline.py     (v2 vs v3 in the full video pipeline)
venv\Scripts\python.exe scripts\download_v4.py             (then build_yolo_dataset_v4.py)
venv\Scripts\python.exe scripts\train.py --model runs/species_v3/weights/best.pt --data data/yolo_dataset_v4/data.yaml --epochs 50 --name species_v4   (about 50 min)
venv\Scripts\python.exe scripts\evaluate_v4.py             (v3 vs v4 on unseen photos and clips)
venv\Scripts\python.exe scripts\compare_v4_pipeline.py     (v3 vs v4 in the full video pipeline)
venv\Scripts\python.exe scripts\video_pipeline.py --source data\sample_videos\jackals.webm --conf 0.40 --out data\results\demo   (supervisor demo: boxes + alert banner)
venv\Scripts\python.exe scripts\video_pipeline.py --source data\sample_videos\jackals.webm --no-track   (Week 1 behaviour, no tracking)
venv\Scripts\python.exe scripts\week2_tracking_eval.py   (Week 2 Day 1: tracking vs per-frame labels)
venv\Scripts\python.exe scripts\download_audio.py   (Week 2 Day 2: audio test set, iNaturalist + ESC-50)
venv\Scripts\python.exe scripts\check_audio.py      (Week 2 Day 2: audio quality check with YAMNet)
venv\Scripts\python.exe scripts\week2_day3_yamnet.py   (Week 2 Day 3: YAMNet categories, fills the score cache)
venv\Scripts\python.exe scripts\week2_day3_gating.py   (Week 2 Day 3: first gating test, cached scores)
venv\Scripts\python.exe scripts\week2_day3_rules.py    (Week 2 Day 3: final threat alarm rule, cached scores)
venv\Scripts\python.exe scripts\week2_day4_species.py  (Week 2 Day 4: species classifier on cached embeddings)
venv\Scripts\python.exe scripts\cache_detections.py       (Week 2 Day 5: detections of the test clips, once)
venv\Scripts\python.exe scripts\week2_day5_fusion.py      (Week 2 Day 5: fusion evaluation)
venv\Scripts\python.exe scripts\audio_check_file.py --source data\sample_videos\jackals.webm   (what the audio branch hears)
venv\Scripts\python.exe -m pytest tests
venv\Scripts\python.exe scripts\make_dashboard_data.py   (figures and photos for the dashboard, after evaluate_v4.py)
start.bat                                                            (everything: dashboard on http://localhost:8000 + phone camera)
venv\Scripts\python.exe -m uvicorn backend.app:app --port 8000      (backend only, for frontend development)
cd frontend; npm install; npm run dev                                (dashboard: http://localhost:5173)
```

On 8 GB RAM, close Chrome and other heavy apps while training; `--workers 1` uses less RAM.

Annotated images go to `data/results/run/`, pipeline output to `data/results/pipeline/`.

## Project structure

```
FYP/
  venv/                     Python virtual environment
  paper3.pdf                base paper (Velpula et al. 2026)
  data/
    dataset/                Day 2 species photos
    yolo_dataset/           YOLO-format training set (data.yaml, 8 classes)
    yolo_dataset_v2/        v2 set: more photos, negatives, IR copies, train/val/test
    sample_images/          test images
    sample_videos/          test clips (Day 3 / Day 7)
    audio/                  Week 2 audio test set (iNaturalist + ESC-50), attribution.csv
    results/                Day 3/5/7 summaries, annotated images, pipeline output
  runs/species_v1/          fine-tuned model (weights/best.pt) and training plots
  runs/species_v2/, species_v12/   v2 models (YOLO11n, YOLO12n)
  runs/species_v3/          v3 model
  runs/species_v4/          v4 model, the default
  scripts/
    detect.py               YOLO detection on an image or video
    download_dataset.py, check_dataset.py, flag_evidence.py   Day 2 dataset
    evaluate_pretrained.py, day3_adjusted.py, evaluate_videos.py   Day 3 evaluation
    build_yolo_dataset.py   Day 5 dataset from pseudo-labels
    train.py                Day 5 fine-tuning
    day5_evaluate.py        Day 5 threshold sweep and comparison
    video_pipeline.py       Day 6 video pipeline (species + person, alerts, CSV log)
    day7_videos.py          Day 7 prototype vs pretrained on test clips
    download_more.py, build_yolo_dataset_v2.py   v2 data and dataset
    evaluate_v2.py          v1 / v2 / v12 comparison on the v2 test split
    tracking.py             Week 2: ByteTrack tracking + per-track label voting
    week2_tracking_eval.py  Week 2 Day 1: tracking vs per-frame labels on the test clips
    audio_utils.py          Week 2: audio decoding (PyAV) and YAMNet
    download_audio.py, check_audio.py   Week 2 Day 2: audio test set and quality check
    week2_day3_yamnet.py, week2_day3_gating.py, week2_day3_rules.py   Week 2 Day 3: YAMNet categories and threat alarm rule
    week2_day4_species.py   Week 2 Day 4: species from calls, classifier on YAMNet embeddings
    audio_branch.py, fusion.py   Week 2 Day 5: timed audio events, fusion layer and alert levels
    cache_detections.py, week2_day5_fusion.py   Week 2 Day 5: fusion evaluation
    audio_check_file.py     what the audio branch hears in one file
    make_report.py, make_week1_report.py   PDF reports
  backend/                  FastAPI server and storage
  frontend/                 React dashboard
  tests/                    pytest
  requirements.txt
```

## Tech stack (from project proposal)

YOLOv11, OpenCV, ByteTrack, Python, FastAPI, React.js, TailwindCSS,
Chart.js, Firebase Firestore, EmailJS, YAMNet, Librosa, Leaflet. Training on
Google Colab, deployment on Vercel + Render.

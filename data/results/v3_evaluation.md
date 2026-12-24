## Species model v2 vs v3

### A. v2 test split

316 animal photos, 248 negatives. Same split for both models.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |
|---|---|---|---|---|---|---|
| v2 | 0.30 | 0.792 | 0.615 | 0.91 | 0.73 | 50 / 248 |
| v2 | 0.40 | 0.792 | 0.615 | 0.92 | 0.70 | 41 / 248 |
| v3 | 0.30 | 0.769 | 0.597 | 0.92 | 0.72 | 39 / 248 |
| v3 | 0.50 | 0.769 | 0.597 | 0.95 | 0.70 | 24 / 248 |

Precision / recall per species at conf 0.30:

| Species | v2 | v3 |
|---|---|---|
| leopard | 0.90 / 0.92 | 0.94 / 0.92 |
| chinkara | 0.90 / 0.70 | 0.98 / 0.63 |
| wild_boar | 0.88 / 0.66 | 0.82 / 0.56 |
| striped_hyena | 0.94 / 0.84 | 1.00 / 0.84 |
| golden_jackal | 0.81 / 0.55 | 0.85 / 0.55 |
| indian_peafowl | 0.93 / 0.66 | 0.93 / 0.64 |
| nilgai | 0.96 / 0.66 | 0.92 / 0.79 |
| mugger | 0.89 / 0.91 | 0.88 / 0.88 |

Negatives with any species box at conf 0.30:

| Negative type | v2 | v3 |
|---|---|---|
| empty habitat scenes | 2 / 41 | 3 / 41 |
| confuser animals | 48 / 187 | 36 / 187 |
| people / everyday (COCO128) | 0 / 20 | 0 / 20 |

### B. New photos (test part): images called nilgai / called another species

| Group | v2 | v3 |
|---|---|---|
| look-alikes | 18 / 12 of 78 | 5 / 3 of 78 |
| - aepyceros melampus | 1 of 8 | 1 of 8 |
| - axis axis | 0 of 5 | 0 of 5 |
| - cervus canadensis | 6 of 18 | 2 of 18 |
| - cervus elaphus | 1 of 3 | 0 of 3 |
| - equus caballus | 3 of 21 | 1 of 21 |
| - kobus ellipsiprymnus | 3 of 6 | 1 of 6 |
| - odocoileus hemionus | 0 of 6 | 0 of 6 |
| - odocoileus virginianus | 1 of 5 | 0 of 5 |
| - rusa unicolor | 1 of 2 | 0 of 2 |
| - taurotragus oryx | 1 of 2 | 0 of 2 |
| - tragelaphus strepsiceros | 1 of 2 | 0 of 2 |
| nilgai captive | 22 / 1 of 39 | 36 / 0 of 39 |
| nilgai wild | 12 / 2 of 21 | 15 / 1 of 21 |

For nilgai the first number should be high; for look-alikes both should be 0. Lines with a dash: called nilgai, per look-alike.

### C. Test clips: frames with the right species / with a wrong species

Species model only: no person model, unknown-animal detector or tracking.

| Clip | expected | v2 | v3 |
|---|---|---|---|
| boar_berlin | wild_boar | 2 / 0 of 13 | 1 / 2 of 13 |
| boar_bulgaria | wild_boar | 0 / 4 of 20 | 0 / 0 of 20 |
| camtrap_general | none | 0 / 9 of 20 | 0 / 7 of 20 |
| camtrap_jaguarundi | none | 0 / 5 of 30 | 0 / 6 of 30 |
| crocodile_nile | mugger | 0 / 0 of 42 | 0 / 0 of 42 |
| gazelle_hluhluwe | none | 0 / 46 of 46 | 0 / 10 of 46 |
| human_hiking | person | 0 / 15 of 50 | 0 / 22 of 50 |
| hyena_spotted | none | 0 / 0 of 7 | 0 / 1 of 7 |
| jackals | golden_jackal | 48 / 5 of 49 | 48 / 0 of 49 |
| leopard_india | leopard | 31 / 0 of 31 | 31 / 0 of 31 |
| leopard_tree | leopard | 16 / 0 of 17 | 4 / 0 of 17 |
| nilgai_zoo | nilgai | 0 / 0 of 42 | 0 / 0 of 42 |
| peafowl_running | indian_peafowl | 0 / 0 of 46 | 0 / 0 of 46 |
| peafowl_walking | indian_peafowl | 31 / 0 of 31 | 31 / 0 of 31 |

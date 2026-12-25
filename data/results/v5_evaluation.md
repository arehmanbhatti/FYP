## Species model v4 vs v5

### A. v2 test split

316 animal photos, 248 negatives. Same split for both models.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |
|---|---|---|---|---|---|---|
| v4 | 0.40 | 0.828 | 0.651 | 0.94 | 0.74 | 28 / 248 |
| v5 | 0.40 | 0.817 | 0.674 | 0.93 | 0.75 | 39 / 248 |
| v5 | 0.30 | 0.817 | 0.674 | 0.91 | 0.77 | 59 / 248 |

Precision / recall per species:

| Species | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| leopard | 0.96 / 0.88 | 0.94 / 0.92 | 0.94 / 0.94 |
| chinkara | 1.00 / 0.70 | 0.98 / 0.66 | 0.98 / 0.68 |
| wild_boar | 0.93 / 0.78 | 0.83 / 0.75 | 0.74 / 0.78 |
| striped_hyena | 1.00 / 0.84 | 1.00 / 0.86 | 1.00 / 0.86 |
| golden_jackal | 0.93 / 0.65 | 0.89 / 0.60 | 0.88 / 0.70 |
| indian_peafowl | 0.93 / 0.61 | 0.89 / 0.64 | 0.84 / 0.69 |
| nilgai | 0.92 / 0.79 | 0.95 / 0.77 | 0.93 / 0.77 |
| mugger | 0.86 / 0.74 | 0.97 / 0.88 | 0.94 / 0.88 |

Negatives with any species box:

| Negative type | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| empty habitat scenes | 2 / 41 | 1 / 41 | 2 / 41 |
| confuser animals | 26 / 187 | 38 / 187 | 57 / 187 |
| people / everyday (COCO128) | 0 / 20 | 0 / 20 | 0 / 20 |

### B. New photos (test part)

Precision / recall:

| Species | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| chinkara (39 photos) | 0.98 / 0.71 | 1.00 / 0.64 | 1.00 / 0.66 |
| golden_jackal (47 photos) | 0.83 / 0.56 | 0.85 / 0.63 | 0.82 / 0.63 |
| indian_peafowl (46 photos) | 0.87 / 0.74 | 0.85 / 0.73 | 0.80 / 0.76 |
| wild_boar (68 photos) | 0.84 / 0.54 | 0.80 / 0.57 | 0.80 / 0.64 |
| leopard (28 photos) | 0.95 / 0.70 | 0.96 / 0.80 | 0.96 / 0.83 |
| mugger (53 photos) | 0.91 / 0.70 | 0.88 / 0.75 | 0.86 / 0.75 |

Photos without any of the 8 species: called any species / called wild boar:

| Photos | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| canis familiaris | 7 / 1 of 18 | 5 / 1 of 18 | 7 / 2 of 18 |
| canis latrans | 11 / 2 of 21 | 9 / 0 of 21 | 11 / 1 of 21 |
| canis lupus | 2 / 1 of 6 | 3 / 1 of 6 | 4 / 1 of 6 |
| coco backpack | 0 / 0 of 27 | 0 / 0 of 27 | 0 / 0 of 27 |
| coco dog | 0 / 0 of 15 | 1 / 1 of 15 | 2 / 1 of 15 |
| dicotyles tajacu | 8 / 7 of 9 | 7 / 6 of 9 | 7 / 6 of 9 |
| meleagris gallopavo | 5 / 1 of 10 | 3 / 1 of 10 | 3 / 1 of 10 |
| numida meleagris | 2 / 0 of 2 | 1 / 0 of 2 | 1 / 0 of 2 |
| phacochoerus africanus | 6 / 2 of 12 | 5 / 4 of 12 | 5 / 4 of 12 |
| ursus americanus | 5 / 5 of 13 | 8 / 8 of 13 | 8 / 8 of 13 |
| vulpes vulpes | 1 / 0 of 10 | 1 / 0 of 10 | 1 / 0 of 10 |
| cervus canadensis | 5 / 2 of 34 | 4 / 2 of 34 | 4 / 2 of 34 |
| coco dark person | 1 / 0 of 91 | 1 / 0 of 91 | 2 / 1 of 91 |

### C. Nilgai photos of v3 (test part): images called nilgai / called another species

| Group | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| look-alikes | 4 / 0 of 78 | 1 / 6 of 78 | 2 / 8 of 78 |
| nilgai captive | 33 / 0 of 39 | 35 / 1 of 39 | 35 / 1 of 39 |
| nilgai wild | 14 / 0 of 21 | 14 / 1 of 21 | 14 / 2 of 21 |

### D. Test clips: frames with the right species / with a wrong species

Species model only: no person model, unknown-animal detector or tracking.

| Clip | v4 @ 0.40 | v5 @ 0.40 | v5 @ 0.30 |
|---|---|---|---|
| boar_berlin (wild_boar) | 2 / 1 of 13 | 0 / 4 of 13 | 0 / 7 of 13 |
| boar_bulgaria (wild_boar) | 0 / 0 of 20 | 0 / 0 of 20 | 0 / 0 of 20 |
| camtrap_general (none) | 0 / 14 of 20 | 0 / 0 of 20 | 0 / 0 of 20 |
| camtrap_jaguarundi (none) | 0 / 2 of 30 | 0 / 1 of 30 | 0 / 3 of 30 |
| crocodile_nile (mugger) | 0 / 0 of 42 | 1 / 0 of 42 | 4 / 0 of 42 |
| gazelle_hluhluwe (none) | 0 / 3 of 46 | 0 / 0 of 46 | 0 / 3 of 46 |
| human_hiking (person) | 0 / 26 of 50 | 0 / 35 of 50 | 0 / 44 of 50 |
| hyena_spotted (none) | 0 / 0 of 7 | 0 / 0 of 7 | 0 / 0 of 7 |
| jackals (golden_jackal) | 44 / 3 of 49 | 44 / 0 of 49 | 45 / 0 of 49 |
| leopard_india (leopard) | 31 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 |
| leopard_tree (leopard) | 5 / 0 of 17 | 6 / 0 of 17 | 12 / 0 of 17 |
| nilgai_zoo (nilgai) | 4 / 0 of 42 | 1 / 0 of 42 | 1 / 0 of 42 |
| peafowl_running (indian_peafowl) | 0 / 0 of 46 | 0 / 0 of 46 | 0 / 0 of 46 |
| peafowl_walking (indian_peafowl) | 29 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 |

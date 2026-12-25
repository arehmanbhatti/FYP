## Species model v4 vs v6

### A. v2 test split

316 animal photos, 248 negatives. Same split for both models.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |
|---|---|---|---|---|---|---|
| v4 | 0.40 | 0.828 | 0.651 | 0.94 | 0.74 | 28 / 248 |
| v6 | 0.40 | 0.838 | 0.684 | 0.96 | 0.76 | 39 / 248 |
| v6 | 0.45 | 0.838 | 0.684 | 0.96 | 0.76 | 30 / 248 |

Precision / recall per species:

| Species | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| leopard | 0.96 / 0.88 | 0.96 / 0.92 | 0.96 / 0.92 |
| chinkara | 1.00 / 0.70 | 1.00 / 0.67 | 1.00 / 0.67 |
| wild_boar | 0.93 / 0.78 | 0.93 / 0.81 | 0.93 / 0.81 |
| striped_hyena | 1.00 / 0.84 | 0.97 / 0.84 | 0.97 / 0.84 |
| golden_jackal | 0.93 / 0.65 | 0.91 / 0.72 | 0.90 / 0.65 |
| indian_peafowl | 0.93 / 0.61 | 0.93 / 0.66 | 0.95 / 0.66 |
| nilgai | 0.92 / 0.79 | 0.96 / 0.79 | 0.96 / 0.79 |
| mugger | 0.86 / 0.74 | 0.97 / 0.82 | 0.97 / 0.82 |

Negatives with any species box:

| Negative type | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| empty habitat scenes | 2 / 41 | 0 / 41 | 0 / 41 |
| confuser animals | 26 / 187 | 39 / 187 | 30 / 187 |
| people / everyday (COCO128) | 0 / 20 | 0 / 20 | 0 / 20 |

### B. New photos (test part)

Precision / recall:

| Species | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| chinkara (39 photos) | 0.98 / 0.71 | 1.00 / 0.68 | 1.00 / 0.66 |
| golden_jackal (47 photos) | 0.83 / 0.56 | 0.89 / 0.63 | 0.89 / 0.63 |
| indian_peafowl (46 photos) | 0.87 / 0.74 | 0.85 / 0.81 | 0.88 / 0.79 |
| wild_boar (68 photos) | 0.84 / 0.54 | 0.84 / 0.57 | 0.84 / 0.54 |
| leopard (28 photos) | 0.95 / 0.70 | 1.00 / 0.77 | 1.00 / 0.73 |
| mugger (53 photos) | 0.91 / 0.70 | 0.98 / 0.77 | 0.98 / 0.75 |

Photos without any of the 8 species: called any species / called wild boar:

| Photos | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| canis familiaris | 7 / 1 of 18 | 5 / 0 of 18 | 4 / 0 of 18 |
| canis latrans | 11 / 2 of 21 | 11 / 2 of 21 | 10 / 1 of 21 |
| canis lupus | 2 / 1 of 6 | 3 / 1 of 6 | 3 / 1 of 6 |
| coco backpack | 0 / 0 of 27 | 0 / 0 of 27 | 0 / 0 of 27 |
| coco dog | 0 / 0 of 15 | 0 / 0 of 15 | 0 / 0 of 15 |
| dicotyles tajacu | 8 / 7 of 9 | 7 / 7 of 9 | 6 / 6 of 9 |
| meleagris gallopavo | 5 / 1 of 10 | 4 / 1 of 10 | 3 / 1 of 10 |
| numida meleagris | 2 / 0 of 2 | 2 / 0 of 2 | 1 / 0 of 2 |
| phacochoerus africanus | 6 / 2 of 12 | 6 / 4 of 12 | 6 / 3 of 12 |
| ursus americanus | 5 / 5 of 13 | 8 / 8 of 13 | 8 / 8 of 13 |
| vulpes vulpes | 1 / 0 of 10 | 1 / 0 of 10 | 1 / 0 of 10 |
| cervus canadensis | 5 / 2 of 34 | 5 / 2 of 34 | 5 / 2 of 34 |
| coco dark person | 1 / 0 of 91 | 1 / 0 of 91 | 1 / 0 of 91 |

### C. Nilgai photos of v3 (test part): images called nilgai / called another species

| Group | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| look-alikes | 4 / 0 of 78 | 5 / 4 of 78 | 4 / 2 of 78 |
| nilgai captive | 33 / 0 of 39 | 36 / 1 of 39 | 35 / 1 of 39 |
| nilgai wild | 14 / 0 of 21 | 15 / 0 of 21 | 15 / 0 of 21 |

### D. Test clips: frames with the right species / with a wrong species

Species model only: no person model, unknown-animal detector or tracking.

| Clip | v4 @ 0.40 | v6 @ 0.40 | v6 @ 0.45 |
|---|---|---|---|
| boar_berlin (wild_boar) | 2 / 1 of 13 | 1 / 2 of 13 | 0 / 1 of 13 |
| boar_bulgaria (wild_boar) | 0 / 0 of 20 | 0 / 0 of 20 | 0 / 0 of 20 |
| camtrap_general (none) | 0 / 14 of 20 | 0 / 4 of 20 | 0 / 2 of 20 |
| camtrap_jaguarundi (none) | 0 / 2 of 30 | 0 / 1 of 30 | 0 / 1 of 30 |
| crocodile_nile (mugger) | 0 / 0 of 42 | 0 / 0 of 42 | 0 / 0 of 42 |
| gazelle_hluhluwe (none) | 0 / 3 of 46 | 0 / 3 of 46 | 0 / 2 of 46 |
| human_hiking (person) | 0 / 26 of 50 | 0 / 41 of 50 | 0 / 37 of 50 |
| hyena_spotted (none) | 0 / 0 of 7 | 0 / 0 of 7 | 0 / 0 of 7 |
| jackals (golden_jackal) | 44 / 3 of 49 | 46 / 0 of 49 | 46 / 0 of 49 |
| leopard_india (leopard) | 31 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 |
| leopard_tree (leopard) | 5 / 0 of 17 | 0 / 0 of 17 | 0 / 0 of 17 |
| nilgai_zoo (nilgai) | 4 / 0 of 42 | 5 / 0 of 42 | 5 / 0 of 42 |
| peafowl_running (indian_peafowl) | 0 / 0 of 46 | 0 / 0 of 46 | 0 / 0 of 46 |
| peafowl_walking (indian_peafowl) | 29 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 |

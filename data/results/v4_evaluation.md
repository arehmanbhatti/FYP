## Species model v3 vs v4

### A. v2 test split

316 animal photos, 248 negatives. Same split for both models.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |
|---|---|---|---|---|---|---|
| v3 | 0.30 | 0.769 | 0.597 | 0.92 | 0.72 | 39 / 248 |
| v3 | 0.50 | 0.769 | 0.597 | 0.95 | 0.70 | 24 / 248 |
| v4 | 0.30 | 0.828 | 0.651 | 0.91 | 0.77 | 42 / 248 |
| v4 | 0.40 | 0.828 | 0.651 | 0.94 | 0.74 | 28 / 248 |

Precision / recall per species:

| Species | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| leopard | 0.94 / 0.92 | 0.96 / 0.92 | 0.96 / 0.90 | 0.96 / 0.88 |
| chinkara | 0.98 / 0.63 | 1.00 / 0.62 | 0.95 / 0.70 | 1.00 / 0.70 |
| wild_boar | 0.82 / 0.56 | 0.89 / 0.50 | 0.84 / 0.84 | 0.93 / 0.78 |
| striped_hyena | 1.00 / 0.84 | 1.00 / 0.84 | 0.97 / 0.86 | 1.00 / 0.84 |
| golden_jackal | 0.85 / 0.55 | 0.83 / 0.47 | 0.83 / 0.72 | 0.93 / 0.65 |
| indian_peafowl | 0.93 / 0.64 | 0.95 / 0.62 | 0.93 / 0.67 | 0.93 / 0.61 |
| nilgai | 0.92 / 0.79 | 0.96 / 0.76 | 0.90 / 0.79 | 0.92 / 0.79 |
| mugger | 0.88 / 0.88 | 0.91 / 0.85 | 0.84 / 0.76 | 0.86 / 0.74 |

Negatives with any species box:

| Negative type | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| empty habitat scenes | 3 / 41 | 1 / 41 | 2 / 41 | 2 / 41 |
| confuser animals | 36 / 187 | 23 / 187 | 40 / 187 | 26 / 187 |
| people / everyday (COCO128) | 0 / 20 | 0 / 20 | 0 / 20 | 0 / 20 |

### B. New photos (test part)

Precision / recall:

| Species | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| chinkara (39 photos) | 1.00 / 0.63 | 1.00 / 0.56 | 0.98 / 0.71 | 0.98 / 0.71 |
| golden_jackal (47 photos) | 0.67 / 0.46 | 0.79 / 0.42 | 0.74 / 0.62 | 0.83 / 0.56 |
| indian_peafowl (46 photos) | 0.79 / 0.68 | 0.87 / 0.65 | 0.84 / 0.77 | 0.87 / 0.74 |
| wild_boar (68 photos) | 0.67 / 0.32 | 0.69 / 0.27 | 0.81 / 0.55 | 0.84 / 0.54 |

Photos without any of the 8 species: called any species / called wild boar:

| Photos | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| canis familiaris | 6 / 1 of 18 | 3 / 0 of 18 | 7 / 1 of 18 | 7 / 1 of 18 |
| canis latrans | 8 / 1 of 21 | 6 / 1 of 21 | 13 / 3 of 21 | 11 / 2 of 21 |
| canis lupus | 4 / 1 of 6 | 2 / 1 of 6 | 4 / 1 of 6 | 2 / 1 of 6 |
| coco backpack | 0 / 0 of 27 | 0 / 0 of 27 | 0 / 0 of 27 | 0 / 0 of 27 |
| coco dog | 2 / 2 of 15 | 2 / 2 of 15 | 0 / 0 of 15 | 0 / 0 of 15 |
| dicotyles tajacu | 7 / 6 of 9 | 6 / 5 of 9 | 8 / 7 of 9 | 8 / 7 of 9 |
| meleagris gallopavo | 6 / 1 of 10 | 4 / 1 of 10 | 5 / 1 of 10 | 5 / 1 of 10 |
| numida meleagris | 1 / 0 of 2 | 1 / 0 of 2 | 2 / 0 of 2 | 2 / 0 of 2 |
| phacochoerus africanus | 5 / 2 of 12 | 4 / 2 of 12 | 7 / 3 of 12 | 6 / 2 of 12 |
| ursus americanus | 5 / 4 of 13 | 3 / 2 of 13 | 5 / 5 of 13 | 5 / 5 of 13 |
| vulpes vulpes | 1 / 0 of 10 | 1 / 0 of 10 | 1 / 0 of 10 | 1 / 0 of 10 |

### C. Nilgai photos of v3 (test part): images called nilgai / called another species

| Group | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| look-alikes | 5 / 3 of 78 | 4 / 2 of 78 | 5 / 4 of 78 | 4 / 0 of 78 |
| nilgai captive | 36 / 0 of 39 | 35 / 0 of 39 | 34 / 0 of 39 | 33 / 0 of 39 |
| nilgai wild | 15 / 1 of 21 | 14 / 1 of 21 | 16 / 1 of 21 | 14 / 0 of 21 |

### D. Test clips: frames with the right species / with a wrong species

Species model only: no person model, unknown-animal detector or tracking.

| Clip | v3 @ 0.30 | v3 @ 0.50 | v4 @ 0.30 | v4 @ 0.40 |
|---|---|---|---|---|
| boar_berlin (wild_boar) | 1 / 2 of 13 | 1 / 1 of 13 | 5 / 3 of 13 | 2 / 1 of 13 |
| boar_bulgaria (wild_boar) | 0 / 0 of 20 | 0 / 0 of 20 | 0 / 0 of 20 | 0 / 0 of 20 |
| camtrap_general (none) | 0 / 7 of 20 | 0 / 6 of 20 | 0 / 15 of 20 | 0 / 14 of 20 |
| camtrap_jaguarundi (none) | 0 / 6 of 30 | 0 / 4 of 30 | 0 / 2 of 30 | 0 / 2 of 30 |
| crocodile_nile (mugger) | 0 / 0 of 42 | 0 / 0 of 42 | 0 / 0 of 42 | 0 / 0 of 42 |
| gazelle_hluhluwe (none) | 0 / 10 of 46 | 0 / 5 of 46 | 0 / 4 of 46 | 0 / 3 of 46 |
| human_hiking (person) | 0 / 22 of 50 | 0 / 8 of 50 | 0 / 37 of 50 | 0 / 26 of 50 |
| hyena_spotted (none) | 0 / 1 of 7 | 0 / 0 of 7 | 0 / 1 of 7 | 0 / 0 of 7 |
| jackals (golden_jackal) | 48 / 0 of 49 | 48 / 0 of 49 | 44 / 4 of 49 | 44 / 3 of 49 |
| leopard_india (leopard) | 31 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 |
| leopard_tree (leopard) | 4 / 0 of 17 | 2 / 0 of 17 | 7 / 0 of 17 | 5 / 0 of 17 |
| nilgai_zoo (nilgai) | 0 / 0 of 42 | 0 / 0 of 42 | 6 / 1 of 42 | 4 / 0 of 42 |
| peafowl_running (indian_peafowl) | 0 / 0 of 46 | 0 / 0 of 46 | 0 / 0 of 46 | 0 / 0 of 46 |
| peafowl_walking (indian_peafowl) | 31 / 0 of 31 | 31 / 0 of 31 | 31 / 0 of 31 | 29 / 0 of 31 |

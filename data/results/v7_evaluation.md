## Species model v4 vs v7

### A. v2 test split

316 animal photos, 248 negatives. Same split for both models.

| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |
|---|---|---|---|---|---|---|
| v4 | 0.40 | 0.828 | 0.651 | 0.94 | 0.74 | 28 / 248 |
| v7 | 0.40 | 0.834 | 0.676 | 0.95 | 0.77 | 40 / 248 |

Precision / recall per species:

| Species | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| leopard | 0.96 / 0.88 | 0.96 / 0.96 |
| chinkara | 1.00 / 0.70 | 0.98 / 0.73 |
| wild_boar | 0.93 / 0.78 | 0.89 / 0.75 |
| striped_hyena | 1.00 / 0.84 | 1.00 / 0.81 |
| golden_jackal | 0.93 / 0.65 | 0.87 / 0.68 |
| indian_peafowl | 0.93 / 0.61 | 0.96 / 0.72 |
| nilgai | 0.92 / 0.79 | 0.96 / 0.74 |
| mugger | 0.86 / 0.74 | 0.90 / 0.82 |

Negatives with any species box:

| Negative type | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| empty habitat scenes | 2 / 41 | 3 / 41 |
| confuser animals | 26 / 187 | 37 / 187 |
| people / everyday (COCO128) | 0 / 20 | 0 / 20 |

### B. New photos (test part)

Precision / recall:

| Species | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| chinkara (39 photos) | 0.98 / 0.71 | 0.98 / 0.71 |
| golden_jackal (47 photos) | 0.83 / 0.56 | 0.90 / 0.69 |
| indian_peafowl (46 photos) | 0.87 / 0.74 | 0.84 / 0.74 |
| wild_boar (68 photos) | 0.84 / 0.54 | 0.84 / 0.54 |
| leopard (28 photos) | 0.95 / 0.70 | 1.00 / 0.77 |
| mugger (53 photos) | 0.91 / 0.70 | 0.91 / 0.75 |
| camera trap leopard, day (132 photos) | 0.95 / 0.67 | 0.96 / 0.87 |
| camera trap leopard, night (40 photos) | 0.87 / 0.63 | 0.97 / 0.85 |
| camera trap striped_hyena, day (10 photos) | 1.00 / 0.90 | 1.00 / 0.90 |
| camera trap striped_hyena, night (13 photos) | 0.89 / 0.62 | 0.90 / 0.69 |
| camera trap wild_boar, day (96 photos) | 0.87 / 0.36 | 0.98 / 0.73 |
| camera trap wild_boar, night (10 photos) | 1.00 / 0.60 | 0.89 / 0.80 |

Photos without any of the 8 species: called any species / called wild boar:

| Photos | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| canis familiaris | 7 / 1 of 18 | 5 / 0 of 18 |
| canis latrans | 11 / 2 of 21 | 11 / 0 of 21 |
| canis lupus | 2 / 1 of 6 | 3 / 2 of 6 |
| coco backpack | 0 / 0 of 27 | 0 / 0 of 27 |
| coco dog | 0 / 0 of 15 | 0 / 0 of 15 |
| dicotyles tajacu | 8 / 7 of 9 | 5 / 4 of 9 |
| meleagris gallopavo | 5 / 1 of 10 | 3 / 1 of 10 |
| numida meleagris | 2 / 0 of 2 | 1 / 0 of 2 |
| phacochoerus africanus | 6 / 2 of 12 | 6 / 4 of 12 |
| ursus americanus | 5 / 5 of 13 | 6 / 6 of 13 |
| vulpes vulpes | 1 / 0 of 10 | 1 / 0 of 10 |
| cervus canadensis | 5 / 2 of 34 | 5 / 2 of 34 |
| coco dark person | 1 / 0 of 91 | 1 / 0 of 91 |
| camera empty day | 2 / 0 of 35 | 4 / 1 of 35 |
| camera empty night | 0 / 0 of 7 | 0 / 0 of 7 |
| camera other day | 8 / 5 of 40 | 14 / 8 of 40 |
| camera other night | 7 / 2 of 23 | 5 / 4 of 23 |

### C. Nilgai photos of v3 (test part): images called nilgai / called another species

| Group | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| look-alikes | 4 / 0 of 78 | 5 / 6 of 78 |
| nilgai captive | 33 / 0 of 39 | 33 / 0 of 39 |
| nilgai wild | 14 / 0 of 21 | 13 / 0 of 21 |

### D. Test clips: frames with the right species / with a wrong species

Species model only: no person model, unknown-animal detector or tracking.

| Clip | v4 @ 0.40 | v7 @ 0.40 |
|---|---|---|
| boar_berlin (wild_boar) | 2 / 1 of 13 | 0 / 6 of 13 |
| boar_bulgaria (wild_boar) | 0 / 0 of 20 | 0 / 0 of 20 |
| camtrap_general (none) | 0 / 14 of 20 | 0 / 2 of 20 |
| camtrap_jaguarundi (none) | 0 / 2 of 30 | 0 / 7 of 30 |
| crocodile_nile (mugger) | 0 / 0 of 42 | 2 / 0 of 42 |
| gazelle_hluhluwe (none) | 0 / 3 of 46 | 0 / 42 of 46 |
| human_hiking (person) | 0 / 26 of 50 | 0 / 34 of 50 |
| hyena_spotted (none) | 0 / 0 of 7 | 0 / 1 of 7 |
| jackals (golden_jackal) | 44 / 3 of 49 | 40 / 0 of 49 |
| leopard_india (leopard) | 31 / 0 of 31 | 31 / 0 of 31 |
| leopard_tree (leopard) | 5 / 0 of 17 | 9 / 0 of 17 |
| nilgai_zoo (nilgai) | 4 / 0 of 42 | 1 / 0 of 42 |
| peafowl_running (indian_peafowl) | 0 / 0 of 46 | 0 / 0 of 46 |
| peafowl_walking (indian_peafowl) | 29 / 0 of 31 | 31 / 0 of 31 |

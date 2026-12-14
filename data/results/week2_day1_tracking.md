## Week 2 Day 1: tracking vs per-frame labels (species_v2, conf 0.25, every 3rd frame)

boxes and alerts: correct / wrong label (alerts: unknown_animal in brackets). flicker: label changes on the same tracked object. individuals: confirmed tracks (>= 5 detections) per final label.

| Clip | expected | boxes W1 | boxes W2 | flicker W1 | flicker W2 | alerts W1 | alerts W2 | individuals (W2) |
|---|---|---|---|---|---|---|---|---|
| boar_berlin | wild_boar | 40 / 21 | 39 / 3 | 8 | 1 | 1 / 2 (0) | 3 / 0 (0) | wild_boar 2, mugger 1 |
| boar_bulgaria | wild_boar | 0 / 29 | 0 / 25 | 0 | 0 | 0 / 1 (1) | 0 / 1 (1) | unknown_animal 1, mugger 1 |
| camtrap_general | none | 0 / 37 | 0 / 26 | 9 | 0 | 0 / 1 (1) | 0 / 1 (2) | unknown_animal 2, nilgai 1 |
| camtrap_jaguarundi | none | 0 / 31 | 0 / 41 | 13 | 1 | 0 / 3 (2) | 0 / 2 (1) | wild_boar 1, leopard 1, unknown_animal 1 |
| crocodile_nile | mugger | 0 / 41 | 0 / 36 | 0 | 0 | 0 / 1 (2) | 0 / 2 (2) | unknown_animal 2, person 2 |
| gazelle_hluhluwe | none | 0 / 201 | 0 / 189 | 1 | 1 | 0 / 5 (2) | 0 / 2 (3) | unknown_animal 2, nilgai 1, chinkara 1 |
| human_hiking | person | 388 / 28 | 382 / 16 | 6 | 0 | 3 / 5 (2) | 2 / 1 (1) | person 2, unknown_animal 1, indian_peafowl 1 |
| hyena_spotted | none | 0 / 1 | 0 / 0 | 0 | 0 | 0 / 1 (1) | 0 / 0 (1) | unknown_animal 1 |
| jackals | golden_jackal | 827 / 68 | 1055 / 7 | 126 | 3 | 3 / 4 (3) | 9 / 0 (1) | golden_jackal 9, unknown_animal 1 |
| leopard_india | leopard | 155 / 0 | 155 / 0 | 0 | 0 | 2 / 0 (0) | 1 / 0 (0) | leopard 1 |
| leopard_tree | leopard | 67 / 0 | 66 / 0 | 0 | 0 | 1 / 0 (0) | 1 / 0 (0) | leopard 1 |
| nilgai_zoo | nilgai | 0 / 19 | 0 / 2 | 0 | 0 | 0 / 1 (3) | 0 / 0 (2) | unknown_animal 2 |
| peafowl_running | indian_peafowl | 0 / 4 | 0 / 0 | 0 | 0 | 0 / 2 (1) | 0 / 0 (0) | - |
| peafowl_walking | indian_peafowl | 170 / 0 | 166 / 0 | 0 | 0 | 2 / 0 (0) | 2 / 0 (0) | indian_peafowl 2 |
| **total** | | 1647 / 480 | 1863 / 345 | 163 | 6 | 12 / 26 (18) | 18 / 9 (14) | |

## v2 vs v3 in the full video pipeline

Confirmed tracks per label. Person model, unknown-animal detector and tracking included, no sound.
0.40 (v2) and 0.50 (v3) are the best-F1 thresholds of the v2 validation split.

| Clip | expected | v2 @ 0.30 | v2 @ 0.40 | v3 @ 0.30 | v3 @ 0.50 |
|---|---|---|---|---|---|
| boar_berlin | wild_boar | wild_boar 2, mugger 1 | wild_boar 2, mugger 1 | wild_boar 2, mugger 1 | wild_boar 1, mugger 1 |
| boar_bulgaria | wild_boar | unknown_animal 1, mugger 1 | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| camtrap_general | none | unknown_animal 2, nilgai 1 | unknown_animal 2, nilgai 1 | unknown_animal 2, nilgai 1 | unknown_animal 2, nilgai 1 |
| camtrap_jaguarundi | none | wild_boar 1, unknown_animal 1 | wild_boar 1, leopard 1, unknown_animal 1 | wild_boar 1, unknown_animal 1 | wild_boar 1, unknown_animal 1 |
| crocodile_nile | mugger | unknown_animal 2, person 2 | unknown_animal 2, person 2 | unknown_animal 2, person 2 | unknown_animal 2, person 2 |
| gazelle_hluhluwe | none | unknown_animal 2, nilgai 1, chinkara 1 | unknown_animal 2, nilgai 1, chinkara 1 | unknown_animal 3, chinkara 1 | unknown_animal 3, chinkara 1 |
| human_hiking | person | person 2, unknown_animal 1, indian_peafowl 1 | person 2, unknown_animal 1, wild_boar 1 | person 2, wild_boar 2 | person 2, unknown_animal 1, wild_boar 1 |
| hyena_spotted | none | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| jackals | golden_jackal | golden_jackal 7, unknown_animal 1 | golden_jackal 6, striped_hyena 1, unknown_animal 1 | golden_jackal 6, unknown_animal 2 | golden_jackal 4, unknown_animal 2 |
| leopard_india | leopard | leopard 1 | leopard 1 | leopard 1 | leopard 1 |
| leopard_tree | leopard | leopard 1 | leopard 1 | leopard 1 | leopard 1 |
| nilgai_zoo | nilgai | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 |
| peafowl_running | indian_peafowl | - | - | - | - |
| peafowl_walking | indian_peafowl | indian_peafowl 2 | indian_peafowl 2 | indian_peafowl 2 | indian_peafowl 2 |
| **clips where the expected label is found** | | 6 / 10 | 6 / 10 | 6 / 10 | 6 / 10 |
| **tracks with a wrong species** | | 7 | 8 | 6 | 5 |

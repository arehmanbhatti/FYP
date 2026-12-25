## v4 vs v5 in the full video pipeline

Confirmed tracks per label. Person model, unknown-animal detector and tracking included, no sound.
0.40 is the pipeline's threshold. Another one is the model's best-F1 one on the v2 validation split.

| Clip | expected | v4 @ 0.40 | v5 @ 0.30 | v5 @ 0.40 |
|---|---|---|---|---|
| boar_berlin | wild_boar | mugger 2, wild_boar 1 | mugger 2 | mugger 2 |
| boar_bulgaria | wild_boar | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| camtrap_general | none | nilgai 2, unknown_animal 2 | unknown_animal 3 | unknown_animal 3 |
| camtrap_jaguarundi | none | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 |
| crocodile_nile | mugger | unknown_animal 2, person 2 | unknown_animal 2, person 2, mugger 1 | unknown_animal 2, person 2 |
| gazelle_hluhluwe | none | unknown_animal 3 | unknown_animal 4 | unknown_animal 4 |
| human_hiking | person | person 2, wild_boar 2 | person 2, wild_boar 2 | person 2, wild_boar 2 |
| hyena_spotted | none | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| jackals | golden_jackal | golden_jackal 7, nilgai 1 | golden_jackal 5, unknown_animal 2 | golden_jackal 5, unknown_animal 2 |
| leopard_india | leopard | leopard 1 | leopard 1 | leopard 1 |
| leopard_tree | leopard | leopard 2 | leopard 4 | leopard 2 |
| nilgai_zoo | nilgai | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 |
| peafowl_running | indian_peafowl | - | - | - |
| peafowl_walking | indian_peafowl | indian_peafowl 1 | indian_peafowl 2 | indian_peafowl 2 |
| **clips where the expected label is found** | | 6 / 10 | 6 / 10 | 5 / 10 |
| **tracks with a wrong species** | | 7 | 4 | 4 |

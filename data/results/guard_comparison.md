## A person check before the species name, in the full video pipeline

Confirmed tracks per label, no sound, species confidence 0.40.

| Clip | expected | v4 | v4 + check | v7 | v7 + check |
|---|---|---|---|---|---|
| boar_berlin | wild_boar | mugger 2, wild_boar 1 | mugger 2, wild_boar 1 | mugger 1 | mugger 1 |
| boar_bulgaria | wild_boar | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| camtrap_general | none | nilgai 2, unknown_animal 2 | nilgai 2, unknown_animal 2 | unknown_animal 3 | unknown_animal 3 |
| camtrap_jaguarundi | none | unknown_animal 2 | unknown_animal 2 | leopard 1, unknown_animal 1 | leopard 1, unknown_animal 1 |
| crocodile_nile | mugger | unknown_animal 2, person 2 | unknown_animal 2, person 2 | unknown_animal 2, person 2 | unknown_animal 2, person 2 |
| gazelle_hluhluwe | none | unknown_animal 3 | unknown_animal 3 | unknown_animal 3, chinkara 1 | unknown_animal 3, chinkara 1 |
| human_hiking | person | person 2, wild_boar 2 | person 2, wild_boar 1 | wild_boar 4, person 2 | wild_boar 3, person 2 |
| hyena_spotted | none | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 | unknown_animal 1 |
| jackals | golden_jackal | golden_jackal 7, nilgai 1 | golden_jackal 7, nilgai 1 | golden_jackal 5, unknown_animal 2 | golden_jackal 5, unknown_animal 2 |
| leopard_india | leopard | leopard 1 | leopard 1 | leopard 1 | leopard 1 |
| leopard_tree | leopard | leopard 2 | leopard 2 | leopard 1 | leopard 1 |
| nilgai_zoo | nilgai | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 | unknown_animal 2 |
| peafowl_running | indian_peafowl | - | - | - | - |
| peafowl_walking | indian_peafowl | indian_peafowl 1 | indian_peafowl 1 | indian_peafowl 1 | indian_peafowl 1 |
| **clips where the expected label is found** | | 6 / 10 | 6 / 10 | 5 / 10 | 5 / 10 |
| **tracks with a wrong species** | | 7 | 6 | 7 | 6 |
| **frames the check has to look at** | | 0 / 2287 | 993 / 2287 | 0 / 2287 | 1140 / 2287 |

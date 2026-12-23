## Week 2 Day 5: fusion of video tracks and audio events

Evidence window 5 s. Levels: LOW < MEDIUM < HIGH < CRITICAL.

### 1. The test clips with their own sound

| clip | expected | sounds heard | video only | video + audio |
|---|---|---|---|---|
| boar_berlin | wild_boar | animal (indian_peafowl) x1, animal x2 | LOW wild_boar x3, MEDIUM mugger | LOW wild_boar x3, MEDIUM mugger |
| boar_bulgaria | wild_boar | - | LOW unknown_animal, MEDIUM mugger | LOW unknown_animal, MEDIUM mugger |
| camtrap_general | none | animal x2 | LOW nilgai, LOW unknown_animal x2 | LOW nilgai, LOW unknown_animal x2 |
| camtrap_jaguarundi | none | - | LOW wild_boar, MEDIUM leopard, LOW unknown_animal | LOW wild_boar, MEDIUM leopard, LOW unknown_animal |
| crocodile_nile | mugger | threat (Vehicle) x4, human x1 | LOW unknown_animal x2, HIGH person x2 | LOW unknown_animal x2, MEDIUM sound: Vehicle, CRITICAL person x2 |
| gazelle_hluhluwe | none | - | LOW nilgai, LOW unknown_animal x3, MEDIUM chinkara | LOW nilgai, LOW unknown_animal x3, MEDIUM chinkara |
| human_hiking | person | human x1 | HIGH person x2, LOW unknown_animal, LOW indian_peafowl | HIGH person x2, LOW unknown_animal, LOW indian_peafowl |
| hyena_spotted | none | animal (indian_peafowl) x1 | LOW unknown_animal | LOW unknown_animal |
| jackals | golden_jackal | animal (wild_boar) x1 | LOW golden_jackal x9, LOW unknown_animal, MEDIUM chinkara | LOW golden_jackal x9, LOW unknown_animal, MEDIUM chinkara |
| leopard_india | leopard | - | MEDIUM leopard | MEDIUM leopard |
| leopard_tree | leopard | threat (Vehicle) x1 | MEDIUM leopard | MEDIUM leopard, HIGH leopard |
| nilgai_zoo | nilgai | animal x3, animal (indian_peafowl) x4, human x1 | LOW unknown_animal x2 | LOW unknown_animal x2 |
| peafowl_running | indian_peafowl | human x2 | - | - |
| peafowl_walking | indian_peafowl | human x5, animal (wild_boar) x2 | LOW indian_peafowl x2 | LOW indian_peafowl x2 |

### 2. Controlled test: the same clip with different sound tracks

Share of recordings for which the clip's highest alert reaches each level (L / M / H / C = low / medium / high / critical).

| sound track | n | human_hiking (person) | leopard_india (priority species) | jackals (other species) | nilgai_zoo (unknown animal) |
|---|---|---|---|---|---|
| none (video only) | 1 | 0% / 0% / 100% / 0% | 0% / 100% / 0% / 0% | 0% / 100% / 0% / 0% | 100% / 0% / 0% / 0% |
| threat | 120 | 0% / 0% / 9% / 91% | 0% / 9% / 91% / 0% | 0% / 100% / 0% / 0% | 9% / 91% / 0% / 0% |
| human | 120 | 0% / 0% / 97% / 3% | 0% / 97% / 3% / 0% | 0% / 100% / 0% / 0% | 97% / 3% / 0% / 0% |
| confuser | 180 | 0% / 0% / 99% / 1% | 0% / 99% / 1% / 0% | 0% / 100% / 0% / 0% | 99% / 1% / 0% / 0% |
| background | 160 | 0% / 0% / 96% / 4% | 0% / 96% / 4% / 0% | 0% / 100% / 0% / 0% | 96% / 4% / 0% / 0% |
| indian_peafowl | 80 | 0% / 0% / 91% / 9% | 0% / 91% / 9% / 0% | 0% / 99% / 1% / 0% | 91% / 9% / 0% / 0% |
| golden_jackal | 79 | 0% / 0% / 96% / 4% | 0% / 96% / 4% / 0% | 0% / 96% / 4% / 0% | 96% / 4% / 0% / 0% |
| wild_boar | 40 | 0% / 0% / 92% / 8% | 0% / 92% / 8% / 0% | 0% / 100% / 0% / 0% | 92% / 8% / 0% / 0% |

Most confident species claim in each recording, by sound track. This is what the first version used as the animal's name; the final rule only shows it as a hint:

| sound track | indian_peafowl | golden_jackal | wild_boar | no hint |
|---|---|---|---|---|
| threat | 0% | 0% | 4% | 96% |
| human | 0% | 0% | 21% | 79% |
| confuser | 26% | 22% | 29% | 22% |
| background | 7% | 10% | 8% | 76% |
| indian_peafowl | 71% | 0% | 4% | 25% |
| golden_jackal | 37% | 37% | 6% | 20% |
| wild_boar | 22% | 0% | 35% | 42% |

Jackals clip: share of recordings that confirm the jackal by its call at the moment of an alert: threat 0%, human 0%, confuser 23%, background 11%, indian_peafowl 0%, golden_jackal 34%, wild_boar 0%

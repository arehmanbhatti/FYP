## Week 2 Day 2: audio test set check

Duration and loudness are medians. 'YAMNet top class' = most common top-1 class over the label's files.

| group | label | files | decode errors | median s | median dBFS | silent | music | most common YAMNet top class |
|---|---|---|---|---|---|---|---|---|
| background | chirping_birds | 20 | 0 | 5.0 | -29 | 0 | 0 | Animal (13/20) |
| background | crackling_fire | 20 | 0 | 5.0 | -33 | 0 | 0 | Fire (3/20) |
| background | crickets | 20 | 0 | 5.0 | -33 | 0 | 0 | Animal (5/20) |
| background | insects | 20 | 0 | 5.0 | -25 | 0 | 1 | Insect (9/20) |
| background | rain | 20 | 0 | 5.0 | -22 | 0 | 0 | Water (13/20) |
| background | thunderstorm | 20 | 0 | 5.0 | -21 | 0 | 0 | Thunderstorm (17/20) |
| background | water_drops | 20 | 0 | 5.0 | -38 | 0 | 3 | Silence (8/20) |
| background | wind | 20 | 0 | 5.0 | -20 | 0 | 0 | Vehicle (12/20) |
| confuser | cat | 20 | 0 | 5.0 | -23 | 0 | 0 | Domestic animals, pets (5/20) |
| confuser | cow | 20 | 0 | 5.0 | -17 | 0 | 2 | Silence (6/20) |
| confuser | crow | 20 | 0 | 5.0 | -22 | 0 | 0 | Animal (9/20) |
| confuser | dog | 20 | 0 | 5.0 | -21 | 0 | 0 | Animal (10/20) |
| confuser | frog | 20 | 0 | 5.0 | -20 | 0 | 0 | Frog (14/20) |
| confuser | hen | 20 | 0 | 5.0 | -19 | 0 | 0 | Animal (18/20) |
| confuser | pig | 20 | 0 | 5.0 | -17 | 0 | 0 | Animal (11/20) |
| confuser | rooster | 20 | 0 | 5.0 | -18 | 0 | 0 | Animal (11/20) |
| confuser | sheep | 20 | 0 | 5.0 | -25 | 0 | 0 | Sheep (7/20) |
| human | breathing | 20 | 0 | 5.0 | -29 | 0 | 0 | Snort (5/20) |
| human | clapping | 20 | 0 | 5.0 | -21 | 0 | 0 | Applause (7/20) |
| human | coughing | 20 | 0 | 5.0 | -26 | 0 | 0 | Silence (12/20) |
| human | footsteps | 20 | 0 | 5.0 | -30 | 0 | 0 | Walk, footsteps (8/20) |
| human | laughing | 20 | 0 | 5.0 | -20 | 0 | 0 | Speech (10/20) |
| human | sneezing | 20 | 0 | 5.0 | -25 | 0 | 0 | Silence (17/20) |
| species | golden_jackal | 80 | 1 | 20.0 | -43 | 2 | 1 | Animal (38/79) |
| species | indian_peafowl | 80 | 0 | 9.2 | -35 | 1 | 0 | Animal (46/80) |
| species | leopard | 3 | 0 | 5.5 | -23 | 0 | 0 | Wild animals (1/3) |
| species | wild_boar | 40 | 0 | 12.2 | -38 | 0 | 1 | Silence (10/40) |
| threat | car_horn | 20 | 0 | 5.0 | -20 | 0 | 0 | Silence (9/20) |
| threat | chainsaw | 20 | 0 | 5.0 | -16 | 0 | 0 | Chainsaw (10/20) |
| threat | engine | 20 | 0 | 5.0 | -21 | 0 | 0 | Vehicle (14/20) |
| threat | fireworks | 20 | 0 | 5.0 | -31 | 0 | 0 | Fireworks (9/20) |
| threat | hand_saw | 20 | 0 | 5.0 | -22 | 0 | 2 | Wood (9/20) |
| threat | helicopter | 20 | 0 | 5.0 | -16 | 0 | 0 | Vehicle (18/20) |

## Sound tracks of the 14 test clips

| clip | duration s | dBFS | flags | YAMNet top 3 (mean score) |
|---|---|---|---|---|
| boar_berlin | 6.3 | -43 | - | Animal 0.30, Outside, rural or natural 0.26, Wild animals 0.23 |
| boar_bulgaria | 10.0 | -120 | silent | Silence 1.00, Speech 0.00, Music 0.00 |
| camtrap_general | 10.0 | -44 | - | Animal 0.77, Livestock, farm animals, working animals 0.41, Fowl 0.33 |
| camtrap_jaguarundi | 15.0 | -62 | silent | Silence 0.86, Animal 0.01, Wild animals 0.00 |
| crocodile_nile | 20.6 | -42 | - | Vehicle 0.41, Motor vehicle (road) 0.11, Car 0.10 |
| gazelle_hluhluwe | 0.0 | -120 | no audio | - |
| human_hiking | 25.0 | -41 | - | Pink noise 0.30, Rustle 0.17, Water 0.17 |
| hyena_spotted | 3.2 | -39 | - | Vehicle 0.18, Outside, rural or natural 0.13, Animal 0.10 |
| jackals | 24.4 | -31 | - | Outside, rural or natural 0.09, Inside, small room 0.08, Wind 0.08 |
| leopard_india | 15.4 | -11 | music | Music 0.88, New-age music 0.06, Choir 0.03 |
| leopard_tree | 8.4 | -27 | - | Vehicle 0.70, Motor vehicle (road) 0.13, Truck 0.10 |
| nilgai_zoo | 20.9 | -48 | - | Animal 0.32, Bird 0.21, Wild animals 0.21 |
| peafowl_running | 23.0 | -34 | - | Speech 0.74, White noise 0.07, Noise 0.03 |
| peafowl_walking | 15.4 | -50 | - | Speech 0.22, Breathing 0.17, Snoring 0.14 |

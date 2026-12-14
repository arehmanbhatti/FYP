## Week 2 Day 4: species from calls (YAMNet embeddings + logistic regression)

Species recordings: peafowl 80, jackal 79, boar 40 (iNaturalist, 135 recordists). 5-fold cross-validation grouped by recordist.

### 1. Why there is no "other" class

A classifier on the same features tells an iNaturalist recording from an ESC-50 clip with **92%** accuracy (grouped cross-validation). A species-vs-other class would mostly learn the recording source, so confusers are tested as open-set rejection instead (section 4).

### 2. Baseline: pretrained YAMNet class mapping

Accuracy **51%** (balanced: 47%).

| true \ predicted | peafowl | jackal | boar | recall |
|---|---|---|---|---|
| peafowl (80) | 73 | 5 | 2 | 91% |
| jackal (79) | 58 | 18 | 3 | 23% |
| boar (40) | 25 | 4 | 11 | 28% |

### 3. Classifier on YAMNet embeddings

| pooling | accuracy | balanced accuracy |
|---|---|---|
| mean | 66% | 65% |
| max | 73% | 72% |
| mean+max | 71% | 69% |

Confusion matrix, max pooling:

| true \ predicted | peafowl | jackal | boar | recall |
|---|---|---|---|---|
| peafowl (80) | 60 | 7 | 13 | 75% |
| jackal (79) | 12 | 59 | 8 | 75% |
| boar (40) | 11 | 3 | 26 | 65% |

### 4. Open-set rejection: species claims on sounds it was never trained on

A species is claimed only if its probability >= threshold. First row: share of true species recordings still accepted (and correct), out-of-fold. Other rows: share of ESC-50 clips that get a species claim (false claims, lower is better), and which species is claimed most.

| clips | n | >= 0.5 | >= 0.7 | >= 0.9 | most claimed (>= 0.7) |
|---|---|---|---|---|---|
| target species (correct) | 199 | 69% | 59% | 41% | - |
| confuser: cat | 20 | 90% | 65% | 50% | peafowl (10) |
| confuser: cow | 20 | 95% | 60% | 30% | jackal (11) |
| confuser: crow | 20 | 100% | 85% | 55% | peafowl (16) |
| confuser: dog | 20 | 100% | 80% | 30% | boar (15) |
| confuser: frog | 20 | 95% | 80% | 60% | jackal (10) |
| confuser: hen | 20 | 95% | 70% | 35% | jackal (13) |
| confuser: pig | 20 | 100% | 100% | 90% | boar (20) |
| confuser: rooster | 20 | 100% | 90% | 65% | jackal (17) |
| confuser: sheep | 20 | 100% | 70% | 40% | boar (13) |
| human: breathing | 20 | 100% | 100% | 100% | boar (20) |
| human: clapping | 20 | 100% | 100% | 90% | boar (20) |
| human: coughing | 20 | 100% | 100% | 95% | boar (20) |
| human: footsteps | 20 | 100% | 90% | 65% | boar (18) |
| human: laughing | 20 | 100% | 100% | 95% | boar (20) |
| human: sneezing | 20 | 100% | 100% | 100% | boar (20) |
| background: chirping_birds | 20 | 95% | 55% | 5% | boar (8) |
| background: crackling_fire | 20 | 90% | 35% | 25% | boar (5) |
| background: crickets | 20 | 90% | 55% | 20% | peafowl (5) |
| background: insects | 20 | 100% | 80% | 55% | jackal (14) |
| background: rain | 20 | 95% | 85% | 40% | boar (14) |
| background: thunderstorm | 20 | 100% | 60% | 20% | boar (7) |
| background: water_drops | 20 | 100% | 80% | 55% | boar (15) |
| background: wind | 20 | 85% | 50% | 15% | peafowl (6) |
| threat: car_horn | 20 | 100% | 95% | 60% | peafowl (19) |
| threat: chainsaw | 20 | 100% | 70% | 25% | boar (13) |
| threat: engine | 20 | 95% | 70% | 30% | boar (10) |
| threat: fireworks | 20 | 95% | 65% | 20% | boar (12) |
| threat: hand_saw | 20 | 100% | 100% | 95% | boar (20) |
| threat: helicopter | 20 | 90% | 45% | 5% | peafowl (7) |
| **all confuser** | 180 | 97% | 78% | 51% | |
| **all human** | 120 | 100% | 98% | 91% | |
| **all background** | 160 | 94% | 62% | 29% | |
| **all threat** | 120 | 97% | 74% | 39% | |

### 5. Rejecting with the Day 3 categories or with embedding distance

Species recordings: share kept by the rule and correctly named (out-of-fold). ESC-50 groups: share that would get a species claim (lower is better).

| rule | species kept and correct | confuser | human | background | threat |
|---|---|---|---|---|---|
| none (classifier alone) | 73% | 100% | 100% | 100% | 100% |
| animal >= 0.3 | 67% | 98% | 22% | 37% | 6% |
| animal >= 0.3 and above human, threat | 61% | 95% | 11% | 36% | 2% |
| animal >= 0.3, human and threat < 0.3 | 38% | 70% | 2% | 29% | 1% |
| distance <= 80th percentile of species | 59% | 28% | 38% | 44% | 12% |
| distance <= 95th percentile of species | 70% | 64% | 65% | 82% | 46% |

Background clips claimed with "animal >= 0.3 and above human, threat": chirping_birds 100%, crackling_fire 25%, crickets 70%, insects 85%, rain 5%, thunderstorm 0%, water_drops 0%, wind 5%

## Week 2 Day 3: threat alarm rule

Share of files that raise a threat alarm. Threat column = recall (higher is better); every other column = false alarms (lower is better).

### 1. Baseline: threshold and consecutive frames (k)

| rule | threat | human | confuser | species | background | wind | rain | thunderstorm |
|---|---|---|---|---|---|---|---|---|
| thr 0.2, k 1 | 98% | 11% | 9% | 26% | 38% | 85% | 45% | 85% |
| thr 0.2, k 2 | 93% | 6% | 3% | 11% | 24% | 70% | 30% | 65% |
| thr 0.2, k 3 | 88% | 2% | 1% | 8% | 16% | 60% | 10% | 40% |
| thr 0.3, k 1 | 98% | 9% | 6% | 16% | 31% | 75% | 40% | 85% |
| thr 0.3, k 2 | 92% | 3% | 3% | 7% | 15% | 55% | 15% | 40% |
| thr 0.3, k 3 | 86% | 2% | 0% | 6% | 9% | 45% | 5% | 10% |
| thr 0.4, k 1 | 96% | 5% | 4% | 12% | 23% | 60% | 30% | 70% |
| thr 0.4, k 2 | 88% | 3% | 1% | 6% | 12% | 45% | 5% | 35% |
| thr 0.4, k 3 | 81% | 1% | 0% | 3% | 4% | 20% | 0% | 10% |
| thr 0.5, k 1 | 95% | 5% | 2% | 8% | 20% | 55% | 25% | 60% |
| thr 0.5, k 2 | 83% | 2% | 0% | 4% | 9% | 40% | 0% | 20% |
| thr 0.5, k 3 | 71% | 1% | 0% | 2% | 3% | 20% | 0% | 5% |

### 2. "Vehicle" needs a specific vehicle class (thr 0.3, k 2)

| rule | threat | human | confuser | species | background | wind | rain | thunderstorm |
|---|---|---|---|---|---|---|---|---|
| specific class >= 0.05 | 92% | 3% | 2% | 7% | 14% | 50% | 15% | 40% |
| specific class >= 0.1 | 92% | 3% | 2% | 6% | 12% | 40% | 5% | 40% |
| specific class >= 0.15 | 91% | 3% | 1% | 6% | 6% | 10% | 0% | 35% |
| specific class >= 0.2 | 85% | 3% | 1% | 5% | 6% | 5% | 0% | 35% |

### 3-4. Thunder veto and music / silence gate (thr 0.3, specific >= 0.15, k 2)

| rule | threat | human | confuser | species | background | wind | rain | thunderstorm |
|---|---|---|---|---|---|---|---|---|
| no veto | 91% | 3% | 1% | 6% | 6% | 10% | 0% | 35% |
| thunder veto >= 0.05 | 91% | 3% | 1% | 6% | 4% | 10% | 0% | 15% |
| thunder veto >= 0.1 | 91% | 3% | 1% | 6% | 4% | 10% | 0% | 15% |
| thunder veto >= 0.2 | 91% | 3% | 1% | 6% | 5% | 10% | 0% | 25% |
| veto 0.05 + music / silence gate | 91% | 3% | 1% | 6% | 4% | 10% | 0% | 15% |

Music / silence gate: 2369 of 13706 frames gated, alarms unchanged (those frames never carry a threat score >= thr).

### Chosen rule: thr 0.3, "Vehicle" needs specific class >= 0.15, thunder veto 0.05, 2 consecutive frames

| | baseline (thr 0.3, k 1) | chosen |
|---|---|---|
| threat | 98% | 91% |
| human | 9% | 3% |
| confuser | 6% | 1% |
| species | 16% | 6% |
| background | 31% | 4% |
| wind | 75% | 10% |
| rain | 40% | 0% |
| thunderstorm | 85% | 15% |

Recall per threat label (chosen rule): chainsaw 100%, engine 95%, hand_saw 85%, car_horn 80%, helicopter 95%, fireworks 90%

The rule was chosen on this same test set (20 files per label), so these numbers are optimistic.

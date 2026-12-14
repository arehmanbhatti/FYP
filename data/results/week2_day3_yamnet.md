## Week 2 Day 3: pretrained YAMNet mapped to our categories

Share of files whose peak category score (max over 0.96 s frames) is >= threshold. Expected category in bold.

### threshold 0.1

| group | files | threat | human | animal | background |
|---|---|---|---|---|---|
| background | 160 | 55% | 19% | 54% | **71%** |
| confuser | 180 | 16% | 47% | **98%** | 9% |
| human | 120 | 18% | **92%** | 34% | 17% |
| species | 202 | 47% | 64% | **95%** | 59% |
| threat | 120 | **98%** | 18% | 11% | 22% |

### threshold 0.2

| group | files | threat | human | animal | background |
|---|---|---|---|---|---|
| background | 160 | 38% | 12% | 42% | **57%** |
| confuser | 180 | 9% | 33% | **98%** | 5% |
| human | 120 | 11% | **88%** | 24% | 11% |
| species | 202 | 26% | 48% | **93%** | 42% |
| threat | 120 | **98%** | 8% | 7% | 8% |

### threshold 0.3

| group | files | threat | human | animal | background |
|---|---|---|---|---|---|
| background | 160 | 31% | 8% | 37% | **51%** |
| confuser | 180 | 6% | 26% | **98%** | 4% |
| human | 120 | 9% | **86%** | 22% | 8% |
| species | 202 | 16% | 38% | **88%** | 32% |
| threat | 120 | **98%** | 5% | 6% | 4% |

### threshold 0.5

| group | files | threat | human | animal | background |
|---|---|---|---|---|---|
| background | 160 | 20% | 4% | 31% | **33%** |
| confuser | 180 | 2% | 18% | **96%** | 2% |
| human | 120 | 5% | **80%** | 19% | 2% |
| species | 202 | 8% | 24% | **79%** | 15% |
| threat | 120 | **95%** | 2% | 2% | 2% |

Wind clips with a threat peak >= 0.3 (false threat alarm): 15 of 20

## v7 made as strict as v4

On 787 validation negatives v4 at 0.40 raises 124 false alarms, v7 at 0.40 124. v7 needs 0.40 to raise no more than v4.

| Photos | Model | conf | precision | recall | false alarms |
|---|---|---|---|---|---|
| v2 test (316 + 248) | v4 | 0.40 | 0.94 | 0.74 | 28 / 248 |
| v2 test (316 + 248) | v7 | 0.40 | 0.95 | 0.77 | 40 / 248 |
| camera trap test (301 + 105) | v4 | 0.40 | 0.92 | 0.56 | 17 / 105 |
| camera trap test (301 + 105) | v7 | 0.40 | 0.96 | 0.81 | 23 / 105 |

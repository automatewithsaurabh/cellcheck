# Detection: does the station still match the cell model?

Split-conformal threshold per region on 100 normal calibration frames; false-alarm rate (FAR) and detection rate (TPR) on held-out test frames. MDD = minimum detectable displacement (smallest magnitude from which every larger one is detected in >= 90 % of test frames).

## pixel · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.03 | 12 | 0.00 | 0.00 | 0.00 | 0.00 | 0.33 | 0.50 | 1.00 | 1.00 |
| reject_rack | 0.07 | 20 | 0.00 | 0.00 | 0.17 | 0.17 | 0.33 | 0.50 | 0.67 | 1.00 |
| body | 0.07 | 12 | 0.17 | 0.00 | 0.00 | 0.00 | 0.33 | 0.17 | 1.00 | 1.00 |

Whole frame: FAR 0.00; missing TPR 0.67 (AUROC 0.95), foreign TPR 0.33 (AUROC 0.79)

## pixel · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.01 | 20 | 0.17 | 0.00 | 0.00 | 0.00 | 0.00 | 0.33 | 0.83 | 1.00 |
| reject_rack | 0.07 | None | 0.17 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 |

Whole frame: FAR 0.07; missing TPR 0.00 (AUROC 0.91), foreign TPR 0.33 (AUROC 0.81)

## dinov2_s · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.06 | None | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 0.50 |
| reject_rack | 0.04 | None | 0.00 | 0.00 | 0.17 | 0.00 | 0.00 | 0.17 | 0.17 | 0.67 |
| body | 0.03 | None | 0.00 | 0.00 | 0.17 | 0.00 | 0.00 | 0.00 | 0.17 | 0.33 |

Whole frame: FAR 0.06; missing TPR 0.00 (AUROC 0.58), foreign TPR 0.33 (AUROC 0.84)

## dinov2_s · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.08 | 12 | 0.00 | 0.00 | 0.00 | 0.50 | 0.17 | 0.83 | 1.00 | 1.00 |
| reject_rack | 0.02 | 20 | 0.00 | 0.00 | 0.00 | 0.17 | 0.00 | 0.50 | 0.67 | 1.00 |

Whole frame: FAR 0.05; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.79)

## dinov3_s · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.05 | None | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 0.17 | 0.17 | 0.67 |
| reject_rack | 0.04 | None | 0.00 | 0.00 | 0.33 | 0.00 | 0.17 | 0.17 | 0.67 | 0.67 |
| body | 0.09 | None | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 0.00 | 0.00 | 0.17 |

Whole frame: FAR 0.04; missing TPR 0.33 (AUROC 0.71), foreign TPR 1.00 (AUROC 0.99)

## dinov3_s · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.04 | 12 | 0.33 | 0.00 | 0.17 | 0.00 | 0.00 | 0.33 | 1.00 | 1.00 |
| reject_rack | 0.03 | 20 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.33 | 0.67 | 1.00 |

Whole frame: FAR 0.04; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.89)

## siglip2_b · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.08 | 20 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.50 | 0.67 | 1.00 |
| reject_rack | 0.05 | None | 0.00 | 0.17 | 0.00 | 0.00 | 0.17 | 0.17 | 0.33 | 0.83 |
| body | 0.02 | None | 0.17 | 0.00 | 0.00 | 0.00 | 0.00 | 0.17 | 0.17 | 0.50 |

Whole frame: FAR 0.04; missing TPR 0.00 (AUROC 0.54), foreign TPR 0.83 (AUROC 0.98)

## siglip2_b · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.09 | 5 | 0.00 | 0.00 | 0.33 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 0.03 | 20 | 0.00 | 0.00 | 0.00 | 0.17 | 0.17 | 0.33 | 0.50 | 1.00 |

Whole frame: FAR 0.03; missing TPR 0.67 (AUROC 0.98), foreign TPR 0.67 (AUROC 0.79)

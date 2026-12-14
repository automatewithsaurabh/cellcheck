# Detection: does the station still match the cell model?

Split-conformal threshold per region on 100 normal calibration frames; false-alarm rate (FAR) and detection rate (TPR) on held-out test frames. MDD = minimum detectable displacement (smallest magnitude from which every larger one is detected in >= 90 % of test frames).

## pixel · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 0.96 | 1 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| body | 0.98 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 1.00; missing TPR 1.00 (AUROC 0.95), foreign TPR 1.00 (AUROC 0.79)

## pixel · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.58 | 3 | 1.00 | 0.33 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 0.35 | 5 | 0.17 | 0.33 | 0.83 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.58; missing TPR 1.00 (AUROC 0.91), foreign TPR 1.00 (AUROC 0.81)

## dinov2_s · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| body | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 1.00; missing TPR 1.00 (AUROC 0.58), foreign TPR 1.00 (AUROC 0.84)

## dinov2_s · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.80 | 3 | 1.00 | 0.67 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.87; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.83 (AUROC 0.79)

## dinov3_s · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| body | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 1.00; missing TPR 1.00 (AUROC 0.71), foreign TPR 1.00 (AUROC 0.99)

## dinov3_s · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 1.00; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 0.89)

## siglip2_b · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 3 | 1.00 | 1.00 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| body | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 1.00; missing TPR 1.00 (AUROC 0.54), foreign TPR 1.00 (AUROC 0.98)

## siglip2_b · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.66 | 3 | 0.83 | 0.50 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 1.00 | 0.5 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.81; missing TPR 1.00 (AUROC 0.98), foreign TPR 0.83 (AUROC 0.79)

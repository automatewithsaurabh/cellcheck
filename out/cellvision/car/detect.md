# Detection: does the station still match the cell model?

Split-conformal threshold per region on 100 normal calibration frames; false-alarm rate (FAR) and detection rate (TPR) on held-out test frames. MDD = minimum detectable displacement (smallest magnitude from which every larger one is detected in >= 90 % of test frames).

## pixel · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.01 | 8 | 0.06 | 0.11 | 0.17 | 0.06 | 0.61 | 0.94 | 1.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| reject_rack | 0.03 | 12 | 0.00 | 0.06 | 0.06 | 0.22 | 0.56 | 0.78 | 0.94 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| body | 0.08 | 8 | 0.06 | 0.22 | 0.17 | 0.44 | 0.72 | 1.00 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.09; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 1.00)

## pixel · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.02 | 5 | 0.00 | 0.17 | 0.39 | 0.56 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |
| reject_rack | 0.00 | 8 | 0.00 | 0.06 | 0.33 | 0.39 | 0.89 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |

Whole frame: FAR 0.02; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.79)

## pixel · camera `pillar` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.02 | 5 | 0.06 | 0.06 | 0.50 | 0.83 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.02; foreign TPR 1.00 (AUROC 1.00)

## dinov2_s · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.02 | 8 | 0.06 | 0.06 | 0.17 | 0.28 | 0.78 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| reject_rack | 0.05 | 8 | 0.00 | 0.17 | 0.17 | 0.39 | 0.72 | 0.94 | 1.00 | 1.00 | 0.50 | 0.50 | 1.00 | 1.00 |
| body | 0.04 | 8 | 0.11 | 0.11 | 0.17 | 0.22 | 0.56 | 1.00 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.06; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 1.00)

## dinov2_s · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.01 | 12 | 0.00 | 0.00 | 0.22 | 0.28 | 0.67 | 0.89 | 1.00 | 1.00 | 0.00 | 0.50 | 0.00 | 1.00 |
| reject_rack | 0.01 | 8 | 0.06 | 0.11 | 0.50 | 0.61 | 0.83 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.03; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.78)

## dinov2_s · camera `pillar` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.03 | 12 | 0.06 | 0.00 | 0.17 | 0.11 | 0.61 | 0.89 | 1.00 | 1.00 |

Whole frame: FAR 0.03; foreign TPR 1.00 (AUROC 1.00)

## dinov2_b · camera `overview` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.15 | 8 | 0.11 | 0.11 | 0.39 | 0.28 | 0.83 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |
| reject_rack | 0.03 | 8 | 0.00 | 0.06 | 0.17 | 0.28 | 0.67 | 0.94 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| body | 0.04 | 12 | 0.11 | 0.11 | 0.06 | 0.06 | 0.28 | 0.78 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.07; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 1.00)

## dinov2_b · camera `feeder` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.01 | 8 | 0.06 | 0.17 | 0.22 | 0.22 | 0.83 | 0.94 | 1.00 | 1.00 | 0.00 | 0.50 | 0.50 | 1.00 |
| reject_rack | 0.03 | 8 | 0.06 | 0.00 | 0.39 | 0.61 | 0.78 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.01; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.82)

## dinov2_b · camera `pillar` · alpha 0.05 · grid 48x36

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.05 | 8 | 0.06 | 0.17 | 0.17 | 0.50 | 0.72 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.05; foreign TPR 1.00 (AUROC 1.00)

## dinov3_s · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.03 | 8 | 0.00 | 0.06 | 0.17 | 0.39 | 0.67 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| reject_rack | 0.11 | 8 | 0.11 | 0.06 | 0.11 | 0.56 | 0.78 | 1.00 | 1.00 | 1.00 | 0.50 | 0.50 | 1.00 | 1.00 |
| body | 0.04 | 5 | 0.00 | 0.00 | 0.00 | 0.22 | 1.00 | 1.00 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.04; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 1.00)

## dinov3_s · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.03 | 5 | 0.00 | 0.28 | 0.56 | 0.72 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 |
| reject_rack | 0.06 | 8 | 0.11 | 0.22 | 0.33 | 0.56 | 0.83 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.04; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.95)

## dinov3_s · camera `pillar` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.03 | 8 | 0.00 | 0.00 | 0.11 | 0.22 | 0.89 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.03; foreign TPR 1.00 (AUROC 1.00)

## dinov3_b · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.03 | 8 | 0.00 | 0.17 | 0.22 | 0.33 | 0.83 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 1.00 |
| reject_rack | 0.03 | 8 | 0.17 | 0.11 | 0.17 | 0.50 | 0.78 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |
| body | 0.08 | 8 | 0.00 | 0.00 | 0.00 | 0.06 | 0.78 | 0.94 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.08; missing TPR 1.00 (AUROC 1.00), foreign TPR 1.00 (AUROC 1.00)

## dinov3_b · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.04 | 5 | 0.00 | 0.22 | 0.56 | 0.78 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 1.00 |
| reject_rack | 0.01 | 8 | 0.17 | 0.22 | 0.44 | 0.61 | 0.72 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.07; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.91)

## dinov3_b · camera `pillar` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.03 | 8 | 0.00 | 0.00 | 0.22 | 0.28 | 0.89 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.03; foreign TPR 1.00 (AUROC 1.00)

## siglip2_b · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.07 | 12 | 0.11 | 0.11 | 0.17 | 0.39 | 0.61 | 0.89 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 1.00 |
| reject_rack | 0.05 | 12 | 0.06 | 0.00 | 0.06 | 0.06 | 0.56 | 0.83 | 0.94 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 |
| body | 0.08 | 8 | 0.11 | 0.06 | 0.28 | 0.44 | 0.89 | 1.00 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.09; missing TPR 1.00 (AUROC 0.99), foreign TPR 1.00 (AUROC 1.00)

## siglip2_b · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.02 | 5 | 0.00 | 0.06 | 0.17 | 0.44 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| reject_rack | 0.01 | 5 | 0.00 | 0.17 | 0.28 | 0.61 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.03; missing TPR 1.00 (AUROC 1.00), foreign TPR 0.67 (AUROC 0.91)

## siglip2_b · camera `pillar` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.02 | 5 | 0.06 | 0.00 | 0.28 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 |

Whole frame: FAR 0.02; foreign TPR 1.00 (AUROC 1.00)

## clip_b · camera `overview` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.08 | 12 | 0.06 | 0.06 | 0.22 | 0.28 | 0.50 | 0.78 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 1.00 |
| reject_rack | 0.05 | 12 | 0.00 | 0.06 | 0.00 | 0.06 | 0.50 | 0.83 | 0.94 | 1.00 | 0.00 | 0.00 | 0.00 | 0.50 |
| body | 0.03 | 8 | 0.22 | 0.00 | 0.17 | 0.28 | 0.72 | 1.00 | 1.00 | 1.00 |  |  |  |  |

Whole frame: FAR 0.06; missing TPR 0.33 (AUROC 0.93), foreign TPR 1.00 (AUROC 0.95)

## clip_b · camera `feeder` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 | yaw:0.25 | yaw:0.5 | yaw:1 | yaw:2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| feeder | 0.02 | 12 | 0.06 | 0.11 | 0.06 | 0.39 | 0.72 | 0.89 | 1.00 | 1.00 | 0.00 | 0.00 | 0.50 | 1.00 |
| reject_rack | 0.04 | 5 | 0.06 | 0.28 | 0.44 | 0.67 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | 0.50 | 1.00 | 1.00 |

Whole frame: FAR 0.06; missing TPR 0.67 (AUROC 0.95), foreign TPR 0.67 (AUROC 0.79)

## clip_b · camera `pillar` · alpha 0.05 · grid 40x30

| region | FAR | MDD (mm) | shift:0.5 | shift:1 | shift:2 | shift:3 | shift:5 | shift:8 | shift:12 | shift:20 |
|---|---|---|---|---|---|---|---|---|---|---|
| body | 0.01 | None | 0.00 | 0.06 | 0.06 | 0.11 | 0.17 | 0.28 | 0.28 | 0.61 |

Whole frame: FAR 0.01; foreign TPR 1.00 (AUROC 1.00)

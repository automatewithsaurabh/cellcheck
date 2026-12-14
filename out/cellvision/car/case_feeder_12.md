# feeder: true move [12.0, 0.0, 0.0] mm

- measured [12.69, -0.17, -1.39] mm, +- [3.33, 3.84, 8.74] mm (conformal, alpha 0.1)
- tolerance 3.0 mm (assumption) -> **moved**

- correction applied on the resolved axes only: [12.69, 0.0, 0.0] mm
- residual uncertainty after the correction is wider than the 3 mm tolerance ([3.33, 3.84, 8.74] mm): **correction proposed - re-measure after the move before the certificate is signed**

## The running program, under the measured cell model

Validator: **abstain**
- insufficient_evidence: Contact pose is offset from its taught frame with no record

## Candidate re-teach

`pFeeder` -> [562.7, -600.0, 250.0] mm (was [550, -600, 250]); the frame it binds to is grounded in `VIS-A7-hinge_feeder`

Lifter: 100.0% of statements read, 0 blocking gap(s)

# Change-impact certificate

- running program: `shy-chakan-a7/A7_Hinge`
- proposed change: `shy-chakan-a7/A7_Hinge`
- compared: 4 branch-outcome sequence(s) × 2 cycles

## Verdict: CERTIFIED

## What changes

No signal the peer machines see changes.

Sequence on the main path — I/O, motion, zone entries interleaved (`-` before / `+` after):
```
 c1 set fixture_clamp=1
-c1 joint -> hinge_feeder +[-0.0127, 0.0, 0.15] @0.8
-c1 linear -> hinge_feeder +[-0.0127, 0.0, 0.0] @0.8
+c1 joint -> hinge_feeder +[0.0, 0.0, 0.15] @0.8
+c1 linear -> hinge_feeder @0.8
 c1 gripper close
 c1 dwell 0.45 s
-c1 linear -> hinge_feeder +[-0.0127, 0.0, 0.2] @0.8
+c1 linear -> hinge_feeder +[0.0, 0.0, 0.2] @0.8
 c1 joint -> standby @0.8
 c2 set fixture_clamp=1
-c2 joint -> hinge_feeder +[-0.0127, 0.0, 0.15] @0.8
-c2 linear -> hinge_feeder +[-0.0127, 0.0, 0.0] @0.8
+c2 joint -> hinge_feeder +[0.0, 0.0, 0.15] @0.8
+c2 linear -> hinge_feeder @0.8
 c2 gripper close
 c2 dwell 0.45 s
-c2 linear -> hinge_feeder +[-0.0127, 0.0, 0.2] @0.8
+c2 linear -> hinge_feeder +[0.0, 0.0, 0.2] @0.8
 c2 joint -> standby @0.8
```

## What provably does not change

Identical write/wait sequence on every branch outcome and cycle: `andon_call`, `body_in_station`, `fixture_clamp`, `line_release`, `line_stopped`, `nutrunner_done`, `nutrunner_start`, `operator_ack`, `torque_ok`

## Findings

- none resolved
- none introduced

## Validator and timing

- validator: abstain → **approved_with_advisories**
- estimated worst-case cycle time (slowest branch): 53.9 s → 53.9 s (+0.0 s)

Scope: robot outputs and zone membership are modelled exactly across cycles; peer inputs are assumed to arrive; timing is the validator's estimate, not a controller measurement.

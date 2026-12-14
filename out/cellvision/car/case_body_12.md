# body: true move [12.0, 0.0, 0.0] mm

- measured [13.26, -0.37, -0.97] mm, +- [2.59, 2.54, 1.87] mm (conformal, alpha 0.1)
- tolerance 3.0 mm (assumption) -> **moved**

- correction applied on the resolved axes only: [13.26, 0.0, 0.0] mm
- residual uncertainty after the correction is within the tolerance on every axis: the re-teach can be certified as is

## The running program, under the measured cell model

Validator: **abstain**
- insufficient_evidence: Contact pose is offset from its taught frame with no record

## Candidate re-teach

`pHingeFace` -> [763.3, 350.0, 950.0] mm (was [750, 350, 950]); the frame it binds to is grounded in `VIS-A7-body_hinge_face`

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
 c1 wait line_stopped=1
-c1 joint -> body_hinge_face +[-0.1333, 0.0, 0.05] @0.8
+c1 joint -> body_hinge_face +[-0.12, 0.0, 0.05] @0.8
 c1 ENTER body_envelope
-c1 linear -> body_hinge_face +[-0.0133, 0.0, 0.0] @0.8
+c1 linear -> body_hinge_face @0.8
 c1 dwell 0.4 s
 c1 set nutrunner_start=0
-c1 linear -> body_hinge_face +[-0.3333, 0.0, 0.15] @0.8
+c1 linear -> body_hinge_face +[-0.32, 0.0, 0.15] @0.8
 c1 LEAVE body_envelope
 c2 wait line_stopped=1
-c2 joint -> body_hinge_face +[-0.1333, 0.0, 0.05] @0.8
+c2 joint -> body_hinge_face +[-0.12, 0.0, 0.05] @0.8
 c2 ENTER body_envelope
-c2 linear -> body_hinge_face +[-0.0133, 0.0, 0.0] @0.8
+c2 linear -> body_hinge_face @0.8
 c2 dwell 0.4 s
 c2 set nutrunner_start=0
-c2 linear -> body_hinge_face +[-0.3333, 0.0, 0.15] @0.8
+c2 linear -> body_hinge_face +[-0.32, 0.0, 0.15] @0.8
 c2 LEAVE body_envelope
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

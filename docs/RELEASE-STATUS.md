# Acceptance gates — 2.0.0rc1 synthetic candidate

| Gate | Status | Evidence / blocker |
|---|---|---|
| A Source preservation | PASS | 22/22 archive entries match; 7 original checkpoints; source audit and digest manifest |
| B Canonical simulator boundary | PASS within toy scope | Engine tests, randomized transitions, replay, conservation |
| C SUMO integration | BLOCKED | Generated inputs and mapping tests; actual netconvert/SUMO/TraCI unavailable; install log; smoke adapter unexecuted |
| D Perception | PARTIAL | ROI/fusion/tracking tests and optional video adapter; no Ultralytics/video/calibration/holdout |
| E Research | PARTIAL | 360 synthetic runs, 24 PPO episodes, held-out comparisons; learned policy loses; no real SUMO, publication-grade ablations or full MARL |
| F Product / operations | PARTIAL | Local read-only console and HTTP tests; CI/Docker templates, no remote CI/build/security audit or browser visual verification |
| G Documentation | PARTIAL | Research draft, hazard log, deployment, claims; no independent pilot validation or complete legal review |

Default is actuated because it had lowest queue integral in five of six synthetic scenarios. Original source semantics (area-based occupancy, immediate emergency switch, legacy PPO features) are intentionally not carried forward uncritically. The current simulator supports neither pedestrian clearance nor turn phases. Confidence is illustrative and no actual calibration is performed. No field actuation, production certification, or verified commercial readiness is claimed.

## Rights
Original MIT license is retained, but does not establish rights to third-party models, datasets or team-confidential sources. Legacy checkpoints are archived privately and require independent licensing/ownership review before redistribution. Ultralytics license/enterprise terms must be reviewed with primary sources before commercial deployment. No new license grant over third-party content is implied.

# Safety case draft — not certified

Scope is synthetic straight-through two-axis traffic and generated local SUMO only. The controller proposes phases, enforces simulated clearances, and never connects to real signal equipment. Modeled transition and conservation tests are software evidence, not actual collision safety or traffic authority approval.

| Hazard | Mitigation in this scope | Remaining exposure |
|---|---|---|
| Conflicting or skipped modeled phase | Exclusive phase enum, min/max and explicit yellow/red transitions | Turns, pedestrians and real conflict matrix absent |
| Stale/malformed input | Validity/freshness gate, fallback | Replay timing and calibration not field validated |
| False emergency | Class filtering; simulated priority cannot skip clearance | No event-level validated detector; competing requests simplistic |
| Downstream spillback | Finite linked queue admission | Toy dynamics, no route choice or lane changing |
| Model incompatibility | Named versioned features; JSON inference model; legacy quarantine | No legacy compatibility proven |
| Loss of communications | Local simulator and degraded input test | No distributed failover or hardware fault handling |

An actual road pilot requires independent hazard analysis, certified hardware, site engineering, legal/traffic authority approval, approved clearance and pedestrian constraints, independent testing, privacy review and supervised validation. This release is explicitly not authorized for actuation.

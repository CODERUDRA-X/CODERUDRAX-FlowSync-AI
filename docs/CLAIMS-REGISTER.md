# Claims register
| Source claim | Status |
|---|---|
| 78.2% mAP50, 78.7% precision, 72.6% recall | README-reported only; raw holdout evaluation not supplied or reproduced. |
| Four coordinated PPO agents | Four checkpoints exist; runtime uses agent 0; training/inference schema differs. Coordination not established. |
| Camera-to-decision <1 s | Presentation claim; no latency trace reproduced. |
| 120 to 67 s wait, 800 to 1240 vehicles/hour, 30–40% CO2 | Illustrative report simulation values; no raw traces supplied. |
| 10x cheaper deployment / IRC standard | Report or deck claim; no cost model or standard clause supplied. |
| Safe simulated two-phase transition | Tested only within synthetic starter assumptions; no field safety certification. |

## RC1 evidence
360 synthetic paired runs, 24 exploratory PPO training episodes and the local stress run are reproducible artifacts in `research/`. All numbers are model ticks or local compute time, not public-road outcomes. SUMO runtime and vision model inference NOT RUN. No commercial or regulatory compliance claim.

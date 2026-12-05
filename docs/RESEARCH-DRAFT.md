# Research draft — uncertainty-aware heterogeneous traffic optimization

## Abstract
We investigate deterministic and learned local policies over a four-node synthetic linked queue model with an independent clearance boundary. A shared-parameter clipped PPO policy is trained on 24 episodes and evaluated against fixed-time, actuated, count, weighted and downstream-pressure baselines on held-out seeds. The learned policy does not outperform the actuated baseline; it is retained solely as a research artifact. The results are exploratory and are not traffic-field or SUMO evidence.

## Method
Six scenarios, 10 common random seeds (1000–1009), 240 ticks per run, fixed arrival traces and terminal backlog accounting. The total queue integral includes pending boundary arrivals and unfinished vehicles. Mean completed-trip ticks are censored and must not be compared in isolation. Bootstrap paired differences against actuated use 2,000 resamples; no multiple-comparison correction or power analysis. Model training uses distinct seeds (1900–1923), shared linear actor/critic and synchronous node observations; variable decision gaps are discounted. This is shared-policy PPO research, not evidence of MAPPO/CTDE or convergence. Safety gates remain enabled throughout. See model, training log and `research/linked` for executable evidence.

## Results (mixed scenario, mean per run)
| Policy | Completed | Unfinished | Queue vehicle-ticks |
|---|---:|---:|---:|
| Fixed | 543.0 | 201.5 | 24379.5 |
| Actuated | 581.3 | 163.2 | 21509.5 |
| Count | 570.9 | 173.6 | 25013.3 |
| Weighted | 561.2 | 183.3 | 26580.4 |
| Pressure | 542.3 | 202.2 | 28040.0 |
| Learned | 321.0 | 423.5 | 49868.1 |

The paired queue-integral difference of learned versus actuated is +28358.6 (exploratory 95% bootstrap interval 27125.3–29809.3). Fixed wins the balanced scenario on mean queue integral; actuated wins the other five in this experiment. These results challenge rather than establish the original hypothesis. No evidence of novelty or real-world benefit is claimed.

## Related work and next validation
Original report discusses SCOOT, SCATS, SURTRAC, Google Green Light and NoTraffic; original master prompt lists RESCO, PressLight/CoLight and heterogeneous max-pressure research. The URLs in the master prompt are bibliography leads, not independently verified here. A full primary-source review, matched baselines, calibrated real-world demand, SUMO verification, pedestrian/turning modeling, external perception holdout, wider seeds and independent replication are required before a publication submission. No CO2 or lives-saved estimate is reproduced. Original example values (44% delay, 55% throughput, 30–40% emissions) remain unverified.

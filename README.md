<div align="center">

<img src="assets/readme/hero.png" alt="FlowSync AI 2.0 — adaptive traffic intelligence, independent safety constraints, measurable evidence" width="100%" />

# FlowSync AI 2.0

**Simulation-first urban traffic intelligence & decision-support research platform**

*Observe traffic. Propose decisions. Enforce constraints. Measure outcomes.*

![Release 2.0.0rc1](https://img.shields.io/badge/release-2.0.0rc1-D7261E?style=flat-square)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Core dependencies zero](https://img.shields.io/badge/core_dependencies-0-0B7A75?style=flat-square)
![Local simulation only](https://img.shields.io/badge/mode-simulation_only-FF9F1C?style=flat-square)
![RC1 test log 20 passed](https://img.shields.io/badge/RC1_test_log-20_passed-16a34a?style=flat-square)
[![Original MIT license](https://img.shields.io/badge/original_code-MIT-64748b?style=flat-square)](LICENSE)

[Quickstart](#quickstart) · [Command center](#flowsync-command) · [Architecture](#system-architecture) · [Research](#experimental-evaluation) · [Verification](#verification--resilience) · [Release status](#release-boundary)

</div>

<div align="center">
  <img src="https://img.shields.io/badge/MULTI--AGENT_REINFORCEMENT_LEARNING-IN_ACTION-7B2CBF?style=for-the-badge&logo=python&logoColor=white&labelColor=24113D" alt="Multi-Agent Reinforcement Learning in Action" />
</div>

<p align="center">
  <img src="https://github.com/CODERUDRA-X/CODERUDRAX-FlowSync-AI/blob/main/assets/VID-20260316-WA0057-ezgif.com-video-to-gif-converter.gif" alt="FlowSync AI Simulation" width="100%" />
</p>

<p align="center">
  <em>
    Original FlowSync AI research prototype demonstrating
    multi-agent PPO, dynamic traffic signals, vehicle
    movement and real-time simulation analytics.
  </em>
</p>

> [!IMPORTANT]
> **Research software candidate — not certified traffic infrastructure.** The current implementation operates in synthetic simulation and offline advisory replay only. It neither connects to nor actuates physical traffic signals. All numerical performance results on this page are synthetic or local compute measurements, not real-world traffic outcomes.

## Why FlowSync exists

Fixed schedules cannot always respond effectively to changing demand, heterogeneous vehicle mixes, downstream congestion and emergency vehicles. FlowSync began as a camera-to-decision hackathon prototype at **UHack 4.0**. The 2.0 release consolidates that foundation into a modular research system that can compare decision policies on repeatable traffic scenarios, inspect the reasons for modeled transitions and retain evidence of failures as well as successes.

The guiding principle is deliberately simple: **a policy proposes; an independent modeled clearance boundary decides whether a transition can occur.** A learned policy earns its place by measured performance, not by being more complex.

<img src="assets/readme/evidence.png" alt="RC1 evidence: 360 synthetic benchmark runs, 20 passing tests, seven original checkpoints preserved and zero modeled transition violations in the benchmark set" width="100%" />

| System | Purpose | RC1 implementation |
| :--- | :--- | :--- |
| **FlowSync Engine** | Traffic state, decision policies and modeled constraints | Four linked synthetic intersections, five deterministic policies and a research-only learned policy |
| **FlowSync Command** | Local decision-support visualization | Read-only network state, lane queues, transition evidence and benchmark explorer |
| **FlowSync Research** | Repeatable experimental evaluation | Paired runs, raw results, exploratory PPO training, confidence intervals and integrity manifests |

## Quickstart

Requires **Python 3.11+**. The core uses the Python standard library; optional vision, learning and SUMO tooling have separate dependencies. RC1 evidence was collected on Python 3.13.5 / Linux.

From the extracted `FlowSync-AI/` repository root:

```bash
python -m flowsync serve
```

Open **[http://127.0.0.1:8080](http://127.0.0.1:8080)**. Stop with `Ctrl+C`. No external service, API key or model download is needed for the synthetic demo.

```bash
# Emergency-demand scenario
python -m flowsync serve --scenario emergency --ticks 300

# Inspect synthetic run results in the terminal
python -m flowsync demo --scenario mixed --policy actuated --ticks 300

# Sensor-confidence fault scenario
python -m flowsync demo --scenario sensor_loss --policy pressure

# Offline advisory replay (separate controller; no actuation)
python -m flowsync replay configs/example-replay.jsonl

# Regression suite
python -m unittest discover -s tests -v
```

Scenario names: `balanced`, `mixed`, `surge`, `blocked`, `emergency`, `sensor_loss`.

CLI policy names: `fixed`, `actuated`, `count`, `weighted`, `pressure`. The learned policy is evaluated via the research benchmark, not exposed as a CLI demo default.

## FlowSync Command

The command center provides a single local view of network state, queue pressure, candidate decisions, modeled phases and historical transition evidence. The benchmark explorer exposes completed and unfinished trips, mean queue integral and differences relative to the actuated baseline.

<p align="center">
  <img src="assets/readme/command-center.png" alt="Original FlowSync RC1 command center rendering from an actual synthetic emergency-scenario snapshot" width="100%" />
</p>

*Dashboard capture: original RC1 HTML/CSS/JavaScript rendered in Chromium using a recorded simulator snapshot (tick 79) and actual benchmark JSON. This is an offline browser render, not a live traffic feed or a redesigned product mockup. See [capture provenance](assets/readme/capture-provenance.json).*

<details>
<summary><b>Mobile viewport capture</b></summary>
<br />
<img src="assets/readme/command-mobile.png" width="390" alt="Original console rendered at a mobile viewport using the same recorded data" />
</details>

### Local API

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/health` | Worker health and run completion |
| `GET` | `/api/v1/state` | Current synthetic network snapshot and transition evidence |
| `GET` | `/api/v1/benchmarks` | Available benchmark summaries |
| `GET` | `/` | Read-only command center |

```bash
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8080/api/v1/state
```

The server binds to loopback, limits concurrent request handling, provides fixed routes and security headers, and rejects write methods. It is a **local development console**, not a hardened Internet-facing service. See [threat model](docs/THREAT_MODEL.md) and [operations](docs/OPERATIONS.md).

## System architecture

<img src="assets/readme/architecture.svg" alt="Two isolated execution paths: synthetic network and read-only offline replay, each applying policy proposals and modeled clearance constraints" width="100%" />

### Engine internals

| Component | Role |
| :--- | :--- |
| [`engine.py`](flowsync/engine.py) | Typed observation and phase contracts, policy proposals, deterministic transition controller, freshness checks |
| [`network.py`](flowsync/network.py) | Seeded heterogeneous demand, finite internal lane capacity, downstream transfers, boundary queues, conservation checks |
| [`perception.py`](flowsync/perception.py) | ROI assignment, duplicate fusion and greedy IoU tracking foundation |
| [`replay.py`](flowsync/replay.py) | Independent offline advisory processing |
| [`learning.py`](flowsync/learning.py) / [`train.py`](flowsync/train.py) | Versioned 14-feature policy inference and exploratory shared-parameter PPO training |
| [`benchmark.py`](flowsync/benchmark.py) | Paired synthetic evaluation and summary generation |
| [`server.py`](flowsync/server.py) | Local read-only snapshots, evidence and benchmark endpoints |

The 2×2 linked network models straight movements across four nodes. Lane directions refer to **direction of travel**, not camera strips. Vehicle transfers respect finite downstream capacity. Unadmitted arrivals remain in boundary queues and are included in the queue integral. A conservation assertion checks that arrived vehicles equal completed plus remaining vehicles at every step.

The PCU-style vehicle weights are illustrative, not verified standards compliance. The offline perception adapter estimates visible presence rather than calibrated road occupancy, queue length or speed. See [architecture decisions](docs/ARCHITECTURE.md).

### Deterministic modeled safety boundary

<img src="assets/readme/safety-boundary.svg" alt="Conceptual decision sequence: all-red startup, candidate proposal, validity checks, clearance and simulated phase transition" width="100%" />

- Independent clearance state machine per intersection; policies cannot directly set a simulated phase.
- Startup all-red, modeled minimum/maximum green, yellow and all-red clearance states.
- Stale, malformed or low-confidence observations trigger modeled fallback behavior.
- Emergency candidates are considered through the same constraints; they do not bypass clearance.
- Conflicting emergency candidates and policy failures are explicitly handled.

The simplified controller does **not** model pedestrian clearance, protected turns or approved field timing requirements. Its invariants are not a substitute for a certified traffic-engineering safety case. Read the [draft safety case](docs/SAFETY_CASE_DRAFT.md).

## Experimental evaluation

### Evaluation protocol

| Parameter | RC1 experiment |
| :--- | :--- |
| Environment | Four-node linked synthetic queue model |
| Scenarios | Balanced, mixed, surge, blocked, emergency, sensor loss |
| Policies | Fixed-time, actuated, count-based, weighted, downstream pressure, learned PPO |
| Held-out seeds | 1000–1009, shared across policies |
| Horizon | 240 ticks per run |
| Total | 6 scenarios × 6 policies × 10 seeds = **360 runs** |
| Primary metric | Queue vehicle-ticks (includes unfinished backlog) |
| Secondary metrics | Completed/unfinished trips, queue peaks, emergency metrics, spillback and modeled transition violations |

### Mixed-traffic results

<img src="assets/readme/mixed-benchmark.svg" alt="Mixed-traffic synthetic queue integrals for six policies; actuated has the lowest mean and learned PPO the highest" width="100%" />

| Policy | Completed trips ↑ | Unfinished trips ↓ | Queue vehicle-ticks ↓ |
| :--- | ---: | ---: | ---: |
| **Actuated** | **581.3** | **163.2** | **21,509.5** |
| Fixed-time | 543.0 | 201.5 | 24,379.5 |
| Count-based | 570.9 | 173.6 | 25,013.3 |
| Weighted | 561.2 | 183.3 | 26,580.4 |
| Downstream pressure | 542.3 | 202.2 | 28,040.0 |
| Trained PPO | 321.0 | 423.5 | 49,868.1 |

*Mean over ten paired held-out synthetic seeds. Values are not physical vehicles per hour or seconds of road delay.*

Compared with fixed-time in this scenario, actuated has **11.77% lower mean queue integral** and **7.05% more mean completed trips**. These are descriptive differences in this simulator, not deployment impact estimates.

### Cross-scenario comparison

<img src="assets/readme/scenario-matrix.svg" alt="Six by six scenario-policy matrix of synthetic queue integrals, with lowest scenario values outlined" width="100%" />

**Actuated achieves the lowest mean queue integral in five of six scenarios.** Fixed-time wins balanced demand. The learned PPO policy does not outperform the actuated baseline; it remains research-only. This negative result is retained as evidence, not hidden behind a best-case comparison.

### Learning experiment

The new shared-parameter PPO experiment uses a common feature contract and four simulated nodes. It was trained for 24 episodes; its inference artifact stores JSON weights rather than an executable Python checkpoint. This is exploratory learning, not a validated full multi-agent coordination algorithm.

```bash
# Optional: PyTorch is required for training
python -m flowsync.train

# Re-evaluate the recorded actor against deterministic baselines
python -m flowsync.benchmark --model research/models/shared-ppo.json
```

Training and evaluation seeds are recorded separately. The original four PPO checkpoints and three YOLO checkpoints are preserved as historical assets; compatibility, accuracy and redistribution rights are not established by preservation alone.

### Evidence ledger

| Artifact | What it supports |
| :--- | :--- |
| [Raw benchmark runs](research/linked/runs.csv) | All 360 per-run records |
| [Benchmark summaries](research/linked/summary.json) | Scenario/policy means and exploratory paired bootstrap intervals |
| [Training trace](research/models/shared-ppo.training.json) | 24 training episodes |
| [Learned actor](research/models/shared-ppo.json) | Feature contract and JSON weights |
| [Environment](research/environment.json) | Python, platform and training environment |
| [Research draft](docs/RESEARCH-DRAFT.md) | Method, findings and limitations |
| [Claims register](docs/CLAIMS-REGISTER.md) | Boundaries between historical claims and measured evidence |

Fixed horizons, no warm-up/cool-down, no pedestrian/turn/emission modeling, censored completed-trip measures and exploratory confidence intervals constrain interpretation. No multiplicity correction or independent reproduction has been established.

## Verification & resilience

<img src="assets/readme/coverage.svg" alt="Coverage.py results: engine 98 percent, simulator 99 percent, model adapter 100 percent, perception 96 percent, replay 86 percent, HTTP server 80 percent, whole package 67 percent" width="100%" />

| Validation artifact | Recorded RC1 result |
| :--- | :--- |
| Automated unit and integration suite | **20/20 passed** |
| Original archive integrity | **22/22 entries matched** |
| Original model checkpoints | **7/7 retained** |
| Modeled transition violations across benchmark set | **0 observed** |
| Full-package combined coverage.py result | **67%** |

Tests include phase transitions, emergency clearance, contradictory candidates, invalid/stale input, clock handling, randomized invariants, deterministic demand, conservation, replay, perception foundation, model validation, HTTP constraints and SUMO input/mapping logic.

### Local compute profile

| Metric | 10,000-tick synthetic compute run |
| :--- | ---: |
| Elapsed | 0.828 s |
| Median step | 0.081 ms |
| P95 step | 0.098 ms |
| P99 step | 0.111 ms |
| Remaining trips | 12,809 |

The surge stress run retained substantial backlog; a fast compute step is not equivalent to successful congestion clearance. These are local simulator measurements, **not camera-to-decision latency, API latency or an endurance test of a deployed service**.

[Raw test log](research/test-log.txt) · [Coverage report](research/coverage.txt) · [Stress-run JSON](research/soak.json) · [Source manifest](docs/SOURCE-MANIFEST.sha256)

## Optional integrations

| Integration | Local command / requirement | Validation status |
| :--- | :--- | :--- |
| SUMO input generation | `python -m flowsync.sumo_tools --size 2 --out configs/sumo/grid2 --build` | Input/mapping tests; `netconvert` required for actual conversion |
| SUMO smoke adapter | `python -m flowsync.sumo_runner --help` | Actual SUMO/TraCI execution unverified |
| Offline video | `python -m flowsync.vision_video --help` | OpenCV + Ultralytics, trusted model, local video and explicit ROI configuration required |
| PPO training | `python -m flowsync.train` | Exploratory training executed with CPU PyTorch |
| Docker | `docker build -t flowsync-local .` | Dockerfile supplied; build not verified |
| CI | [Workflow](.github/workflows/ci.yml) | Supplied; remote execution not verified |

For Docker networking and loopback constraints see [deployment](docs/DEPLOYMENT.md). Do not expose the development console to public ingress. Model files requiring deserialization must be trusted, integrity-checked and explicitly opted into; review their licenses first.

## Repository layout

```text
FlowSync-AI/
├── flowsync/                  # Canonical runtime; no legacy imports
│   ├── engine.py              # Modeled clearance boundary and policies
│   ├── network.py             # Linked synthetic simulator
│   ├── perception.py          # ROI, fusion, IoU tracking
│   ├── replay.py              # Offline advisory execution
│   ├── learning.py            # JSON policy adapter
│   ├── train.py               # Exploratory PPO
│   ├── benchmark.py           # Research harness
│   ├── sumo_tools.py          # Generated network tooling
│   ├── sumo_runner.py         # Optional smoke adapter
│   ├── vision_video.py        # Optional offline vision adapter
│   ├── server.py              # Local read-only HTTP service
│   └── web/                   # Command center
├── configs/                   # SUMO inputs and replay fixture
├── schemas/                   # Versioned observation schema
├── tests/                     # Regression suite
├── research/                  # Raw results, model artifacts and logs
├── docs/                      # Architecture, risks and release gates
├── legacy/                    # Historical sources and checkpoints
├── assets/readme/             # Documentation artwork and captures
├── .github/workflows/         # CI configuration
├── Dockerfile
├── pyproject.toml
└── README.md
```

## Release boundary

| Area | Status in RC1 |
| :--- | :--- |
| Source preservation and canonical package | **Verified within supplied archive** |
| Linked simulator and modeled phase constraints | **Tested within synthetic scope** |
| Local read-only console and replay | **Implemented; regression-tested** |
| Experimental benchmark and PPO artifacts | **Executed; exploratory** |
| Real YOLO/traffic footage validation | **Pending** |
| Actual SUMO/TraCI benchmark | **Blocked in RC1 environment** |
| Pedestrian and turning movements; calibrated occupancy | **Not implemented / validated** |
| Public service authentication and independent security review | **Pending** |
| Field trials, certified safety case and commercial approval | **Not established** |

The next engineering milestones are actual SUMO experiments, calibrated real-video holdouts, improved perception and movement models, systematic ablations, security hardening and independent review. These are **future validation gates**, not shipped functionality. Full details: [release acceptance gates](docs/RELEASE-STATUS.md).

## Attribution, licensing & responsible use

FlowSync originated as a **Team FlowSync** project at UHack 4.0. The original research brief and prototype assets inform this release. RC1 retains original source attribution and the [original MIT license](LICENSE); that license does not automatically grant redistribution or commercial rights over third-party weights, datasets, model frameworks or confidential team materials. Review the release-status rights section before a public upload. Keep private or remove third-party artifacts from a public distribution unless redistribution is authorized.

For reproducible research, report the exact release, policy, seed set, scenario, horizon and measured limitations. Do not use experimental results as claims of saved lives, real-world emissions reduction or approved field operation.

<div align="center">
  <img src="assets/readme/logo.svg" width="72" alt="FlowSync logo" />

  **FlowSync AI** · Engine / Command / Research

  *Intelligence must earn trust through evidence.*
</div>

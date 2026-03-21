import os
import sys
import json

# Add SUMO tools to path (required for TraCI)
if "SUMO_HOME" in os.environ:
    tools = os.path.join(os.environ["SUMO_HOME"], "tools")
    sys.path.append(tools)
else:
    sys.exit("Please set the environment variable SUMO_HOME to your SUMO installation.")

import traci

CONFIG_FILE = "run.sumocfg"
OUTPUT_JSON = "traffic_data.json"
STEP_INTERVAL = 10
TLS_ID = None

# Hard-coded mapping: physical lane IDs -> clean lane names
LANE_ID_TO_NAME = {
    "A1B1_0": "Lane_A",
    "B0B1_0": "Lane_B",
    "B2B1_0": "Lane_C",
    "C1B1_0": "Lane_D",
}

PCU_WEIGHTS = {
    "car": 1.0,
    "bus": 3.0,
    "truck": 3.0,
    "motorcycle": 0.75,
    "ambulance": 5.0,
    "DEFAULT": 1.0,
}


PHASE_SCHEDULE = (
    (0, 30.0, "Lane_A_C_GREEN"),
    (1, 3.0, "Lane_A_C_YELLOW"),
    (2, 30.0, "Lane_B_D_GREEN"),
    (3, 3.0, "Lane_B_D_YELLOW"),
)
PHASE_CYCLE = sum(d for _, d, _ in PHASE_SCHEDULE)


def _phase_label(phase_idx: int) -> str:
    for idx, _, label in PHASE_SCHEDULE:
        if idx == phase_idx:
            return label
    return f"PHASE_{phase_idx}"


def _scheduled_phase(sim_time: float) -> int:
    t = sim_time % PHASE_CYCLE
    acc = 0.0
    for phase_idx, duration, _ in PHASE_SCHEDULE:
        acc += duration
        if t < acc:
            return phase_idx
    return PHASE_SCHEDULE[-1][0]


def set_emergency_phase(emergency_lane: str):
    # Give green to emergency lane immediately
    if emergency_lane == "Lane_A":
        traci.trafficlight.setPhase(TLS_ID, 0)
    elif emergency_lane == "Lane_B":
        traci.trafficlight.setPhase(TLS_ID, 2)
    elif emergency_lane == "Lane_C":
        traci.trafficlight.setPhase(TLS_ID, 0)
    elif emergency_lane == "Lane_D":
        traci.trafficlight.setPhase(TLS_ID, 2)


def update_traffic_light(sim_time: float, emergency_lane: str | None):
    if TLS_ID is None:
        return

    if emergency_lane:
        set_emergency_phase(emergency_lane)
        return

    desired = _scheduled_phase(sim_time)
    current_phase = traci.trafficlight.getPhase(TLS_ID)
    if current_phase != desired:
        traci.trafficlight.setPhase(TLS_ID, desired)


def collect_lane_metrics():
    """Collect metrics for each tracked lane and return (snapshot, emergency_lane)."""
    snapshot = {}
    emergency = False
    emergency_lane = None

    for lane_id, clean_name in LANE_ID_TO_NAME.items():
        vehicle_count = traci.lane.getLastStepVehicleNumber(lane_id)
        waiting_time = traci.lane.getWaitingTime(lane_id)
        queue_length = traci.lane.getLastStepHaltingNumber(lane_id)
        avg_speed = traci.lane.getLastStepMeanSpeed(lane_id)

        pcu_score = 0.0
        veh_list = traci.lane.getLastStepVehicleIDs(lane_id)
        for veh_id in veh_list:
            vtype = traci.vehicle.getTypeID(veh_id)
            # Handle vTypeDistribution helper types like "car_d"
            vtype_norm = vtype[:-2] if vtype.endswith("_d") else vtype
            pcu_score += PCU_WEIGHTS.get(vtype_norm, 1.0)

            if vtype_norm == "ambulance":
                emergency = True
                if emergency_lane is None:
                    emergency_lane = clean_name

        snapshot[clean_name] = {
            "count": int(vehicle_count),
            "pcu": float(pcu_score),
            "waiting_time": float(waiting_time),
            "queue": int(queue_length),
            "avg_speed": float(avg_speed),
        }

    snapshot["emergency"] = emergency
    snapshot["timestamp"] = float(traci.simulation.getTime())

    if TLS_ID is not None:
        current_phase = traci.trafficlight.getPhase(TLS_ID)
        phase_duration = traci.trafficlight.getPhaseDuration(TLS_ID)
        snapshot["current_signal"] = _phase_label(int(current_phase))
        snapshot["_current_phase"] = int(current_phase)
        snapshot["_phase_duration"] = float(phase_duration)
    else:
        snapshot["current_signal"] = "NO_TLS"
        snapshot["_current_phase"] = None
        snapshot["_phase_duration"] = None

    return snapshot, emergency_lane


def main():
    # Use sumo-gui for visual simulation
    sumo_binary = "sumo-gui"
    traci.start([sumo_binary, "-c", CONFIG_FILE])

    try:
        global TLS_ID
        tl_ids = list(traci.trafficlight.getIDList())
        print(traci.trafficlight.getIDList())
        TLS_ID = tl_ids[0] if tl_ids else None

        if TLS_ID is None:
            print("Warning: no traffic light selected; signal control disabled.")
        else:
            print(f"Using traffic light ID: {TLS_ID}")

        print("Tracking lanes:")
        for lane_id, name in LANE_ID_TO_NAME.items():
            print(f"  {lane_id} -> {name}")
        print()

        step = 0
        peak_data = {
            name: {"count": 0, "pcu": 0.0, "waiting_time": 0.0, "queue": 0, "avg_speed": 0.0}
            for name in sorted(LANE_ID_TO_NAME.values())
        }
        peak_out = {
            **peak_data,
            "emergency": False,
            "timestamp": 0.0,
            "current_signal": "UNKNOWN",
        }

        while traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            sim_time = float(traci.simulation.getTime())

            if step % STEP_INTERVAL == 0:
                snapshot, emergency_lane = collect_lane_metrics()
                update_traffic_light(sim_time=sim_time, emergency_lane=emergency_lane if snapshot["emergency"] else None)

                any_nonzero = any(
                    snapshot[name]["count"] > 0 for name in LANE_ID_TO_NAME.values()
                )
                if any_nonzero:
                    for name in LANE_ID_TO_NAME.values():
                        if snapshot[name]["count"] > peak_data[name]["count"]:
                            peak_data[name] = snapshot[name]

                    peak_out = {
                        **{k: peak_data[k] for k in sorted(peak_data.keys())},
                        "emergency": bool(snapshot["emergency"]),
                        "timestamp": float(snapshot["timestamp"]),
                        "current_signal": snapshot.get("current_signal", "UNKNOWN"),
                    }

                    # Write peak data (max counts seen so far)
                    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
                        json.dump(peak_out, f, indent=2)

                # Print current snapshot
                print(json.dumps(snapshot))

            step += 1

        print(f"\nSnapshots saved to {OUTPUT_JSON}")

    finally:
        traci.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())


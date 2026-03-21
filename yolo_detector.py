"""
YOLOv8 lane vehicle detector - WITH separate window + dashboard feed
Run: python yolo_detector.py
"""

import json
import sys
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

OUTPUT_JSON = Path(__file__).with_name("traffic_data.json")
LATEST_FRAME_JPG = Path(__file__).with_name("latest_frame.jpg")
SAVE_INTERVAL_FRAMES = 10

REAL_AREAS = {
    "car": 9.0, "truck": 22.5, "bus": 30.0,
    "motorcycle": 1.6, "person": 0.5,
    "ambulance": 10.5, "firetruck": 25.0,
}
LANE_AREA = 175.0


def get_device():
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_models(device):
    model1 = YOLO("yolov8n.pt")
    model1.to(device)
    model2 = YOLO("best.pt")
    model2.to(device)
    return model1, model2


def classify_lane(x_center, width):
    if width <= 0:
        return None
    lw = width / 4.0
    if x_center < lw:      return "Lane_A"
    elif x_center < 2*lw:  return "Lane_B"
    elif x_center < 3*lw:  return "Lane_C"
    else:                   return "Lane_D"


def draw_lanes(frame):
    h, w = frame.shape[:2]
    lw = w // 4
    for i in range(1, 4):
        cv2.line(frame, (i*lw, 0), (i*lw, h), (255, 255, 255), 1)
    for i, label in enumerate(["Lane_A", "Lane_B", "Lane_C", "Lane_D"]):
        x = int((i + 0.5) * lw)
        cv2.putText(frame, label, (x - 40, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)


def process_frame(model1, model2, frame, device):
    height, width = frame.shape[:2]
    lanes = {k: {"count": 0, "occupied": 0.0}
             for k in ["Lane_A", "Lane_B", "Lane_C", "Lane_D"]}
    emergency_detected = False
    emergency_lane = None

    results1 = model1.predict(frame, device=device, conf=0.25, verbose=False)[0]
    for box in results1.boxes:
        cls_id = int(box.cls.item())
        conf = float(box.conf.item())
        label = results1.names.get(cls_id, str(cls_id))
        if label not in {"car", "truck", "bus", "motorcycle", "person"} or conf < 0.25:
            continue
        x1, y1, x2, y2 = map(float, box.xyxy[0].tolist())
        lane = classify_lane((x1 + x2) / 2, width)
        if lane:
            lanes[lane]["count"] += 1
            lanes[lane]["occupied"] += REAL_AREAS.get(label, 0.0)
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.putText(frame, f"{label} {conf*100:.0f}%",
                        (int(x1), max(0, int(y1) - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1, cv2.LINE_AA)

    results2 = model2.predict(frame, device=device, conf=0.60, verbose=False)[0]
    for box in results2.boxes:
        conf = float(box.conf.item())
        if conf < 0.60:
            continue
        x1, y1, x2, y2 = map(float, box.xyxy[0].tolist())
        if ((x2 - x1) * (y2 - y1)) / (width * height) > 0.35:
            continue
        label = results2.names.get(int(box.cls.item()), "ambulance")
        lane = classify_lane((x1 + x2) / 2, width)
        if lane:
            lanes[lane]["count"] += 1
            lanes[lane]["occupied"] += REAL_AREAS.get("ambulance", 10.5)
            emergency_detected = True
            if emergency_lane is None:
                emergency_lane = lane
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
            cv2.putText(frame, f"{label} {conf*100:.0f}%",
                        (int(x1), max(0, int(y1) - 5)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1, cv2.LINE_AA)

    draw_lanes(frame)

    out = {}
    for name, data in lanes.items():
        density = (data["occupied"] / LANE_AREA) * 100.0 if LANE_AREA > 0 else 0.0
        out[name] = {"count": int(data["count"]), "density": round(density, 1)}

    return out, emergency_detected, emergency_lane, frame


def main():
    device = get_device()
    print(f"Using device: {device}")
    print("Press 'q' to quit.")

    model1, model2 = load_models(device)
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        sys.exit(1)

    frame_idx = 0
    emergency_counter = 0
    last_emergency_lane = None
    last_saved_data = {
        "Lane_A": {"count": 0, "density": 0.0},
        "Lane_B": {"count": 0, "density": 0.0},
        "Lane_C": {"count": 0, "density": 0.0},
        "Lane_D": {"count": 0, "density": 0.0},
        "emergency": False,
        "emergency_lane": None,
    }

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        lane_data, emergency, emg_lane, annotated = process_frame(model1, model2, frame, device)

        if emergency:
            emergency_counter += 1
            last_emergency_lane = emg_lane or last_emergency_lane
        else:
            emergency_counter = 0
            last_emergency_lane = None

        confirmed = emergency_counter >= 3
        frame_idx += 1

        last_saved_data = {
            "Lane_A": lane_data["Lane_A"],
            "Lane_B": lane_data["Lane_B"],
            "Lane_C": lane_data["Lane_C"],
            "Lane_D": lane_data["Lane_D"],
            "emergency": bool(confirmed),
            "emergency_lane": last_emergency_lane if confirmed else None,
        }

        # Save every frame for smooth dashboard stream
        try:
            _, buf = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 70])
            LATEST_FRAME_JPG.write_bytes(buf.tobytes())
        except Exception:
            pass

        if frame_idx % SAVE_INTERVAL_FRAMES == 0:
            try:
                with OUTPUT_JSON.open("w", encoding="utf-8") as f:
                    json.dump(last_saved_data, f, indent=2)
                print("Saved:", last_saved_data)
            except Exception as e:
                print(f"Error: {e}")

        # YOLO window
        cv2.imshow("YOLOv8 Lane Detector", annotated)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q") or key == 27:
            break

    try:
        with OUTPUT_JSON.open("w", encoding="utf-8") as f:
            json.dump(last_saved_data, f, indent=2)
    except Exception:
        pass

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
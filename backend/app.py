import os
import time
import threading
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import cv2
from flask import Flask, Response, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "trafficvision.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 150 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)

# Set YOLO_MODEL=yolov8n.pt to use a local weights file.
# Ultralytics downloads yolov8n.pt on first run if it is not present.
MODEL_PATH = os.getenv("YOLO_MODEL", "yolov8n.pt")
CONFIDENCE = float(os.getenv("YOLO_CONFIDENCE", "0.35"))
CAMERA_SOURCE = os.getenv("CAMERA_SOURCE", "0")
VEHICLE_NAMES = {"car", "motorcycle", "bus", "truck"}
model = None
model_error = None
model_lock = threading.Lock()
camera_lock = threading.Lock()
camera = None
camera_source_active = None
latest_metrics = {
    "vehicles": 0, "cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0,
    "people": 0, "updated_at": None, "fps": 0.0
}

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                camera TEXT NOT NULL,
                vehicle_count INTEGER NOT NULL,
                cars INTEGER NOT NULL,
                motorcycles INTEGER NOT NULL,
                buses INTEGER NOT NULL,
                trucks INTEGER NOT NULL,
                people INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                camera TEXT NOT NULL,
                incident_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Active'
            )
        """)
        conn.commit()

def get_model():
    global model, model_error
    if model is not None:
        return model
    with model_lock:
        if model is not None:
            return model
        try:
            from ultralytics import YOLO
            model = YOLO(MODEL_PATH)
            model_error = None
            return model
        except Exception as exc:
            model_error = str(exc)
            raise RuntimeError(
                "YOLO model could not be loaded. Install requirements and check YOLO_MODEL. "
                + model_error
            )

def class_name(names, class_id):
    if isinstance(names, dict):
        return str(names.get(int(class_id), class_id)).lower()
    try:
        return str(names[int(class_id)]).lower()
    except Exception:
        return str(class_id).lower()

def infer_frame(frame, camera_name="Camera 01", persist=False):
    detector = get_model()
    results = detector.track(
        frame, persist=persist, conf=CONFIDENCE, verbose=False,
        tracker="bytetrack.yaml"
    )
    result = results[0]
    counts = {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0, "people": 0}
    boxes_out = []
    if result.boxes is not None:
        for box in result.boxes:
            cls_id = int(box.cls[0].item())
            name = class_name(result.names, cls_id)
            if name == "car":
                counts["cars"] += 1
            elif name == "motorcycle":
                counts["motorcycles"] += 1
            elif name == "bus":
                counts["buses"] += 1
            elif name == "truck":
                counts["trucks"] += 1
            elif name == "person":
                counts["people"] += 1
            else:
                continue
            xyxy = [round(float(v), 1) for v in box.xyxy[0].tolist()]
            confidence = round(float(box.conf[0].item()), 3)
            track_id = None
            if box.id is not None:
                track_id = int(box.id[0].item())
            boxes_out.append({
                "class": name, "confidence": confidence,
                "box": xyxy, "track_id": track_id
            })
    vehicle_count = counts["cars"] + counts["motorcycles"] + counts["buses"] + counts["trucks"]
    snapshot = {
        "vehicles": vehicle_count, **counts,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "camera": camera_name
    }
    latest_metrics.update(snapshot)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """INSERT INTO detections
            (created_at,camera,vehicle_count,cars,motorcycles,buses,trucks,people)
            VALUES (?,?,?,?,?,?,?,?)""",
            (snapshot["updated_at"], camera_name, vehicle_count,
             counts["cars"], counts["motorcycles"], counts["buses"],
             counts["trucks"], counts["people"])
        )
        conn.commit()
    return result.plot(), snapshot, boxes_out

@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")

@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "yolo_loaded": model is not None,
        "yolo_error": model_error,
        "model": MODEL_PATH,
        "timestamp": datetime.now(timezone.utc).isoformat()
    })

@app.get("/api/dashboard")
def dashboard():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("""
            SELECT COALESCE(SUM(vehicle_count),0) AS total,
                   COALESCE(AVG(vehicle_count),0) AS average
            FROM detections
            WHERE created_at >= datetime('now','-1 hour')
        """).fetchone()
        incidents = conn.execute("""
            SELECT id, created_at, camera, incident_type, severity, description, status
            FROM incidents WHERE status='Active'
            ORDER BY id DESC LIMIT 10
        """).fetchall()
    return jsonify({
        "metrics": dict(latest_metrics),
        "last_hour": {"vehicle_detections": row["total"], "avg_per_sample": round(row["average"], 1)},
        "active_incidents": [dict(r) for r in incidents],
        "system": {"yolo_loaded": model is not None, "model": MODEL_PATH}
    })

@app.post("/api/detect")
def detect_image():
    if "image" not in request.files:
        return jsonify({"error": "Upload an image using form field 'image'."}), 400
    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "No image selected."}), 400
    filename = secure_filename(file.filename)
    path = UPLOAD_DIR / f"{int(time.time())}_{filename}"
    file.save(path)
    frame = cv2.imread(str(path))
    if frame is None:
        path.unlink(missing_ok=True)
        return jsonify({"error": "The uploaded file is not a readable image."}), 400
    try:
        annotated, metrics, boxes = infer_frame(frame, request.form.get("camera", "Upload"), False)
        output_name = f"annotated_{path.stem}.jpg"
        output_path = UPLOAD_DIR / output_name
        cv2.imwrite(str(output_path), annotated)
        return jsonify({
            "metrics": metrics, "detections": boxes,
            "annotated_image": f"/uploads/{output_name}"
        })
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

@app.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

def open_camera(source):
    global camera, camera_source_active
    with camera_lock:
        if camera is not None and camera.isOpened() and str(camera_source_active) == str(source):
            return camera
        if camera is not None:
            camera.release()
        parsed = int(source) if str(source).isdigit() else source
        camera = cv2.VideoCapture(parsed)
        camera_source_active = source
        return camera

def generate_stream(source):
    while True:
        cap = open_camera(source)
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.5)
            continue
        started = time.time()
        try:
            annotated, metrics, _ = infer_frame(frame, f"Live Camera {source}", True)
            elapsed = max(time.time() - started, 0.001)
            latest_metrics["fps"] = round(1.0 / elapsed, 1)
            latest_metrics.update(metrics)
            ok, encoded = cv2.imencode(".jpg", annotated)
            if ok:
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" +
                       encoded.tobytes() + b"\r\n")
        except Exception as exc:
            app.logger.exception("Live inference failed: %s", exc)
            time.sleep(1)

@app.get("/video_feed")
def video_feed():
    source = request.args.get("source", CAMERA_SOURCE)
    return Response(generate_stream(source),
                    mimetype="multipart/x-mixed-replace; boundary=frame")

@app.get("/api/detections/recent")
def recent_detections():
    limit = min(max(request.args.get("limit", default=20, type=int), 1), 200)
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM detections ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return jsonify([dict(r) for r in rows])

@app.post("/api/incidents")
def create_incident():
    data = request.get_json(silent=True) or {}
    required = ["incident_type", "description"]
    if any(not data.get(k) for k in required):
        return jsonify({"error": "incident_type and description are required."}), 400
    severity = data.get("severity", "Medium")
    if severity not in {"Low", "Medium", "High", "Critical"}:
        return jsonify({"error": "Invalid severity."}), 400
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """INSERT INTO incidents(created_at,camera,incident_type,severity,description)
            VALUES (?,?,?,?,?)""",
            (datetime.now(timezone.utc).isoformat(), data.get("camera", "Manual"),
             data["incident_type"], severity, data["description"])
        )
        conn.commit()
        incident_id = cur.lastrowid
    return jsonify({"id": incident_id, "message": "Incident created."}), 201

@app.patch("/api/incidents/<int:incident_id>")
def update_incident(incident_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in {"Active", "Resolved"}:
        return jsonify({"error": "status must be Active or Resolved."}), 400
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("UPDATE incidents SET status=? WHERE id=?", (status, incident_id))
        conn.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Incident not found."}), 404
    return jsonify({"message": "Incident updated."})

@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": "Upload too large. Maximum size is 150 MB."}), 413

if __name__ == "__main__":
    init_db()
    print("TrafficVision API: http://127.0.0.1:5000")
    print("Live stream: http://127.0.0.1:5000/video_feed")
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False, threaded=True)

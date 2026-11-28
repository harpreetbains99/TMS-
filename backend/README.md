# TrafficVision — Python + YOLO backend

This is a Flask API backend for the included TrafficVision dashboard. It uses Ultralytics YOLO for vehicle/person detection, ByteTrack for object tracking on a live camera stream, OpenCV for video frames, and SQLite for detection/incident history.

## 1. Requirements

- Python 3.10 or newer
- A webcam, IP camera URL, or recorded image/video source
- Internet access on first model run if `yolov8n.pt` is not already downloaded
- For live video, use a machine with enough CPU/GPU resources

## 2. Install

### Windows PowerShell
```powershell
cd trafficvision_yolo_backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS / Linux
```bash
cd trafficvision_yolo_backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Run

```bash
python app.py
```

Open `http://127.0.0.1:5000`. The Flask app serves the included dashboard from `static/`.

By default, YOLO uses `yolov8n.pt` (small COCO pretrained model). The weights are downloaded by Ultralytics on first inference. You can select another compatible model with the `YOLO_MODEL` environment variable.

Windows PowerShell examples:
```powershell
$env:YOLO_MODEL="yolov8n.pt"
$env:YOLO_CONFIDENCE="0.35"
$env:CAMERA_SOURCE="0"
python app.py
```

For an IP camera, set `CAMERA_SOURCE` to its RTSP/HTTP stream URL. Keep credentials out of source control.

## 4. API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API and model status |
| GET | `/api/dashboard` | Latest counts, last-hour sample totals, active incidents |
| POST | `/api/detect` | Run detection on an uploaded image (`multipart/form-data`, field `image`) |
| GET | `/video_feed` | Annotated MJPEG live stream; optional `?source=0` |
| GET | `/api/detections/recent?limit=20` | Recent detection samples |
| POST | `/api/incidents` | Create an incident (JSON) |
| PATCH | `/api/incidents/<id>` | Set incident status to `Active` or `Resolved` |
| GET | `/uploads/<filename>` | Retrieve annotated image returned by image detection |

### Test image detection

```bash
curl -X POST -F "image=@road.jpg" http://127.0.0.1:5000/api/detect
```

Example incident payload:
```json
{
  "incident_type": "Traffic congestion",
  "severity": "High",
  "description": "Heavy vehicle queue detected near the junction.",
  "camera": "CAM-01"
}
```

## 5. Vehicle classes and interpretation

The default COCO model counts `car`, `motorcycle`, `bus`, and `truck` as vehicles. It also reports `person` detections separately. Detection counts are per processed frame; they are **not unique vehicle totals** across time.

The backend does not claim accurate km/h speed from a single uncalibrated camera. Real speed estimation requires camera calibration, road-plane mapping, and timestamps/track positions. The frontend's illustrative speed/map values remain demo UI unless you connect calibrated speed analytics.

## 6. Important notes

- This is a development/demo backend, not a hardened public deployment.
- Live stream processing is shared by requests and intended for a single camera feed. Use a production capture worker/queue for multiple cameras.
- SQLite stores processed-frame counts and manually created incidents in `trafficvision.db`.
- Model loading is lazy: `/api/health` may show `yolo_loaded: false` until the first detection request.
- If you deploy beyond localhost, add authentication, HTTPS, access controls, upload validation, retention limits, and monitoring.

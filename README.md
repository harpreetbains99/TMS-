# TrafficVision — Traffic Monitoring System (TMS)

A traffic monitoring dashboard with an optional Python + YOLO detection backend.

## Structure

| Path | What it is |
|---|---|
| `index.html`, `style.css`, `script.js` | Dashboard frontend (demo/simulated data, no backend required) |
| `backend/` | Flask + Ultralytics YOLO backend (detection API, live MJPEG stream, SQLite history) |
| `app.py`, `detection.py`, `traffic.py` | Early root-level prototype stubs (superseded by `backend/app.py`) |
| `trafficvision_yolo_backend.zip` | Original backend bundle (same content as `backend/`) |

> **Note:** `package.json`, `tsconfig.json`, `launch.json`, `tasks.json`,
> `settings.json`, `extensions.json`, `.travis.yml`, `CHANGELOG.md` and
> `LICENCE` in this repo are leftovers from an unrelated VS Code extension
> template (`vscode-live-server-plus-plus`) and are not used by TrafficVision.

## Run the frontend only (demo mode)

Any static server works, e.g.:

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

The dashboard runs standalone with simulated values (clock, chart, map
markers, CSV export, refresh). No backend needed.

## Run the backend (YOLO detection)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
# open http://127.0.0.1:5000
```

The backend serves its own copy of the dashboard from `backend/static/`,
downloads `yolov8n.pt` on first inference, and exposes:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API + model status |
| GET | `/api/dashboard` | Latest counts, last-hour totals, active incidents |
| POST | `/api/detect` | Detect vehicles in an uploaded image (`image` field) |
| GET | `/video_feed` | Annotated MJPEG live stream (`?source=0`) |
| GET | `/api/detections/recent?limit=20` | Recent detection samples |
| POST / PATCH | `/api/incidents[/<id>]` | Create / resolve incidents |

Config via env: `YOLO_MODEL`, `YOLO_CONFIDENCE`, `CAMERA_SOURCE`, `PORT`
(see `backend/.env.example`).

## Root prototype (`app.py`)

`app.py` at the repo root is an early stub serving a static
`/api/traffic` payload. It needs `flask` + `flask-cors`
(see `requirements.txt`) and is kept for reference — use `backend/` for
real detection.

## Known limitations

- Frontend figures are simulated demo data; speed/map values are illustrative.
- Detection counts are per-frame, not unique-vehicle totals.
- Backend is a dev/demo server (no auth/HTTPS) — not for public deployment.

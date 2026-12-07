# Vehicle Analytics

A Python-based vehicle monitoring system that processes traffic video and detects cars, motorcycles, buses, and trucks. It uses YOLO11n for vehicle detection, SORT for tracking, and OpenCV for video processing. The system also classifies vehicle colours and counts vehicles crossing a defined line.

## Tech Stack

| Area | Technology |
|---|---|
| Programming Language | Python |
| Object Detection | YOLO11n |
| Video Processing | OpenCV |
| Object Tracking | SORT |
| Colour Classification | OpenCV, HSV |
| Video Streaming | MediaMTX, FFmpeg |
| Database | PostgreSQL |
| Backend | Django, Django REST Framework |
| Frontend | React.js, Vite |
| Charts | Recharts |
| GPU Deployment (planned) | NVIDIA DeepStream |

## What It Does

The application reads traffic video from an MP4 file or an RTSP stream.

For each frame, YOLO11n detects vehicles. SORT assigns tracking IDs so the same vehicle can be followed across multiple frames. The application then estimates the vehicle colour and checks whether it crosses a configured counting line.

Vehicle events are intended to be stored in PostgreSQL and exposed through Django REST Framework APIs. The React dashboard reads those APIs and displays vehicle statistics and recent events.

## Project Structure

```text
VehicleAnalytics/
│
├── video-ingestion/
│   ├── mediamtx/
│   └── videos/
│
├── vision/
│   ├── main.py
│   ├── video_stream.py
│   │
│   ├── detection/
│   │   └── vehicle_detection.py
│   │
│   ├── tracking/
│   │   └── sort_tracker.py
│   │
│   ├── classification/
│   │   └── color_classifier.py
│   │
│   ├── analytics/
│   │   └── line_counter.py
│   │
│   └── deepstream/
│       ├── config/
│       └── custom_parser/
│
├── backend/
│   ├── manage.py
│   ├── config/
│   └── analytics/
│
├── frontend/
│
├── database/
│   ├── db_connection.py
│   └── vehicle_repository.py
│
├── models/
│   ├── yolo11n.pt
│   └── labels.txt
│
├── docs/
└── README.md
```

## Requirements

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- FFmpeg (if using video streaming)
- MediaMTX (if using RTSP streaming)

For local development, the detection pipeline runs on the CPU. An NVIDIA GPU is not required for this setup.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/kalpesh-patil01/VehicleAnalytics.git
cd VehicleAnalytics
```

### 2. Create a Python environment

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Install the vision dependencies:

```powershell
python -m pip install --upgrade pip
pip install ultralytics opencv-python numpy scipy
pip install "psycopg[binary]"
```

Install the backend dependencies:

```powershell
pip install django djangorestframework django-cors-headers
```

If the project has separate `requirements.txt` files, use those instead of installing packages individually.

### 3. Configure PostgreSQL

Create the project database:

```sql
CREATE DATABASE vehicle_analytics;
```

Connect to the database and create the vehicle events table:

```sql
CREATE TABLE vehicle_events (
    id SERIAL PRIMARY KEY,
    track_id INTEGER NOT NULL,
    vehicle_type VARCHAR(50),
    vehicle_color VARCHAR(50),
    event_type VARCHAR(50) DEFAULT 'line_crossing',
    event_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

Check the PostgreSQL connection settings in:

```text
database/db_connection.py
```

Make sure the database name, username, password, host, and port match your local PostgreSQL installation.

The Django backend also needs to point to the same database.

### 4. Install frontend dependencies

Open another terminal:

```powershell
cd frontend
npm install
```

The frontend uses Vite. Its API base URL is configured through `VITE_API_BASE_URL`, with the current default:

```text
http://localhost:8000/api
```

## Running Locally

Start each part in a separate terminal.

### 1. Run vehicle detection

From the project root:

```powershell
.venv\Scripts\activate
python -m vision.main
```

`vision/main.py` calls `vehicle_tracking_with_color()` from `vision/detection/vehicle_detection.py`.

The video source and processing loop are handled by the detection pipeline.

### 2. Run the Django backend

```powershell
cd backend
python manage.py runserver
```

The API endpoints are:

| Endpoint | Purpose |
|---|---|
| `/api/vehicle-events/` | List vehicle events |
| `/api/vehicle-events/<id>/` | Retrieve one event |
| `/api/analytics/summary/` | Retrieve analytics summary |

### 3. Run the React frontend

```powershell
cd frontend
npm run dev
```

Open the local Vite address shown in the terminal, usually:

```text
http://localhost:5173
```

## Vehicle Detection

The current detection pipeline uses YOLO11n with the COCO vehicle classes:

| Vehicle | COCO Class ID |
|---|---:|
| Car | 2 |
| Motorcycle | 3 |
| Bus | 5 |
| Truck | 7 |

The inference configuration uses CPU processing:

```python
model.predict(
    frame,
    imgsz=416,
    conf=0.35,
    classes=[2, 3, 5, 7],
    device="cpu",
    verbose=False
)
```

The current local processing settings are intended to keep memory usage manageable:

- Video resolution: 640 × 480
- Processing rate: approximately 5–10 FPS
- Model: YOLO11n
- Inference device: CPU

## Notes and Current Status

### Implemented or prepared

- YOLO11n vehicle detection.
- SORT-based vehicle tracking.
- HSV-based vehicle colour classification.
- Line-crossing counter.
- PostgreSQL database schema and repository code.
- Django REST Framework API structure.
- React dashboard with vehicle statistics and recent events.
- ONNX export and initial DeepStream integration files.

### Still needs verification or completion

- Confirm that line-crossing events are actually saved to PostgreSQL from the video pipeline.
- Verify all Django API endpoints against real database records.
- Verify the dashboard using actual vehicle events.
- Test the complete pipeline with an RTSP stream.
- Test the DeepStream parser against the actual exported model output.

### DeepStream

DeepStream integration is currently a deployment-stage task.

The development machine uses Intel UHD Graphics and does not have an NVIDIA GPU available through WSL. The DeepStream SDK is also not installed in the current Ubuntu environment.

The custom parser and inference configuration are preliminary. They need to be checked against the actual TensorRT output before deployment on a compatible NVIDIA system.

## Development Notes

- Run Python commands from the repository root when using `python -m vision.main`.
- Keep the original COCO class IDs when filtering vehicle detections.
- Do not insert a database event on every video frame. Save events when a vehicle actually crosses the counting line.
- The dashboard currently polls the backend periodically; it is not a WebSocket-based live dashboard.
- Test detection and tracking with short video clips before using longer traffic streams.

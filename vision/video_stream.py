
import cv2
import time
import numpy as np

from ultralytics import YOLO

from vision.tracking.sort_tracker import Sort
from vision.classification.color_classifier import classify_vehicle_color
from vision.analytics.line_counter import LineCounter


# ==========================================
# CONFIGURATION
# ==========================================

RTSP_URL = "rtsp://localhost:8554/traffic"

VIDEO_WIDTH = 640
VIDEO_HEIGHT = 480

MODEL_PATH = "yolo11n.pt"

CONFIDENCE = 0.35

VEHICLE_CLASSES = [2, 3, 5, 7]

COUNTING_LINE_Y = 300


# ==========================================
# VEHICLE TRACKING AND COUNTING
# ==========================================

def vehicle_tracking_with_color():

    # Load YOLO model
    model = YOLO(MODEL_PATH)

    # Initialize SORT tracker
    tracker = Sort(
        max_age=10,
        min_hits=2,
        iou_threshold=0.3
    )

    # Initialize vehicle counter
    counter = LineCounter(
        line_y=COUNTING_LINE_Y
    )

    # Open RTSP stream
    cap = cv2.VideoCapture(
        RTSP_URL,
        cv2.CAP_FFMPEG
    )

    if not cap.isOpened():

        print("Error: Unable to connect to RTSP stream.")

        return

    print("RTSP stream connected successfully.")

    # FPS calculation
    previous_time = time.time()

    # ======================================
    # VIDEO PROCESSING LOOP
    # ======================================

    while True:

        ret, frame = cap.read()

        if not ret:

            print("Error: Unable to read video frame.")

            break

        # Resize frame
        frame = cv2.resize(
            frame,
            (VIDEO_WIDTH, VIDEO_HEIGHT)
        )

        # ==================================
        # STEP 1: VEHICLE DETECTION
        # ==================================

        results = model.predict(
            frame,
            imgsz=416,
            conf=CONFIDENCE,
            classes=VEHICLE_CLASSES,
            device="cpu",
            verbose=False
        )

        detections = []

        for result in results:

            for box in result.boxes:

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                confidence = float(
                    box.conf[0]
                )

                detections.append([
                    x1,
                    y1,
                    x2,
                    y2,
                    confidence
                ])

        # Convert detections to NumPy array
        detections = np.array(
            detections,
            dtype=float
        ).reshape(-1, 5)

        # ==================================
        # STEP 2: VEHICLE TRACKING
        # ==================================

        tracks = tracker.update(detections)

        # ==================================
        # STEP 3: VEHICLE COUNTING
        # ==================================

        total_count = counter.update(tracks)

        # ==================================
        # STEP 4: VEHICLE CLASSIFICATION
        # ==================================

        for track in tracks:

            x1, y1, x2, y2, track_id = track[:5]

            x1 = max(0, int(x1))
            y1 = max(0, int(y1))

            x2 = min(VIDEO_WIDTH, int(x2))
            y2 = min(VIDEO_HEIGHT, int(y2))

            track_id = int(track_id)

            # Extract vehicle image
            vehicle_crop = frame[
                y1:y2,
                x1:x2
            ]

            if vehicle_crop.size == 0:
                continue

            # Classify vehicle colour
            vehicle_color = classify_vehicle_color(
                vehicle_crop
            )

            # Draw bounding box
            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            # Display tracking ID and colour
            label = f"ID: {track_id} | {vehicle_color}"

            cv2.putText(
                frame,
                label,
                (x1, max(20, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )

        # ==================================
        # STEP 5: DRAW COUNTING LINE
        # ==================================

        cv2.line(
            frame,
            (0, COUNTING_LINE_Y),
            (VIDEO_WIDTH, COUNTING_LINE_Y),
            (0, 0, 255),
            2
        )

        # ==================================
        # STEP 6: DISPLAY VEHICLE COUNT
        # ==================================

        cv2.putText(
            frame,
            f"Total Vehicles: {total_count}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        # ==================================
        # STEP 7: FPS CALCULATION
        # ==================================

        current_time = time.time()

        fps = 1 / max(
            current_time - previous_time,
            0.000001
        )

        previous_time = current_time

        cv2.putText(
            frame,
            f"FPS: {fps:.2f}",
            (20, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 0),
            2
        )

        # ==================================
        # STEP 8: DISPLAY VIDEO
        # ==================================

        cv2.imshow(
            "Vehicle Analytics",
            frame
        )

        # Press Q to exit
        if cv2.waitKey(1) & 0xFF == ord("q"):

            break

    # ======================================
    # RELEASE RESOURCES
    # ======================================

    cap.release()

    cv2.destroyAllWindows()

    print("--------------------------------")

    print("Vehicle Processing Completed.")

    print(f"Total Vehicles Counted: {counter.total_count}")

    print("--------------------------------")


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    vehicle_tracking_with_color()

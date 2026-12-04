
# import cv2
# import time
# import queue
# import threading
# import numpy as np
# from collections import Counter, defaultdict

# from ultralytics import YOLO

# from vision.tracking.sort_tracker import Sort
# from vision.classification.color_classifier import classify_vehicle_color
# from vision.analytics.line_counter import LineCounter
# from database.vehicle_repository import save_vehicle_event


# # ==========================================
# # CONFIGURATION
# # ==========================================

# RTSP_URL = "rtsp://localhost:8554/traffic"
# MODEL_PATH = "yolo11n.pt"

# FRAME_WIDTH = 640               # frame is scaled to this width, aspect ratio kept
# IMG_SIZE = 512                  # YOLO inference size (480-640; lower = faster on CPU)
# CONFIDENCE = 0.30
# VEHICLE_CLASSES = [2, 3, 5, 7]  # car, motorcycle, bus, truck
# CLASS_NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

# LINE_POSITION = 0.625           # counting line as a fraction of frame height
# MAX_COLOR_VOTES = 15            # stop voting after this many samples per vehicle
# MIN_BOX_SIZE = 40               # ignore tiny crops when sampling color
# STALE_AFTER_FRAMES = 300        # forget a track ID after this many unseen frames

# SHOW_WINDOW = True              # set False on headless machines

# cv2.setNumThreads(2)


# # ==========================================
# # THREADED STREAM READER (ALWAYS LATEST FRAME)
# # ==========================================

# class LatestFrameReader:
#     """Reads the stream in a thread so we always process the newest frame."""

#     def __init__(self, url):
#         self.url = url
#         self.cap = None
#         self.frame = None
#         self.lock = threading.Lock()
#         self.running = True
#         self._connect()
#         self.thread = threading.Thread(target=self._loop, daemon=True)
#         self.thread.start()

#     def _connect(self):
#         if self.cap is not None:
#             self.cap.release()
#         self.cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
#         self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

#     def _loop(self):
#         while self.running:
#             ok, frame = self.cap.read()
#             if not ok:
#                 if not self.running:
#                     break
#                 print("Stream lost, reconnecting...")
#                 time.sleep(2)
#                 self._connect()
#                 continue
#             with self.lock:
#                 self.frame = frame

#     def read(self):
#         with self.lock:
#             frame, self.frame = self.frame, None  # None = no new frame yet
#         return frame

#     def stop(self):
#         self.running = False
#         self.thread.join(timeout=3)   # let the thread exit before releasing
#         if self.cap is not None:
#             self.cap.release()


# # ==========================================
# # HELPERS
# # ==========================================

# def match_class(box, det_boxes, det_classes, min_iou=0.3):
#     """SORT output has no class, so take it from the best-overlapping detection."""
#     if len(det_boxes) == 0:
#         return None
#     xx1 = np.maximum(box[0], det_boxes[:, 0])
#     yy1 = np.maximum(box[1], det_boxes[:, 1])
#     xx2 = np.minimum(box[2], det_boxes[:, 2])
#     yy2 = np.minimum(box[3], det_boxes[:, 3])
#     inter = np.maximum(0, xx2 - xx1) * np.maximum(0, yy2 - yy1)
#     area_a = (box[2] - box[0]) * (box[3] - box[1])
#     area_b = (det_boxes[:, 2] - det_boxes[:, 0]) * (det_boxes[:, 3] - det_boxes[:, 1])
#     iou = inter / np.maximum(area_a + area_b - inter, 1e-6)
#     best = int(np.argmax(iou))
#     return int(det_classes[best]) if iou[best] >= min_iou else None


# def db_worker(events):
#     """Saves events in the background so the database never slows the video loop."""
#     while True:
#         item = events.get()
#         if item is None:
#             break
#         if not save_vehicle_event(*item):
#             print(f"Could not save event for track {item[0]}")


# # ==========================================
# # MAIN PIPELINE
# # ==========================================

# def vehicle_tracking_with_color():
#     model = YOLO(MODEL_PATH)
#     tracker = Sort(max_age=15, min_hits=2, iou_threshold=0.25)
#     counter = None  # created after the first frame, once the height is known

#     color_votes = defaultdict(Counter)  # track_id -> Counter of colors
#     vote_counts = Counter()             # track_id -> samples taken
#     last_seen = {}                      # track_id -> frame index
#     type_votes = defaultdict(Counter)   # track_id -> Counter of vehicle types
#     saved_ids = set()                   # track IDs already written to the database

#     events = queue.Queue(maxsize=1000)
#     db_thread = threading.Thread(target=db_worker, args=(events,), daemon=True)
#     db_thread.start()

#     reader = LatestFrameReader(RTSP_URL)
#     print("Vehicle detection, counting and color classification started")

#     frame_index = 0
#     fps_frames, fps_start = 0, time.time()
#     fps_text = "FPS: --"

#     try:
#         while True:
#             frame = reader.read()
#             if frame is None:
#                 time.sleep(0.005)
#                 continue

#             frame_index += 1

#             # Keep aspect ratio: scale width to FRAME_WIDTH
#             h0, w0 = frame.shape[:2]
#             scale = FRAME_WIDTH / w0
#             frame = cv2.resize(frame, (FRAME_WIDTH, int(h0 * scale)))
#             fh, fw = frame.shape[:2]

#             if counter is None:
#                 counter = LineCounter(line_y=int(fh * LINE_POSITION))

#             # ---- Step 1: detection ----
#             results = model.predict(
#                 frame, imgsz=IMG_SIZE, conf=CONFIDENCE,
#                 classes=VEHICLE_CLASSES, device="cpu", verbose=False
#             )

#             boxes = results[0].boxes
#             if len(boxes) > 0:
#                 detections = np.column_stack((
#                     boxes.xyxy.cpu().numpy(),
#                     boxes.conf.cpu().numpy()
#                 )).astype(float)
#                 det_classes = boxes.cls.cpu().numpy().astype(int)
#             else:
#                 detections = np.empty((0, 5), dtype=float)
#                 det_classes = np.empty((0,), dtype=int)

#             # ---- Step 2: tracking ----
#             tracked = tracker.update(detections)

#             # ---- Step 3: counting ----
#             total_count = counter.update(tracked)

#             # ---- Step 4: color voting + drawing ----
#             # Crop from `frame` (clean), draw on `display`
#             display = frame.copy()

#             for track in tracked:
#                 x1, y1, x2, y2, vid = track[:5].astype(int)
#                 x1, y1 = max(0, x1), max(0, y1)
#                 x2, y2 = min(fw, x2), min(fh, y2)
#                 if x2 <= x1 or y2 <= y1:
#                     continue

#                 last_seen[vid] = frame_index

#                 # Vote on vehicle type from the matching detection
#                 cls_id = match_class(track[:4], detections[:, :4], det_classes)
#                 if cls_id in CLASS_NAMES:
#                     type_votes[vid][CLASS_NAMES[cls_id]] += 1

#                 # Sample color only from big, fully visible boxes
#                 w, h = x2 - x1, y2 - y1
#                 touches_edge = (x1 <= 2 or y1 <= 2
#                                 or x2 >= fw - 2 or y2 >= fh - 2)
#                 if (vote_counts[vid] < MAX_COLOR_VOTES
#                         and w >= MIN_BOX_SIZE and h >= MIN_BOX_SIZE
#                         and not touches_edge):
#                     color = classify_vehicle_color(frame[y1:y2, x1:x2])
#                     if color != "Unknown":
#                         color_votes[vid][color] += 1
#                         vote_counts[vid] += 1

#                 votes = color_votes.get(vid)
#                 color = votes.most_common(1)[0][0] if votes else "..."
#                 tv = type_votes.get(vid)
#                 vtype = tv.most_common(1)[0][0] if tv else "vehicle"

#                 cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
#                 cv2.putText(display, f"ID {vid} | {vtype} | {color}",
#                             (x1, max(y1 - 10, 20)),
#                             cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

#             # ---- Step 4b: save newly counted vehicles to the database ----
#             for vid in counter.counted_ids - saved_ids:
#                 saved_ids.add(vid)
#                 tv, cv = type_votes.get(vid), color_votes.get(vid)
#                 vtype = tv.most_common(1)[0][0] if tv else "unknown"
#                 vcolor = cv.most_common(1)[0][0] if cv else "Unknown"
#                 try:
#                     events.put_nowait((vid, vtype, vcolor))
#                 except queue.Full:
#                     print("DB queue full, event dropped")

#             # ---- Step 5: forget stale IDs (prevents memory growth) ----
#             if frame_index % STALE_AFTER_FRAMES == 0:
#                 stale = [vid for vid, seen in last_seen.items()
#                          if frame_index - seen > STALE_AFTER_FRAMES]
#                 for vid in stale:
#                     last_seen.pop(vid, None)
#                     color_votes.pop(vid, None)
#                     vote_counts.pop(vid, None)
#                     type_votes.pop(vid, None)

#             # ---- Step 6: counting line + overlay ----
#             cv2.line(display, (0, counter.line_y), (fw, counter.line_y),
#                      (0, 0, 255), 2)
#             cv2.putText(display, f"Total Vehicles: {total_count}",
#                         (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
#                         (0, 255, 0), 2)

#             # ---- Step 7: FPS (updated once per second) ----
#             fps_frames += 1
#             elapsed = time.time() - fps_start
#             if elapsed >= 1:
#                 fps = fps_frames / elapsed
#                 fps_text = f"FPS: {fps:.1f}"
#                 print(f"{fps_text} | detections: {len(detections)} | "
#                       f"tracks: {len(tracked)} | total: {total_count}")
#                 fps_frames, fps_start = 0, time.time()

#             cv2.putText(display, fps_text, (20, 75),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

#             # ---- Step 8: display ----
#             if SHOW_WINDOW:
#                 cv2.imshow("Vehicle Analytics", display)
#                 if cv2.waitKey(1) & 0xFF == ord("q"):
#                     break

#     except KeyboardInterrupt:
#         pass
#     finally:
#         reader.stop()
#         events.put(None)          # flush remaining events, then stop worker
#         db_thread.join(timeout=10)
#         cv2.destroyAllWindows()
#         total = counter.total_count if counter else 0
#         print("--------------------------------")
#         print("Vehicle processing completed.")
#         print(f"Total vehicles counted: {total}")
#         print("--------------------------------")


# if __name__ == "__main__":
#     vehicle_tracking_with_color()
import cv2
import time
import queue
import threading
import numpy as np
from collections import Counter, defaultdict

from ultralytics import YOLO

from vision.tracking.sort_tracker import Sort
from vision.classification.color_classifier import classify_vehicle_color
from vision.analytics.line_counter import LineCounter
from vision.streaming.mjpeg_server import FrameBuffer, start_stream_server
from database.vehicle_repository import save_vehicle_event


# ==========================================
# CONFIGURATION
# ==========================================

RTSP_URL = "rtsp://localhost:8554/traffic"
MODEL_PATH = "yolo11n.pt"

FRAME_WIDTH = 640               # frame is scaled to this width, aspect ratio kept
IMG_SIZE = 512                  # YOLO inference size (480-640; lower = faster on CPU)
CONFIDENCE = 0.30
VEHICLE_CLASSES = [2, 3, 5, 7]  # car, motorcycle, bus, truck
CLASS_NAMES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

LINE_POSITION = 0.625           # counting line as a fraction of frame height
MAX_COLOR_VOTES = 15            # stop voting after this many samples per vehicle
MIN_BOX_SIZE = 40               # ignore tiny crops when sampling color
STALE_AFTER_FRAMES = 300        # forget a track ID after this many unseen frames

SHOW_WINDOW = True              # set False on headless machines

# Browser live stream:  http://127.0.0.1:5000/video_feed
STREAM_HOST = "0.0.0.0"
STREAM_PORT = 5000
STREAM_JPEG_QUALITY = 80        # lower = less bandwidth and CPU

cv2.setNumThreads(2)


# ==========================================
# THREADED STREAM READER (ALWAYS LATEST FRAME)
# ==========================================

class LatestFrameReader:
    """Reads the stream in a thread so we always process the newest frame."""

    def __init__(self, url):
        self.url = url
        self.cap = None
        self.frame = None
        self.lock = threading.Lock()
        self.running = True
        self._connect()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _connect(self):
        if self.cap is not None:
            self.cap.release()
        self.cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    def _loop(self):
        while self.running:
            ok, frame = self.cap.read()
            if not ok:
                if not self.running:
                    break
                print("Stream lost, reconnecting...")
                time.sleep(2)
                self._connect()
                continue
            with self.lock:
                self.frame = frame

    def read(self):
        with self.lock:
            frame, self.frame = self.frame, None  # None = no new frame yet
        return frame

    def stop(self):
        self.running = False
        self.thread.join(timeout=3)   # let the thread exit before releasing
        if self.cap is not None:
            self.cap.release()


# ==========================================
# HELPERS
# ==========================================

def match_class(box, det_boxes, det_classes, min_iou=0.3):
    """SORT output has no class, so take it from the best-overlapping detection."""
    if len(det_boxes) == 0:
        return None
    xx1 = np.maximum(box[0], det_boxes[:, 0])
    yy1 = np.maximum(box[1], det_boxes[:, 1])
    xx2 = np.minimum(box[2], det_boxes[:, 2])
    yy2 = np.minimum(box[3], det_boxes[:, 3])
    inter = np.maximum(0, xx2 - xx1) * np.maximum(0, yy2 - yy1)
    area_a = (box[2] - box[0]) * (box[3] - box[1])
    area_b = (det_boxes[:, 2] - det_boxes[:, 0]) * (det_boxes[:, 3] - det_boxes[:, 1])
    iou = inter / np.maximum(area_a + area_b - inter, 1e-6)
    best = int(np.argmax(iou))
    return int(det_classes[best]) if iou[best] >= min_iou else None


def db_worker(events):
    """Saves events in the background so the database never slows the video loop."""
    while True:
        item = events.get()
        if item is None:
            break
        if not save_vehicle_event(*item):
            print(f"Could not save event for track {item[0]}")


# ==========================================
# MAIN PIPELINE
# ==========================================

def vehicle_tracking_with_color():
    model = YOLO(MODEL_PATH)
    tracker = Sort(max_age=15, min_hits=2, iou_threshold=0.25)
    counter = None  # created after the first frame, once the height is known

    color_votes = defaultdict(Counter)  # track_id -> Counter of colors
    vote_counts = Counter()             # track_id -> samples taken
    last_seen = {}                      # track_id -> frame index
    type_votes = defaultdict(Counter)   # track_id -> Counter of vehicle types
    saved_ids = set()                   # track IDs already written to the database

    events = queue.Queue(maxsize=1000)
    db_thread = threading.Thread(target=db_worker, args=(events,), daemon=True)
    db_thread.start()

    # Browser live stream server
    frame_buffer = FrameBuffer()
    start_stream_server(frame_buffer, host=STREAM_HOST, port=STREAM_PORT)
    print(f"Live stream: http://127.0.0.1:{STREAM_PORT}/video_feed")

    reader = LatestFrameReader(RTSP_URL)
    print("Vehicle detection, counting and color classification started")

    frame_index = 0
    fps_frames, fps_start = 0, time.time()
    fps_text = "FPS: --"

    try:
        while True:
            frame = reader.read()
            if frame is None:
                time.sleep(0.005)
                continue

            frame_index += 1

            # Keep aspect ratio: scale width to FRAME_WIDTH
            h0, w0 = frame.shape[:2]
            scale = FRAME_WIDTH / w0
            frame = cv2.resize(frame, (FRAME_WIDTH, int(h0 * scale)))
            fh, fw = frame.shape[:2]

            if counter is None:
                counter = LineCounter(line_y=int(fh * LINE_POSITION))

            # ---- Step 1: detection ----
            results = model.predict(
                frame, imgsz=IMG_SIZE, conf=CONFIDENCE,
                classes=VEHICLE_CLASSES, device="cpu", verbose=False
            )

            boxes = results[0].boxes
            if len(boxes) > 0:
                detections = np.column_stack((
                    boxes.xyxy.cpu().numpy(),
                    boxes.conf.cpu().numpy()
                )).astype(float)
                det_classes = boxes.cls.cpu().numpy().astype(int)
            else:
                detections = np.empty((0, 5), dtype=float)
                det_classes = np.empty((0,), dtype=int)

            # ---- Step 2: tracking ----
            tracked = tracker.update(detections)

            # ---- Step 3: counting ----
            total_count = counter.update(tracked)

            # ---- Step 4: color voting + drawing ----
            # Crop from `frame` (clean), draw on `display`
            display = frame.copy()

            for track in tracked:
                x1, y1, x2, y2, vid = track[:5].astype(int)
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(fw, x2), min(fh, y2)
                if x2 <= x1 or y2 <= y1:
                    continue

                last_seen[vid] = frame_index

                # Vote on vehicle type from the matching detection
                cls_id = match_class(track[:4], detections[:, :4], det_classes)
                if cls_id in CLASS_NAMES:
                    type_votes[vid][CLASS_NAMES[cls_id]] += 1

                # Sample color only from big, fully visible boxes
                w, h = x2 - x1, y2 - y1
                touches_edge = (x1 <= 2 or y1 <= 2
                                or x2 >= fw - 2 or y2 >= fh - 2)
                if (vote_counts[vid] < MAX_COLOR_VOTES
                        and w >= MIN_BOX_SIZE and h >= MIN_BOX_SIZE
                        and not touches_edge):
                    color = classify_vehicle_color(frame[y1:y2, x1:x2])
                    if color != "Unknown":
                        color_votes[vid][color] += 1
                        vote_counts[vid] += 1

                votes = color_votes.get(vid)
                color = votes.most_common(1)[0][0] if votes else "..."
                tv = type_votes.get(vid)
                vtype = tv.most_common(1)[0][0] if tv else "vehicle"

                cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(display, f"ID {vid} | {vtype} | {color}",
                            (x1, max(y1 - 10, 20)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)

            # ---- Step 4b: save newly counted vehicles to the database ----
            for vid in counter.counted_ids - saved_ids:
                saved_ids.add(vid)
                tv, cv = type_votes.get(vid), color_votes.get(vid)
                vtype = tv.most_common(1)[0][0] if tv else "unknown"
                vcolor = cv.most_common(1)[0][0] if cv else "Unknown"
                try:
                    events.put_nowait((vid, vtype, vcolor))
                except queue.Full:
                    print("DB queue full, event dropped")

            # ---- Step 5: forget stale IDs (prevents memory growth) ----
            if frame_index % STALE_AFTER_FRAMES == 0:
                stale = [vid for vid, seen in last_seen.items()
                         if frame_index - seen > STALE_AFTER_FRAMES]
                for vid in stale:
                    last_seen.pop(vid, None)
                    color_votes.pop(vid, None)
                    vote_counts.pop(vid, None)
                    type_votes.pop(vid, None)

            # ---- Step 6: counting line + overlay ----
            cv2.line(display, (0, counter.line_y), (fw, counter.line_y),
                     (0, 0, 255), 2)
            cv2.putText(display, f"Total Vehicles: {total_count}",
                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                        (0, 255, 0), 2)

            # ---- Step 7: FPS (updated once per second) ----
            fps_frames += 1
            elapsed = time.time() - fps_start
            if elapsed >= 1:
                fps = fps_frames / elapsed
                fps_text = f"FPS: {fps:.1f}"
                print(f"{fps_text} | detections: {len(detections)} | "
                      f"tracks: {len(tracked)} | total: {total_count}")
                fps_frames, fps_start = 0, time.time()

            cv2.putText(display, fps_text, (20, 75),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # ---- Step 8: send the annotated frame to the browser ----
            frame_buffer.publish(display, quality=STREAM_JPEG_QUALITY)

            # ---- Step 9: display ----
            if SHOW_WINDOW:
                cv2.imshow("Vehicle Analytics", display)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    except KeyboardInterrupt:
        pass
    finally:
        reader.stop()
        events.put(None)          # flush remaining events, then stop worker
        db_thread.join(timeout=10)
        cv2.destroyAllWindows()
        total = counter.total_count if counter else 0
        print("--------------------------------")
        print("Vehicle processing completed.")
        print(f"Total vehicles counted: {total}")
        print("--------------------------------")


if __name__ == "__main__":
    vehicle_tracking_with_color()


"""
SORT (Simple Online and Realtime Tracking) for VehicleAnalytics.

Input to Sort.update():  np.ndarray of shape (N, 5) -> [x1, y1, x2, y2, score]
Output of Sort.update(): np.ndarray of shape (M, 5) -> [x1, y1, x2, y2, track_id]

Requires: numpy, scipy, filterpy
"""

import numpy as np

from filterpy.kalman import KalmanFilter
from scipy.optimize import linear_sum_assignment


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def calculate_iou(box1, box2):
    """Intersection over Union of two [x1, y1, x2, y2] boxes."""
    # Find the overlapping rectangle between both boxes
    x1 = max(box1[0], box2[0])
    y1 = max(box1[1], box2[1])
    x2 = min(box1[2], box2[2])
    y2 = min(box1[3], box2[3])

    intersection = max(0.0, x2 - x1) * max(0.0, y2 - y1)

    area1 = max(0.0, box1[2] - box1[0]) * max(0.0, box1[3] - box1[1])
    area2 = max(0.0, box2[2] - box2[0]) * max(0.0, box2[3] - box2[1])

    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0.0


def convert_bbox_to_z(bbox):
    """[x1, y1, x2, y2] -> Kalman measurement [cx, cy, area, aspect_ratio]."""
    x1, y1, x2, y2 = bbox[:4]

    width = x2 - x1
    height = y2 - y1

    center_x = x1 + width / 2.0
    center_y = y1 + height / 2.0

    area = width * height
    ratio = width / height if height > 0 else 1.0

    return np.array([[center_x], [center_y], [area], [ratio]], dtype=float)


def convert_x_to_bbox(state):
    """Kalman state [cx, cy, area, ratio] -> [x1, y1, x2, y2]."""
    area = float(state[2])
    ratio = float(state[3])

    # Recover width and height from area and aspect ratio
    width = np.sqrt(max(0.0, area * ratio))
    height = area / width if width > 0 else 0.0

    center_x = float(state[0])
    center_y = float(state[1])

    return np.array([
        center_x - width / 2.0,
        center_y - height / 2.0,
        center_x + width / 2.0,
        center_y + height / 2.0,
    ])


# ---------------------------------------------------------------------------
# Single-object tracker
# ---------------------------------------------------------------------------

class KalmanBoxTracker:
    """Tracks one bounding box with a constant-velocity Kalman filter."""

    count = 0

    def __init__(self, bbox):
        # State has 7 values [cx, cy, area, ratio, vx, vy, v_area]; measurement has 4
        self.kf = KalmanFilter(dim_x=7, dim_z=4)

        # State transition matrix moves center and area by their velocities each frame
        self.kf.F = np.array([
            [1, 0, 0, 0, 1, 0, 0],
            [0, 1, 0, 0, 0, 1, 0],
            [0, 0, 1, 0, 0, 0, 1],
            [0, 0, 0, 1, 0, 0, 0],
            [0, 0, 0, 0, 1, 0, 0],
            [0, 0, 0, 0, 0, 1, 0],
            [0, 0, 0, 0, 0, 0, 1],
        ], dtype=float)

        # Measurement matrix maps the first 4 state values directly to detections
        self.kf.H = np.array([
            [1, 0, 0, 0, 0, 0, 0],
            [0, 1, 0, 0, 0, 0, 0],
            [0, 0, 1, 0, 0, 0, 0],
            [0, 0, 0, 1, 0, 0, 0],
        ], dtype=float)

        # Give area and aspect ratio higher measurement noise and high initial velocity uncertainty
        self.kf.R[2:, 2:] *= 10.0
        self.kf.P[4:, 4:] *= 1000.0
        self.kf.P *= 10.0
        self.kf.Q[-1, -1] *= 0.01
        self.kf.Q[4:, 4:] *= 0.01

        self.kf.x[:4] = convert_bbox_to_z(bbox)

        self.time_since_update = 0
        self.hits = 0
        self.hit_streak = 0
        self.age = 0

        KalmanBoxTracker.count += 1
        self.id = KalmanBoxTracker.count  # IDs start at 1

    def update(self, bbox):
        """Correct the filter with a matched detection."""
        self.time_since_update = 0
        self.hits += 1
        self.hit_streak += 1

        self.kf.update(convert_bbox_to_z(bbox))

    def predict(self):
        """Advance the filter one frame and return the predicted box."""
        # Prevent the area from going negative
        if self.kf.x[6] + self.kf.x[2] <= 0:
            self.kf.x[6] = 0

        self.kf.predict()
        self.age += 1

        # FIX: check BEFORE incrementing. The streak resets only if the
        # previous frame was a miss.
        if self.time_since_update > 0:
            self.hit_streak = 0

        self.time_since_update += 1

        return convert_x_to_bbox(self.kf.x[:4].flatten())

    def get_state(self):
        return convert_x_to_bbox(self.kf.x[:4].flatten())


# ---------------------------------------------------------------------------
# Data association
# ---------------------------------------------------------------------------

def associate_detections(detections, trackers, iou_threshold=0.3):
    """
    Match detections to predicted tracker boxes using the Hungarian algorithm.

    Returns (matches, unmatched_detection_indices, unmatched_tracker_indices).
    """
    if len(trackers) == 0:
        return [], list(range(len(detections))), []

    if len(detections) == 0:
        return [], [], list(range(len(trackers)))

    iou_matrix = np.zeros((len(detections), len(trackers)), dtype=float)

    for d, detection in enumerate(detections):
        for t, tracker_box in enumerate(trackers):
            iou_matrix[d, t] = calculate_iou(detection[:4], tracker_box)

    # Hungarian algorithm minimizes cost, so pass negative IoU to maximize overlap
    row_indices, col_indices = linear_sum_assignment(-iou_matrix)

    matched = []
    unmatched_detections = set(range(len(detections)))
    unmatched_trackers = set(range(len(trackers)))

    for row, col in zip(row_indices, col_indices):
        # Reject pairs that overlap too little
        if iou_matrix[row, col] < iou_threshold:
            continue

        matched.append((row, col))
        unmatched_detections.discard(row)
        unmatched_trackers.discard(col)

    return matched, sorted(unmatched_detections), sorted(unmatched_trackers)


# ---------------------------------------------------------------------------
# SORT
# ---------------------------------------------------------------------------

class Sort:
    """
    Multi-object tracker.

    max_age       : frames a track survives without a matching detection
    min_hits      : consecutive matched frames before a track is reported
    iou_threshold : minimum IoU for a detection-to-track match
    """

    def __init__(self, max_age=15, min_hits=2, iou_threshold=0.2):
        self.max_age = max_age
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold

        self.trackers = []
        self.frame_count = 0

    def reset(self):
        """Clear all tracks (e.g. after a stream reconnect)."""
        self.trackers = []
        self.frame_count = 0
        KalmanBoxTracker.count = 0

    def update(self, detections=None):
        self.frame_count += 1

        if detections is None or len(detections) == 0:
            detections = np.empty((0, 5), dtype=float)
        else:
            detections = np.asarray(detections, dtype=float).reshape(-1, 5)

        # 1. Predict new positions; drop trackers whose prediction is invalid
        predictions = []
        valid_trackers = []

        for tracker in self.trackers:
            prediction = tracker.predict()

            if np.all(np.isfinite(prediction)):
                predictions.append(prediction)
                valid_trackers.append(tracker)

        self.trackers = valid_trackers
        predictions = np.array(predictions, dtype=float).reshape(-1, 4)

        # 2. Associate detections with predictions
        matched, unmatched_dets, _ = associate_detections(
            detections,
            predictions,
            self.iou_threshold,
        )

        # 3. Update matched trackers
        for detection_index, tracker_index in matched:
            self.trackers[tracker_index].update(detections[detection_index, :4])

        # 4. Create trackers for unmatched detections
        for detection_index in unmatched_dets:
            self.trackers.append(KalmanBoxTracker(detections[detection_index, :4]))

        # 5. Collect output
        results = []

        # Only return recently updated tracks that have built enough hit history
        for tracker in reversed(self.trackers):
            if (
                tracker.time_since_update < 1
                and (
                    tracker.hit_streak >= self.min_hits
                    or self.frame_count <= self.min_hits
                )
            ):
                bbox = tracker.get_state()
                results.append([*bbox, tracker.id])

        # 6. Remove dead trackers
        self.trackers = [
            tracker
            for tracker in self.trackers
            if tracker.time_since_update <= self.max_age
        ]

        return np.array(results, dtype=float).reshape(-1, 5)

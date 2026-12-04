import cv2
import numpy as np

# OpenCV hue scale is 0-179
HUE_RANGES = [
    ("Red", 0, 10),
    ("Orange", 11, 25),
    ("Yellow", 26, 35),
    ("Green", 36, 85),
    ("Blue", 86, 130),
    ("Purple", 131, 169),
    ("Red", 170, 179),   # red wraps around
]


def classify_vehicle_color(vehicle_image):
    if vehicle_image is None or vehicle_image.size == 0:
        return "Unknown"

    img = cv2.resize(vehicle_image, (100, 100))
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # Focus on body area: skip top (windshield) and edges (background)
    height, width = hsv.shape[:2]
    roi = hsv[int(height * 0.3):int(height * 0.85),
              int(width * 0.15):int(width * 0.85)]

    h = roi[:, :, 0].ravel()
    s = roi[:, :, 1].ravel()
    v = roi[:, :, 2].ravel()
    total = h.size

    # Per-pixel categories
    dark = v < 50                                  # tires, glass, deep shadow
    achromatic = ~dark & (s < 40)
    white = achromatic & (v > 180)
    silver = achromatic & (v <= 180)
    chromatic = ~dark & (s >= 60) & (v >= 60)

    # Mostly dark pixels -> black car
    if dark.sum() / total > 0.5:
        return "Black"

    # Enough colored pixels -> pick by hue vote
    if chromatic.sum() / total > 0.25:
        hist = np.bincount(h[chromatic], minlength=180)
        votes = {}
        for name, lo, hi in HUE_RANGES:
            votes[name] = votes.get(name, 0) + hist[lo:hi + 1].sum()
        return max(votes, key=votes.get)

    # Otherwise white vs silver
    if white.sum() == 0 and silver.sum() == 0:
        return "Unknown"
    return "White" if white.sum() >= silver.sum() else "Silver"

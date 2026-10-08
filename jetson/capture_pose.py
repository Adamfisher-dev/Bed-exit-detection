import cv2
import json
import time
import numpy as np
from ultralytics import YOLO

model = YOLO("yolov8n-pose.engine")

# Countdown so you can get into position
for i in range(5, 0, -1):
    print(f"Capturing in {i}...")
    time.sleep(1)

cap = cv2.VideoCapture(0)
for _ in range(10):              # let the camera adjust first
    ok, frame = cap.read()
cap.release()
if not ok:
    raise SystemExit("Could not read from camera")

# Run the pose model and draw the skeleton
result = model(frame, verbose=False)[0]
annotated = result.plot()

# Draw the bed zone in blue
with open("jetson/bed_zone.json") as f:
    corners = np.array(json.load(f)["corners"], dtype=np.int32)
cv2.polylines(annotated, [corners], True, (255, 0, 0), 2)

filename = f"jetson/pose_frame_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
cv2.imwrite(filename, annotated)
print(f"Saved {filename}")
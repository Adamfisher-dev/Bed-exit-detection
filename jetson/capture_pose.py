"""
capture_pose.py - runs a 5 second countdown where it takes a photo and drawns the bed zone (in blue) on top of it.
It then runs YOLO and draws a skeleton giving a person confidence score. It is then stored in the captures/ folder
with the date and time.
I used this to check my bed zone was correct and that the camera hadn't moved, whilst providing good figures for
my report.

capture_pose.py is not used in main.py

Development note: initial structure generated with Claude (Anthropic),
then rebuilt, commented, tested and debugged by me on the Jetson.
"""

import cv2
import json
import time
import numpy as np
from ultralytics import YOLO

model = YOLO("yolov8n-pose.engine")


for i in range(5, 0, -1):
    print(f"Capturing in {i}...")
    time.sleep(1)

cap = cv2.VideoCapture(0)
for _ in range(10):              
    ok, frame = cap.read()
cap.release()
if not ok:
    raise SystemExit("Could not read from camera")


result = model(frame, verbose=False)[0]
annotated = result.plot()


with open("jetson/bed_zone.json") as f:
    corners = np.array(json.load(f)["corners"], dtype=np.int32)
cv2.polylines(annotated, [corners], True, (255, 0, 0), 2)

filename = f"jetson/pose_frame_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
cv2.imwrite(filename, annotated)
print(f"Saved {filename}")
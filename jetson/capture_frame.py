"""
capture_frame.py - This takes a photo using the camera and gives me a .jpg file which shows a grid with coordinates, 
which i can then use to mark out my bed zone. I then take the chosen coordinates and update bed_zone.json. 
This comes in handy if the camera moves or the system moves to a new environment.

capture_frame.py is not used in main.py

Development note: initial structure generated with Claude (Anthropic),
then rebuilt, commented, tested and debugged by me on the Jetson.
"""

import cv2

cap = cv2.VideoCapture(0)
for _ in range(10):
    ok, frame = cap.read()
cap.release()

if not ok:
    raise SystemExit("Could not read from camera")

h, w = frame.shape[:2]
step = 50
for x in range(0, w, step):
    cv2.line(frame, (x, 0), (x, h), (0, 255, 0), 1)
    cv2.putText(frame, str(x), (x + 2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 0), 1)
for y in range(0, h, step):
    cv2.line(frame, (0, y), (w, y), (0, 255, 0), 1)
    cv2.putText(frame, str(y), (2, y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 0), 1)

cv2.imwrite("jetson/bed_frame.jpg", frame)
print(f"Saved jetson/bed_frame.jpg ({w}x{h})")

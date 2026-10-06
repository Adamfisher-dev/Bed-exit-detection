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

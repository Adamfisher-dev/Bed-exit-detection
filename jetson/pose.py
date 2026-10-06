from ultralytics import YOLO

model = YOLO("yolov8n-pose.engine")

for result in model.predict(source=0, stream=True, verbose=False):
    if result.keypoints is None or len(result.keypoints.xy) == 0:
        print("No person")
        continue
    kp = result.keypoints.xy[0]
    print(f"L shoulder {kp[5].tolist()}  L hip {kp[11].tolist()}  L knee {kp[13].tolist()}")

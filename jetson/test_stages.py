from ultralytics import YOLO
from stages import load_bed_zone, classify_stage
 
model = YOLO("../yolov8n-pose.engine")
bed = load_bed_zone("bed_zone.json")
last_stage = None 
for result in model.predict(source=0, stream=True, verbose=False):
    if result.keypoints is None or len(result.keypoints.xy) == 0:
        print("no person")
        continue
 
    kp = result.keypoints.xy[0].tolist()
    conf = result.keypoints.conf[0].tolist()
    stage, ratio, hip_dist = classify_stage(kp, conf, bed)
    
    if stage != last_stage:
        print(f"{stage}  ratio={ratio:.2f}  hip_dist={hip_dist:.0f}")
        last_stage = stage
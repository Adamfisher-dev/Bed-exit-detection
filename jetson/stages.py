import json
import numpy as np
import cv2

# Keypoint numbers (COCO format used by YOLOv8-pose)
L_SHOULDER, R_SHOULDER = 5, 6
L_HIP, R_HIP = 11, 12
L_KNEE, R_KNEE = 13, 14


def load_bed_zone(path="bed_zone.json"):
    with open(path) as f:
        corners = json.load(f)["corners"]
    return np.array(corners, dtype=np.int32)


def midpoint(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def distance_inside_bed(point, bed):
    return cv2.pointPolygonTest(bed, (float(point[0]), float(point[1])), True)


def best_point(kp, conf, left, right, min_conf=0.5):
    # Use both sides if visible, one side if only one is, None if neither
    l_ok = conf[left] > min_conf
    r_ok = conf[right] > min_conf
    if l_ok and r_ok:
        return midpoint(kp[left], kp[right])
    if l_ok:
        return kp[left]
    if r_ok:
        return kp[right]
    return None


def classify_stage(keypoints, confidences, bed):
    shoulders = best_point(keypoints, confidences, L_SHOULDER, R_SHOULDER)
    hips = best_point(keypoints, confidences, L_HIP, R_HIP)
    knees = best_point(keypoints, confidences, L_KNEE, R_KNEE)

    if shoulders is None or hips is None:
        return None, 0, 0

    dx = abs(shoulders[0] - hips[0])
    dy = abs(hips[1] - shoulders[1])
    ratio = dy / max(dx, 1)
    hip_dist = distance_inside_bed(hips, bed)

    # Rule 1
    if ratio < 1.5:
        return "lying", ratio, hip_dist
    
    # Rule 2
    if hip_dist < 0:
        return "out_of_bed", ratio, hip_dist

    # Rule 3
    if knees is not None and distance_inside_bed(knees, bed) < 0:
        return "edge", ratio, hip_dist

    # Rule 4
    return "sitting", ratio, hip_dist
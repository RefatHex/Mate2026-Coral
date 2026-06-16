#!/usr/bin/env python3
"""
Hybrid measurement:
  - Stereo  → gives Z (distance to object)  
  - Pixels  → gives W and H via similar triangles
  
Much more robust than sampling 3D edge points.
Z only needs to be approximately right (+/-10cm is fine).
Width/height formula: real = pixel_count * Z / focal_length
"""

import cv2
import numpy as np
import json
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import time
import os
from pathlib import Path
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ── load calibration ────────────────────────────────────────────────────────
data      = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
Q         = data['Q']
map1_l    = data['map1_left']
map2_l    = data['map2_left']
map1_r    = data['map1_right']
map2_r    = data['map2_right']
baseline  = float(data['baseline'][0])          # metres
f_from_Q  = float(Q[2, 3])                      # focal length in pixels
CAP_W, CAP_H = (int(v) for v in data['image_size'])

# Camera matrix of the RECTIFIED left view.
# After rectification fx = f_from_Q  (they must match).
fx = abs(f_from_Q)
fy = abs(f_from_Q)          # square pixels after rectification
# principal point from Q:  cx = -Q[0,3],  cy = -Q[1,3]
cx = -float(Q[0, 3])
cy = -float(Q[1, 3])

print(f"Calibration: B={baseline*100:.1f}cm  f={fx:.1f}px  "
      f"cx={cx:.1f}  cy={cy:.1f}")
print(f"Capture res : {CAP_W}x{CAP_H}")

# ── YOLO ────────────────────────────────────────────────────────────────────
MODEL_PATH = str(PROJECT_ROOT / 'my_model' / 'train' / 'weights' / 'best.pt')
model = YOLO(MODEL_PATH if os.path.exists(MODEL_PATH) else 'yolov8n.pt')
TARGET_CLASSES = None if os.path.exists(MODEL_PATH) else ['bottle', 'cup']
print("YOLO ready")

# ── ground truth ────────────────────────────────────────────────────────────
TRUE_H = float(input("\nTrue HEIGHT (cm): "))
TRUE_W = float(input("True WIDTH  (cm): "))

# ── open cameras ────────────────────────────────────────────────────────────
with open(str(PROJECT_ROOT / 'output' / 'camera_config.json')) as f:
    cfg = json.load(f)
LEFT_ID  = cfg['left_cam_id']
RIGHT_ID = cfg['right_cam_id']

cap_l = cv2.VideoCapture(LEFT_ID,  cv2.CAP_DSHOW)
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
for cap in (cap_l, cap_r):
    cap.set(cv2.CAP_PROP_FOURCC,       cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAP_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

time.sleep(2)
for _ in range(20):
    cap_l.read(); cap_r.read()

# ── live loop ────────────────────────────────────────────────────────────────
sgbm = cv2.StereoSGBM_create(
    minDisparity=0, numDisparities=128, blockSize=5,
    P1=8*3*25, P2=32*3*25,
    disp12MaxDiff=1, uniquenessRatio=10,
    speckleWindowSize=100, speckleRange=2,
    preFilterCap=63,
    mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
)

frame_l = frame_r = None
detected_box = detected_class = detected_conf = None
depth_preview = None
fc = 0

print("\nPress SPACE to capture, Q to quit")

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r:
        continue
    fc += 1

    # ── YOLO every 5 frames ─────────────────────────────────────────────────
    if fc % 5 == 0:
        res = model(fl, verbose=False, conf=0.3)
        detected_box = None
        best_c = 0
        for r in res:
            for b in r.boxes:
                cname = model.names[int(b.cls[0])]
                conf  = float(b.conf[0])
                if TARGET_CLASSES and cname not in TARGET_CLASSES:
                    continue
                if conf > best_c:
                    best_c = conf
                    x1,y1,x2,y2 = b.xyxy[0].cpu().numpy().astype(int)
                    detected_box   = (x1,y1,x2,y2)
                    detected_class = cname
                    detected_conf  = conf

    # ── depth every 10 frames ───────────────────────────────────────────────
    if fc % 10 == 0:
        lr = cv2.remap(fl, map1_l, map2_l, cv2.INTER_LINEAR)
        rr = cv2.remap(fr, map1_r, map2_r, cv2.INTER_LINEAR)
        lg = cv2.cvtColor(lr, cv2.COLOR_BGR2GRAY)
        rg = cv2.cvtColor(rr, cv2.COLOR_BGR2GRAY)
        disp = sgbm.compute(lg, rg).astype(np.float32) / 16.0
        valid = disp > 0
        depth_live = np.zeros_like(disp)
        depth_live[valid] = fx * baseline / disp[valid] * 100   # cm
        d_vis  = np.clip(depth_live, 20, 200)
        d_norm = ((d_vis - 20) / 180 * 255).astype(np.uint8)
        depth_preview = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET)
        depth_preview[~valid] = 0

    # ── display ──────────────────────────────────────────────────────────────
    show = fl.copy()
    if detected_box:
        x1,y1,x2,y2 = detected_box
        cv2.rectangle(show, (x1,y1), (x2,y2), (0,255,0), 2)
        cv2.putText(show, f"{detected_class} {detected_conf:.0%}",
                    (x1, y1-8), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,255,0), 2)

    cv2.putText(show, "SPACE=capture  Q=quit",
                (10, show.shape[0]-10), cv2.FONT_HERSHEY_SIMPLEX,
                0.55, (200,200,200), 1)

    panels = [show]
    if depth_preview is not None:
        dp = depth_preview.copy()
        if detected_box:
            cv2.rectangle(dp, (x1,y1),(x2,y2),(0,255,0),2)
        panels.append(dp)

    combined = cv2.hconcat(panels)
    if combined.shape[1] > 1400:
        sc = 1400 / combined.shape[1]
        combined = cv2.resize(combined, None, fx=sc, fy=sc)
    cv2.imshow("Hybrid measure", combined)

    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        if detected_box:
            frame_l = fl.copy()
            frame_r = fr.copy()
            print(f"Captured: {detected_class} ({detected_conf:.0%})")
            break
        else:
            print("No detection yet!")
    elif key == ord('q'):
        break

cap_l.release(); cap_r.release()
cv2.destroyAllWindows()

if frame_l is None:
    raise SystemExit("No capture.")

# ── rectify captured frames ──────────────────────────────────────────────────
print("\nProcessing captured frames...")
left_rect  = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
lg = cv2.cvtColor(left_rect,  cv2.COLOR_BGR2GRAY)
rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# ── re-detect on rectified frame ─────────────────────────────────────────────
print("Re-detecting on rectified frame...")
res2 = model(left_rect, verbose=False, conf=0.2)
best_c = 0
for r in res2:
    for b in r.boxes:
        cname = model.names[int(b.cls[0])]
        conf  = float(b.conf[0])
        if TARGET_CLASSES and cname not in TARGET_CLASSES:
            continue
        if conf > best_c:
            best_c = conf
            x1,y1,x2,y2 = b.xyxy[0].cpu().numpy().astype(int)
            detected_box   = (x1,y1,x2,y2)
            detected_class = cname
            detected_conf  = conf
print(f"Box (rectified): {detected_box}  conf={detected_conf:.0%}")

# ── high quality disparity on captured pair ──────────────────────────────────
print("Computing disparity...")

# try WLS filter first, fall back to plain SGBM
try:
    right_m = cv2.ximgproc.createRightMatcher(sgbm)
    wls     = cv2.ximgproc.createDisparityWLSFilter(sgbm)
    wls.setLambda(8000)
    wls.setSigmaColor(1.5)
    dL = sgbm.compute(lg, rg)
    dR = right_m.compute(rg, lg)
    disp = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
    print("  WLS filter applied")
except Exception as e:
    print(f"  WLS unavailable ({e}), using plain SGBM")
    disp = sgbm.compute(lg, rg).astype(np.float32) / 16.0

# ── depth map (cm) ───────────────────────────────────────────────────────────
valid_mask = disp > 0
depth_map  = np.zeros_like(disp)
depth_map[valid_mask] = fx * baseline / disp[valid_mask] * 100   # cm

print(f"  Valid pixels: {valid_mask.sum()/valid_mask.size*100:.1f}%")

# ════════════════════════════════════════════════════════════════════════════
#  HYBRID MEASUREMENT
#  Step 1: get Z from the CENTER of the bounding box (robust median)
#  Step 2: real_size = pixel_size * Z / focal_length
#  This avoids sampling two noisy 3D edge points entirely.
# ════════════════════════════════════════════════════════════════════════════
x1,y1,x2,y2 = detected_box
bx, by = (x1+x2)//2, (y1+y2)//2       # box centre
pw = x2 - x1                           # pixel width
ph = y2 - y1                           # pixel height

# sample a central patch for Z  (avoid edges which may be background)
margin_x = max(10, pw // 6)
margin_y = max(10, ph // 6)
patch_depths = depth_map[
    y1 + margin_y : y2 - margin_y,
    x1 + margin_x : x2 - margin_x
]
valid_depths = patch_depths[(patch_depths > 10) & (patch_depths < 500)]

print(f"\nCentral patch valid depth pixels: {len(valid_depths)}")

if len(valid_depths) < 30:
    # fall back to full box
    print("  Sparse centre patch - using full box")
    patch_depths  = depth_map[y1:y2, x1:x2]
    valid_depths  = patch_depths[(patch_depths > 10) & (patch_depths < 500)]

if len(valid_depths) == 0:
    print("ERROR: no valid depth in box - check stereo calibration / lighting")
    raise SystemExit

# Use 25th-50th percentile: foreground surface, reject outliers
Z_cm = float(np.percentile(valid_depths, 35))
Z_m  = Z_cm / 100.0
print(f"Object Z = {Z_cm:.1f} cm  (from {len(valid_depths)} px)")

# ── similar-triangle measurement ─────────────────────────────────────────────
#   real_W = pixel_W * Z / fx
#   real_H = pixel_H * Z / fy
meas_W = (pw * Z_cm) / fx
meas_H = (ph * Z_cm) / fy

err_W = abs(meas_W - TRUE_W)
err_H = abs(meas_H - TRUE_H)

print(f"\n{'='*50}")
print(f"  HYBRID RESULTS")
print(f"{'='*50}")
print(f"  Baseline : {baseline*100:.1f} cm")
print(f"  Distance : {Z_cm:.1f} cm")
print(f"  Pixel box: {pw} x {ph} px")
print(f"  Focal len: {fx:.1f} px")
print(f"")
print(f"  {'':10} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
print(f"  {'WIDTH':<10} {meas_W:>8.1f}cm {TRUE_W:>8.1f}cm {err_W:>8.1f}cm")
print(f"  {'HEIGHT':<10} {meas_H:>8.1f}cm {TRUE_H:>8.1f}cm {err_H:>8.1f}cm")
print(f"  {'PASS' if err_W<=2 and err_H<=2 else 'FAIL - see notes below'}")
print(f"{'='*50}")


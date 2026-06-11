
import cv2
import os
import json
import time
from pathlib import Path

print("=" * 50)
print("  STEP 4: Calibration Photos")
print("=" * 50)

# Resolve all paths from project root so this script works from any CWD.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
config_path = PROJECT_ROOT / 'output' / 'camera_config.json'
calib_left_dir = PROJECT_ROOT / 'calib' / 'left'
calib_right_dir = PROJECT_ROOT / 'calib' / 'right'

with open(config_path, 'r') as f:
    config = json.load(f)

LEFT_ID = config['left_cam_id']
RIGHT_ID = config['right_cam_id']
W = config['width']
H = config['height']

os.makedirs(calib_left_dir, exist_ok=True)
os.makedirs(calib_right_dir, exist_ok=True)

# ════════════════════════════════════════
#  FIX: CAP_DSHOW backend (MSMF fails 
#  with 2 USB cameras on Windows)
# ════════════════════════════════════════
print(f"\n  Opening LEFT camera (ID={LEFT_ID})...")
cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
if not cap_l.isOpened():
    print(f"  ERROR: LEFT camera {LEFT_ID} open fail!")
    exit(1)
print("  OK: LEFT opened")

print(f"  Opening RIGHT camera (ID={RIGHT_ID})...")
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
if not cap_r.isOpened():
    print(f"  ERROR: RIGHT camera {RIGHT_ID} open fail!")
    cap_l.release()
    exit(1)
print("  OK: RIGHT opened")

cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, W)
cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, W)
cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, H)

# Test read
ret_l, test_l = cap_l.read()
ret_r, test_r = cap_r.read()
if not ret_l:
    print("  ERROR: LEFT camera frame read fail!")
    exit(1)
if not ret_r:
    print("  ERROR: RIGHT camera frame read fail!")
    exit(1)

actual_h, actual_w = test_l.shape[:2]
print(f"  OK: Both cameras working ({actual_w}x{actual_h})")

count = 0
fail_count = 0

print(f"\n  SPACE = capture pair")
print(f"  Q     = quit (need 20+ pairs)")
print("=" * 50)

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()

    if not ret_l or not ret_r:
        fail_count += 1
        if fail_count > 30:
            print("  Camera failed too many times!")
            break
        time.sleep(0.1)
        continue
    fail_count = 0

    gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
    gray_r = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    found_l, _ = cv2.findChessboardCorners(gray_l, (9, 7), None)
    found_r, _ = cv2.findChessboardCorners(gray_r, (9, 7), None)

    show_l = fl.copy()
    show_r = fr.copy()

    cl = (0, 255, 0) if found_l else (0, 0, 255)
    cr = (0, 255, 0) if found_r else (0, 0, 255)
    cv2.putText(show_l, "L:FOUND" if found_l else "L:NO", 
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, cl, 2)
    cv2.putText(show_r, "R:FOUND" if found_r else "R:NO",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, cr, 2)
    cv2.putText(show_l, f"Pairs: {count}", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

    if found_l and found_r:
        cv2.putText(show_l, "READY! Press SPACE", 
                    (10, actual_h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    combined = cv2.hconcat([show_l, show_r])
    if combined.shape[1] > 1600:
        scale = 1600 / combined.shape[1]
        combined = cv2.resize(combined, None, fx=scale, fy=scale)

    cv2.imshow("Calibration - SPACE/Q", combined)
    key = cv2.waitKey(1) & 0xFF

    if key == ord(' '):
        if found_l and found_r:
            cv2.imwrite(str(calib_left_dir / f'img_{count:03d}.png'), fl)
            cv2.imwrite(str(calib_right_dir / f'img_{count:03d}.png'), fr)
            count += 1
            print(f"  Pair {count} saved!")
            time.sleep(0.3)
        else:
            print("  Checkerboard not found on both sides!")
    elif key == ord('q'):
        break

cap_l.release()
cap_r.release()
cv2.destroyAllWindows()

print(f"\n  Total pairs: {count}")
if count >= 20:
    print("  OK!")
else:
    print(f"  Need {20 - count} more!")
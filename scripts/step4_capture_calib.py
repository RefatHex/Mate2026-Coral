
# import cv2
# import os
# import json
# import time
# from pathlib import Path

# print("=" * 50)
# print("  STEP 4: Calibration Photos")
# print("=" * 50)

# # Resolve all paths from project root so this script works from any CWD.
# PROJECT_ROOT = Path(__file__).resolve().parents[1]
# config_path = PROJECT_ROOT / 'output' / 'camera_config.json'
# calib_left_dir = PROJECT_ROOT / 'calib' / 'left'
# calib_right_dir = PROJECT_ROOT / 'calib' / 'right'

# with open(config_path, 'r') as f:
#     config = json.load(f)

# LEFT_ID = config['left_cam_id']
# RIGHT_ID = config['right_cam_id']
# W = config['width']
# H = config['height']

# os.makedirs(calib_left_dir, exist_ok=True)
# os.makedirs(calib_right_dir, exist_ok=True)

# # ════════════════════════════════════════
# #  FIX: CAP_DSHOW backend (MSMF fails 
# #  with 2 USB cameras on Windows)
# # ════════════════════════════════════════
# print(f"\n  Opening LEFT camera (ID={LEFT_ID})...")
# cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
# if not cap_l.isOpened():
#     print(f"  ERROR: LEFT camera {LEFT_ID} open fail!")
#     exit(1)
# print("  OK: LEFT opened")

# print(f"  Opening RIGHT camera (ID={RIGHT_ID})...")
# cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
# if not cap_r.isOpened():
#     print(f"  ERROR: RIGHT camera {RIGHT_ID} open fail!")
#     cap_l.release()
#     exit(1)
# print("  OK: RIGHT opened")

# cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, W)
# cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, H)
# cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, W)
# cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, H)

# # Test read
# ret_l, test_l = cap_l.read()
# ret_r, test_r = cap_r.read()
# if not ret_l:
#     print("  ERROR: LEFT camera frame read fail!")
#     exit(1)
# if not ret_r:
#     print("  ERROR: RIGHT camera frame read fail!")
#     exit(1)

# actual_h, actual_w = test_l.shape[:2]
# print(f"  OK: Both cameras working ({actual_w}x{actual_h})")

# count = 0
# fail_count = 0

# print(f"\n  SPACE = capture pair")
# print(f"  Q     = quit (need 20+ pairs)")
# print("=" * 50)

# while True:
#     ret_l, fl = cap_l.read()
#     ret_r, fr = cap_r.read()

#     if not ret_l or not ret_r:
#         fail_count += 1
#         if fail_count > 30:
#             print("  Camera failed too many times!")
#             break
#         time.sleep(0.1)
#         continue
#     fail_count = 0

#     gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
#     gray_r = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
#     found_l, _ = cv2.findChessboardCorners(gray_l, (9, 7), None)
#     found_r, _ = cv2.findChessboardCorners(gray_r, (9, 7), None)

#     show_l = fl.copy()
#     show_r = fr.copy()

#     cl = (0, 255, 0) if found_l else (0, 0, 255)
#     cr = (0, 255, 0) if found_r else (0, 0, 255)
#     cv2.putText(show_l, "L:FOUND" if found_l else "L:NO", 
#                 (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, cl, 2)
#     cv2.putText(show_r, "R:FOUND" if found_r else "R:NO",
#                 (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, cr, 2)
#     cv2.putText(show_l, f"Pairs: {count}", (10, 60),
#                 cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

#     if found_l and found_r:
#         cv2.putText(show_l, "READY! Press SPACE", 
#                     (10, actual_h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

#     combined = cv2.hconcat([show_l, show_r])
#     if combined.shape[1] > 1600:
#         scale = 1600 / combined.shape[1]
#         combined = cv2.resize(combined, None, fx=scale, fy=scale)

#     cv2.imshow("Calibration - SPACE/Q", combined)
#     key = cv2.waitKey(1) & 0xFF

#     if key == ord(' '):
#         if found_l and found_r:
#             cv2.imwrite(str(calib_left_dir / f'img_{count:03d}.png'), fl)
#             cv2.imwrite(str(calib_right_dir / f'img_{count:03d}.png'), fr)
#             count += 1
#             print(f"  Pair {count} saved!")
#             time.sleep(0.3)
#         else:
#             print("  Checkerboard not found on both sides!")
#     elif key == ord('q'):
#         break

# cap_l.release()
# cap_r.release()
# cv2.destroyAllWindows()

# print(f"\n  Total pairs: {count}")
# if count >= 20:
#     print("  OK!")
# else:
#     print(f"  Need {20 - count} more!")


#!/usr/bin/env python3
"""
FILE: scripts/step4_capture_synced.py

Captures synchronized stereo chessboard pairs for two Logitech C270s.
Designed to eliminate the DESYNC that inflates stereo error:

  1. grab() BOTH cameras back-to-back, THEN retrieve() — minimizes the
     time gap between the left and right frame.
  2. Flush the driver buffer before each capture so read() never returns
     a stale buffered frame.
  3. Motion gate: only allows a capture when BOTH views are visually
     STILL (low frame-to-frame difference), so the board isn't moving
     when the (tiny) inter-camera offset happens.

Saves matched pairs to  calib/left/img_NNN.png  and  calib/right/img_NNN.png
Then run step5 to calibrate.
"""

import cv2
import numpy as np
import os
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ---- config -------------------------------------------------------------
LEFT_INDEX  = 0
RIGHT_INDEX = 1            # change to whatever your right cam enumerates as
RESOLUTION  = (1280, 720)  # C270 native; drop to (640,480) if USB-starved
CHECKERBOARD = (9, 7)
STILL_THRESHOLD = 1.2      # mean abs frame diff below this = "still" (0..255)
CAPTURE_COOLDOWN = 1.0     # seconds between auto-captures
TARGET_PAIRS = 25

LEFT_DIR  = PROJECT_ROOT / 'calib' / 'left'
RIGHT_DIR = PROJECT_ROOT / 'calib' / 'right'
os.makedirs(LEFT_DIR,  exist_ok=True)
os.makedirs(RIGHT_DIR, exist_ok=True)

def open_cam(idx):
    # CAP_DSHOW is the reliable backend on Windows for USB webcams.
    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  RESOLUTION[0])
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, RESOLUTION[1])
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # ask for minimal buffering
    if not cap.isOpened():
        raise RuntimeError(f"cannot open camera {idx}")
    return cap

def synced_pair(capL, capR):
    """Flush buffers, then grab both and retrieve both. Returns (L, R, dt_ms)."""
    # flush a couple of stale buffered frames from each
    for _ in range(2):
        capL.grab(); capR.grab()
    t0 = time.perf_counter()
    capL.grab()
    capR.grab()
    dt_ms = (time.perf_counter() - t0) * 1000.0
    okL, frameL = capL.retrieve()
    okR, frameR = capR.retrieve()
    if not (okL and okR):
        return None, None, dt_ms
    return frameL, frameR, dt_ms

def main():
    capL = open_cam(LEFT_INDEX)
    capR = open_cam(RIGHT_INDEX)

    prevL = prevR = None
    last_capture = 0.0
    n = 0
    find_flags = cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_FAST_CHECK

    print("Hold the board STILL. Auto-captures when steady + visible in both.")
    print("[SPACE] force capture   [q] quit\n")

    while True:
        frameL, frameR, dt_ms = synced_pair(capL, capR)
        if frameL is None:
            print("grab failed — check indices/USB"); break

        grayL = cv2.cvtColor(frameL, cv2.COLOR_BGR2GRAY)
        grayR = cv2.cvtColor(frameR, cv2.COLOR_BGR2GRAY)

        # motion estimate vs previous frame
        moveL = moveR = 999
        if prevL is not None:
            moveL = float(np.mean(cv2.absdiff(grayL, prevL)))
            moveR = float(np.mean(cv2.absdiff(grayR, prevR)))
        prevL, prevR = grayL, grayR
        still = max(moveL, moveR) < STILL_THRESHOLD

        foundL, cL = cv2.findChessboardCorners(grayL, CHECKERBOARD, find_flags)
        foundR, cR = cv2.findChessboardCorners(grayR, CHECKERBOARD, find_flags)
        both = foundL and foundR

        dispL, dispR = frameL.copy(), frameR.copy()
        if foundL: cv2.drawChessboardCorners(dispL, CHECKERBOARD, cL, foundL)
        if foundR: cv2.drawChessboardCorners(dispR, CHECKERBOARD, cR, foundR)

        ready = both and still
        now = time.perf_counter()
        do_capture = False
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        if (ready and now - last_capture > CAPTURE_COOLDOWN) or (key == ord(' ') and both):
            do_capture = True

        if do_capture:
            cv2.imwrite(str(LEFT_DIR  / f"img_{n:03d}.png"), frameL)
            cv2.imwrite(str(RIGHT_DIR / f"img_{n:03d}.png"), frameR)
            n += 1
            last_capture = now
            print(f"  saved pair {n}  (grab gap {dt_ms:.1f} ms)")

        status = (f"pairs {n}/{TARGET_PAIRS} | "
                  f"{'BOTH' if both else 'find board'} | "
                  f"{'STILL' if still else 'HOLD STILL'} | "
                  f"gap {dt_ms:.0f}ms")
        view = np.hstack((dispL, dispR))
        if view.shape[1] > 1600:
            s = 1600 / view.shape[1]
            view = cv2.resize(view, None, fx=s, fy=s)
        color = (0, 255, 0) if ready else (0, 165, 255) if both else (0, 0, 255)
        cv2.putText(view, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        cv2.imshow("Synced capture  L | R", view)

        if n >= TARGET_PAIRS:
            print("\nReached target. Press q to finish or keep going.")

    capL.release(); capR.release()
    cv2.destroyAllWindows()
    print(f"\nDone. {n} pairs saved. Now run step5 to calibrate.")
    if n:
        print("Tip: a healthy grab gap is a few ms. Tens of ms = USB-starved,")
        print("     drop RESOLUTION to (640,480) or split cams across USB ports.")

if __name__ == "__main__":
    main()
# # -------------------------------------------------------------------------

# """
# FILE: scripts/step8_stereo_measure.py
# YOLO object detection + Stereo depth measurement
# YOLO finds the object → Stereo measures it
# """

# import cv2
# import numpy as np
# import matplotlib
# matplotlib.use('TkAgg')
# import matplotlib.pyplot as plt
# import json
# import os
# import time
# from pathlib import Path
# from ultralytics import YOLO

# print("=" * 55)
# print("  STEP 8: YOLO + Stereo Measurement")
# print("=" * 55)

# PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # ═══════════════════════
# # LOAD YOLO MODEL
# # ═══════════════════════
# print("\n  Loading YOLO model...")

# # Change this path to YOUR trained YOLO model
# # If using pretrained YOLOv8:
# YOLO_MODEL_PATH = str(PROJECT_ROOT / 'my_model' / 'train' / 'weights' /'best.pt')

# # If model file doesn't exist, try pretrained
# if not os.path.exists(YOLO_MODEL_PATH):
#     print(f"  Custom model not found at: {YOLO_MODEL_PATH}")
#     print(f"  Using pretrained YOLOv8n (detects 'bottle', 'cup', etc.)")
#     model = YOLO('yolov8n.pt')  # pretrained on COCO
#     # COCO classes: 'bottle'=39, 'cup'=41
#     TARGET_CLASSES = ['bottle', 'cup']
# else:
#     model = YOLO(YOLO_MODEL_PATH)
#     # For custom model, detect all classes or specify
#     TARGET_CLASSES = None  # None = detect all classes
#     print(f"  Custom model loaded: {YOLO_MODEL_PATH}")

# print(f"  YOLO ready!")

# # ═══════════════════════
# # INPUT
# # ═══════════════════════
# TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
# TRUE_WIDTH_CM = float(input("  Object WIDTH (ruler, cm): "))

# os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
# with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
#     json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# # ═══════════════════════
# # LOAD CALIBRATION
# # ═══════════════════════
# with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
#     config = json.load(f)

# LEFT_ID = config['left_cam_id']
# RIGHT_ID = config['right_cam_id']

# data = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
# Q = data['Q']
# map1_l = data['map1_left']
# map2_l = data['map2_left']
# map1_r = data['map1_right']
# map2_r = data['map2_right']
# baseline = float(data['baseline'][0])
# f_from_Q = Q[2][3]

# print(f"\n  Calibration: baseline={baseline*100:.2f}cm  focal={f_from_Q:.1f}px")

# # ═══════════════════════
# # CAPTURE WITH LIVE YOLO DETECTION
# # ═══════════════════════
# print(f"\n  Place object in front of cameras")
# print(f"  YOLO will detect it in real-time!")
# print(f"  Green box = object detected")
# print(f"  Wait for STABLE + DETECTED, then SPACE")

# cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
# cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
# cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
# cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
# cap_l.set(cv2.CAP_PROP_AUTOFOCUS, 0)
# cap_r.set(cv2.CAP_PROP_AUTOFOCUS, 0)

# time.sleep(2)
# for _ in range(20):
#     cap_l.read()
#     cap_r.read()

# blur_history = []
# STABLE_FRAMES = 30
# frame_l, frame_r = None, None
# detected_box = None
# detected_class = None
# detected_conf = None

# # YOLO detection interval (not every frame for speed)
# yolo_interval = 5
# frame_count = 0

# # Fast stereo matcher for live depth preview
# bm_live = cv2.StereoBM_create(numDisparities=64, blockSize=15)
# depth_preview = None
# depth_interval = 10  # compute depth every N frames

# while True:
#     ret_l, fl = cap_l.read()
#     ret_r, fr = cap_r.read()
#     if not ret_l or not ret_r:
#         continue
    
#     frame_count += 1
    
#     # Focus stability
#     gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
#     blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
#     blur_history.append(blur_val)
#     if len(blur_history) > STABLE_FRAMES:
#         blur_history.pop(0)
    
#     is_stable = False
#     if len(blur_history) >= STABLE_FRAMES:
#         cv_val = np.std(blur_history) / max(np.mean(blur_history), 1) * 100
#         is_stable = cv_val < 5
    
#     # YOLO detection (every N frames for speed)
#     if frame_count % yolo_interval == 0:
#         results = model(fl, verbose=False, conf=0.3)
        
#         detected_box = None
#         best_conf = 0
        
#         for result in results:
#             for box in result.boxes:
#                 cls_id = int(box.cls[0])
#                 cls_name = model.names[cls_id]
#                 conf = float(box.conf[0])
                
#                 # Filter by target classes if specified
#                 if TARGET_CLASSES is not None:
#                     if cls_name not in TARGET_CLASSES:
#                         continue
                
#                 # Keep highest confidence detection
#                 if conf > best_conf:
#                     best_conf = conf
#                     x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
#                     detected_box = (x1, y1, x2, y2)
#                     detected_class = cls_name
#                     detected_conf = conf
    
#     # Live depth preview (every N frames for speed)
#     if frame_count % depth_interval == 0:
#         lrect_live = cv2.remap(fl, map1_l, map2_l, cv2.INTER_LINEAR)
#         rrect_live = cv2.remap(fr, map1_r, map2_r, cv2.INTER_LINEAR)
#         lg_live = cv2.cvtColor(lrect_live, cv2.COLOR_BGR2GRAY)
#         rg_live = cv2.cvtColor(rrect_live, cv2.COLOR_BGR2GRAY)
#         disp_live = bm_live.compute(lg_live, rg_live).astype(np.float32) / 16.0
#         valid_live = disp_live > 0
#         depth_live = np.zeros_like(disp_live)
#         depth_live[valid_live] = f_from_Q * baseline / disp_live[valid_live] * 100
#         d_vis = np.clip(depth_live, 20, 200)
#         d_norm = ((d_vis - 20) / 180 * 255).astype(np.uint8)
#         depth_preview = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET)
#         depth_preview[~valid_live] = 0

#     # Draw on display
#     show_l = fl.copy()
#     show_r = fr.copy()
    
#     h = fl.shape[0]
    
#     # Draw YOLO detection box
#     if detected_box is not None:
#         x1, y1, x2, y2 = detected_box
#         cv2.rectangle(show_l, (x1, y1), (x2, y2), (0, 255, 0), 3)
#         cv2.putText(show_l, f"{detected_class} {detected_conf:.0%}",
#                     (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
#         # Box dimensions in pixels
#         box_w = x2 - x1
#         box_h = y2 - y1
#         cv2.putText(show_l, f"Box: {box_w}x{box_h}px",
#                     (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
#     else:
#         cv2.putText(show_l, "NO OBJECT DETECTED", (10, 60),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
#     # Status
#     if is_stable and detected_box is not None:
#         cv2.putText(show_l, "READY! Press SPACE", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#     elif not is_stable:
#         cv2.putText(show_l, "FOCUSING... hold still", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
#     elif detected_box is None:
#         cv2.putText(show_l, "Move object into view", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)
    
#     cv2.putText(show_l, "LEFT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
#     cv2.putText(show_r, "RIGHT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
    
#     if depth_preview is not None:
#         dp_show = depth_preview.copy()
#         cv2.putText(dp_show, "DEPTH", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
#         cv2.putText(dp_show, "near=red far=blue", (10, h - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
#         if detected_box is not None:
#             bx1, by1, bx2, by2 = detected_box
#             cv2.rectangle(dp_show, (bx1, by1), (bx2, by2), (0, 255, 0), 2)
#         combined = cv2.hconcat([show_l, show_r, dp_show])
#     else:
#         combined = cv2.hconcat([show_l, show_r])
#     if combined.shape[1] > 1400:
#         sc = 1400 / combined.shape[1]
#         combined = cv2.resize(combined, None, fx=sc, fy=sc)
    
#     cv2.imshow("YOLO + Stereo - SPACE/Q", combined)
#     key = cv2.waitKey(1) & 0xFF
    
#     if key == ord(' '):
#         if is_stable and detected_box is not None:
#             frame_l = fl.copy()
#             frame_r = fr.copy()
#             print(f"  Captured! Detected: {detected_class} ({detected_conf:.0%})")
#             print(f"  Bounding box: {detected_box}")
#             break
#         elif detected_box is None:
#             print("  No object detected! Move it into view.")
#         else:
#             print("  Wait! Not stable yet.")
#     elif key == ord('q'):
#         break

# cap_l.release()
# cap_r.release()
# cv2.destroyAllWindows()

# if frame_l is None or detected_box is None:
#     print("  No capture or no detection!")
#     exit()

# # Save
# stereo_dir = PROJECT_ROOT / 'stereo_pair'
# os.makedirs(str(stereo_dir), exist_ok=True)
# cv2.imwrite(str(stereo_dir / 'mug_left.png'), frame_l)
# cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# # ═══════════════════════
# # RECTIFY + DISPARITY
# # ═══════════════════════
# print("\n  Processing...")
# left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
# right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)

# lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
# rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# # Try multiple stereo configs
# print("  Trying stereo settings...")

# configs = [
#     {"name": "Fine",   "block": 5,  "uniq": 5, "spWin": 200, "spRange": 2},
#     {"name": "Medium", "block": 9,  "uniq": 1, "spWin": 400, "spRange": 4},
#     {"name": "Coarse", "block": 15, "uniq": 0, "spWin": 500, "spRange": 8},
# ]

# best_disparity = None
# best_valid = 0
# best_name = ""

# for cfg in configs:
#     b = cfg["block"]
#     st = cv2.StereoSGBM_create(
#         minDisparity=0, numDisparities=256, blockSize=b,
#         P1=8*3*b**2, P2=32*3*b**2,
#         disp12MaxDiff=2, uniquenessRatio=cfg["uniq"],
#         speckleWindowSize=cfg["spWin"], speckleRange=cfg["spRange"],
#         preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
#     )
#     try:
#         st_R = cv2.ximgproc.createRightMatcher(st)
#         wls_t = cv2.ximgproc.createDisparityWLSFilter(st)
#         wls_t.setLambda(12000)
#         wls_t.setSigmaColor(2.0)
#         dL_t = st.compute(lg, rg)
#         dR_t = st_R.compute(rg, lg)
#         disp_t = wls_t.filter(dL_t, lg, None, dR_t).astype(np.float32) / 16.0
#     except:
#         dL_t = st.compute(lg, rg)
#         disp_t = dL_t.astype(np.float32) / 16.0
    
#     vc = (disp_t > 0).sum()
#     pct = vc / disp_t.size * 100
#     print(f"    {cfg['name']:8s}: valid={pct:.1f}%")
#     if vc > best_valid:
#         best_valid = vc
#         best_disparity = disp_t.copy()
#         best_name = cfg["name"]

# disparity = best_disparity
# print(f"  Selected: {best_name}")

# # Fill holes
# valid_d = disparity[disparity > 0]
# if len(valid_d) > disparity.size * 0.03:
#     d_min = valid_d.min()
#     d_max = valid_d.max()
#     disp_norm = np.zeros_like(disparity, dtype=np.uint8)
#     m = disparity > 0
#     disp_norm[m] = ((disparity[m] - d_min) / max(d_max - d_min, 1) * 255).astype(np.uint8)
#     inpaint_mask = (disparity <= 0).astype(np.uint8)
#     filled = cv2.inpaint(disp_norm, inpaint_mask, 15, cv2.INPAINT_TELEA)
#     disp_filled = filled.astype(np.float32) / 255.0 * (d_max - d_min) + d_min
#     disparity_final = disparity.copy()
#     disparity_final[disparity <= 0] = disp_filled[disparity <= 0]
#     print(f"  Holes filled: {(disparity_final > 0).sum() / disparity_final.size * 100:.1f}%")
#     disparity = disparity_final

# points_3D = cv2.reprojectImageTo3D(disparity, Q)

# # ═══════════════════════════════════════════
# # USE YOLO BOUNDING BOX AS OBJECT MASK
# # This is THE KEY CHANGE!
# # Instead of auto-detecting by depth,
# # we USE the YOLO box to know WHERE the object is!
# # ═══════════════════════════════════════════

# print(f"\n  Using YOLO bounding box for object region...")

# x1, y1, x2, y2 = detected_box

# # YOLO box was on original image, need to check if rectification shifted it
# # For simplicity, use the same box (rectification usually doesn't shift much)
# # Clamp to image bounds
# h_img, w_img = left_rect.shape[:2]
# x1 = max(0, min(x1, w_img - 1))
# y1 = max(0, min(y1, h_img - 1))
# x2 = max(0, min(x2, w_img - 1))
# y2 = max(0, min(y2, h_img - 1))

# print(f"  YOLO box: ({x1},{y1}) to ({x2},{y2})")
# print(f"  Box size: {x2-x1} x {y2-y1} pixels")

# # Create mask from YOLO box
# yolo_mask = np.zeros((h_img, w_img), dtype=bool)
# yolo_mask[y1:y2, x1:x2] = True

# # Get depth inside YOLO box
# depth_map = np.zeros_like(disparity)
# vm = disparity > 0
# depth_map[vm] = f_from_Q * baseline / disparity[vm] * 100  # cm

# # Object depth = median depth inside YOLO box
# box_depths = depth_map[y1:y2, x1:x2]
# box_valid = box_depths[(box_depths > 10) & (box_depths < 500)]

# if len(box_valid) > 0:
#     obj_depth = float(np.median(box_valid))
#     print(f"  Object depth (from YOLO box): {obj_depth:.0f} cm")
# else:
#     print("  WARNING: No valid depth inside YOLO box!")
#     print("  Using overall closest depth...")
#     valid_all = depth_map[(depth_map > 10) & (depth_map < 500)]
#     if len(valid_all) > 0:
#         obj_depth = float(np.percentile(valid_all, 10))
#     else:
#         print("  ERROR: No depth at all!")
#         exit()

# # Refine mask: YOLO box + depth filtering
# depth_tol = obj_depth * 0.4
# object_mask = yolo_mask & \
#               (depth_map > (obj_depth - depth_tol)) & \
#               (depth_map < (obj_depth + depth_tol)) & \
#               (depth_map > 0)

# # If depth filtering removes too much, use just YOLO box
# if object_mask.sum() < yolo_mask.sum() * 0.1:
#     print("  Depth filtering too aggressive, using YOLO box only")
#     object_mask = yolo_mask

# print(f"  Object pixels: {object_mask.sum()} ({object_mask.sum()/depth_map.size*100:.1f}%)")

# # ═══════════════════════
# # AUTO-MEASURE FROM BOUNDING BOX
# # ═══════════════════════

# print(f"\n  --- AUTO-MEASUREMENT from YOLO box ---")

# # Method 1: Use bounding box corners for measurement
# # Get 3D points at box edges

# def get_3D_pt(x, y, window=15):
#     h, w = points_3D.shape[:2]
#     half = window // 2
#     patch = points_3D[max(0,y-half):min(h,y+half+1),
#                       max(0,x-half):min(w,x+half+1)]
#     ok = np.isfinite(patch[:,:,2]) & (patch[:,:,2] > 0) & (patch[:,:,2] < 20)
#     if ok.sum() == 0:
#         return None
#     return np.array([np.median(patch[ok, i]) for i in range(3)])

# # Auto measurement points from YOLO box
# mid_y = (y1 + y2) // 2
# mid_x = (x1 + x2) // 2

# auto_points = {
#     'LEFT':   (x1 + 5, mid_y),          # left edge, middle height
#     'RIGHT':  (x2 - 5, mid_y),          # right edge, middle height
#     'BOTTOM': (mid_x, y2 - 5),          # center, bottom
#     'TOP':    (mid_x, y1 + 5),          # center, top
# }

# print(f"\n  Auto measurement points (from YOLO box):")
# auto_3d = {}
# auto_ok = True

# for name, (px, py) in auto_points.items():
#     p = get_3D_pt(px, py)
#     auto_3d[name] = p
#     if p is not None:
#         print(f"    {name}: pixel=({px},{py}) depth={p[2]*100:.0f}cm")
#     else:
#         print(f"    {name}: pixel=({px},{py}) FAILED")
#         auto_ok = False

# if auto_ok:
#     auto_width = float(np.linalg.norm(auto_3d['LEFT'] - auto_3d['RIGHT'])) * 100
#     auto_height = float(np.linalg.norm(auto_3d['BOTTOM'] - auto_3d['TOP'])) * 100
    
#     print(f"\n  AUTO results:")
#     print(f"    WIDTH  = {auto_width:.1f} cm (true: {TRUE_WIDTH_CM:.1f} cm, error: {abs(auto_width - TRUE_WIDTH_CM):.1f} cm)")
#     print(f"    HEIGHT = {auto_height:.1f} cm (true: {TRUE_HEIGHT_CM:.1f} cm, error: {abs(auto_height - TRUE_HEIGHT_CM):.1f} cm)")

# # ═══════════════════════
# # SHOW + MANUAL CLICK OPTION
# # ═══════════════════════

# fig, axes = plt.subplots(2, 2, figsize=(16, 10))

# # 1: Left image with YOLO box
# img_with_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(img_with_box, (x1, y1), (x2, y2), (0, 255, 0), 3)
# cv2.putText(img_with_box, f"{detected_class} {detected_conf:.0%}",
#             (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

# # Draw auto measurement points
# for name, (px, py) in auto_points.items():
#     color = (255, 0, 0) if name in ['LEFT', 'RIGHT'] else (0, 255, 0)
#     cv2.circle(img_with_box, (px, py), 8, color, -1)
#     cv2.circle(img_with_box, (px, py), 8, (255, 255, 255), 2)

# # Draw measurement lines
# cv2.line(img_with_box, auto_points['LEFT'], auto_points['RIGHT'], (255, 0, 0), 2)
# cv2.line(img_with_box, auto_points['BOTTOM'], auto_points['TOP'], (0, 255, 0), 2)

# axes[0][0].imshow(img_with_box)
# axes[0][0].set_title(f"YOLO Detection: {detected_class}\n"
#                       f"Red=WIDTH  Green=HEIGHT")

# # 2: Disparity
# dv = disparity.copy()
# dv[disparity <= 0] = 0
# axes[0][1].imshow(dv, cmap='jet')
# cv2.rectangle(dv, (x1, y1), (x2, y2), (255,), 2)
# axes[0][1].set_title("Disparity + YOLO box")

# # 3: Depth
# ds = depth_map.copy()
# ds[ds <= 0] = np.nan
# im3 = axes[1][0].imshow(ds, cmap='jet_r',
#                           vmin=max(10, obj_depth - 50),
#                           vmax=obj_depth + 80)
# axes[1][0].set_title(f"Depth - Object at ~{obj_depth:.0f}cm")
# plt.colorbar(im3, ax=axes[1][0])

# # 4: Object highlighted
# mi = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# dk = (mi * 0.3).astype(np.uint8)
# hl = np.where(object_mask[:,:,np.newaxis], mi, dk)
# cv2.rectangle(hl, (x1, y1), (x2, y2), (0, 255, 0), 2)
# axes[1][1].imshow(hl)
# axes[1][1].set_title("Object region (YOLO + depth)")

# plt.suptitle(f"Object: {detected_class} at ~{obj_depth:.0f}cm", fontsize=14)
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=150)
# plt.show()

# # ═══════════════════════
# # CHOOSE: AUTO or MANUAL
# # ═══════════════════════

# use_auto = False

# if auto_ok:
#     print(f"\n  AUTO measurement available:")
#     print(f"    WIDTH  = {auto_width:.1f} cm")
#     print(f"    HEIGHT = {auto_height:.1f} cm")
#     choice = input("  Use AUTO measurement? (y/n, n=click manually): ").strip().lower()
#     use_auto = (choice == 'y')

# if use_auto:
#     width_cm = auto_width
#     height_cm = auto_height
#     p1 = auto_3d['LEFT']
#     p2 = auto_3d['RIGHT']
#     p3 = auto_3d['BOTTOM']
#     p4 = auto_3d['TOP']
# else:
#     # Manual click inside YOLO box
#     print(f"\n  Click 4 points INSIDE the green YOLO box:")
#     print(f"  1.LEFT edge  2.RIGHT edge  3.BOTTOM  4.TOP")
    
#     def on_move(event):
#         if event.inaxes == ax_click and event.xdata is not None:
#             x, y = int(event.xdata), int(event.ydata)
#             if 0 <= y < depth_map.shape[0] and 0 <= x < depth_map.shape[1]:
#                 d = depth_map[y, x]
#                 inside = x1 <= x <= x2 and y1 <= y <= y2
#                 if d > 0:
#                     s = "INSIDE BOX" if inside else "OUTSIDE BOX!"
#                     ax_click.set_xlabel(f"[{x},{y}] depth={d:.0f}cm {s}")
#                 else:
#                     ax_click.set_xlabel(f"[{x},{y}] NO DEPTH")
#                 event.canvas.draw_idle()
    
#     fig, (ax_click, ax_ref) = plt.subplots(1, 2, figsize=(18, 9))
    
#     # Show image with YOLO box highlighted
#     click_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
#     dark_img = (click_img * 0.3).astype(np.uint8)
#     click_display = np.where(object_mask[:,:,np.newaxis], click_img, dark_img)
#     cv2.rectangle(click_display, (x1, y1), (x2, y2), (0, 255, 0), 3)
    
#     ax_click.imshow(click_display)
#     ax_click.set_title("Click 4 points INSIDE green box\n1.LEFT 2.RIGHT 3.BOTTOM 4.TOP",
#                         fontsize=12, fontweight='bold')
    
#     ds2 = depth_map.copy()
#     ds2[ds2 <= 0] = np.nan
#     ax_ref.imshow(ds2, cmap='jet_r', vmin=max(10, obj_depth-50), vmax=obj_depth+80)
#     ax_ref.set_title(f"Depth ~{obj_depth:.0f}cm")
    
#     fig.canvas.mpl_connect('motion_notify_event', on_move)
#     plt.tight_layout()
#     clicks = plt.ginput(4, timeout=0)
#     plt.close()
    
#     if len(clicks) < 4:
#         print("  Need 4 clicks!")
#         exit()
    
#     # Get 3D
#     points = []
#     labels = ["1.LEFT", "2.RIGHT", "3.BOTTOM", "4.TOP"]
    
#     for pt, lbl in zip(clicks, labels):
#         p = get_3D_pt(int(pt[0]), int(pt[1]))
#         points.append(p)
#         if p is not None:
#             inside = x1 <= int(pt[0]) <= x2 and y1 <= int(pt[1]) <= y2
#             print(f"  {lbl}: depth={p[2]*100:.0f}cm {'INSIDE' if inside else 'OUTSIDE!'}")
#         else:
#             print(f"  {lbl}: FAILED")
    
#     p1, p2, p3, p4 = points
    
#     if any(p is None for p in points):
#         print("  Some points failed!")
#         exit()
    
#     width_cm = float(np.linalg.norm(p1 - p2)) * 100
#     height_cm = float(np.linalg.norm(p3 - p4)) * 100

# # ═══════════════════════
# # RESULTS
# # ═══════════════════════
# err_w = abs(width_cm - TRUE_WIDTH_CM)
# err_h = abs(height_cm - TRUE_HEIGHT_CM)

# # Check depth consistency
# depths = [p[2]*100 for p in [p1, p2, p3, p4]]
# d_range = max(depths) - min(depths)

# print(f"\n  {'=' * 55}")
# print(f"  RESULTS {'(AUTO)' if use_auto else '(MANUAL)'}")
# print(f"  {'=' * 55}")
# print(f"  Detection:    {detected_class} ({detected_conf:.0%})")
# print(f"  Object depth: {obj_depth:.0f} cm")
# print(f"  Depth spread: {d_range:.0f} cm")
# print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
# print(f"  {'-' * 45}")
# print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
# print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
# print(f"  {'-' * 45}")

# if err_w <= 5.0 and err_h <= 5.0:
#     print(f"  BOTH WITHIN 5cm -- PASS!")
# else:
#     print(f"  Needs improvement")
# print(f"  {'=' * 55}")

# # Draw final result
# fig, ax = plt.subplots(figsize=(14, 9))
# result_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(result_img, (x1, y1), (x2, y2), (0, 255, 0), 2)

# # Add measurements on image
# cv2.putText(result_img, f"WIDTH = {width_cm:.1f}cm", (x1, y2 + 30),
#             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
# cv2.putText(result_img, f"HEIGHT = {height_cm:.1f}cm", (x2 + 10, mid_y),
#             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
# cv2.putText(result_img, f"{detected_class} at {obj_depth:.0f}cm",
#             (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

# ax.imshow(result_img)
# ax.set_title(f"RESULT: {detected_class} | WIDTH={width_cm:.1f}cm | HEIGHT={height_cm:.1f}cm",
#              fontsize=14, fontweight='bold')
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=150)
# plt.show()

# # Save
# with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
#     json.dump({
#         'width_cm': round(float(width_cm), 1),
#         'height_cm': round(float(height_cm), 1),
#         'true_width_cm': float(TRUE_WIDTH_CM),
#         'true_height_cm': float(TRUE_HEIGHT_CM),
#         'error_width_cm': round(float(err_w), 1),
#         'error_height_cm': round(float(err_h), 1),
#         'baseline_cm': round(float(baseline * 100), 2),
#         'detected_depth_cm': round(float(obj_depth), 1),
#         'detected_class': detected_class,
#         'detected_confidence': round(float(detected_conf), 3),
#         'yolo_box': [int(x1), int(y1), int(x2), int(y2)],
#         'method': 'auto' if use_auto else 'manual'
#     }, f, indent=2)

# print(f"\n  Saved: output/mug_measurements.json")
# print(f"  DONE!")


#!/usr/bin/env python3
"""
FILE: scripts/step8_stereo_measure_fixed.py
YOLO object detection + Stereo depth measurement.

FIXES vs the previous version:
  * Reads image_size from stereo_calib.npz and forces BOTH cameras to that
    resolution. The rectify maps / Q / focal length are only valid at the
    resolution you calibrated at (1280x720). Capturing at 640x480 produced
    a meaningless rectification AND the hconcat crash (480-row frames vs
    720-row rectified images).
  * stack_h() resizes panels to a common height before stacking, so the
    display can never crash on a size mismatch again.
  * Removed the pointless AUTOFOCUS calls (C270 is fixed-focus).
  * MJPG on both cameras so two C270s can sustain 1280x720 over USB.
"""

import cv2
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import json
import os
import time
from pathlib import Path
from ultralytics import YOLO

print("=" * 55)
print("  STEP 8: YOLO + Stereo Measurement (resolution-fixed)")
print("=" * 55)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ---------- safe horizontal stack -------------------------------------------
def stack_h(images, height=None):
    """hconcat images of differing sizes by resizing each to a common height."""
    imgs = []
    for im in images:
        imgs.append(cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im)
    if height is None:
        height = min(im.shape[0] for im in imgs)
    out = []
    for im in imgs:
        s = height / im.shape[0]
        out.append(cv2.resize(im, (int(round(im.shape[1] * s)), height)))
    return cv2.hconcat(out)

# ---------- YOLO ------------------------------------------------------------
print("\n  Loading YOLO model...")
YOLO_MODEL_PATH = str(PROJECT_ROOT / 'my_model' / 'train' / 'weights' / 'best.pt')
if not os.path.exists(YOLO_MODEL_PATH):
    print(f"  Custom model not found at: {YOLO_MODEL_PATH}")
    print(f"  Using pretrained YOLOv8n")
    model = YOLO('yolov8n.pt')
    TARGET_CLASSES = ['bottle', 'cup']
else:
    model = YOLO(YOLO_MODEL_PATH)
    TARGET_CLASSES = None
    print(f"  Custom model loaded: {YOLO_MODEL_PATH}")
print("  YOLO ready!")

# ---------- ground truth input ----------------------------------------------
TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
TRUE_WIDTH_CM = float(input("  Object WIDTH (ruler, cm): "))

os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
    json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# ---------- load calibration ------------------------------------------------
with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
    config = json.load(f)
LEFT_ID = config['left_cam_id']
RIGHT_ID = config['right_cam_id']

data = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
Q = data['Q']
map1_l, map2_l = data['map1_left'], data['map2_left']
map1_r, map2_r = data['map1_right'], data['map2_right']
baseline = float(data['baseline'][0])        # meters
f_from_Q = Q[2][3]

# *** the key fix: capture at the resolution we calibrated at ***
CAP_W, CAP_H = (int(v) for v in data['image_size'])   # (width, height)

print(f"\n  Calibration: baseline={baseline*100:.2f}cm  focal={f_from_Q:.1f}px")
print(f"  Calibrated resolution: {CAP_W}x{CAP_H}  <-- cameras forced to match")

# ---------- open cameras at the calibrated resolution -----------------------
print(f"\n  Place object in front of cameras.")
print(f"  Wait for STABLE + DETECTED, then SPACE.")

cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
for cap in (cap_l, cap_r):
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAP_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

# verify the driver honored it — if not, depth will be wrong
aw, ah = int(cap_l.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap_l.get(cv2.CAP_PROP_FRAME_HEIGHT))
if (aw, ah) != (CAP_W, CAP_H):
    print(f"  WARNING: camera reports {aw}x{ah}, calibration is {CAP_W}x{CAP_H}.")
    print(f"           Depth values will be invalid until these match.")
else:
    print(f"  OK: capture resolution matches calibration ({CAP_W}x{CAP_H}).")

time.sleep(2)
for _ in range(20):
    cap_l.read(); cap_r.read()

blur_history = []
STABLE_FRAMES = 30
frame_l, frame_r = None, None
detected_box = None
detected_class = None
detected_conf = None

yolo_interval = 5
frame_count = 0

bm_live = cv2.StereoBM_create(numDisparities=64, blockSize=15)
depth_preview = None
depth_interval = 10

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r:
        continue
    frame_count += 1

    gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
    blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
    blur_history.append(blur_val)
    if len(blur_history) > STABLE_FRAMES:
        blur_history.pop(0)

    is_stable = False
    if len(blur_history) >= STABLE_FRAMES:
        cv_val = np.std(blur_history) / max(np.mean(blur_history), 1) * 100
        is_stable = cv_val < 5

    if frame_count % yolo_interval == 0:
        results = model(fl, verbose=False, conf=0.3)
        detected_box = None
        best_conf = 0
        for result in results:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf = float(box.conf[0])
                if TARGET_CLASSES is not None and cls_name not in TARGET_CLASSES:
                    continue
                if conf > best_conf:
                    best_conf = conf
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                    detected_box = (x1, y1, x2, y2)
                    detected_class = cls_name
                    detected_conf = conf

    if frame_count % depth_interval == 0:
        lrect_live = cv2.remap(fl, map1_l, map2_l, cv2.INTER_LINEAR)
        rrect_live = cv2.remap(fr, map1_r, map2_r, cv2.INTER_LINEAR)
        lg_live = cv2.cvtColor(lrect_live, cv2.COLOR_BGR2GRAY)
        rg_live = cv2.cvtColor(rrect_live, cv2.COLOR_BGR2GRAY)
        disp_live = bm_live.compute(lg_live, rg_live).astype(np.float32) / 16.0
        valid_live = disp_live > 0
        depth_live = np.zeros_like(disp_live)
        depth_live[valid_live] = f_from_Q * baseline / disp_live[valid_live] * 100
        d_vis = np.clip(depth_live, 20, 200)
        d_norm = ((d_vis - 20) / 180 * 255).astype(np.uint8)
        depth_preview = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET)
        depth_preview[~valid_live] = 0

    show_l = fl.copy()
    show_r = fr.copy()
    h = fl.shape[0]

    if detected_box is not None:
        x1, y1, x2, y2 = detected_box
        cv2.rectangle(show_l, (x1, y1), (x2, y2), (0, 255, 0), 3)
        cv2.putText(show_l, f"{detected_class} {detected_conf:.0%}",
                    (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(show_l, f"Box: {x2-x1}x{y2-y1}px",
                    (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
    else:
        cv2.putText(show_l, "NO OBJECT DETECTED", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

    if is_stable and detected_box is not None:
        cv2.putText(show_l, "READY! Press SPACE", (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    elif not is_stable:
        cv2.putText(show_l, "FOCUSING... hold still", (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    elif detected_box is None:
        cv2.putText(show_l, "Move object into view", (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

    cv2.putText(show_l, "LEFT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
    cv2.putText(show_r, "RIGHT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

    panels = [show_l, show_r]
    if depth_preview is not None:
        dp_show = depth_preview.copy()
        cv2.putText(dp_show, "DEPTH", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
        cv2.putText(dp_show, "near=red far=blue", (10, dp_show.shape[0]-20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200,200,200), 1)
        if detected_box is not None:
            bx1, by1, bx2, by2 = detected_box
            cv2.rectangle(dp_show, (bx1, by1), (bx2, by2), (0, 255, 0), 2)
        panels.append(dp_show)

    # safe stack — resizes panels to a common height, never crashes on mismatch
    combined = stack_h(panels)
    if combined.shape[1] > 1400:
        sc = 1400 / combined.shape[1]
        combined = cv2.resize(combined, None, fx=sc, fy=sc)

    cv2.imshow("YOLO + Stereo - SPACE/Q", combined)
    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        if is_stable and detected_box is not None:
            frame_l = fl.copy(); frame_r = fr.copy()
            print(f"  Captured! Detected: {detected_class} ({detected_conf:.0%})")
            print(f"  Bounding box: {detected_box}")
            break
        elif detected_box is None:
            print("  No object detected! Move it into view.")
        else:
            print("  Wait! Not stable yet.")
    elif key == ord('q'):
        break

cap_l.release(); cap_r.release()
cv2.destroyAllWindows()

if frame_l is None or detected_box is None:
    print("  No capture or no detection!")
    raise SystemExit

stereo_dir = PROJECT_ROOT / 'stereo_pair'
os.makedirs(str(stereo_dir), exist_ok=True)
cv2.imwrite(str(stereo_dir / 'mug_left.png'), frame_l)
cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# ---------- rectify + disparity ---------------------------------------------
print("\n  Processing...")
left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# FIX 1: Re-run YOLO on the RECTIFIED left image.
# The live detection ran on the raw (unrectified) frame.  After rectification
# pixel coordinates shift by tens of pixels (undistortion + epipolar rotation),
# so the raw-frame box is misaligned with the rectified depth map.  Re-detecting
# on left_rect gives coordinates that are valid in the rectified space.
print("  Re-detecting on rectified frame (aligning box to depth map)...")
_rect_results = model(left_rect, verbose=False, conf=0.2)
_best_conf_r = 0
for _res in _rect_results:
    for _box in _res.boxes:
        _cls_id  = int(_box.cls[0])
        _cls_name = model.names[_cls_id]
        _conf    = float(_box.conf[0])
        if TARGET_CLASSES is not None and _cls_name not in TARGET_CLASSES:
            continue
        if _conf > _best_conf_r:
            _best_conf_r = _conf
            _xr1, _yr1, _xr2, _yr2 = _box.xyxy[0].cpu().numpy().astype(int)
            detected_box   = (_xr1, _yr1, _xr2, _yr2)
            detected_class = _cls_name
            detected_conf  = _conf
if _best_conf_r > 0:
    print(f"  Re-detected: {detected_class} ({detected_conf:.0%})  box {detected_box}")
else:
    print("  WARNING: No detection on rectified frame — using live box (may be misaligned).")

print("  Trying stereo settings...")
configs = [
    {"name": "Fine",   "block": 5,  "uniq": 5, "spWin": 200, "spRange": 2},
    {"name": "Medium", "block": 9,  "uniq": 1, "spWin": 400, "spRange": 4},
    {"name": "Coarse", "block": 15, "uniq": 0, "spWin": 500, "spRange": 8},
]
best_disparity = None
best_valid = 0
best_name = ""
for cfg in configs:
    b = cfg["block"]
    st = cv2.StereoSGBM_create(
        minDisparity=0, numDisparities=256, blockSize=b,
        P1=8*3*b**2, P2=32*3*b**2,
        disp12MaxDiff=2, uniquenessRatio=cfg["uniq"],
        speckleWindowSize=cfg["spWin"], speckleRange=cfg["spRange"],
        preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
    try:
        st_R = cv2.ximgproc.createRightMatcher(st)
        wls_t = cv2.ximgproc.createDisparityWLSFilter(st)
        wls_t.setLambda(12000); wls_t.setSigmaColor(2.0)
        dL_t = st.compute(lg, rg); dR_t = st_R.compute(rg, lg)
        disp_t = wls_t.filter(dL_t, lg, None, dR_t).astype(np.float32) / 16.0
    except Exception:
        disp_t = st.compute(lg, rg).astype(np.float32) / 16.0
    vc = (disp_t > 0).sum()
    print(f"    {cfg['name']:8s}: valid={vc/disp_t.size*100:.1f}%")
    if vc > best_valid:
        best_valid = vc; best_disparity = disp_t.copy(); best_name = cfg["name"]

disparity = best_disparity
print(f"  Selected: {best_name}")

valid_d = disparity[disparity > 0]
if len(valid_d) > disparity.size * 0.03:
    d_min, d_max = valid_d.min(), valid_d.max()
    disp_norm = np.zeros_like(disparity, dtype=np.uint8)
    m = disparity > 0
    disp_norm[m] = ((disparity[m] - d_min) / max(d_max - d_min, 1) * 255).astype(np.uint8)
    inpaint_mask = (disparity <= 0).astype(np.uint8)
    filled = cv2.inpaint(disp_norm, inpaint_mask, 15, cv2.INPAINT_TELEA)
    disp_filled = filled.astype(np.float32) / 255.0 * (d_max - d_min) + d_min
    disparity_final = disparity.copy()
    disparity_final[disparity <= 0] = disp_filled[disparity <= 0]
    print(f"  Holes filled: {(disparity_final > 0).sum()/disparity_final.size*100:.1f}%")
    # FIX 2: remember which pixels were REAL before inpainting.
    # depth_map must only use real SGBM disparities, not synthetic fill values.
    real_disp_mask = (disparity > 0).copy()
    disparity = disparity_final
else:
    real_disp_mask = (disparity > 0)

points_3D = cv2.reprojectImageTo3D(disparity, Q)

# ---------- YOLO box as object region ---------------------------------------
print("\n  Using YOLO bounding box for object region...")
x1, y1, x2, y2 = detected_box
h_img, w_img = left_rect.shape[:2]
x1 = max(0, min(x1, w_img - 1)); y1 = max(0, min(y1, h_img - 1))
x2 = max(0, min(x2, w_img - 1)); y2 = max(0, min(y2, h_img - 1))
print(f"  YOLO box: ({x1},{y1}) to ({x2},{y2})  size {x2-x1}x{y2-y1}px")

yolo_mask = np.zeros((h_img, w_img), dtype=bool)
yolo_mask[y1:y2, x1:x2] = True

# FIX 2 cont.: build depth_map from REAL disparities only (not inpainted fill).
depth_map = np.zeros_like(disparity)
vm = real_disp_mask          # only genuine SGBM pixels
depth_map[vm] = f_from_Q * baseline / disparity[vm] * 100

box_depths = depth_map[y1:y2, x1:x2]
box_valid = box_depths[(box_depths > 10) & (box_depths < 500)]
if len(box_valid) > 0:
    obj_depth = float(np.median(box_valid))
    print(f"  Object depth (from YOLO box): {obj_depth:.0f} cm")
else:
    print("  WARNING: no valid depth inside YOLO box, using closest overall...")
    valid_all = depth_map[(depth_map > 10) & (depth_map < 500)]
    if len(valid_all) == 0:
        print("  ERROR: no depth at all!"); raise SystemExit
    obj_depth = float(np.percentile(valid_all, 10))

depth_tol = obj_depth * 0.4
object_mask = (yolo_mask & (depth_map > (obj_depth - depth_tol)) &
               (depth_map < (obj_depth + depth_tol)) & (depth_map > 0))
if object_mask.sum() < yolo_mask.sum() * 0.1:
    print("  Depth filter too aggressive, using YOLO box only.")
    object_mask = yolo_mask
print(f"  Object pixels: {object_mask.sum()} ({object_mask.sum()/depth_map.size*100:.1f}%)")

# ---------- auto-measure from box -------------------------------------------
print("\n  --- AUTO-MEASUREMENT from YOLO box ---")
def get_3D_pt(x, y, window=15):
    hh, ww = points_3D.shape[:2]
    half = window // 2
    patch = points_3D[max(0,y-half):min(hh,y+half+1), max(0,x-half):min(ww,x+half+1)]
    ok = np.isfinite(patch[:,:,2]) & (patch[:,:,2] > 0) & (patch[:,:,2] < 20)
    if ok.sum() == 0:
        return None
    return np.array([np.median(patch[ok, i]) for i in range(3)])

mid_y = (y1 + y2) // 2
mid_x = (x1 + x2) // 2
# FIX 3: get_3D_pt uses a ±7 px window.  With only 5 px inset the window
# extended 2 px outside the box and sampled background pixels.  Use 10 px
# inset so the full window stays inside the object region.
auto_points = {
    'LEFT':   (x1 + 10, mid_y),
    'RIGHT':  (x2 - 10, mid_y),
    'BOTTOM': (mid_x, y2 - 10),
    'TOP':    (mid_x, y1 + 10),
}
print("\n  Auto measurement points (from YOLO box):")
auto_3d = {}
auto_ok = True
for name, (px, py) in auto_points.items():
    p = get_3D_pt(px, py)
    auto_3d[name] = p
    if p is not None:
        print(f"    {name}: pixel=({px},{py}) depth={p[2]*100:.0f}cm")
    else:
        print(f"    {name}: pixel=({px},{py}) FAILED")
        auto_ok = False

if auto_ok:
    auto_width = float(np.linalg.norm(auto_3d['LEFT'] - auto_3d['RIGHT'])) * 100
    auto_height = float(np.linalg.norm(auto_3d['BOTTOM'] - auto_3d['TOP'])) * 100
    print(f"\n  AUTO results:")
    print(f"    WIDTH  = {auto_width:.1f} cm (true {TRUE_WIDTH_CM:.1f}, err {abs(auto_width-TRUE_WIDTH_CM):.1f})")
    print(f"    HEIGHT = {auto_height:.1f} cm (true {TRUE_HEIGHT_CM:.1f}, err {abs(auto_height-TRUE_HEIGHT_CM):.1f})")

# ---------- overview figure --------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(16, 10))
img_with_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(img_with_box, (x1, y1), (x2, y2), (0, 255, 0), 3)
cv2.putText(img_with_box, f"{detected_class} {detected_conf:.0%}",
            (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
for name, (px, py) in auto_points.items():
    color = (255, 0, 0) if name in ['LEFT', 'RIGHT'] else (0, 255, 0)
    cv2.circle(img_with_box, (px, py), 8, color, -1)
    cv2.circle(img_with_box, (px, py), 8, (255, 255, 255), 2)
cv2.line(img_with_box, auto_points['LEFT'], auto_points['RIGHT'], (255, 0, 0), 2)
cv2.line(img_with_box, auto_points['BOTTOM'], auto_points['TOP'], (0, 255, 0), 2)
axes[0][0].imshow(img_with_box)
axes[0][0].set_title(f"YOLO: {detected_class}\nRed=WIDTH  Green=HEIGHT")

dv = disparity.copy(); dv[disparity <= 0] = 0
axes[0][1].imshow(dv, cmap='jet')
axes[0][1].set_title("Disparity")

ds = depth_map.copy(); ds[ds <= 0] = np.nan
im3 = axes[1][0].imshow(ds, cmap='jet_r', vmin=max(10, obj_depth-50), vmax=obj_depth+80)
axes[1][0].set_title(f"Depth - object ~{obj_depth:.0f}cm")
plt.colorbar(im3, ax=axes[1][0])

mi = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
dk = (mi * 0.3).astype(np.uint8)
hl = np.where(object_mask[:,:,np.newaxis], mi, dk)
cv2.rectangle(hl, (x1, y1), (x2, y2), (0, 255, 0), 2)
axes[1][1].imshow(hl)
axes[1][1].set_title("Object region")

plt.suptitle(f"{detected_class} at ~{obj_depth:.0f}cm", fontsize=14)
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=150)
plt.show()

# ---------- auto or manual --------------------------------------------------
use_auto = False
if auto_ok:
    choice = input("  Use AUTO measurement? (y/n, n=click manually): ").strip().lower()
    use_auto = (choice == 'y')

if use_auto:
    width_cm, height_cm = auto_width, auto_height
    p1, p2 = auto_3d['LEFT'], auto_3d['RIGHT']
    p3, p4 = auto_3d['BOTTOM'], auto_3d['TOP']
else:
    print("\n  Click 4 points INSIDE the green box: 1.LEFT 2.RIGHT 3.BOTTOM 4.TOP")
    def on_move(event):
        if event.inaxes == ax_click and event.xdata is not None:
            x, y = int(event.xdata), int(event.ydata)
            if 0 <= y < depth_map.shape[0] and 0 <= x < depth_map.shape[1]:
                d = depth_map[y, x]
                inside = x1 <= x <= x2 and y1 <= y <= y2
                ax_click.set_xlabel(f"[{x},{y}] depth={d:.0f}cm "
                                    f"{'INSIDE' if inside else 'OUTSIDE!'}" if d > 0
                                    else f"[{x},{y}] NO DEPTH")
                event.canvas.draw_idle()
    fig, (ax_click, ax_ref) = plt.subplots(1, 2, figsize=(18, 9))
    click_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
    dark_img = (click_img * 0.3).astype(np.uint8)
    click_display = np.where(object_mask[:,:,np.newaxis], click_img, dark_img)
    cv2.rectangle(click_display, (x1, y1), (x2, y2), (0, 255, 0), 3)
    ax_click.imshow(click_display)
    ax_click.set_title("Click 4: 1.LEFT 2.RIGHT 3.BOTTOM 4.TOP")
    ds2 = depth_map.copy(); ds2[ds2 <= 0] = np.nan
    ax_ref.imshow(ds2, cmap='jet_r', vmin=max(10, obj_depth-50), vmax=obj_depth+80)
    ax_ref.set_title(f"Depth ~{obj_depth:.0f}cm")
    fig.canvas.mpl_connect('motion_notify_event', on_move)
    plt.tight_layout()
    clicks = plt.ginput(4, timeout=0)
    plt.close()
    if len(clicks) < 4:
        print("  Need 4 clicks!"); raise SystemExit
    points, labels = [], ["1.LEFT", "2.RIGHT", "3.BOTTOM", "4.TOP"]
    for pt, lbl in zip(clicks, labels):
        p = get_3D_pt(int(pt[0]), int(pt[1]))
        points.append(p)
        print(f"  {lbl}: {'depth='+format(p[2]*100,'.0f')+'cm' if p is not None else 'FAILED'}")
    if any(p is None for p in points):
        print("  Some points failed!"); raise SystemExit
    p1, p2, p3, p4 = points
    width_cm = float(np.linalg.norm(p1 - p2)) * 100
    height_cm = float(np.linalg.norm(p3 - p4)) * 100

# ---------- results ----------------------------------------------------------
err_w = abs(width_cm - TRUE_WIDTH_CM)
err_h = abs(height_cm - TRUE_HEIGHT_CM)
depths = [p[2]*100 for p in [p1, p2, p3, p4]]
d_range = max(depths) - min(depths)

print(f"\n  {'=' * 55}")
print(f"  RESULTS {'(AUTO)' if use_auto else '(MANUAL)'}")
print(f"  {'=' * 55}")
print(f"  Detection:    {detected_class} ({detected_conf:.0%})")
print(f"  Object depth: {obj_depth:.0f} cm   depth spread: {d_range:.0f} cm")
print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
print(f"  {'PASS' if err_w <= 5.0 and err_h <= 5.0 else 'Needs improvement'}")
print(f"  {'=' * 55}")

result_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(result_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
cv2.putText(result_img, f"WIDTH = {width_cm:.1f}cm", (x1, y2 + 30),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
cv2.putText(result_img, f"HEIGHT = {height_cm:.1f}cm", (x2 + 10, mid_y),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
fig, ax = plt.subplots(figsize=(14, 9))
ax.imshow(result_img)
ax.set_title(f"{detected_class} | W={width_cm:.1f}cm | H={height_cm:.1f}cm")
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=150)
plt.show()

with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
    json.dump({
        'width_cm': round(float(width_cm), 1),
        'height_cm': round(float(height_cm), 1),
        'true_width_cm': float(TRUE_WIDTH_CM),
        'true_height_cm': float(TRUE_HEIGHT_CM),
        'error_width_cm': round(float(err_w), 1),
        'error_height_cm': round(float(err_h), 1),
        'baseline_cm': round(float(baseline * 100), 2),
        'detected_depth_cm': round(float(obj_depth), 1),
        'detected_class': detected_class,
        'detected_confidence': round(float(detected_conf), 3),
        'yolo_box': [int(x1), int(y1), int(x2), int(y2)],
        'method': 'auto' if use_auto else 'manual',
        'capture_resolution': [CAP_W, CAP_H],
    }, f, indent=2)
print(f"\n  Saved: output/mug_measurements.json\n  DONE!")
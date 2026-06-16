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
# print("  STEP 8: YOLO + Stereo Measurement (depth-fixed)")
# print("=" * 55)

# PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # ---------- safe horizontal stack -------------------------------------------
# def stack_h(images, height=None):
#     imgs = []
#     for im in images:
#         imgs.append(cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im)
#     if height is None:
#         height = min(im.shape[0] for im in imgs)
#     out = []
#     for im in imgs:
#         s = height / im.shape[0]
#         out.append(cv2.resize(im, (int(round(im.shape[1] * s)), height)))
#     return cv2.hconcat(out)

# # ---------- YOLO ------------------------------------------------------------
# print("\n  Loading YOLO model...")
# YOLO_MODEL_PATH = str(PROJECT_ROOT / 'my_model' / 'train' / 'weights' / 'best.pt')
# if not os.path.exists(YOLO_MODEL_PATH):
#     print(f"  Custom model not found at: {YOLO_MODEL_PATH}")
#     print(f"  Using pretrained YOLOv8n")
#     model = YOLO('yolov8n.pt')
#     TARGET_CLASSES = ['bottle', 'cup']
# else:
#     model = YOLO(YOLO_MODEL_PATH)
#     TARGET_CLASSES = None
#     print(f"  Custom model loaded: {YOLO_MODEL_PATH}")
# print("  YOLO ready!")

# # ---------- ground truth input ----------------------------------------------
# TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
# TRUE_WIDTH_CM  = float(input("  Object WIDTH  (ruler, cm): "))

# os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
# with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
#     json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# # ---------- load calibration ------------------------------------------------
# with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
#     config = json.load(f)
# LEFT_ID  = config['left_cam_id']
# RIGHT_ID = config['right_cam_id']

# data     = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
# Q        = data['Q']
# map1_l, map2_l = data['map1_left'],  data['map2_left']
# map1_r, map2_r = data['map1_right'], data['map2_right']
# baseline = float(data['baseline'][0])          # metres

# # ── FIX 1: Q[2][3] is stored as -f in OpenCV's convention.
# #    Using it directly gives negative depths.  Take the absolute value.
# f_from_Q = abs(float(Q[2][3]))

# CAP_W, CAP_H = (int(v) for v in data['image_size'])   # calibrated resolution

# print(f"\n  Q matrix (for verification):")
# print(Q)
# print(f"\n  Q[2][3]  = {Q[2][3]:.4f}  → focal length used = {f_from_Q:.1f} px")
# print(f"  baseline = {baseline*100:.2f} cm")
# print(f"  Calibrated resolution: {CAP_W}x{CAP_H}")

# # ---------- open cameras at calibrated resolution ---------------------------
# print(f"\n  Place object in front of cameras.")
# print(f"  Wait for STABLE + DETECTED, then press SPACE.")

# cap_l = cv2.VideoCapture(LEFT_ID,  cv2.CAP_DSHOW)
# cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
# for cap in (cap_l, cap_r):
#     cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAP_W)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

# aw = int(cap_l.get(cv2.CAP_PROP_FRAME_WIDTH))
# ah = int(cap_l.get(cv2.CAP_PROP_FRAME_HEIGHT))
# if (aw, ah) != (CAP_W, CAP_H):
#     print(f"  WARNING: camera reports {aw}x{ah}, calibration is {CAP_W}x{CAP_H}.")
#     print(f"           Depth values will be wrong until resolutions match.")
# else:
#     print(f"  OK: capture resolution matches calibration ({CAP_W}x{CAP_H}).")

# time.sleep(2)
# for _ in range(20):
#     cap_l.read(); cap_r.read()

# blur_history  = []
# STABLE_FRAMES = 30
# frame_l = frame_r = None
# detected_box = detected_class = detected_conf = None

# yolo_interval  = 5
# frame_count    = 0
# bm_live        = cv2.StereoBM_create(numDisparities=64, blockSize=15)
# depth_preview  = None
# depth_interval = 10

# while True:
#     ret_l, fl = cap_l.read()
#     ret_r, fr = cap_r.read()
#     if not ret_l or not ret_r:
#         continue
#     frame_count += 1

#     gray_l   = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
#     blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
#     blur_history.append(blur_val)
#     if len(blur_history) > STABLE_FRAMES:
#         blur_history.pop(0)

#     is_stable = False
#     if len(blur_history) >= STABLE_FRAMES:
#         cv_val    = np.std(blur_history) / max(np.mean(blur_history), 1) * 100
#         is_stable = cv_val < 5

#     if frame_count % yolo_interval == 0:
#         results    = model(fl, verbose=False, conf=0.3)
#         detected_box = None
#         best_conf  = 0
#         for result in results:
#             for box in result.boxes:
#                 cls_id   = int(box.cls[0])
#                 cls_name = model.names[cls_id]
#                 conf     = float(box.conf[0])
#                 if TARGET_CLASSES is not None and cls_name not in TARGET_CLASSES:
#                     continue
#                 if conf > best_conf:
#                     best_conf = conf
#                     x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
#                     detected_box   = (x1, y1, x2, y2)
#                     detected_class = cls_name
#                     detected_conf  = conf

#     if frame_count % depth_interval == 0:
#         lrect_live = cv2.remap(fl, map1_l, map2_l, cv2.INTER_LINEAR)
#         rrect_live = cv2.remap(fr, map1_r, map2_r, cv2.INTER_LINEAR)
#         lg_live    = cv2.cvtColor(lrect_live, cv2.COLOR_BGR2GRAY)
#         rg_live    = cv2.cvtColor(rrect_live, cv2.COLOR_BGR2GRAY)
#         disp_live  = bm_live.compute(lg_live, rg_live).astype(np.float32) / 16.0
#         valid_live = disp_live > 0
#         depth_live = np.zeros_like(disp_live)
#         # FIX 1 applied: f_from_Q is now positive
#         depth_live[valid_live] = f_from_Q * baseline / disp_live[valid_live] * 100
#         d_vis  = np.clip(depth_live, 20, 200)
#         d_norm = ((d_vis - 20) / 180 * 255).astype(np.uint8)
#         depth_preview = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET)
#         depth_preview[~valid_live] = 0

#     show_l = fl.copy()
#     show_r = fr.copy()
#     h      = fl.shape[0]

#     if detected_box is not None:
#         x1, y1, x2, y2 = detected_box
#         cv2.rectangle(show_l, (x1, y1), (x2, y2), (0, 255, 0), 3)
#         cv2.putText(show_l, f"{detected_class} {detected_conf:.0%}",
#                     (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#         cv2.putText(show_l, f"Box: {x2-x1}x{y2-y1}px",
#                     (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
#     else:
#         cv2.putText(show_l, "NO OBJECT DETECTED", (10, 60),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

#     if is_stable and detected_box is not None:
#         cv2.putText(show_l, "READY! Press SPACE", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
#     elif not is_stable:
#         cv2.putText(show_l, "FOCUSING... hold still", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
#     else:
#         cv2.putText(show_l, "Move object into view", (10, h - 20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)

#     cv2.putText(show_l, "LEFT",  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
#     cv2.putText(show_r, "RIGHT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

#     panels = [show_l, show_r]
#     if depth_preview is not None:
#         dp_show = depth_preview.copy()
#         cv2.putText(dp_show, "DEPTH", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
#         cv2.putText(dp_show, "near=red far=blue", (10, dp_show.shape[0]-20),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200,200,200), 1)
#         if detected_box is not None:
#             bx1, by1, bx2, by2 = detected_box
#             cv2.rectangle(dp_show, (bx1, by1), (bx2, by2), (0, 255, 0), 2)
#         panels.append(dp_show)

#     combined = stack_h(panels)
#     if combined.shape[1] > 1400:
#         sc       = 1400 / combined.shape[1]
#         combined = cv2.resize(combined, None, fx=sc, fy=sc)

#     cv2.imshow("YOLO + Stereo - SPACE/Q", combined)
#     key = cv2.waitKey(1) & 0xFF
#     if key == ord(' '):
#         if is_stable and detected_box is not None:
#             frame_l = fl.copy(); frame_r = fr.copy()
#             print(f"  Captured! Detected: {detected_class} ({detected_conf:.0%})")
#             print(f"  Bounding box: {detected_box}")
#             break
#         elif detected_box is None:
#             print("  No object detected — move it into view.")
#         else:
#             print("  Not stable yet — hold still.")
#     elif key == ord('q'):
#         break

# cap_l.release(); cap_r.release()
# cv2.destroyAllWindows()

# if frame_l is None or detected_box is None:
#     print("  No capture or no detection!")
#     raise SystemExit

# stereo_dir = PROJECT_ROOT / 'stereo_pair'
# os.makedirs(str(stereo_dir), exist_ok=True)
# cv2.imwrite(str(stereo_dir / 'mug_left.png'),  frame_l)
# cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# # ---------- rectify ---------------------------------------------------------
# print("\n  Processing...")
# left_rect  = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
# right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
# lg = cv2.cvtColor(left_rect,  cv2.COLOR_BGR2GRAY)
# rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# # Re-run YOLO on rectified image so box aligns with depth map
# print("  Re-detecting on rectified frame...")
# _rect_results = model(left_rect, verbose=False, conf=0.2)
# _best_conf_r  = 0
# for _res in _rect_results:
#     for _box in _res.boxes:
#         _cls_id   = int(_box.cls[0])
#         _cls_name = model.names[_cls_id]
#         _conf     = float(_box.conf[0])
#         if TARGET_CLASSES is not None and _cls_name not in TARGET_CLASSES:
#             continue
#         if _conf > _best_conf_r:
#             _best_conf_r = _conf
#             _xr1, _yr1, _xr2, _yr2 = _box.xyxy[0].cpu().numpy().astype(int)
#             detected_box   = (_xr1, _yr1, _xr2, _yr2)
#             detected_class = _cls_name
#             detected_conf  = _conf
# if _best_conf_r > 0:
#     print(f"  Re-detected: {detected_class} ({detected_conf:.0%})  box {detected_box}")
# else:
#     print("  WARNING: no detection on rectified frame — using live box (may be misaligned).")

# # ---------- disparity (multi-config SGBM with WLS) --------------------------
# print("  Trying stereo settings...")
# configs = [
#     {"name": "Fine",   "block":  5, "uniq": 5, "spWin": 200, "spRange": 2},
#     {"name": "Medium", "block":  9, "uniq": 1, "spWin": 400, "spRange": 4},
#     {"name": "Coarse", "block": 15, "uniq": 0, "spWin": 500, "spRange": 8},
# ]
# best_disparity = None
# best_valid     = 0
# best_name      = ""
# for cfg in configs:
#     b  = cfg["block"]
#     st = cv2.StereoSGBM_create(
#         minDisparity=0, numDisparities=256, blockSize=b,
#         P1=8*3*b**2, P2=32*3*b**2,
#         disp12MaxDiff=2, uniquenessRatio=cfg["uniq"],
#         speckleWindowSize=cfg["spWin"], speckleRange=cfg["spRange"],
#         preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
#     try:
#         st_R  = cv2.ximgproc.createRightMatcher(st)
#         wls_t = cv2.ximgproc.createDisparityWLSFilter(st)
#         wls_t.setLambda(12000); wls_t.setSigmaColor(2.0)
#         dL_t  = st.compute(lg, rg); dR_t = st_R.compute(rg, lg)
#         disp_t = wls_t.filter(dL_t, lg, None, dR_t).astype(np.float32) / 16.0
#     except Exception:
#         disp_t = st.compute(lg, rg).astype(np.float32) / 16.0
#     vc = (disp_t > 0).sum()
#     print(f"    {cfg['name']:8s}: valid={vc/disp_t.size*100:.1f}%")
#     if vc > best_valid:
#         best_valid     = vc
#         best_disparity = disp_t.copy()
#         best_name      = cfg["name"]

# disparity = best_disparity
# print(f"  Selected: {best_name}")

# # ── real_disp_mask: remember which pixels came from real SGBM data BEFORE any
# #    inpainting.  Depth must only be computed from these pixels (FIX 2).
# real_disp_mask = (disparity > 0).copy()

# valid_d = disparity[disparity > 0]
# if len(valid_d) > disparity.size * 0.03:
#     d_min, d_max = valid_d.min(), valid_d.max()
#     disp_norm    = np.zeros_like(disparity, dtype=np.uint8)
#     m = disparity > 0
#     disp_norm[m] = ((disparity[m] - d_min) / max(d_max - d_min, 1) * 255).astype(np.uint8)
#     inpaint_mask = (disparity <= 0).astype(np.uint8)
#     filled       = cv2.inpaint(disp_norm, inpaint_mask, 15, cv2.INPAINT_TELEA)
#     disp_filled  = filled.astype(np.float32) / 255.0 * (d_max - d_min) + d_min
#     disparity_final             = disparity.copy()
#     disparity_final[disparity <= 0] = disp_filled[disparity <= 0]
#     print(f"  Holes filled: {(disparity_final > 0).sum()/disparity_final.size*100:.1f}%")
#     disparity = disparity_final
# # else real_disp_mask already set above

# # reprojectImageTo3D uses the full (inpainted) disparity for geometry,
# # but we only READ from it through real_disp_mask (see get_3D_pt below).
# points_3D = cv2.reprojectImageTo3D(disparity, Q)

# # ---------- depth_map (cm) — REAL pixels only, FIX 1 + FIX 2 ---------------
# # ── FIX 1: f_from_Q = abs(Q[2][3])  (done at load time above)
# # ── FIX 2: only write depth where real_disp_mask is True
# depth_map = np.zeros_like(disparity)               # metres
# vm = real_disp_mask & (disparity > 0)
# depth_map[vm] = f_from_Q * baseline / disparity[vm]   # Z in metres
# depth_map_cm  = depth_map * 100.0                  # cm — used everywhere below

# # Sanity-check print
# valid_cm = depth_map_cm[(depth_map_cm > 5) & (depth_map_cm < 2000)]
# print(f"\n  === DEPTH SANITY ===")
# print(f"  focal  = {f_from_Q:.1f} px   baseline = {baseline*100:.2f} cm")
# if len(valid_cm):
#     print(f"  depth range  : {valid_cm.min():.0f} – {valid_cm.max():.0f} cm")
#     print(f"  median depth : {np.median(valid_cm):.0f} cm")
# else:
#     print("  WARNING: no valid depth pixels found at all!")

# # ---------- YOLO box as object region ---------------------------------------
# print("\n  Using YOLO bounding box for object region...")
# x1, y1, x2, y2 = detected_box
# h_img, w_img = left_rect.shape[:2]
# x1 = max(0, min(x1, w_img-1)); y1 = max(0, min(y1, h_img-1))
# x2 = max(0, min(x2, w_img-1)); y2 = max(0, min(y2, h_img-1))
# print(f"  YOLO box: ({x1},{y1}) to ({x2},{y2})  size {x2-x1}x{y2-y1}px")

# yolo_mask = np.zeros((h_img, w_img), dtype=bool)
# yolo_mask[y1:y2, x1:x2] = True

# box_depths = depth_map_cm[y1:y2, x1:x2]
# box_valid  = box_depths[(box_depths > 10) & (box_depths < 500)]
# if len(box_valid) > 0:
#     obj_depth = float(np.median(box_valid))
#     print(f"  Object depth (median inside YOLO box): {obj_depth:.0f} cm")
# else:
#     print("  WARNING: no valid depth inside YOLO box — using closest overall...")
#     valid_all = depth_map_cm[(depth_map_cm > 10) & (depth_map_cm < 500)]
#     if len(valid_all) == 0:
#         print("  ERROR: no depth at all!"); raise SystemExit
#     obj_depth = float(np.percentile(valid_all, 10))
#     print(f"  Fallback depth: {obj_depth:.0f} cm")

# depth_tol   = obj_depth * 0.4
# object_mask = (yolo_mask
#                & (depth_map_cm > (obj_depth - depth_tol))
#                & (depth_map_cm < (obj_depth + depth_tol))
#                & (depth_map_cm > 0))
# if object_mask.sum() < yolo_mask.sum() * 0.1:
#     print("  Depth filter too aggressive — using YOLO box only.")
#     object_mask = yolo_mask
# print(f"  Object pixels: {object_mask.sum()} ({object_mask.sum()/depth_map_cm.size*100:.1f}%)")

# # ---------- 3-D point extraction — REAL pixels only (FIX 3) -----------------
# def get_3D_pt(x, y, window=15):
#     """Return median 3-D point in a window, using only real SGBM pixels."""
#     hh, ww = points_3D.shape[:2]
#     half   = window // 2
#     sy, ey = max(0, y-half), min(hh, y+half+1)
#     sx, ex = max(0, x-half), min(ww, x+half+1)
#     patch_3d   = points_3D[sy:ey, sx:ex]
#     patch_real = real_disp_mask[sy:ey, sx:ex]          # FIX 3
#     # points_3D Z is in metres (OpenCV uses the Q matrix units)
#     ok = (patch_real
#           & np.isfinite(patch_3d[:, :, 2])
#           & (patch_3d[:, :, 2] > 0)
#           & (patch_3d[:, :, 2] < 20))                  # < 20 m
#     if ok.sum() < 4:
#         return None
#     return np.array([np.median(patch_3d[ok, i]) for i in range(3)])

# # ---------- auto-measurement ------------------------------------------------
# print("\n  --- AUTO-MEASUREMENT from YOLO box ---")
# mid_y = (y1 + y2) // 2
# mid_x = (x1 + x2) // 2
# auto_points = {
#     'LEFT':   (x1 + 10, mid_y),
#     'RIGHT':  (x2 - 10, mid_y),
#     'BOTTOM': (mid_x,   y2 - 10),
#     'TOP':    (mid_x,   y1 + 10),
# }
# print("\n  Auto measurement points:")
# auto_3d = {}
# auto_ok = True
# for name, (px, py) in auto_points.items():
#     p = get_3D_pt(px, py)
#     auto_3d[name] = p
#     if p is not None:
#         print(f"    {name:6s}: pixel=({px},{py})  depth={p[2]*100:.0f} cm")
#     else:
#         print(f"    {name:6s}: pixel=({px},{py})  FAILED (no real disparity nearby)")
#         auto_ok = False

# if auto_ok:
#     auto_width  = float(np.linalg.norm(auto_3d['LEFT']   - auto_3d['RIGHT']))  * 100
#     auto_height = float(np.linalg.norm(auto_3d['BOTTOM'] - auto_3d['TOP']))    * 100
#     print(f"\n  AUTO results:")
#     print(f"    WIDTH  = {auto_width:.1f} cm  (true {TRUE_WIDTH_CM:.1f}, err {abs(auto_width-TRUE_WIDTH_CM):.1f})")
#     print(f"    HEIGHT = {auto_height:.1f} cm  (true {TRUE_HEIGHT_CM:.1f}, err {abs(auto_height-TRUE_HEIGHT_CM):.1f})")

# # ---------- overview figure -------------------------------------------------
# fig, axes = plt.subplots(2, 2, figsize=(16, 10))

# img_with_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(img_with_box, (x1, y1), (x2, y2), (0, 255, 0), 3)
# cv2.putText(img_with_box, f"{detected_class} {detected_conf:.0%}",
#             (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
# for name, (px, py) in auto_points.items():
#     color = (255, 0, 0) if name in ['LEFT', 'RIGHT'] else (0, 255, 0)
#     cv2.circle(img_with_box, (px, py), 8, color, -1)
#     cv2.circle(img_with_box, (px, py), 8, (255,255,255), 2)
# cv2.line(img_with_box, auto_points['LEFT'],   auto_points['RIGHT'],  (255, 0, 0), 2)
# cv2.line(img_with_box, auto_points['BOTTOM'], auto_points['TOP'],    (0, 255, 0), 2)
# axes[0][0].imshow(img_with_box)
# axes[0][0].set_title(f"YOLO: {detected_class}\nRed=WIDTH  Green=HEIGHT")

# dv = disparity.copy(); dv[disparity <= 0] = 0
# axes[0][1].imshow(dv, cmap='jet')
# axes[0][1].set_title("Disparity")

# ds  = depth_map_cm.copy(); ds[ds <= 0] = np.nan
# im3 = axes[1][0].imshow(ds, cmap='jet_r',
#                          vmin=max(10, obj_depth-50), vmax=obj_depth+80)
# axes[1][0].set_title(f"Depth (cm) — object ~{obj_depth:.0f} cm")
# plt.colorbar(im3, ax=axes[1][0])

# mi  = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# dk  = (mi * 0.3).astype(np.uint8)
# hl  = np.where(object_mask[:, :, np.newaxis], mi, dk)
# cv2.rectangle(hl, (x1, y1), (x2, y2), (0, 255, 0), 2)
# axes[1][1].imshow(hl)
# axes[1][1].set_title("Object region")

# plt.suptitle(f"{detected_class} at ~{obj_depth:.0f} cm", fontsize=14)
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=150)
# plt.show()

# # ---------- auto or manual --------------------------------------------------
# use_auto = False
# if auto_ok:
#     choice   = input("  Use AUTO measurement? (y/n, n=click manually): ").strip().lower()
#     use_auto = (choice == 'y')

# if use_auto:
#     width_cm, height_cm = auto_width, auto_height
#     p1, p2 = auto_3d['LEFT'],   auto_3d['RIGHT']
#     p3, p4 = auto_3d['BOTTOM'], auto_3d['TOP']
# else:
#     print("\n  Click 4 points INSIDE the green box: 1.LEFT 2.RIGHT 3.BOTTOM 4.TOP")

#     def on_move(event):
#         if event.inaxes == ax_click and event.xdata is not None:
#             x, y = int(event.xdata), int(event.ydata)
#             if 0 <= y < depth_map_cm.shape[0] and 0 <= x < depth_map_cm.shape[1]:
#                 d      = depth_map_cm[y, x]
#                 inside = x1 <= x <= x2 and y1 <= y <= y2
#                 real   = real_disp_mask[y, x]
#                 ax_click.set_xlabel(
#                     (f"[{x},{y}] depth={d:.0f}cm "
#                      f"{'INSIDE' if inside else 'OUTSIDE!'} "
#                      f"{'real' if real else 'inpainted'}") if d > 0
#                     else f"[{x},{y}] NO DEPTH")
#                 event.canvas.draw_idle()

#     fig, (ax_click, ax_ref) = plt.subplots(1, 2, figsize=(18, 9))
#     click_img     = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
#     dark_img      = (click_img * 0.3).astype(np.uint8)
#     click_display = np.where(object_mask[:, :, np.newaxis], click_img, dark_img)
#     cv2.rectangle(click_display, (x1, y1), (x2, y2), (0, 255, 0), 3)
#     ax_click.imshow(click_display)
#     ax_click.set_title("Click 4: 1.LEFT 2.RIGHT 3.BOTTOM 4.TOP")
#     ds2 = depth_map_cm.copy(); ds2[ds2 <= 0] = np.nan
#     ax_ref.imshow(ds2, cmap='jet_r',
#                   vmin=max(10, obj_depth-50), vmax=obj_depth+80)
#     ax_ref.set_title(f"Depth (cm) ~{obj_depth:.0f} cm")
#     fig.canvas.mpl_connect('motion_notify_event', on_move)
#     plt.tight_layout()
#     clicks = plt.ginput(4, timeout=0)
#     plt.close()
#     if len(clicks) < 4:
#         print("  Need 4 clicks!"); raise SystemExit
#     points, labels = [], ["1.LEFT", "2.RIGHT", "3.BOTTOM", "4.TOP"]
#     for pt, lbl in zip(clicks, labels):
#         p = get_3D_pt(int(pt[0]), int(pt[1]))
#         points.append(p)
#         status = f"depth={p[2]*100:.0f}cm" if p is not None else "FAILED"
#         print(f"  {lbl}: {status}")
#     if any(p is None for p in points):
#         print("  Some points failed — try clicking areas with real disparity."); raise SystemExit
#     p1, p2, p3, p4 = points
#     width_cm  = float(np.linalg.norm(p1 - p2)) * 100
#     height_cm = float(np.linalg.norm(p3 - p4)) * 100

# # ---------- results ----------------------------------------------------------
# err_w  = abs(width_cm  - TRUE_WIDTH_CM)
# err_h  = abs(height_cm - TRUE_HEIGHT_CM)
# depths = [p[2]*100 for p in [p1, p2, p3, p4]]
# d_range = max(depths) - min(depths)

# print(f"\n  {'=' * 55}")
# print(f"  RESULTS {'(AUTO)' if use_auto else '(MANUAL)'}")
# print(f"  {'=' * 55}")
# print(f"  Detection:    {detected_class} ({detected_conf:.0%})")
# print(f"  Object depth: {obj_depth:.0f} cm   depth spread: {d_range:.0f} cm")
# print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
# print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
# print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
# print(f"  {'PASS' if err_w <= 5.0 and err_h <= 5.0 else 'Needs improvement'}")
# print(f"  {'=' * 55}")

# result_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(result_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
# cv2.putText(result_img, f"WIDTH = {width_cm:.1f}cm",  (x1, y2 + 30),
#             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
# cv2.putText(result_img, f"HEIGHT = {height_cm:.1f}cm", (x2 + 10, mid_y),
#             cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
# fig, ax = plt.subplots(figsize=(14, 9))
# ax.imshow(result_img)
# ax.set_title(f"{detected_class} | W={width_cm:.1f}cm | H={height_cm:.1f}cm")
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=150)
# plt.show()

# with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
#     json.dump({
#         'width_cm':           round(float(width_cm),  1),
#         'height_cm':          round(float(height_cm), 1),
#         'true_width_cm':      float(TRUE_WIDTH_CM),
#         'true_height_cm':     float(TRUE_HEIGHT_CM),
#         'error_width_cm':     round(float(err_w), 1),
#         'error_height_cm':    round(float(err_h), 1),
#         'baseline_cm':        round(float(baseline * 100), 2),
#         'focal_length_px':    round(float(f_from_Q), 1),
#         'detected_depth_cm':  round(float(obj_depth), 1),
#         'detected_class':     detected_class,
#         'detected_confidence': round(float(detected_conf), 3),
#         'yolo_box':           [int(x1), int(y1), int(x2), int(y2)],
#         'method':             'auto' if use_auto else 'manual',
#         'capture_resolution': [CAP_W, CAP_H],
#     }, f, indent=2)
# print(f"\n  Saved: output/mug_measurements.json\n  DONE!")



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
# print("  STEP 8: YOLO + Stereo Measurement (close-range fix)")
# print("=" * 55)

# PROJECT_ROOT = Path(__file__).resolve().parents[1]

# def stack_h(images, height=None):
#     imgs = []
#     for im in images:
#         imgs.append(cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im)
#     if height is None:
#         height = min(im.shape[0] for im in imgs)
#     out = []
#     for im in imgs:
#         s = height / im.shape[0]
#         out.append(cv2.resize(im, (int(round(im.shape[1] * s)), height)))
#     return cv2.hconcat(out)

# # ---------- YOLO ------------------------------------------------------------
# print("\n  Loading YOLO model...")
# YOLO_MODEL_PATH = str(PROJECT_ROOT / 'my_model' / 'train' / 'weights' / 'best.pt')
# if not os.path.exists(YOLO_MODEL_PATH):
#     print(f"  Custom model not found, using YOLOv8n")
#     model = YOLO('yolov8n.pt')
#     TARGET_CLASSES = ['bottle', 'cup']
# else:
#     model = YOLO(YOLO_MODEL_PATH)
#     TARGET_CLASSES = None
#     print(f"  Custom model loaded: {YOLO_MODEL_PATH}")
# print("  YOLO ready!")

# # ---------- ground truth ----------------------------------------------------
# TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
# TRUE_WIDTH_CM  = float(input("  Object WIDTH  (ruler, cm): "))

# os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
# with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
#     json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# # ---------- calibration -----------------------------------------------------
# with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
#     config = json.load(f)
# LEFT_ID  = config['left_cam_id']
# RIGHT_ID = config['right_cam_id']

# data     = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
# Q        = data['Q']
# map1_l, map2_l = data['map1_left'],  data['map2_left']
# map1_r, map2_r = data['map1_right'], data['map2_right']
# baseline = float(data['baseline'][0])          # metres
# CAP_W, CAP_H = (int(v) for v in data['image_size'])

# # Q[2][3] is focal length (positive in this calibration's convention).
# # Q[3][2] = 1/baseline. Cross-check both.
# f_px        = abs(float(Q[2][3]))
# q32         = float(Q[3][2])
# baseline_q  = 1.0 / q32 if abs(q32) > 1e-9 else baseline
# # Use Q[3][2]-derived baseline as ground truth (it's what reprojectImageTo3D uses)
# print(f"\n  Q matrix:")
# print(Q)
# print(f"\n  focal (Q[2][3])       = {f_px:.2f} px")
# print(f"  Q[3][2]               = {q32:.6f}  → baseline = {baseline_q*100:.2f} cm")
# print(f"  baseline (calib file) = {baseline*100:.2f} cm")

# # Predicted disparity at common distances (sanity check)
# print(f"\n  Expected disparity at distance:")
# for dist_cm in [30, 50, 70, 100, 150]:
#     exp_d = f_px * (baseline_q * 100) / dist_cm
#     print(f"    {dist_cm:4d} cm → disp ≈ {exp_d:.1f} px")

# print(f"\n  Calibrated resolution: {CAP_W}x{CAP_H}")

# # ---------- camera open -----------------------------------------------------
# print(f"\n  Place object ~30-80 cm from cameras.")
# print(f"  Wait for STABLE + DETECTED, then press SPACE.")

# cap_l = cv2.VideoCapture(LEFT_ID,  cv2.CAP_DSHOW)
# cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
# for cap in (cap_l, cap_r):
#     cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAP_W)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

# aw = int(cap_l.get(cv2.CAP_PROP_FRAME_WIDTH))
# ah = int(cap_l.get(cv2.CAP_PROP_FRAME_HEIGHT))
# if (aw, ah) != (CAP_W, CAP_H):
#     print(f"  WARNING: camera {aw}x{ah} != calibration {CAP_W}x{CAP_H}")
# else:
#     print(f"  OK: {CAP_W}x{CAP_H}")

# time.sleep(2)
# for _ in range(20):
#     cap_l.read(); cap_r.read()

# blur_history  = []
# STABLE_FRAMES = 30
# frame_l = frame_r = None
# detected_box = detected_class = detected_conf = None
# yolo_interval = 5
# frame_count   = 0

# # Live preview BM — tuned for close range
# bm_live = cv2.StereoBM_create(numDisparities=128, blockSize=21)
# bm_live.setMinDisparity(0)
# depth_preview = None
# depth_interval = 10

# while True:
#     ret_l, fl = cap_l.read()
#     ret_r, fr = cap_r.read()
#     if not ret_l or not ret_r:
#         continue
#     frame_count += 1

#     gray_l   = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
#     blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
#     blur_history.append(blur_val)
#     if len(blur_history) > STABLE_FRAMES:
#         blur_history.pop(0)

#     is_stable = False
#     if len(blur_history) >= STABLE_FRAMES:
#         cv_val    = np.std(blur_history) / max(np.mean(blur_history), 1) * 100
#         is_stable = cv_val < 5

#     if frame_count % yolo_interval == 0:
#         results      = model(fl, verbose=False, conf=0.3)
#         detected_box = None
#         best_conf    = 0
#         for result in results:
#             for box in result.boxes:
#                 cls_id   = int(box.cls[0])
#                 cls_name = model.names[cls_id]
#                 conf     = float(box.conf[0])
#                 if TARGET_CLASSES is not None and cls_name not in TARGET_CLASSES:
#                     continue
#                 if conf > best_conf:
#                     best_conf = conf
#                     x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
#                     detected_box   = (x1, y1, x2, y2)
#                     detected_class = cls_name
#                     detected_conf  = conf

#     if frame_count % depth_interval == 0:
#         lrect_live = cv2.remap(fl, map1_l, map2_l, cv2.INTER_LINEAR)
#         rrect_live = cv2.remap(fr, map1_r, map2_r, cv2.INTER_LINEAR)
#         lg_live    = cv2.cvtColor(lrect_live, cv2.COLOR_BGR2GRAY)
#         rg_live    = cv2.cvtColor(rrect_live, cv2.COLOR_BGR2GRAY)
#         disp_live  = bm_live.compute(lg_live, rg_live).astype(np.float32) / 16.0
#         valid_live = disp_live > 1
#         depth_live = np.zeros_like(disp_live)
#         depth_live[valid_live] = f_px * (baseline_q * 100) / disp_live[valid_live]
#         d_vis  = np.clip(depth_live, 10, 200)
#         d_norm = ((d_vis - 10) / 190 * 255).astype(np.uint8)
#         depth_preview = cv2.applyColorMap(d_norm, cv2.COLORMAP_JET)
#         depth_preview[~valid_live] = 0

#     show_l = fl.copy()
#     show_r = fr.copy()
#     h      = fl.shape[0]

#     if detected_box is not None:
#         x1, y1, x2, y2 = detected_box
#         cv2.rectangle(show_l, (x1, y1), (x2, y2), (0, 255, 0), 3)
#         cv2.putText(show_l, f"{detected_class} {detected_conf:.0%}",
#                     (x1, max(y1-10,20)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
#     else:
#         cv2.putText(show_l, "NO OBJECT DETECTED", (10, 60),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)

#     status_color = (0,255,0) if (is_stable and detected_box is not None) else (0,0,255)
#     status_text  = ("READY! Press SPACE" if (is_stable and detected_box is not None)
#                     else "FOCUSING..." if not is_stable
#                     else "Move object into view")
#     cv2.putText(show_l, status_text, (10, h-20),
#                 cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
#     cv2.putText(show_l, "LEFT",  (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
#     cv2.putText(show_r, "RIGHT", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

#     panels = [show_l, show_r]
#     if depth_preview is not None:
#         dp = depth_preview.copy()
#         cv2.putText(dp, "DEPTH", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)
#         if detected_box is not None:
#             cv2.rectangle(dp, (detected_box[0],detected_box[1]),
#                           (detected_box[2],detected_box[3]), (0,255,0), 2)
#         panels.append(dp)

#     combined = stack_h(panels)
#     if combined.shape[1] > 1400:
#         sc       = 1400 / combined.shape[1]
#         combined = cv2.resize(combined, None, fx=sc, fy=sc)

#     cv2.imshow("YOLO + Stereo - SPACE/Q", combined)
#     key = cv2.waitKey(1) & 0xFF
#     if key == ord(' '):
#         if is_stable and detected_box is not None:
#             frame_l = fl.copy(); frame_r = fr.copy()
#             print(f"  Captured! {detected_class} ({detected_conf:.0%})  box={detected_box}")
#             break
#         elif detected_box is None:
#             print("  No object detected.")
#         else:
#             print("  Not stable yet.")
#     elif key == ord('q'):
#         break

# cap_l.release(); cap_r.release()
# cv2.destroyAllWindows()

# if frame_l is None or detected_box is None:
#     print("  No capture!"); raise SystemExit

# stereo_dir = PROJECT_ROOT / 'stereo_pair'
# os.makedirs(str(stereo_dir), exist_ok=True)
# cv2.imwrite(str(stereo_dir / 'mug_left.png'),  frame_l)
# cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# # ---------- rectify ---------------------------------------------------------
# print("\n  Processing...")
# left_rect  = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
# right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
# lg = cv2.cvtColor(left_rect,  cv2.COLOR_BGR2GRAY)
# rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# # Save rectified pair for debugging
# cv2.imwrite(str(stereo_dir / 'rect_left.png'),  left_rect)
# cv2.imwrite(str(stereo_dir / 'rect_right.png'), right_rect)

# # Re-detect on rectified frame
# print("  Re-detecting on rectified frame...")
# _best_conf_r = 0
# for _res in model(left_rect, verbose=False, conf=0.2):
#     for _box in _res.boxes:
#         _cls_id   = int(_box.cls[0])
#         _cls_name = model.names[_cls_id]
#         _conf     = float(_box.conf[0])
#         if TARGET_CLASSES is not None and _cls_name not in TARGET_CLASSES:
#             continue
#         if _conf > _best_conf_r:
#             _best_conf_r = _conf
#             _xr1, _yr1, _xr2, _yr2 = _box.xyxy[0].cpu().numpy().astype(int)
#             detected_box   = (_xr1, _yr1, _xr2, _yr2)
#             detected_class = _cls_name
#             detected_conf  = _conf
# if _best_conf_r > 0:
#     print(f"  Re-detected: {detected_class} ({detected_conf:.0%})  box {detected_box}")
# else:
#     print("  WARNING: using live box (may be misaligned).")

# x1, y1, x2, y2 = detected_box
# h_img, w_img = left_rect.shape[:2]
# x1 = max(0, min(x1, w_img-1)); y1 = max(0, min(y1, h_img-1))
# x2 = max(0, min(x2, w_img-1)); y2 = max(0, min(y2, h_img-1))

# # ---------- compute expected disparity range from box ----------------------
# # Use the pixel width of the bounding box as a first-pass depth estimate.
# # Real depth ≈ f * real_width / pixel_width  (pinhole approx)
# box_px_width  = x2 - x1
# box_px_height = y2 - y1
# # Rough depth estimate from known object size
# est_depth_from_width  = f_px * (TRUE_WIDTH_CM  / 100.0) / box_px_width   * 100  # cm
# est_depth_from_height = f_px * (TRUE_HEIGHT_CM / 100.0) / box_px_height  * 100  # cm
# est_depth_cm = (est_depth_from_width + est_depth_from_height) / 2.0
# exp_disp = f_px * (baseline_q * 100) / est_depth_cm  # expected disparity in pixels

# print(f"\n  Box size: {box_px_width}x{box_px_height} px")
# print(f"  Estimated object depth from box size: {est_depth_cm:.0f} cm")
# print(f"  Expected disparity at that depth:     {exp_disp:.1f} px")

# # ---------- SGBM — parameters tuned to actual expected disparity range ------
# # numDisparities must be a multiple of 16 and > exp_disp.
# # minDisparity: set slightly below expected so we don't miss it.
# min_disp  = max(0, int(exp_disp * 0.5 // 16) * 16)
# num_disp  = int(np.ceil((exp_disp * 1.5 - min_disp) / 16)) * 16
# num_disp  = max(num_disp, 64)   # at least 64
# print(f"  SGBM minDisparity={min_disp}  numDisparities={num_disp}")

# print("  Trying stereo settings...")
# configs = [
#     {"name": "Fine",    "block":  5, "uniq": 5, "spWin": 100, "spRange": 2},
#     {"name": "Medium",  "block":  9, "uniq": 3, "spWin": 200, "spRange": 2},
#     {"name": "Coarse",  "block": 15, "uniq": 1, "spWin": 300, "spRange": 4},
# ]

# best_disparity = None
# best_valid_box = 0
# best_name      = ""

# for cfg in configs:
#     b  = cfg["block"]
#     st = cv2.StereoSGBM_create(
#         minDisparity=min_disp,
#         numDisparities=num_disp,
#         blockSize=b,
#         P1=8 * 3 * b**2,
#         P2=32 * 3 * b**2,
#         disp12MaxDiff=1,
#         uniquenessRatio=cfg["uniq"],
#         speckleWindowSize=cfg["spWin"],
#         speckleRange=cfg["spRange"],
#         preFilterCap=63,
#         mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
#     try:
#         st_R  = cv2.ximgproc.createRightMatcher(st)
#         wls   = cv2.ximgproc.createDisparityWLSFilter(st)
#         wls.setLambda(8000); wls.setSigmaColor(1.5)
#         dL    = st.compute(lg, rg)
#         dR    = st_R.compute(rg, lg)
#         disp_t = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
#     except Exception:
#         disp_t = st.compute(lg, rg).astype(np.float32) / 16.0

#     # Score by valid pixels INSIDE the bounding box
#     box_region = disp_t[y1:y2, x1:x2]
#     vc_box = (box_region > min_disp + 1).sum()
#     vc_all = (disp_t > min_disp + 1).sum()
#     print(f"    {cfg['name']:8s}: valid_all={vc_all/disp_t.size*100:.1f}%  "
#           f"valid_box={vc_box/(box_region.size+1)*100:.1f}%")
#     if vc_box > best_valid_box:
#         best_valid_box = vc_box
#         best_disparity = disp_t.copy()
#         best_name      = cfg["name"]

# disparity = best_disparity
# print(f"  Selected: {best_name}")

# # Track real SGBM pixels BEFORE inpainting
# real_disp_mask = (disparity > min_disp + 1).copy()
# print(f"  Real disparity pixels in box: "
#       f"{real_disp_mask[y1:y2,x1:x2].sum()} / {(y2-y1)*(x2-x1)}")

# # Inpaint only if coverage is reasonable
# valid_d = disparity[real_disp_mask]
# if len(valid_d) > disparity.size * 0.05:
#     d_min, d_max = valid_d.min(), valid_d.max()
#     disp_norm = np.zeros_like(disparity, dtype=np.uint8)
#     disp_norm[real_disp_mask] = (
#         (disparity[real_disp_mask] - d_min) / max(d_max - d_min, 1) * 255
#     ).astype(np.uint8)
#     filled = cv2.inpaint(disp_norm, (~real_disp_mask).astype(np.uint8), 15, cv2.INPAINT_TELEA)
#     disp_filled = filled.astype(np.float32) / 255.0 * (d_max - d_min) + d_min
#     disparity_final = disparity.copy()
#     disparity_final[~real_disp_mask] = disp_filled[~real_disp_mask]
#     disparity = disparity_final
#     print(f"  After inpaint: {(real_disp_mask).sum()/real_disp_mask.size*100:.1f}% real pixels kept")
# else:
#     print("  WARNING: very few valid disparity pixels — results may be unreliable.")

# points_3D = cv2.reprojectImageTo3D(disparity, Q)

# # ---------- depth map (cm) — real pixels only --------------------------------
# depth_map_cm = np.zeros_like(disparity)
# vm = real_disp_mask & (disparity > min_disp + 1)
# depth_map_cm[vm] = f_px * (baseline_q * 100) / disparity[vm]

# # Clamp to physically reasonable range
# depth_map_cm[(depth_map_cm < 5) | (depth_map_cm > 1000)] = 0

# print(f"\n  === DEPTH SANITY ===")
# print(f"  focal={f_px:.1f}px  baseline={baseline_q*100:.2f}cm")
# valid_cm = depth_map_cm[depth_map_cm > 0]
# if len(valid_cm):
#     print(f"  depth range  : {valid_cm.min():.0f} – {valid_cm.max():.0f} cm")
#     print(f"  median depth : {np.median(valid_cm):.0f} cm")
#     print(f"  estimated    : {est_depth_cm:.0f} cm  (from box pixel size)")
# else:
#     print("  ERROR: no valid depth pixels!")

# # ---------- object depth from YOLO box ---------------------------------------
# print(f"\n  YOLO box: ({x1},{y1}) to ({x2},{y2})  size {x2-x1}x{y2-y1}px")
# box_depths = depth_map_cm[y1:y2, x1:x2]
# box_valid  = box_depths[(box_depths > 5) & (box_depths < 1000)]

# if len(box_valid) > 10:
#     obj_depth = float(np.median(box_valid))
#     print(f"  Object depth (stereo): {obj_depth:.0f} cm")
# else:
#     # Fall back to pinhole estimate when stereo fails
#     obj_depth = est_depth_cm
#     print(f"  Stereo depth unreliable — using pinhole estimate: {obj_depth:.0f} cm")

# depth_tol   = obj_depth * 0.35
# object_mask = (
#     np.zeros((h_img, w_img), dtype=bool) |
#     (depth_map_cm[0:h_img, 0:w_img] > (obj_depth - depth_tol)) &
#     (depth_map_cm[0:h_img, 0:w_img] < (obj_depth + depth_tol)) &
#     (depth_map_cm[0:h_img, 0:w_img] > 0)
# )
# yolo_mask = np.zeros((h_img, w_img), dtype=bool)
# yolo_mask[y1:y2, x1:x2] = True
# object_mask = object_mask & yolo_mask
# if object_mask.sum() < 500:
#     object_mask = yolo_mask
# print(f"  Object pixels: {object_mask.sum()}")

# # ---------- 3-D point extraction (real pixels only) -------------------------
# def get_3D_pt(x, y, window=21):
#     """Median 3-D point in window, real SGBM pixels only, falling back to
#     pinhole projection if stereo is sparse."""
#     hh, ww  = points_3D.shape[:2]
#     half    = window // 2
#     sy, ey  = max(0, y-half), min(hh, y+half+1)
#     sx, ex  = max(0, x-half), min(ww, x+half+1)
#     p3d     = points_3D[sy:ey, sx:ex]
#     p_real  = real_disp_mask[sy:ey, sx:ex]
#     ok = (p_real
#           & np.isfinite(p3d[:,:,2])
#           & (p3d[:,:,2] > 0.01)
#           & (p3d[:,:,2] < 20))
#     if ok.sum() >= 4:
#         return np.array([np.median(p3d[ok, i]) for i in range(3)])

#     # Pinhole fallback: use estimated depth and camera intrinsics from Q
#     # Q[0][3] = -cx,  Q[1][3] = -cy,  Q[2][3] = f
#     cx = -float(Q[0][3])
#     cy = -float(Q[1][3])
#     Z  = obj_depth / 100.0  # metres
#     X  = (x - cx) * Z / f_px
#     Y  = (y - cy) * Z / f_px
#     return np.array([X, Y, Z])

# # ---------- auto-measurement ------------------------------------------------
# print("\n  --- AUTO-MEASUREMENT ---")
# mid_y = (y1 + y2) // 2
# mid_x = (x1 + x2) // 2

# # Use 15% inset (not fixed 10px) so it scales with box size
# inset_x = max(10, int((x2 - x1) * 0.12))
# inset_y = max(10, int((y2 - y1) * 0.05))

# auto_points = {
#     'LEFT':   (x1 + inset_x, mid_y),
#     'RIGHT':  (x2 - inset_x, mid_y),
#     'TOP':    (mid_x, y1 + inset_y),
#     'BOTTOM': (mid_x, y2 - inset_y),
# }
# print("\n  Measurement points:")
# auto_3d = {}
# for name, (px, py) in auto_points.items():
#     p = get_3D_pt(px, py)
#     auto_3d[name] = p
#     src = "stereo" if (real_disp_mask[py, px] if 0<=py<h_img and 0<=px<w_img else False) else "pinhole"
#     print(f"    {name:6s}: pixel=({px},{py})  depth={p[2]*100:.0f}cm  [{src}]")

# auto_width  = float(np.linalg.norm(auto_3d['LEFT']   - auto_3d['RIGHT']))  * 100
# auto_height = float(np.linalg.norm(auto_3d['TOP']    - auto_3d['BOTTOM'])) * 100

# # Also compute direct pixel-based size using median depth (most robust when stereo is sparse)
# cx_q = -float(Q[0][3])
# cy_q = -float(Q[1][3])
# pixel_width_cm  = (x2 - x1) * obj_depth / f_px
# pixel_height_cm = (y2 - y1) * obj_depth / f_px

# print(f"\n  === MEASUREMENT COMPARISON ===")
# print(f"  Method             WIDTH       HEIGHT")
# print(f"  3-D points     {auto_width:7.1f}cm  {auto_height:7.1f}cm")
# print(f"  Pixel / depth  {pixel_width_cm:7.1f}cm  {pixel_height_cm:7.1f}cm  ← use if 3-D is bad")
# print(f"  True           {TRUE_WIDTH_CM:7.1f}cm  {TRUE_HEIGHT_CM:7.1f}cm")

# # ---------- overview figure --------------------------------------------------
# fig, axes = plt.subplots(2, 3, figsize=(20, 10))

# img_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(img_box, (x1,y1), (x2,y2), (0,255,0), 3)
# for name,(px,py) in auto_points.items():
#     c = (255,0,0) if name in ('LEFT','RIGHT') else (0,200,0)
#     cv2.circle(img_box, (px,py), 8, c, -1)
# cv2.line(img_box, auto_points['LEFT'], auto_points['RIGHT'], (255,0,0), 2)
# cv2.line(img_box, auto_points['TOP'],  auto_points['BOTTOM'],(0,200,0), 2)
# axes[0][0].imshow(img_box)
# axes[0][0].set_title(f"YOLO: {detected_class}\nRed=width  Green=height")

# dv = disparity.copy(); dv[~real_disp_mask] = 0
# axes[0][1].imshow(dv, cmap='jet')
# axes[0][1].set_title(f"Disparity (real pixels)\nmin_disp={min_disp} num={num_disp}")

# real_vis = real_disp_mask.astype(np.uint8)*255
# cv2.rectangle(real_vis, (x1,y1),(x2,y2),128,2)
# axes[0][2].imshow(real_vis, cmap='gray')
# axes[0][2].set_title(f"Real SGBM mask\n(white=valid, box outlined)")

# ds = depth_map_cm.copy(); ds[ds<=0] = np.nan
# im3 = axes[1][0].imshow(ds, cmap='jet_r',
#                          vmin=max(5, obj_depth-50), vmax=obj_depth+80)
# plt.colorbar(im3, ax=axes[1][0])
# axes[1][0].set_title(f"Depth map (cm)\nobject ~{obj_depth:.0f}cm")

# # Depth histogram inside box
# if len(box_valid):
#     axes[1][1].hist(box_valid, bins=40, color='steelblue')
#     axes[1][1].axvline(obj_depth, color='red', lw=2, label=f'median {obj_depth:.0f}cm')
#     axes[1][1].set_title("Depth distribution inside YOLO box")
#     axes[1][1].set_xlabel("depth (cm)"); axes[1][1].legend()
# else:
#     axes[1][1].text(0.5,0.5,'No valid depth in box',
#                     ha='center',va='center',transform=axes[1][1].transAxes)
#     axes[1][1].set_title("Depth histogram (empty)")

# mi  = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# dk  = (mi * 0.3).astype(np.uint8)
# hl  = np.where(object_mask[:,:,np.newaxis], mi, dk)
# cv2.rectangle(hl,(x1,y1),(x2,y2),(0,255,0),2)
# axes[1][2].imshow(hl)
# axes[1][2].set_title("Object region highlight")

# plt.suptitle(f"{detected_class} | stereo depth ~{obj_depth:.0f}cm | "
#              f"pinhole est ~{est_depth_cm:.0f}cm", fontsize=13)
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=120)
# plt.show()

# # ---------- choose method ---------------------------------------------------
# print("\n  Which width/height to use?")
# print(f"  (a) 3-D stereo points : W={auto_width:.1f}cm  H={auto_height:.1f}cm")
# print(f"  (b) Pixel / depth     : W={pixel_width_cm:.1f}cm  H={pixel_height_cm:.1f}cm")
# print(f"  (m) Manual click")
# choice = input("  Choice (a/b/m): ").strip().lower()

# if choice == 'b':
#     width_cm  = pixel_width_cm
#     height_cm = pixel_height_cm
#     p1 = auto_3d['LEFT'];   p2 = auto_3d['RIGHT']
#     p3 = auto_3d['TOP'];    p4 = auto_3d['BOTTOM']
# elif choice == 'a':
#     width_cm  = auto_width
#     height_cm = auto_height
#     p1 = auto_3d['LEFT'];   p2 = auto_3d['RIGHT']
#     p3 = auto_3d['TOP'];    p4 = auto_3d['BOTTOM']
# else:
#     print("\n  Click 4 points: 1.LEFT 2.RIGHT 3.TOP 4.BOTTOM")

#     def on_move(event):
#         if event.inaxes == ax_click and event.xdata is not None:
#             x,y = int(event.xdata), int(event.ydata)
#             if 0<=y<h_img and 0<=x<w_img:
#                 d    = depth_map_cm[y,x]
#                 real = real_disp_mask[y,x]
#                 ax_click.set_xlabel(
#                     f"[{x},{y}] {d:.0f}cm {'real' if real else 'inpainted'}"
#                     if d>0 else f"[{x},{y}] NO DEPTH")
#                 event.canvas.draw_idle()

#     fig2,(ax_click,ax_ref) = plt.subplots(1,2,figsize=(18,9))
#     click_img = cv2.cvtColor(left_rect,cv2.COLOR_BGR2RGB).copy()
#     dark_img  = (click_img*0.3).astype(np.uint8)
#     click_display = np.where(object_mask[:,:,np.newaxis], click_img, dark_img)
#     cv2.rectangle(click_display,(x1,y1),(x2,y2),(0,255,0),3)
#     ax_click.imshow(click_display)
#     ax_click.set_title("Click 4: 1.LEFT 2.RIGHT 3.TOP 4.BOTTOM")
#     ds2 = depth_map_cm.copy(); ds2[ds2<=0]=np.nan
#     ax_ref.imshow(ds2,cmap='jet_r',vmin=max(5,obj_depth-50),vmax=obj_depth+80)
#     ax_ref.set_title(f"Depth (cm)")
#     fig2.canvas.mpl_connect('motion_notify_event',on_move)
#     plt.tight_layout()
#     clicks = plt.ginput(4,timeout=0)
#     plt.close()
#     if len(clicks)<4:
#         print("  Need 4 clicks!"); raise SystemExit
#     pts = []
#     for pt,lbl in zip(clicks,["LEFT","RIGHT","TOP","BOTTOM"]):
#         p = get_3D_pt(int(pt[0]),int(pt[1]))
#         pts.append(p)
#         print(f"  {lbl}: depth={p[2]*100:.0f}cm")
#     p1,p2,p3,p4 = pts
#     width_cm  = float(np.linalg.norm(p1-p2))*100
#     height_cm = float(np.linalg.norm(p3-p4))*100

# # ---------- results ----------------------------------------------------------
# err_w = abs(width_cm  - TRUE_WIDTH_CM)
# err_h = abs(height_cm - TRUE_HEIGHT_CM)
# depths = [p[2]*100 for p in [p1,p2,p3,p4]]

# print(f"\n  {'='*55}")
# print(f"  FINAL RESULTS")
# print(f"  {'='*55}")
# print(f"  Detection: {detected_class} ({detected_conf:.0%})")
# print(f"  Object depth: {obj_depth:.0f} cm  (pinhole est: {est_depth_cm:.0f} cm)")
# print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
# print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
# print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
# print(f"  {'PASS ✓' if err_w<=2.0 and err_h<=2.0 else 'Needs improvement'}")
# print(f"  {'='*55}")

# result_img = cv2.cvtColor(left_rect,cv2.COLOR_BGR2RGB).copy()
# cv2.rectangle(result_img,(x1,y1),(x2,y2),(0,255,0),2)
# cv2.putText(result_img,f"W={width_cm:.1f}cm",(x1,y2+30),
#             cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,0,0),2)
# cv2.putText(result_img,f"H={height_cm:.1f}cm",(x2+10,mid_y),
#             cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,200,0),2)
# fig3,ax3 = plt.subplots(figsize=(12,8))
# ax3.imshow(result_img)
# ax3.set_title(f"{detected_class} | W={width_cm:.1f}cm | H={height_cm:.1f}cm")
# plt.tight_layout()
# plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=120)
# plt.show()

# with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
#     json.dump({
#         'width_cm':            round(float(width_cm),  1),
#         'height_cm':           round(float(height_cm), 1),
#         'true_width_cm':       float(TRUE_WIDTH_CM),
#         'true_height_cm':      float(TRUE_HEIGHT_CM),
#         'error_width_cm':      round(float(err_w), 1),
#         'error_height_cm':     round(float(err_h), 1),
#         'baseline_cm':         round(float(baseline_q*100), 2),
#         'focal_length_px':     round(float(f_px), 1),
#         'stereo_depth_cm':     round(float(obj_depth), 1),
#         'pinhole_depth_cm':    round(float(est_depth_cm), 1),
#         'detected_class':      detected_class,
#         'detected_confidence': round(float(detected_conf), 3),
#         'yolo_box':            [int(x1),int(y1),int(x2),int(y2)],
#         'sgbm_min_disp':       min_disp,
#         'sgbm_num_disp':       num_disp,
#         'capture_resolution':  [CAP_W, CAP_H],
#     }, f, indent=2)
# print(f"\n  Saved: output/mug_measurements.json\n  DONE!")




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
print("  STEP 8: YOLO + Stereo Measurement (robust depth)")
print("=" * 55)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def stack_h(images, height=None):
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
    model = YOLO('yolov8n.pt')
    TARGET_CLASSES = ['bottle', 'cup']
else:
    model = YOLO(YOLO_MODEL_PATH)
    TARGET_CLASSES = None
    print(f"  Custom model loaded.")
print("  YOLO ready!")

TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
TRUE_WIDTH_CM  = float(input("  Object WIDTH  (ruler, cm): "))

os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)

# ---------- calibration -----------------------------------------------------
with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
    config = json.load(f)
LEFT_ID  = config['left_cam_id']
RIGHT_ID = config['right_cam_id']

data     = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
Q        = data['Q']
map1_l, map2_l = data['map1_left'],  data['map2_left']
map1_r, map2_r = data['map1_right'], data['map2_right']
CAP_W, CAP_H   = (int(v) for v in data['image_size'])

f_px       = abs(float(Q[2][3]))
baseline_m = 1.0 / abs(float(Q[3][2]))   # metres, from Q
baseline_cm = baseline_m * 100.0

print(f"  focal={f_px:.1f}px  baseline={baseline_cm:.2f}cm")

# ---------- camera ----------------------------------------------------------
cap_l = cv2.VideoCapture(LEFT_ID,  cv2.CAP_DSHOW)
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
for cap in (cap_l, cap_r):
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAP_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

print(f"  Resolution: {CAP_W}x{CAP_H}")
print(f"\n  Place object 40-80cm away. Press SPACE when READY.")
time.sleep(2)
for _ in range(20): cap_l.read(); cap_r.read()

blur_history = []
STABLE_FRAMES = 30
frame_l = frame_r = None
detected_box = detected_class = detected_conf = None
frame_count = 0
bm_live = cv2.StereoBM_create(numDisparities=128, blockSize=21)

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r: continue
    frame_count += 1

    gray_l   = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
    blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
    blur_history.append(blur_val)
    if len(blur_history) > STABLE_FRAMES: blur_history.pop(0)
    is_stable = (len(blur_history) >= STABLE_FRAMES and
                 np.std(blur_history) / max(np.mean(blur_history), 1) * 100 < 5)

    if frame_count % 5 == 0:
        results = model(fl, verbose=False, conf=0.3)
        detected_box = None
        best_conf = 0
        for result in results:
            for box in result.boxes:
                cls_id   = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf     = float(box.conf[0])
                if TARGET_CLASSES and cls_name not in TARGET_CLASSES: continue
                if conf > best_conf:
                    best_conf = conf
                    x1,y1,x2,y2 = box.xyxy[0].cpu().numpy().astype(int)
                    detected_box   = (x1,y1,x2,y2)
                    detected_class = cls_name
                    detected_conf  = conf

    show_l = fl.copy()
    h = fl.shape[0]
    if detected_box:
        x1,y1,x2,y2 = detected_box
        cv2.rectangle(show_l,(x1,y1),(x2,y2),(0,255,0),3)
        cv2.putText(show_l,f"{detected_class} {detected_conf:.0%}",
                    (x1,max(y1-10,20)),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)
    status = ("READY! Press SPACE" if is_stable and detected_box else
              "FOCUSING..." if not is_stable else "No object")
    cv2.putText(show_l, status, (10,h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (0,255,0) if (is_stable and detected_box) else (0,0,255), 2)
    cv2.imshow("Stereo - SPACE/Q", stack_h([show_l, fr.copy()]))

    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        if is_stable and detected_box:
            frame_l = fl.copy(); frame_r = fr.copy()
            print(f"  Captured! {detected_class} ({detected_conf:.0%})")
            break
        else:
            print("  Not ready yet.")
    elif key == ord('q'):
        break

cap_l.release(); cap_r.release()
cv2.destroyAllWindows()
if frame_l is None: raise SystemExit("No capture.")

# ---------- rectify ---------------------------------------------------------
left_rect  = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
lg = cv2.cvtColor(left_rect,  cv2.COLOR_BGR2GRAY)
rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

os.makedirs(str(PROJECT_ROOT / 'stereo_pair'), exist_ok=True)
cv2.imwrite(str(PROJECT_ROOT / 'stereo_pair' / 'rect_left.png'),  left_rect)
cv2.imwrite(str(PROJECT_ROOT / 'stereo_pair' / 'rect_right.png'), right_rect)

# Re-detect on rectified
_best = 0
for _res in model(left_rect, verbose=False, conf=0.2):
    for _b in _res.boxes:
        _c = float(_b.conf[0])
        _n = model.names[int(_b.cls[0])]
        if TARGET_CLASSES and _n not in TARGET_CLASSES: continue
        if _c > _best:
            _best = _c
            _xr1,_yr1,_xr2,_yr2 = _b.xyxy[0].cpu().numpy().astype(int)
            detected_box   = (_xr1,_yr1,_xr2,_yr2)
            detected_class = _n
            detected_conf  = _c
if _best == 0:
    print("  WARNING: re-detection failed, using live box.")

h_img, w_img = left_rect.shape[:2]
x1,y1,x2,y2 = detected_box
x1=max(0,min(x1,w_img-1)); y1=max(0,min(y1,h_img-1))
x2=max(0,min(x2,w_img-1)); y2=max(0,min(y2,h_img-1))
print(f"  Box: ({x1},{y1})-({x2},{y2})  size {x2-x1}x{y2-y1}px")

# Pinhole depth estimate from known size
box_w_px = x2 - x1
box_h_px = y2 - y1
est_depth_cm = f_px * ((TRUE_WIDTH_CM/box_w_px + TRUE_HEIGHT_CM/box_h_px) / 2.0)
exp_disp     = f_px * baseline_cm / est_depth_cm
print(f"  Pinhole depth estimate: {est_depth_cm:.0f} cm  (expected disp: {exp_disp:.1f}px)")

# ---------- SGBM with adaptive range ----------------------------------------
min_disp = max(0, int(exp_disp * 0.4 // 16) * 16)
num_disp = int(np.ceil((exp_disp * 1.8 - min_disp) / 16)) * 16
num_disp = max(num_disp, 64)
print(f"  SGBM: minDisp={min_disp}  numDisp={num_disp}")

configs = [
    {"name": "Fine",   "block":  5, "uniq": 5, "spWin": 100, "spRange": 2},
    {"name": "Medium", "block":  9, "uniq": 3, "spWin": 200, "spRange": 2},
    {"name": "Coarse", "block": 15, "uniq": 1, "spWin": 300, "spRange": 4},
]

all_disparities = []
for cfg in configs:
    b  = cfg["block"]
    st = cv2.StereoSGBM_create(
        minDisparity=min_disp, numDisparities=num_disp, blockSize=b,
        P1=8*3*b**2, P2=32*3*b**2,
        disp12MaxDiff=1, uniquenessRatio=cfg["uniq"],
        speckleWindowSize=cfg["spWin"], speckleRange=cfg["spRange"],
        preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
    try:
        st_R = cv2.ximgproc.createRightMatcher(st)
        wls  = cv2.ximgproc.createDisparityWLSFilter(st)
        wls.setLambda(8000); wls.setSigmaColor(1.5)
        dL   = st.compute(lg, rg)
        dR   = st_R.compute(rg, lg)
        disp_t = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
    except Exception:
        disp_t = st.compute(lg, rg).astype(np.float32) / 16.0
    valid_box = (disp_t[y1:y2, x1:x2] > min_disp + 1).sum()
    print(f"    {cfg['name']:8s}: valid_box={valid_box/(box_w_px*box_h_px)*100:.1f}%")
    all_disparities.append((valid_box, disp_t, cfg["name"]))

# Pick best
all_disparities.sort(key=lambda x: x[0], reverse=True)
if all_disparities[0][0] == 0:
    print("  ERROR: no valid disparity in box at all. Check stereo pair images.")
    raise SystemExit
_, disparity, best_name = all_disparities[0]
print(f"  Selected: {best_name}")

# ---------- THE KEY FIX: robust depth using mode of histogram ---------------
# Raw depth from real SGBM pixels only
real_mask = disparity > (min_disp + 1)

raw_depth_cm = np.zeros_like(disparity)
raw_depth_cm[real_mask] = f_px * baseline_cm / disparity[real_mask]
raw_depth_cm[(raw_depth_cm < 5) | (raw_depth_cm > 500)] = 0

# Get depths inside YOLO box, real pixels only
box_depths_all = raw_depth_cm[y1:y2, x1:x2]
box_real       = real_mask[y1:y2, x1:x2]
box_depths     = box_depths_all[box_real & (box_depths_all > 5)]

print(f"\n  Raw box depths: {len(box_depths)} pixels")
if len(box_depths) > 10:
    print(f"  Range: {box_depths.min():.0f}-{box_depths.max():.0f}cm  "
          f"median={np.median(box_depths):.0f}cm  std={box_depths.std():.0f}cm")

# ── ROBUST DEPTH: use histogram mode in a tight window around pinhole estimate
# This rejects outliers from textureless regions that matched wrong features.
# Strategy: find the histogram peak within ±40% of pinhole estimate, then
# use only pixels within ±15% of that peak as the "true" object depth.
lo = est_depth_cm * 0.4
hi = est_depth_cm * 1.8
if len(box_depths) > 20:
    in_range = box_depths[(box_depths >= lo) & (box_depths <= hi)]
    if len(in_range) > 10:
        hist, edges = np.histogram(in_range, bins=60)
        peak_idx    = np.argmax(hist)
        mode_depth  = (edges[peak_idx] + edges[peak_idx+1]) / 2.0
        # Refine: median of pixels near the mode
        near_mode   = box_depths[np.abs(box_depths - mode_depth) < mode_depth * 0.12]
        obj_depth   = float(np.median(near_mode)) if len(near_mode) > 5 else mode_depth
        print(f"  Histogram mode depth: {mode_depth:.0f}cm  "
              f"refined median: {obj_depth:.0f}cm  ({len(near_mode)} pixels)")
    else:
        obj_depth = est_depth_cm
        print(f"  Not enough in-range pixels, using pinhole: {obj_depth:.0f}cm")
else:
    obj_depth = est_depth_cm
    print(f"  Too few depth pixels, using pinhole: {obj_depth:.0f}cm")

print(f"\n  Pinhole estimate : {est_depth_cm:.0f} cm")
print(f"  Stereo depth     : {obj_depth:.0f} cm")
print(f"  Ratio            : {obj_depth/est_depth_cm:.2f}x  "
      f"(should be close to 1.0 if calibration is good)")

# ---------- filter depth map: keep only pixels near obj_depth ---------------
tight_tol  = obj_depth * 0.15   # ±15% — tight band for measurement
loose_tol  = obj_depth * 0.35   # ±35% — for visualization

clean_depth = raw_depth_cm.copy()
clean_depth[np.abs(raw_depth_cm - obj_depth) > tight_tol] = 0
clean_depth[~real_mask] = 0

# Mask inside YOLO box
yolo_mask = np.zeros((h_img, w_img), dtype=bool)
yolo_mask[y1:y2, x1:x2] = True
object_mask = yolo_mask & (clean_depth > 0)
print(f"  Clean object pixels: {object_mask.sum()} / {yolo_mask.sum()}")

if object_mask.sum() < 100:
    print("  Too few clean pixels — loosening tolerance to ±35%")
    clean_depth2 = raw_depth_cm.copy()
    clean_depth2[np.abs(raw_depth_cm - obj_depth) > loose_tol] = 0
    clean_depth2[~real_mask] = 0
    object_mask = yolo_mask & (clean_depth2 > 0)
    print(f"  After loosening: {object_mask.sum()} pixels")
    clean_depth = clean_depth2

# ---------- size from clean pixels directly (most robust method) ------------
# Instead of picking 4 corner points (which can land on bad disparity),
# use the actual extent of clean object pixels in X and Y.
# This is equivalent to finding the object's bounding box in 3D space.

obj_cols = np.where(object_mask.any(axis=0))[0]
obj_rows = np.where(object_mask.any(axis=1))[0]

if len(obj_cols) > 10 and len(obj_rows) > 10:
    # Trim 5% from each side to remove outlier pixels
    trim = 0.05
    col_lo = obj_cols[int(len(obj_cols)*trim)]
    col_hi = obj_cols[int(len(obj_cols)*(1-trim))]
    row_lo = obj_rows[int(len(obj_rows)*trim)]
    row_hi = obj_rows[int(len(obj_rows)*(1-trim))]

    # Physical size from pixel extent + object depth (pinhole formula)
    span_w_px = col_hi - col_lo
    span_h_px = row_hi - row_lo
    direct_width_cm  = span_w_px * obj_depth / f_px
    direct_height_cm = span_h_px * obj_depth / f_px
    print(f"\n  Clean pixel span: {span_w_px}px wide  {span_h_px}px tall")
    print(f"  Direct size: W={direct_width_cm:.1f}cm  H={direct_height_cm:.1f}cm")
else:
    direct_width_cm  = None
    direct_height_cm = None
    col_lo = x1; col_hi = x2; row_lo = y1; row_hi = y2
    print("  Too few clean pixels for direct measurement.")

# ---------- 3D point measurement (corner approach, for comparison) ----------
points_3D = cv2.reprojectImageTo3D(disparity, Q)

def get_3D_pt_clean(px, py, window=25):
    """Median 3D point using ONLY pixels near obj_depth (clean disparity)."""
    hh, ww = h_img, w_img
    half   = window // 2
    sy,ey  = max(0,py-half), min(hh,py+half+1)
    sx,ex  = max(0,px-half), min(ww,px+half+1)
    p3d    = points_3D[sy:ey, sx:ex]
    d_patch = clean_depth[sy:ey, sx:ex]
    ok = (d_patch > 0) & np.isfinite(p3d[:,:,2]) & (p3d[:,:,2] > 0.01) & (p3d[:,:,2] < 15)
    if ok.sum() >= 4:
        return np.array([np.median(p3d[ok,i]) for i in range(3)]), 'stereo'
    # Pinhole fallback
    cx = -float(Q[0][3]); cy = -float(Q[1][3])
    Z  = obj_depth / 100.0
    return np.array([(px-cx)*Z/f_px, (py-cy)*Z/f_px, Z]), 'pinhole'

mid_y = (y1+y2)//2; mid_x = (x1+x2)//2
inset_x = max(15, (x2-x1)//8)
inset_y = max(15, (y2-y1)//10)

corner_points = {
    'LEFT':   (x1+inset_x, mid_y),
    'RIGHT':  (x2-inset_x, mid_y),
    'TOP':    (mid_x, y1+inset_y),
    'BOTTOM': (mid_x, y2-inset_y),
}
print("\n  Corner 3D points:")
p3d_map = {}
for name,(px,py) in corner_points.items():
    p, src = get_3D_pt_clean(px,py)
    p3d_map[name] = p
    print(f"    {name:6s}: ({px},{py}) depth={p[2]*100:.0f}cm [{src}]")

corner_width_cm  = np.linalg.norm(p3d_map['LEFT']  - p3d_map['RIGHT'])  * 100
corner_height_cm = np.linalg.norm(p3d_map['TOP']   - p3d_map['BOTTOM']) * 100

# ---------- final measurement: prefer direct pixel extent -------------------
print(f"\n  ===== MEASUREMENT SUMMARY =====")
print(f"  Method                 WIDTH      HEIGHT")
if direct_width_cm:
    print(f"  [A] Clean pixel extent {direct_width_cm:7.1f}cm {direct_height_cm:7.1f}cm  ← RECOMMENDED")
print(f"  [B] Corner 3D points   {corner_width_cm:7.1f}cm {corner_height_cm:7.1f}cm")
print(f"  [C] Raw box / depth    {box_w_px*obj_depth/f_px:7.1f}cm {box_h_px*obj_depth/f_px:7.1f}cm")
print(f"  True                   {TRUE_WIDTH_CM:7.1f}cm {TRUE_HEIGHT_CM:7.1f}cm")
print(f"  ================================")

choice = input("\n  Use (a) clean extent / (b) 3D corners / (c) raw box [a]: ").strip().lower() or 'a'
if choice == 'b':
    width_cm  = corner_width_cm
    height_cm = corner_height_cm
elif choice == 'c':
    width_cm  = box_w_px * obj_depth / f_px
    height_cm = box_h_px * obj_depth / f_px
else:
    width_cm  = direct_width_cm  if direct_width_cm else corner_width_cm
    height_cm = direct_height_cm if direct_height_cm else corner_height_cm

# ---------- figure ----------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(20, 10))

img_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(img_box,(x1,y1),(x2,y2),(0,255,0),2)
if direct_width_cm:
    cv2.rectangle(img_box,(col_lo,row_lo),(col_hi,row_hi),(0,120,255),2)
    cv2.putText(img_box,"clean extent",(col_lo,row_lo-8),
                cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,120,255),1)
axes[0][0].imshow(img_box)
axes[0][0].set_title(f"Green=YOLO  Orange=clean extent")

raw_vis = disparity.copy(); raw_vis[~real_mask] = 0
axes[0][1].imshow(raw_vis, cmap='jet')
axes[0][1].set_title("Raw disparity (real pixels)")

dm_vis = raw_depth_cm.copy(); dm_vis[dm_vis<=0] = np.nan
im2 = axes[0][2].imshow(dm_vis, cmap='jet_r',
                          vmin=max(5,obj_depth-60), vmax=obj_depth+60)
plt.colorbar(im2,ax=axes[0][2])
axes[0][2].set_title(f"Raw depth map (cm)")

# Histogram of depths in box
if len(box_depths) > 5:
    axes[1][0].hist(box_depths, bins=60, color='steelblue', alpha=0.7, label='all box depths')
    axes[1][0].axvline(est_depth_cm, color='green', lw=2, linestyle='--', label=f'pinhole {est_depth_cm:.0f}cm')
    axes[1][0].axvline(obj_depth,    color='red',   lw=2, label=f'stereo {obj_depth:.0f}cm')
    axes[1][0].set_xlabel("depth (cm)")
    axes[1][0].set_title("Depth histogram inside YOLO box")
    axes[1][0].legend()

clean_vis = clean_depth.copy(); clean_vis[clean_vis<=0] = np.nan
ic = axes[1][1].imshow(clean_vis, cmap='jet_r',
                        vmin=obj_depth*0.85, vmax=obj_depth*1.15)
plt.colorbar(ic, ax=axes[1][1])
axes[1][1].set_title(f"Clean depth (±15% of {obj_depth:.0f}cm)")

hl = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
dark = (hl * 0.3).astype(np.uint8)
hl = np.where(object_mask[:,:,np.newaxis], hl, dark)
cv2.rectangle(hl,(x1,y1),(x2,y2),(0,255,0),2)
if direct_width_cm:
    cv2.rectangle(hl,(col_lo,row_lo),(col_hi,row_hi),(255,100,0),2)
axes[1][2].imshow(hl)
axes[1][2].set_title("Object clean mask")

plt.suptitle(f"{detected_class}  depth={obj_depth:.0f}cm  pinhole={est_depth_cm:.0f}cm", fontsize=13)
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=120)
plt.show()

# ---------- results ---------------------------------------------------------
err_w = abs(width_cm  - TRUE_WIDTH_CM)
err_h = abs(height_cm - TRUE_HEIGHT_CM)
print(f"\n  {'='*55}")
print(f"  FINAL RESULTS")
print(f"  {'='*55}")
print(f"  Detection: {detected_class} ({detected_conf:.0%})")
print(f"  Depth: stereo={obj_depth:.0f}cm  pinhole={est_depth_cm:.0f}cm")
print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
print(f"  {'PASS ✓' if err_w<=2.0 and err_h<=2.0 else 'Needs improvement'}")
print(f"  {'='*55}")

result_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(result_img,(x1,y1),(x2,y2),(0,255,0),2)
cv2.putText(result_img,f"W={width_cm:.1f}cm",(x1,y2+30),
            cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,0,0),2)
cv2.putText(result_img,f"H={height_cm:.1f}cm",(x2+10,mid_y),
            cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,200,0),2)
fig2,ax2 = plt.subplots(figsize=(12,8))
ax2.imshow(result_img)
ax2.set_title(f"W={width_cm:.1f}cm  H={height_cm:.1f}cm  (true: {TRUE_WIDTH_CM}x{TRUE_HEIGHT_CM}cm)")
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=120)
plt.show()

with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
    json.dump({
        'width_cm':           round(float(width_cm),1),
        'height_cm':          round(float(height_cm),1),
        'true_width_cm':      float(TRUE_WIDTH_CM),
        'true_height_cm':     float(TRUE_HEIGHT_CM),
        'error_width_cm':     round(float(err_w),1),
        'error_height_cm':    round(float(err_h),1),
        'stereo_depth_cm':    round(float(obj_depth),1),
        'pinhole_depth_cm':   round(float(est_depth_cm),1),
        'baseline_cm':        round(float(baseline_cm),2),
        'focal_px':           round(float(f_px),1),
        'detected_class':     detected_class,
        'detected_confidence':round(float(detected_conf),3),
        'yolo_box':           [int(x1),int(y1),int(x2),int(y2)],
        'clean_extent_box':   [int(col_lo),int(row_lo),int(col_hi),int(row_hi)],
    }, f, indent=2)
print(f"\n  Saved. DONE!")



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
print("  STEP 8: YOLO + Stereo Measurement (robust depth)")
print("=" * 55)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

def stack_h(images, height=None):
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
    model = YOLO('yolov8n.pt')
    TARGET_CLASSES = ['bottle', 'cup']
else:
    model = YOLO(YOLO_MODEL_PATH)
    TARGET_CLASSES = None
    print(f"  Custom model loaded.")
print("  YOLO ready!")

TRUE_HEIGHT_CM = float(input("\n  Object HEIGHT (ruler, cm): "))
TRUE_WIDTH_CM  = float(input("  Object WIDTH  (ruler, cm): "))

os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)

# ---------- calibration -----------------------------------------------------
with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
    config = json.load(f)
LEFT_ID  = config['left_cam_id']
RIGHT_ID = config['right_cam_id']

data     = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
Q        = data['Q']
map1_l, map2_l = data['map1_left'],  data['map2_left']
map1_r, map2_r = data['map1_right'], data['map2_right']
CAP_W, CAP_H   = (int(v) for v in data['image_size'])

f_px       = abs(float(Q[2][3]))
baseline_m = 1.0 / abs(float(Q[3][2]))   # metres, from Q
baseline_cm = baseline_m * 100.0

print(f"  focal={f_px:.1f}px  baseline={baseline_cm:.2f}cm")

# ---------- camera ----------------------------------------------------------
cap_l = cv2.VideoCapture(LEFT_ID,  cv2.CAP_DSHOW)
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)
for cap in (cap_l, cap_r):
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAP_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAP_H)

print(f"  Resolution: {CAP_W}x{CAP_H}")
print(f"\n  Place object 40-80cm away. Press SPACE when READY.")
time.sleep(2)
for _ in range(20): cap_l.read(); cap_r.read()

blur_history = []
STABLE_FRAMES = 30
frame_l = frame_r = None
detected_box = detected_class = detected_conf = None
frame_count = 0
bm_live = cv2.StereoBM_create(numDisparities=128, blockSize=21)

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r: continue
    frame_count += 1

    gray_l   = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
    blur_val = cv2.Laplacian(gray_l, cv2.CV_64F).var()
    blur_history.append(blur_val)
    if len(blur_history) > STABLE_FRAMES: blur_history.pop(0)
    is_stable = (len(blur_history) >= STABLE_FRAMES and
                 np.std(blur_history) / max(np.mean(blur_history), 1) * 100 < 5)

    if frame_count % 5 == 0:
        results = model(fl, verbose=False, conf=0.3)
        detected_box = None
        best_conf = 0
        for result in results:
            for box in result.boxes:
                cls_id   = int(box.cls[0])
                cls_name = model.names[cls_id]
                conf     = float(box.conf[0])
                if TARGET_CLASSES and cls_name not in TARGET_CLASSES: continue
                if conf > best_conf:
                    best_conf = conf
                    x1,y1,x2,y2 = box.xyxy[0].cpu().numpy().astype(int)
                    detected_box   = (x1,y1,x2,y2)
                    detected_class = cls_name
                    detected_conf  = conf

    show_l = fl.copy()
    h = fl.shape[0]
    if detected_box:
        x1,y1,x2,y2 = detected_box
        cv2.rectangle(show_l,(x1,y1),(x2,y2),(0,255,0),3)
        cv2.putText(show_l,f"{detected_class} {detected_conf:.0%}",
                    (x1,max(y1-10,20)),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,0),2)
    status = ("READY! Press SPACE" if is_stable and detected_box else
              "FOCUSING..." if not is_stable else "No object")
    cv2.putText(show_l, status, (10,h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                (0,255,0) if (is_stable and detected_box) else (0,0,255), 2)
    cv2.imshow("Stereo - SPACE/Q", stack_h([show_l, fr.copy()]))

    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        if is_stable and detected_box:
            frame_l = fl.copy(); frame_r = fr.copy()
            print(f"  Captured! {detected_class} ({detected_conf:.0%})")
            break
        else:
            print("  Not ready yet.")
    elif key == ord('q'):
        break

cap_l.release(); cap_r.release()
cv2.destroyAllWindows()
if frame_l is None: raise SystemExit("No capture.")

# ---------- rectify ---------------------------------------------------------
left_rect  = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
lg = cv2.cvtColor(left_rect,  cv2.COLOR_BGR2GRAY)
rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

os.makedirs(str(PROJECT_ROOT / 'stereo_pair'), exist_ok=True)
cv2.imwrite(str(PROJECT_ROOT / 'stereo_pair' / 'rect_left.png'),  left_rect)
cv2.imwrite(str(PROJECT_ROOT / 'stereo_pair' / 'rect_right.png'), right_rect)

# Re-detect on rectified
_best = 0
for _res in model(left_rect, verbose=False, conf=0.2):
    for _b in _res.boxes:
        _c = float(_b.conf[0])
        _n = model.names[int(_b.cls[0])]
        if TARGET_CLASSES and _n not in TARGET_CLASSES: continue
        if _c > _best:
            _best = _c
            _xr1,_yr1,_xr2,_yr2 = _b.xyxy[0].cpu().numpy().astype(int)
            detected_box   = (_xr1,_yr1,_xr2,_yr2)
            detected_class = _n
            detected_conf  = _c
if _best == 0:
    print("  WARNING: re-detection failed, using live box.")

h_img, w_img = left_rect.shape[:2]
x1,y1,x2,y2 = detected_box
x1=max(0,min(x1,w_img-1)); y1=max(0,min(y1,h_img-1))
x2=max(0,min(x2,w_img-1)); y2=max(0,min(y2,h_img-1))
print(f"  Box: ({x1},{y1})-({x2},{y2})  size {x2-x1}x{y2-y1}px")

# Pinhole depth estimate from known size
box_w_px = x2 - x1
box_h_px = y2 - y1
est_depth_cm = f_px * ((TRUE_WIDTH_CM/box_w_px + TRUE_HEIGHT_CM/box_h_px) / 2.0)
exp_disp     = f_px * baseline_cm / est_depth_cm
print(f"  Pinhole depth estimate: {est_depth_cm:.0f} cm  (expected disp: {exp_disp:.1f}px)")

# ---------- SGBM with adaptive range ----------------------------------------
min_disp = max(0, int(exp_disp * 0.4 // 16) * 16)
num_disp = int(np.ceil((exp_disp * 1.8 - min_disp) / 16)) * 16
num_disp = max(num_disp, 64)
print(f"  SGBM: minDisp={min_disp}  numDisp={num_disp}")

configs = [
    {"name": "Fine",   "block":  5, "uniq": 5, "spWin": 100, "spRange": 2},
    {"name": "Medium", "block":  9, "uniq": 3, "spWin": 200, "spRange": 2},
    {"name": "Coarse", "block": 15, "uniq": 1, "spWin": 300, "spRange": 4},
]

all_disparities = []
for cfg in configs:
    b  = cfg["block"]
    st = cv2.StereoSGBM_create(
        minDisparity=min_disp, numDisparities=num_disp, blockSize=b,
        P1=8*3*b**2, P2=32*3*b**2,
        disp12MaxDiff=1, uniquenessRatio=cfg["uniq"],
        speckleWindowSize=cfg["spWin"], speckleRange=cfg["spRange"],
        preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)
    try:
        st_R = cv2.ximgproc.createRightMatcher(st)
        wls  = cv2.ximgproc.createDisparityWLSFilter(st)
        wls.setLambda(8000); wls.setSigmaColor(1.5)
        dL   = st.compute(lg, rg)
        dR   = st_R.compute(rg, lg)
        disp_t = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
    except Exception:
        disp_t = st.compute(lg, rg).astype(np.float32) / 16.0
    valid_box = (disp_t[y1:y2, x1:x2] > min_disp + 1).sum()
    print(f"    {cfg['name']:8s}: valid_box={valid_box/(box_w_px*box_h_px)*100:.1f}%")
    all_disparities.append((valid_box, disp_t, cfg["name"]))

# Pick best
all_disparities.sort(key=lambda x: x[0], reverse=True)
if all_disparities[0][0] == 0:
    print("  ERROR: no valid disparity in box at all. Check stereo pair images.")
    raise SystemExit
_, disparity, best_name = all_disparities[0]
print(f"  Selected: {best_name}")

# ---------- THE KEY FIX: robust depth using mode of histogram ---------------
# Raw depth from real SGBM pixels only
real_mask = disparity > (min_disp + 1)

raw_depth_cm = np.zeros_like(disparity)
raw_depth_cm[real_mask] = f_px * baseline_cm / disparity[real_mask]
raw_depth_cm[(raw_depth_cm < 5) | (raw_depth_cm > 500)] = 0

# Get depths inside YOLO box, real pixels only
box_depths_all = raw_depth_cm[y1:y2, x1:x2]
box_real       = real_mask[y1:y2, x1:x2]
box_depths     = box_depths_all[box_real & (box_depths_all > 5)]

print(f"\n  Raw box depths: {len(box_depths)} pixels")
if len(box_depths) > 10:
    print(f"  Range: {box_depths.min():.0f}-{box_depths.max():.0f}cm  "
          f"median={np.median(box_depths):.0f}cm  std={box_depths.std():.0f}cm")

# ── ROBUST DEPTH: use histogram mode in a tight window around pinhole estimate
# This rejects outliers from textureless regions that matched wrong features.
# Strategy: find the histogram peak within ±40% of pinhole estimate, then
# use only pixels within ±15% of that peak as the "true" object depth.
lo = est_depth_cm * 0.4
hi = est_depth_cm * 1.8
if len(box_depths) > 20:
    in_range = box_depths[(box_depths >= lo) & (box_depths <= hi)]
    if len(in_range) > 10:
        hist, edges = np.histogram(in_range, bins=60)
        peak_idx    = np.argmax(hist)
        mode_depth  = (edges[peak_idx] + edges[peak_idx+1]) / 2.0
        # Refine: median of pixels near the mode
        near_mode   = box_depths[np.abs(box_depths - mode_depth) < mode_depth * 0.12]
        obj_depth   = float(np.median(near_mode)) if len(near_mode) > 5 else mode_depth
        print(f"  Histogram mode depth: {mode_depth:.0f}cm  "
              f"refined median: {obj_depth:.0f}cm  ({len(near_mode)} pixels)")
    else:
        obj_depth = est_depth_cm
        print(f"  Not enough in-range pixels, using pinhole: {obj_depth:.0f}cm")
else:
    obj_depth = est_depth_cm
    print(f"  Too few depth pixels, using pinhole: {obj_depth:.0f}cm")

print(f"\n  Pinhole estimate : {est_depth_cm:.0f} cm")
print(f"  Stereo depth     : {obj_depth:.0f} cm")
print(f"  Ratio            : {obj_depth/est_depth_cm:.2f}x  "
      f"(should be close to 1.0 if calibration is good)")

# ---------- filter depth map: keep only pixels near obj_depth ---------------
tight_tol  = obj_depth * 0.15   # ±15% — tight band for measurement
loose_tol  = obj_depth * 0.35   # ±35% — for visualization

clean_depth = raw_depth_cm.copy()
clean_depth[np.abs(raw_depth_cm - obj_depth) > tight_tol] = 0
clean_depth[~real_mask] = 0

# Mask inside YOLO box
yolo_mask = np.zeros((h_img, w_img), dtype=bool)
yolo_mask[y1:y2, x1:x2] = True
object_mask = yolo_mask & (clean_depth > 0)
print(f"  Clean object pixels: {object_mask.sum()} / {yolo_mask.sum()}")

if object_mask.sum() < 100:
    print("  Too few clean pixels — loosening tolerance to ±35%")
    clean_depth2 = raw_depth_cm.copy()
    clean_depth2[np.abs(raw_depth_cm - obj_depth) > loose_tol] = 0
    clean_depth2[~real_mask] = 0
    object_mask = yolo_mask & (clean_depth2 > 0)
    print(f"  After loosening: {object_mask.sum()} pixels")
    clean_depth = clean_depth2

# ---------- size from clean pixels directly (most robust method) ------------
# Instead of picking 4 corner points (which can land on bad disparity),
# use the actual extent of clean object pixels in X and Y.
# This is equivalent to finding the object's bounding box in 3D space.

obj_cols = np.where(object_mask.any(axis=0))[0]
obj_rows = np.where(object_mask.any(axis=1))[0]

if len(obj_cols) > 10 and len(obj_rows) > 10:
    # Trim 5% from each side to remove outlier pixels
    trim = 0.05
    col_lo = obj_cols[int(len(obj_cols)*trim)]
    col_hi = obj_cols[int(len(obj_cols)*(1-trim))]
    row_lo = obj_rows[int(len(obj_rows)*trim)]
    row_hi = obj_rows[int(len(obj_rows)*(1-trim))]

    # Physical size from pixel extent + object depth (pinhole formula)
    span_w_px = col_hi - col_lo
    span_h_px = row_hi - row_lo
    direct_width_cm  = span_w_px * obj_depth / f_px
    direct_height_cm = span_h_px * obj_depth / f_px
    print(f"\n  Clean pixel span: {span_w_px}px wide  {span_h_px}px tall")
    print(f"  Direct size: W={direct_width_cm:.1f}cm  H={direct_height_cm:.1f}cm")
else:
    direct_width_cm  = None
    direct_height_cm = None
    col_lo = x1; col_hi = x2; row_lo = y1; row_hi = y2
    print("  Too few clean pixels for direct measurement.")

# ---------- 3D point measurement (corner approach, for comparison) ----------
points_3D = cv2.reprojectImageTo3D(disparity, Q)

def get_3D_pt_clean(px, py, window=25):
    """Median 3D point using ONLY pixels near obj_depth (clean disparity)."""
    hh, ww = h_img, w_img
    half   = window // 2
    sy,ey  = max(0,py-half), min(hh,py+half+1)
    sx,ex  = max(0,px-half), min(ww,px+half+1)
    p3d    = points_3D[sy:ey, sx:ex]
    d_patch = clean_depth[sy:ey, sx:ex]
    ok = (d_patch > 0) & np.isfinite(p3d[:,:,2]) & (p3d[:,:,2] > 0.01) & (p3d[:,:,2] < 15)
    if ok.sum() >= 4:
        return np.array([np.median(p3d[ok,i]) for i in range(3)]), 'stereo'
    # Pinhole fallback
    cx = -float(Q[0][3]); cy = -float(Q[1][3])
    Z  = obj_depth / 100.0
    return np.array([(px-cx)*Z/f_px, (py-cy)*Z/f_px, Z]), 'pinhole'

mid_y = (y1+y2)//2; mid_x = (x1+x2)//2
inset_x = max(15, (x2-x1)//8)
inset_y = max(15, (y2-y1)//10)

corner_points = {
    'LEFT':   (x1+inset_x, mid_y),
    'RIGHT':  (x2-inset_x, mid_y),
    'TOP':    (mid_x, y1+inset_y),
    'BOTTOM': (mid_x, y2-inset_y),
}
print("\n  Corner 3D points:")
p3d_map = {}
for name,(px,py) in corner_points.items():
    p, src = get_3D_pt_clean(px,py)
    p3d_map[name] = p
    print(f"    {name:6s}: ({px},{py}) depth={p[2]*100:.0f}cm [{src}]")

corner_width_cm  = np.linalg.norm(p3d_map['LEFT']  - p3d_map['RIGHT'])  * 100
corner_height_cm = np.linalg.norm(p3d_map['TOP']   - p3d_map['BOTTOM']) * 100

# ---------- final measurement: prefer direct pixel extent -------------------
print(f"\n  ===== MEASUREMENT SUMMARY =====")
print(f"  Method                 WIDTH      HEIGHT")
if direct_width_cm:
    print(f"  [A] Clean pixel extent {direct_width_cm:7.1f}cm {direct_height_cm:7.1f}cm  ← RECOMMENDED")
print(f"  [B] Corner 3D points   {corner_width_cm:7.1f}cm {corner_height_cm:7.1f}cm")
print(f"  [C] Raw box / depth    {box_w_px*obj_depth/f_px:7.1f}cm {box_h_px*obj_depth/f_px:7.1f}cm")
print(f"  True                   {TRUE_WIDTH_CM:7.1f}cm {TRUE_HEIGHT_CM:7.1f}cm")
print(f"  ================================")

choice = input("\n  Use (a) clean extent / (b) 3D corners / (c) raw box [a]: ").strip().lower() or 'a'
if choice == 'b':
    width_cm  = corner_width_cm
    height_cm = corner_height_cm
elif choice == 'c':
    width_cm  = box_w_px * obj_depth / f_px
    height_cm = box_h_px * obj_depth / f_px
else:
    width_cm  = direct_width_cm  if direct_width_cm else corner_width_cm
    height_cm = direct_height_cm if direct_height_cm else corner_height_cm

# ---------- figure ----------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(20, 10))

img_box = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(img_box,(x1,y1),(x2,y2),(0,255,0),2)
if direct_width_cm:
    cv2.rectangle(img_box,(col_lo,row_lo),(col_hi,row_hi),(0,120,255),2)
    cv2.putText(img_box,"clean extent",(col_lo,row_lo-8),
                cv2.FONT_HERSHEY_SIMPLEX,0.5,(0,120,255),1)
axes[0][0].imshow(img_box)
axes[0][0].set_title(f"Green=YOLO  Orange=clean extent")

raw_vis = disparity.copy(); raw_vis[~real_mask] = 0
axes[0][1].imshow(raw_vis, cmap='jet')
axes[0][1].set_title("Raw disparity (real pixels)")

dm_vis = raw_depth_cm.copy(); dm_vis[dm_vis<=0] = np.nan
im2 = axes[0][2].imshow(dm_vis, cmap='jet_r',
                          vmin=max(5,obj_depth-60), vmax=obj_depth+60)
plt.colorbar(im2,ax=axes[0][2])
axes[0][2].set_title(f"Raw depth map (cm)")

# Histogram of depths in box
if len(box_depths) > 5:
    axes[1][0].hist(box_depths, bins=60, color='steelblue', alpha=0.7, label='all box depths')
    axes[1][0].axvline(est_depth_cm, color='green', lw=2, linestyle='--', label=f'pinhole {est_depth_cm:.0f}cm')
    axes[1][0].axvline(obj_depth,    color='red',   lw=2, label=f'stereo {obj_depth:.0f}cm')
    axes[1][0].set_xlabel("depth (cm)")
    axes[1][0].set_title("Depth histogram inside YOLO box")
    axes[1][0].legend()

clean_vis = clean_depth.copy(); clean_vis[clean_vis<=0] = np.nan
ic = axes[1][1].imshow(clean_vis, cmap='jet_r',
                        vmin=obj_depth*0.85, vmax=obj_depth*1.15)
plt.colorbar(ic, ax=axes[1][1])
axes[1][1].set_title(f"Clean depth (±15% of {obj_depth:.0f}cm)")

hl = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
dark = (hl * 0.3).astype(np.uint8)
hl = np.where(object_mask[:,:,np.newaxis], hl, dark)
cv2.rectangle(hl,(x1,y1),(x2,y2),(0,255,0),2)
if direct_width_cm:
    cv2.rectangle(hl,(col_lo,row_lo),(col_hi,row_hi),(255,100,0),2)
axes[1][2].imshow(hl)
axes[1][2].set_title("Object clean mask")

plt.suptitle(f"{detected_class}  depth={obj_depth:.0f}cm  pinhole={est_depth_cm:.0f}cm", fontsize=13)
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=120)
plt.show()

# ---------- results ---------------------------------------------------------
err_w = abs(width_cm  - TRUE_WIDTH_CM)
err_h = abs(height_cm - TRUE_HEIGHT_CM)
print(f"\n  {'='*55}")
print(f"  FINAL RESULTS")
print(f"  {'='*55}")
print(f"  Detection: {detected_class} ({detected_conf:.0%})")
print(f"  Depth: stereo={obj_depth:.0f}cm  pinhole={est_depth_cm:.0f}cm")
print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
print(f"  {'PASS ✓' if err_w<=2.0 and err_h<=2.0 else 'Needs improvement'}")
print(f"  {'='*55}")

result_img = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
cv2.rectangle(result_img,(x1,y1),(x2,y2),(0,255,0),2)
cv2.putText(result_img,f"W={width_cm:.1f}cm",(x1,y2+30),
            cv2.FONT_HERSHEY_SIMPLEX,0.8,(255,0,0),2)
cv2.putText(result_img,f"H={height_cm:.1f}cm",(x2+10,mid_y),
            cv2.FONT_HERSHEY_SIMPLEX,0.8,(0,200,0),2)
fig2,ax2 = plt.subplots(figsize=(12,8))
ax2.imshow(result_img)
ax2.set_title(f"W={width_cm:.1f}cm  H={height_cm:.1f}cm  (true: {TRUE_WIDTH_CM}x{TRUE_HEIGHT_CM}cm)")
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=120)
plt.show()

with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
    json.dump({
        'width_cm':           round(float(width_cm),1),
        'height_cm':          round(float(height_cm),1),
        'true_width_cm':      float(TRUE_WIDTH_CM),
        'true_height_cm':     float(TRUE_HEIGHT_CM),
        'error_width_cm':     round(float(err_w),1),
        'error_height_cm':    round(float(err_h),1),
        'stereo_depth_cm':    round(float(obj_depth),1),
        'pinhole_depth_cm':   round(float(est_depth_cm),1),
        'baseline_cm':        round(float(baseline_cm),2),
        'focal_px':           round(float(f_px),1),
        'detected_class':     detected_class,
        'detected_confidence':round(float(detected_conf),3),
        'yolo_box':           [int(x1),int(y1),int(x2),int(y2)],
        'clean_extent_box':   [int(col_lo),int(row_lo),int(col_hi),int(row_hi)],
    }, f, indent=2)
print(f"\n  Saved. DONE!")


#!/usr/bin/env python3
"""
Stereo YOLO object measurement with robust depth filtering.

Usage:
  python stereo_yolo_measure.py --true-height-cm 10 --true-width-cm 8

Requirements:
  - output/camera_config.json
  - output/stereo_calib.npz
  - ultralytics, opencv-python, numpy, matplotlib
"""

# import argparse
# import json
# import os
# import time
# from pathlib import Path

# import cv2
# import matplotlib
# import numpy as np
# from ultralytics import YOLO

# matplotlib.use("TkAgg")
# import matplotlib.pyplot as plt


# PROJECT_ROOT = Path(__file__).resolve().parent


# def stack_h(images, height=None):
#     out = []
#     converted = [cv2.cvtColor(im, cv2.COLOR_GRAY2BGR) if im.ndim == 2 else im for im in images]
#     if height is None:
#         height = min(im.shape[0] for im in converted)
#     for im in converted:
#         scale = height / im.shape[0]
#         out.append(cv2.resize(im, (int(round(im.shape[1] * scale)), height)))
#     return cv2.hconcat(out)


# def parse_args():
#     parser = argparse.ArgumentParser(description="YOLO + Stereo object measurement")
#     parser.add_argument("--true-height-cm", type=float, required=True)
#     parser.add_argument("--true-width-cm", type=float, required=True)
#     parser.add_argument("--custom-model", type=str, default="my_model/train/weights/best.pt")
#     parser.add_argument("--fallback-model", type=str, default="yolov8n.pt")
#     parser.add_argument("--conf", type=float, default=0.3)
#     parser.add_argument("--stable-frames", type=int, default=30)
#     parser.add_argument("--backend", type=str, default="dshow", choices=["dshow", "default"])
#     parser.add_argument("--target-classes", nargs="*", default=["bottle", "cup"])
#     parser.add_argument(
#         "--measurement-mode",
#         type=str,
#         default="auto",
#         choices=["auto", "manual4"],
#         help="auto = YOLO/depth mask, manual4 = click 4 points (TL,TR,BR,BL)",
#     )
#     return parser.parse_args()


# def load_yolo(project_root: Path, custom_model: str, fallback_model: str, target_classes):
#     model_path = project_root / custom_model
#     if model_path.exists():
#         model = YOLO(str(model_path))
#         classes = None
#         print("Custom YOLO model loaded.")
#     else:
#         model = YOLO(fallback_model)
#         classes = target_classes
#         print(f"Fallback YOLO model loaded: {fallback_model}")
#     return model, classes


# def detect_best_box(model, frame, target_classes, conf):
#     best = {"box": None, "class": None, "conf": 0.0}
#     results = model(frame, verbose=False, conf=conf)
#     for result in results:
#         for box in result.boxes:
#             cls_id = int(box.cls[0])
#             cls_name = model.names[cls_id]
#             score = float(box.conf[0])
#             if target_classes and cls_name not in target_classes:
#                 continue
#             if score > best["conf"]:
#                 x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
#                 best = {"box": (x1, y1, x2, y2), "class": cls_name, "conf": score}
#     return best


# def robust_depth_from_box(raw_depth_cm, real_mask, box, est_depth_cm):
#     x1, y1, x2, y2 = box
#     box_depths = raw_depth_cm[y1:y2, x1:x2]
#     box_real = real_mask[y1:y2, x1:x2]
#     valid = box_depths[box_real & (box_depths > 5)]

#     if len(valid) <= 20:
#         return float(est_depth_cm)

#     lo = est_depth_cm * 0.4
#     hi = est_depth_cm * 1.8
#     in_range = valid[(valid >= lo) & (valid <= hi)]
#     if len(in_range) <= 10:
#         return float(est_depth_cm)

#     hist, edges = np.histogram(in_range, bins=60)
#     peak_idx = int(np.argmax(hist))
#     mode_depth = (edges[peak_idx] + edges[peak_idx + 1]) / 2.0
#     near_mode = valid[np.abs(valid - mode_depth) < mode_depth * 0.12]
#     if len(near_mode) > 5:
#         return float(np.median(near_mode))
#     return float(mode_depth)


# def select_four_points(image_bgr):
#     title = "Click 4 points: TL, TR, BR, BL | r=reset q=cancel ENTER=done"
#     points = []
#     canvas = image_bgr.copy()

#     def _draw():
#         show = canvas.copy()
#         for i, (x, y) in enumerate(points, start=1):
#             cv2.circle(show, (x, y), 5, (0, 255, 255), -1)
#             cv2.putText(show, str(i), (x + 8, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#         cv2.imshow(title, show)

#     def _on_mouse(event, x, y, _flags, _param):
#         if event == cv2.EVENT_LBUTTONDOWN and len(points) < 4:
#             points.append((x, y))
#             _draw()

#     cv2.namedWindow(title)
#     cv2.setMouseCallback(title, _on_mouse)
#     _draw()

#     while True:
#         key = cv2.waitKey(30) & 0xFF
#         if key == ord("r"):
#             points.clear()
#             _draw()
#         elif key in (13, ord(" ")) and len(points) == 4:
#             break
#         elif key == ord("q"):
#             points = []
#             break

#     cv2.destroyWindow(title)
#     return points


# def get_3d_point(points_3d, clean_depth, px, py, Q, f_px, obj_depth, window=21):
#     h_img, w_img = clean_depth.shape[:2]
#     half = window // 2
#     sx, ex = max(0, px - half), min(w_img, px + half + 1)
#     sy, ey = max(0, py - half), min(h_img, py + half + 1)

#     p3d = points_3d[sy:ey, sx:ex]
#     d_patch = clean_depth[sy:ey, sx:ex]
#     ok = (d_patch > 0) & np.isfinite(p3d[:, :, 2]) & (p3d[:, :, 2] > 0.01) & (p3d[:, :, 2] < 15)
#     if ok.sum() >= 4:
#         return np.array([np.median(p3d[ok, i]) for i in range(3)])

#     cx = -float(Q[0][3])
#     cy = -float(Q[1][3])
#     z_m = obj_depth / 100.0
#     return np.array([(px - cx) * z_m / f_px, (py - cy) * z_m / f_px, z_m])


# def main():
#     args = parse_args()

#     print("=" * 55)
#     print("  YOLO + Stereo Measurement (robust depth)")
#     print("=" * 55)

#     model, target_classes = load_yolo(
#         PROJECT_ROOT,
#         args.custom_model,
#         args.fallback_model,
#         args.target_classes,
#     )

#     output_dir = PROJECT_ROOT / "output"
#     output_dir.mkdir(parents=True, exist_ok=True)

#     with open(output_dir / "camera_config.json", "r", encoding="utf-8") as f:
#         config = json.load(f)
#     data = np.load(output_dir / "stereo_calib.npz")

#     left_id = int(config["left_cam_id"])
#     right_id = int(config["right_cam_id"])
#     Q = data["Q"]
#     map1_l, map2_l = data["map1_left"], data["map2_left"]
#     map1_r, map2_r = data["map1_right"], data["map2_right"]
#     cap_w, cap_h = (int(v) for v in data["image_size"])

#     f_px = abs(float(Q[2][3]))
#     baseline_m = 1.0 / abs(float(Q[3][2]))
#     baseline_cm = baseline_m * 100.0
#     print(f"focal={f_px:.1f}px baseline={baseline_cm:.2f}cm")

#     backend = cv2.CAP_DSHOW if args.backend == "dshow" else 0
#     cap_l = cv2.VideoCapture(left_id, backend)
#     cap_r = cv2.VideoCapture(right_id, backend)
#     for cap in (cap_l, cap_r):
#         cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
#         cap.set(cv2.CAP_PROP_FRAME_WIDTH, cap_w)
#         cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cap_h)

#     print(f"Resolution: {cap_w}x{cap_h}")
#     print("Place object 40-80cm away. Press SPACE when ready.")
#     time.sleep(2)
#     for _ in range(20):
#         cap_l.read()
#         cap_r.read()

#     blur_history = []
#     frame_l = frame_r = None
#     detected = {"box": None, "class": None, "conf": 0.0}
#     frame_count = 0

#     while True:
#         ret_l, fl = cap_l.read()
#         ret_r, fr = cap_r.read()
#         if not ret_l or not ret_r:
#             continue

#         frame_count += 1
#         blur_val = cv2.Laplacian(cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
#         blur_history.append(blur_val)
#         if len(blur_history) > args.stable_frames:
#             blur_history.pop(0)

#         is_stable = (
#             len(blur_history) >= args.stable_frames
#             and np.std(blur_history) / max(np.mean(blur_history), 1) * 100 < 5
#         )

#         if frame_count % 5 == 0:
#             detected = detect_best_box(model, fl, target_classes, args.conf)

#         show = fl.copy()
#         if detected["box"]:
#             x1, y1, x2, y2 = detected["box"]
#             cv2.rectangle(show, (x1, y1), (x2, y2), (0, 255, 0), 3)
#             cv2.putText(
#                 show,
#                 f"{detected['class']} {detected['conf']:.0%}",
#                 (x1, max(y1 - 10, 20)),
#                 cv2.FONT_HERSHEY_SIMPLEX,
#                 0.7,
#                 (0, 255, 0),
#                 2,
#             )

#         status = (
#             "READY! Press SPACE"
#             if is_stable and detected["box"]
#             else ("FOCUSING..." if not is_stable else "No object")
#         )
#         cv2.putText(
#             show,
#             status,
#             (10, show.shape[0] - 20),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             0.7,
#             (0, 255, 0) if (is_stable and detected["box"]) else (0, 0, 255),
#             2,
#         )
#         cv2.imshow("Stereo - SPACE/Q", stack_h([show, fr.copy()]))

#         key = cv2.waitKey(1) & 0xFF
#         if key == ord(" ") and is_stable and detected["box"]:
#             frame_l = fl.copy()
#             frame_r = fr.copy()
#             print(f"Captured: {detected['class']} ({detected['conf']:.0%})")
#             break
#         if key == ord("q"):
#             break

#     cap_l.release()
#     cap_r.release()
#     cv2.destroyAllWindows()
#     if frame_l is None:
#         raise SystemExit("No capture.")

#     left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
#     right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)
#     lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
#     rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

#     redetected = detect_best_box(model, left_rect, target_classes, conf=0.2)
#     if redetected["box"]:
#         detected = redetected

#     x1, y1, x2, y2 = detected["box"]
#     h_img, w_img = left_rect.shape[:2]
#     x1, x2 = max(0, min(x1, w_img - 1)), max(0, min(x2, w_img - 1))
#     y1, y2 = max(0, min(y1, h_img - 1)), max(0, min(y2, h_img - 1))

#     box_w_px = max(1, x2 - x1)
#     box_h_px = max(1, y2 - y1)
#     est_depth_cm = f_px * ((args.true_width_cm / box_w_px + args.true_height_cm / box_h_px) / 2.0)
#     exp_disp = f_px * baseline_cm / est_depth_cm

#     min_disp = max(0, int(exp_disp * 0.4 // 16) * 16)
#     num_disp = max(64, int(np.ceil((exp_disp * 1.8 - min_disp) / 16)) * 16)

#     sgbm = cv2.StereoSGBM_create(
#         minDisparity=min_disp,
#         numDisparities=num_disp,
#         blockSize=9,
#         P1=8 * 3 * 9**2,
#         P2=32 * 3 * 9**2,
#         disp12MaxDiff=1,
#         uniquenessRatio=3,
#         speckleWindowSize=200,
#         speckleRange=2,
#         preFilterCap=63,
#         mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
#     )
#     disparity = sgbm.compute(lg, rg).astype(np.float32) / 16.0
#     real_mask = disparity > (min_disp + 1)

#     raw_depth_cm = np.zeros_like(disparity)
#     raw_depth_cm[real_mask] = f_px * baseline_cm / disparity[real_mask]
#     raw_depth_cm[(raw_depth_cm < 5) | (raw_depth_cm > 500)] = 0

#     obj_depth = robust_depth_from_box(raw_depth_cm, real_mask, (x1, y1, x2, y2), est_depth_cm)

#     clean_depth = raw_depth_cm.copy()
#     clean_depth[np.abs(raw_depth_cm - obj_depth) > obj_depth * 0.15] = 0
#     clean_depth[~real_mask] = 0

#     yolo_mask = np.zeros((h_img, w_img), dtype=bool)
#     yolo_mask[y1:y2, x1:x2] = True
#     object_mask = yolo_mask & (clean_depth > 0)

#     obj_cols = np.where(object_mask.any(axis=0))[0]
#     obj_rows = np.where(object_mask.any(axis=1))[0]
#     if len(obj_cols) > 10 and len(obj_rows) > 10:
#         col_lo = obj_cols[int(len(obj_cols) * 0.05)]
#         col_hi = obj_cols[int(len(obj_cols) * 0.95)]
#         row_lo = obj_rows[int(len(obj_rows) * 0.05)]
#         row_hi = obj_rows[int(len(obj_rows) * 0.95)]
#         auto_width_cm = (col_hi - col_lo) * obj_depth / f_px
#         auto_height_cm = (row_hi - row_lo) * obj_depth / f_px
#     else:
#         auto_width_cm = box_w_px * obj_depth / f_px
#         auto_height_cm = box_h_px * obj_depth / f_px

#     width_cm = auto_width_cm
#     height_cm = auto_height_cm
#     manual_points = []
#     manual_width_cm = None
#     manual_height_cm = None

#     if args.measurement_mode == "manual4":
#         print("Manual mode: click 4 points in this order: TL, TR, BR, BL")
#         manual_points = select_four_points(left_rect)
#         if len(manual_points) == 4:
#             points_3d = cv2.reprojectImageTo3D(disparity, Q)
#             p_tl = get_3d_point(points_3d, clean_depth, manual_points[0][0], manual_points[0][1], Q, f_px, obj_depth)
#             p_tr = get_3d_point(points_3d, clean_depth, manual_points[1][0], manual_points[1][1], Q, f_px, obj_depth)
#             p_br = get_3d_point(points_3d, clean_depth, manual_points[2][0], manual_points[2][1], Q, f_px, obj_depth)
#             p_bl = get_3d_point(points_3d, clean_depth, manual_points[3][0], manual_points[3][1], Q, f_px, obj_depth)

#             manual_width_cm = ((np.linalg.norm(p_tl - p_tr) + np.linalg.norm(p_bl - p_br)) / 2.0) * 100.0
#             manual_height_cm = ((np.linalg.norm(p_tl - p_bl) + np.linalg.norm(p_tr - p_br)) / 2.0) * 100.0
#             width_cm = manual_width_cm
#             height_cm = manual_height_cm
#         else:
#             print("Manual mode canceled or incomplete. Falling back to auto measurement.")

#     err_w = abs(width_cm - args.true_width_cm)
#     err_h = abs(height_cm - args.true_height_cm)

#     print("=" * 55)
#     print("FINAL RESULTS")
#     print("=" * 55)
#     print(f"Detection: {detected['class']} ({detected['conf']:.0%})")
#     print(f"Depth: stereo={obj_depth:.0f}cm pinhole={est_depth_cm:.0f}cm")
#     print(f"AUTO  : {auto_width_cm:.1f}cm x {auto_height_cm:.1f}cm")
#     if manual_width_cm is not None and manual_height_cm is not None:
#         print(f"MANUAL: {manual_width_cm:.1f}cm x {manual_height_cm:.1f}cm")
#     print(f"MODE  : {args.measurement_mode}")
#     print(f"WIDTH : {width_cm:.1f}cm (true {args.true_width_cm:.1f}, err {err_w:.1f})")
#     print(f"HEIGHT: {height_cm:.1f}cm (true {args.true_height_cm:.1f}, err {err_h:.1f})")

#     fig, axes = plt.subplots(1, 3, figsize=(18, 6))
#     axes[0].imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
#     axes[0].set_title("Rectified Left")
#     if len(manual_points) == 4:
#         p = np.array(manual_points, dtype=np.int32)
#         axes[0].plot([p[0, 0], p[1, 0]], [p[0, 1], p[1, 1]], "y-", linewidth=2)
#         axes[0].plot([p[1, 0], p[2, 0]], [p[1, 1], p[2, 1]], "y-", linewidth=2)
#         axes[0].plot([p[2, 0], p[3, 0]], [p[2, 1], p[3, 1]], "y-", linewidth=2)
#         axes[0].plot([p[3, 0], p[0, 0]], [p[3, 1], p[0, 1]], "y-", linewidth=2)
#         axes[0].scatter(p[:, 0], p[:, 1], c="yellow", s=24)
#     disp_vis = disparity.copy()
#     disp_vis[~real_mask] = np.nan
#     axes[1].imshow(disp_vis, cmap="jet")
#     axes[1].set_title("Disparity")
#     depth_vis = clean_depth.copy()
#     depth_vis[depth_vis <= 0] = np.nan
#     axes[2].imshow(depth_vis, cmap="jet_r")
#     axes[2].set_title("Clean Depth (cm)")
#     plt.tight_layout()
#     plt.savefig(output_dir / "measurement_debug.png", dpi=120)
#     plt.show()

#     with open(output_dir / "measurement_result.json", "w", encoding="utf-8") as f:
#         json.dump(
#             {
#                 "width_cm": round(float(width_cm), 1),
#                 "height_cm": round(float(height_cm), 1),
#                 "true_width_cm": float(args.true_width_cm),
#                 "true_height_cm": float(args.true_height_cm),
#                 "error_width_cm": round(float(err_w), 1),
#                 "error_height_cm": round(float(err_h), 1),
#                 "stereo_depth_cm": round(float(obj_depth), 1),
#                 "pinhole_depth_cm": round(float(est_depth_cm), 1),
#                 "measurement_mode": args.measurement_mode,
#                 "auto_width_cm": round(float(auto_width_cm), 1),
#                 "auto_height_cm": round(float(auto_height_cm), 1),
#                 "manual_width_cm": round(float(manual_width_cm), 1) if manual_width_cm is not None else None,
#                 "manual_height_cm": round(float(manual_height_cm), 1) if manual_height_cm is not None else None,
#                 "detected_class": detected["class"],
#                 "detected_confidence": round(float(detected["conf"]), 3),
#                 "yolo_box": [int(x1), int(y1), int(x2), int(y2)],
#                 "manual_points": [[int(px), int(py)] for px, py in manual_points],
#             },
#             f,
#             indent=2,
#         )

#     print("Saved output/measurement_result.json and output/measurement_debug.png")


# if __name__ == "__main__":
#     main()
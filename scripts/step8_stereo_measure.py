
# # # import cv2
# # # import numpy as np
# # # import matplotlib
# # # matplotlib.use('TkAgg')
# # # import matplotlib.pyplot as plt
# # # import json
# # # import os
# # # from pathlib import Path

# # # print("═" * 50)
# # # print("  STEP 8: Stereo Measurement ☕")
# # # print("═" * 50)

# # # # ═══════════════════════════════════════

# # # # ═══════════════════════════════════════
# # # TRUE_HEIGHT_CM = float(input("  Mug HEIGHT (using ruler , cm): "))
# # # TRUE_WIDTH_CM = float(input("  Mug WIDTH/DIAMETER (using ruler , cm): "))
# # # # ═══════════════════════════════════════

# # # # Resolve all paths from project root so the script works from any CWD.
# # # PROJECT_ROOT = Path(__file__).resolve().parents[1]
# # # output_dir   = PROJECT_ROOT / 'output'
# # # stereo_dir   = PROJECT_ROOT / 'stereo_pair'

# # # # Save ground truth
# # # os.makedirs(output_dir, exist_ok=True)
# # # with open(output_dir / 'mug_ground_truth.json', 'w') as f:
# # #     json.dump({
# # #         'height_cm': TRUE_HEIGHT_CM,
# # #         'width_cm': TRUE_WIDTH_CM
# # #     }, f, indent=2)

# # # # Load camera config
# # # with open(output_dir / 'camera_config.json', 'r') as f:
# # #     config = json.load(f)
# # # LEFT_ID = config['left_cam_id']
# # # RIGHT_ID = config['right_cam_id']

# # # # Load calibration
# # # data = np.load(str(output_dir / 'stereo_calib.npz'))
# # # Q = data['Q']
# # # map1_l = data['map1_left']
# # # map2_l = data['map2_left']
# # # map1_r = data['map1_right']
# # # map2_r = data['map2_right']
# # # baseline = float(data['baseline'][0])
# # # print(f"\n  ✓ Calibration loaded — Baseline: {baseline*100:.2f} cm")

# # # # ═══════════════════════
# # # # Stereo pair
# # # # ═══════════════════════
# # # print("\n  plsve the mug Mug between 2  camera")

# # # print("  SPACE = Capture,  Q = Quit")

# # # cap_l = cv2.VideoCapture(LEFT_ID)
# # # cap_r = cv2.VideoCapture(RIGHT_ID)
# # # cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# # # cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
# # # cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# # # cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# # # frame_l, frame_r = None, None

# # # while True:
# # #     ret_l, fl = cap_l.read()
# # #     ret_r, fr = cap_r.read()
# # #     if not ret_l or not ret_r:
# # #         break
    
# # #     show = cv2.hconcat([fl, fr])
# # #     cv2.putText(show, "LEFT", (10,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)
# # #     cv2.putText(show, "RIGHT", (650,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,0), 2)
# # #     cv2.putText(show, "SPACE=Capture", (10,470), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 2)
# # #     cv2.imshow("Mug Stereo - SPACE to capture", show)
    
# # #     key = cv2.waitKey(1) & 0xFF
# # #     if key == ord(' '):
# # #         frame_l = fl.copy()
# # #         frame_r = fr.copy()
# # #         print("  ✓ Captured!")
# # #         break
# # #     elif key == ord('q'):
# # #         break

# # # cap_l.release()
# # # cap_r.release()
# # # cv2.destroyAllWindows()

# # # if frame_l is None:
# # #     print("  ❌ Photo ")
# # #     exit()

# # # os.makedirs(stereo_dir, exist_ok=True)
# # # cv2.imwrite(str(stereo_dir / 'mug_left.png'),  frame_l)
# # # cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# # # # ═══════════════════════
# # # # Process
# # # # ═══════════════════════
# # # print("\n  Rectifying...")
# # # left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
# # # right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)

# # # print("  Computing disparity...")
# # # lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
# # # rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# # # block = 5
# # # stereo_L = cv2.StereoSGBM_create(
# # #     minDisparity=0, numDisparities=128, blockSize=block,
# # #     P1=8*3*block**2, P2=32*3*block**2,
# # #     disp12MaxDiff=1, uniquenessRatio=10,
# # #     speckleWindowSize=100, speckleRange=32,
# # #     preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
# # # )
# # # stereo_R = cv2.ximgproc.createRightMatcher(stereo_L)
# # # wls = cv2.ximgproc.createDisparityWLSFilter(stereo_L)
# # # wls.setLambda(8000)
# # # wls.setSigmaColor(1.5)

# # # dL = stereo_L.compute(lg, rg)
# # # dR = stereo_R.compute(rg, lg)
# # # disparity = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0

# # # print("  3D points computing...")
# # # points_3D = cv2.reprojectImageTo3D(disparity, Q)

# # # # Disparity
# # # fig, axes = plt.subplots(1, 2, figsize=(14, 5))
# # # axes[0].imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
# # # axes[0].set_title("Rectified Left")
# # # disp_vis = disparity.copy()
# # # disp_vis[disparity <= 0] = 0
# # # axes[1].imshow(disp_vis, cmap='jet')
# # # axes[1].set_title("Disparity (Depth Map)")
# # # plt.colorbar(axes[1].images[0], ax=axes[1])
# # # plt.tight_layout()
# # # plt.savefig(str(output_dir / 'mug_disparity.png'), dpi=150)
# # # plt.show()

# # # # ═══════════════════════
# # # # 4 points click 
# # # # ═══════════════════════
# # # def get_3D(x, y, window=7):
# # #     h, w = points_3D.shape[:2]
# # #     half = window // 2
# # #     patch = points_3D[max(0,y-half):min(h,y+half+1),
# # #                       max(0,x-half):min(w,x+half+1)]
# # #     ok = np.isfinite(patch[:,:,2]) & (patch[:,:,2] > 0) & (patch[:,:,2] < 10)
# # #     if ok.sum() == 0:
# # #         return None
# # #     return np.array([np.median(patch[ok,i]) for i in range(3)])

# # # print("\n  4 point click :")
# # # print("  ① LEFT edge    ② RIGHT edge   → WIDTH")
# # # print("  ③ BOTTOM        ④ TOP rim     → HEIGHT")

# # # fig, ax = plt.subplots(figsize=(14, 9))
# # # ax.imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
# # # ax.set_title("① LEFT → ② RIGHT → ③ BOTTOM → ④ TOP", fontsize=14, fontweight='bold')

# # # clicks = plt.ginput(4, timeout=0)

# # # labels = ["LEFT", "RIGHT", "BOTTOM", "TOP"]
# # # clrs = ['red', 'red', 'lime', 'lime']
# # # for pt, lbl, c in zip(clicks, labels, clrs):
# # #     ax.plot(pt[0], pt[1], 'o', color=c, markersize=14,
# # #             markeredgecolor='white', markeredgewidth=2)
# # #     ax.annotate(lbl, (pt[0]+10, pt[1]-10), color='white', fontsize=11,
# # #                fontweight='bold', bbox=dict(facecolor='black', alpha=0.8))

# # # ax.plot([clicks[0][0], clicks[1][0]], [clicks[0][1], clicks[1][1]], 'r--', lw=3)
# # # ax.plot([clicks[2][0], clicks[3][0]], [clicks[2][1], clicks[3][1]], 'g--', lw=3)

# # # plt.tight_layout()
# # # plt.savefig(str(output_dir / 'mug_measurement.png'), dpi=150)
# # # plt.show()

# # # # ═══════════════════════
# # # # 3D distance
# # # # ═══════════════════════
# # # p1 = get_3D(int(clicks[0][0]), int(clicks[0][1]))
# # # p2 = get_3D(int(clicks[1][0]), int(clicks[1][1]))
# # # p3 = get_3D(int(clicks[2][0]), int(clicks[2][1]))
# # # p4 = get_3D(int(clicks[3][0]), int(clicks[3][1]))

# # # if any(p is None for p in [p1, p2, p3, p4]):
# # #     print("\n  no depthpoint")
# # #     print("  → click coloured texture ")
# # #     for pt, lbl in zip([p1,p2,p3,p4], labels):
# # #         s = "✓" if pt is not None else "✗"
# # #         print(f"    {lbl}: {s}")
# # #     exit()

# # # width_m = np.linalg.norm(p1 - p2)
# # # height_m = np.linalg.norm(p3 - p4)
# # # width_cm = width_m * 100
# # # height_cm = height_m * 100
# # # err_w = abs(width_cm - TRUE_WIDTH_CM)
# # # err_h = abs(height_cm - TRUE_HEIGHT_CM)

# # # # Result
# # # print(f"\n  ╔════════════════════════════════════════════╗")
# # # print(f"  ║           ☕ RESULT                         ║")
# # # print(f"  ╠═══════════╦══════════╦═════════╦════════════╣")
# # # print(f"  ║           ║ MEASURED ║  TRUE   ║   ERROR    ║")
# # # print(f"  ╠═══════════╬══════════╬═════════╬════════════╣")
# # # print(f"  ║ WIDTH     ║ {width_cm:5.1f} cm ║ {TRUE_WIDTH_CM:5.1f} cm║ {err_w:5.1f} cm  ║")
# # # print(f"  ║ HEIGHT    ║ {height_cm:5.1f} cm ║ {TRUE_HEIGHT_CM:5.1f} cm║ {err_h:5.1f} cm  ║")
# # # print(f"  ╠═══════════╩══════════╩═════════╩════════════╣")

# # # if err_w <= 5.0 and err_h <= 5.0:
# # #     print(f"  ║  ★ between 5cm PASS! ★              ║")
# # # else:
# # #     print(f"  ║  ⚠️5cm after — calibration check   ║")

# # # print(f"  ╚════════════════════════════════════════════╝")

# # # # Save
# # # with open(output_dir / 'mug_measurements.json', 'w') as f:
# # #     json.dump({
# # #         'width_cm': round(width_cm, 1),
# # #         'height_cm': round(height_cm, 1),
# # #         'true_width_cm': TRUE_WIDTH_CM,
# # #         'true_height_cm': TRUE_HEIGHT_CM,
# # #         'error_width_cm': round(err_w, 1),
# # #         'error_height_cm': round(err_h, 1)
# # #     }, f, indent=2)

# # # print(f"\n  ✓ output/mug_measurements.json save ")
# # # print("\n✓ STEP 8 DONE!")
# # # print("  Next: python scripts/step9_capture_survey.py")



# # """
# # FILE: scripts/step8_stereo_measure.py
# # Measure mug HEIGHT + WIDTH using stereo vision
# # """

# # import cv2
# # import numpy as np
# # import matplotlib
# # matplotlib.use('TkAgg')
# # import matplotlib.pyplot as plt
# # import json
# # import os
# # import time
# # from pathlib import Path

# # print("=" * 55)
# # print("  STEP 8: Stereo Measurement")
# # print("=" * 55)

# # PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # # ═══════════════════════
# # # INPUT
# # # ═══════════════════════
# # TRUE_HEIGHT_CM = float(input("  Mug HEIGHT (ruler, cm): "))
# # TRUE_WIDTH_CM = float(input("  Mug WIDTH/DIAMETER (ruler, cm): "))

# # os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
# # with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
# #     json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# # # ═══════════════════════
# # # LOAD CONFIG + CALIBRATION
# # # ═══════════════════════
# # with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
# #     config = json.load(f)

# # LEFT_ID = config['left_cam_id']
# # RIGHT_ID = config['right_cam_id']

# # data = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
# # Q = data['Q']
# # map1_l = data['map1_left']
# # map2_l = data['map2_left']
# # map1_r = data['map1_right']
# # map2_r = data['map2_right']
# # baseline = float(data['baseline'][0])

# # f_from_Q = Q[2][3]

# # print(f"\n  Calibration loaded:")
# # print(f"    Baseline:     {baseline*100:.2f} cm")
# # print(f"    Focal length: {f_from_Q:.1f} px")
# # print(f"    Depth formula: Z = {f_from_Q:.0f} x {baseline:.4f} / disparity")

# # # ═══════════════════════
# # # CAPTURE STEREO PAIR
# # # ═══════════════════════
# # print(f"\n  Place your mug 50-80cm in front of both cameras")
# # print(f"  Make sure entire mug is visible in BOTH cameras")
# # print(f"  Hold everything STILL for 3-5 seconds (let autofocus settle)")
# # print(f"  Then press SPACE to capture")
# # print(f"  Q = quit")

# # cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
# # cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)

# # cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# # cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
# # cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
# # cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# # # Try autofocus off
# # cap_l.set(cv2.CAP_PROP_AUTOFOCUS, 0)
# # cap_r.set(cv2.CAP_PROP_AUTOFOCUS, 0)

# # # Wait for camera
# # time.sleep(2)
# # for _ in range(20):
# #     cap_l.read()
# #     cap_r.read()

# # # Stability tracking
# # blur_history_l = []
# # blur_history_r = []
# # STABLE_FRAMES = 30

# # frame_l, frame_r = None, None

# # while True:
# #     ret_l, fl = cap_l.read()
# #     ret_r, fr = cap_r.read()
    
# #     if not ret_l or not ret_r:
# #         time.sleep(0.1)
# #         continue
    
# #     # Track focus stability
# #     gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
# #     gray_r = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    
# #     bl_l = cv2.Laplacian(gray_l, cv2.CV_64F).var()
# #     bl_r = cv2.Laplacian(gray_r, cv2.CV_64F).var()
    
# #     blur_history_l.append(bl_l)
# #     blur_history_r.append(bl_r)
# #     if len(blur_history_l) > STABLE_FRAMES:
# #         blur_history_l.pop(0)
# #         blur_history_r.pop(0)
    
# #     # Check stability
# #     is_stable = False
# #     if len(blur_history_l) >= STABLE_FRAMES:
# #         cv_l = np.std(blur_history_l) / max(np.mean(blur_history_l), 1) * 100
# #         cv_r = np.std(blur_history_r) / max(np.mean(blur_history_r), 1) * 100
# #         is_stable = max(cv_l, cv_r) < 5
    
# #     show_l = fl.copy()
# #     show_r = fr.copy()
    
# #     cv2.putText(show_l, "LEFT", (10, 30), 
# #                 cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
# #     cv2.putText(show_r, "RIGHT", (10, 30), 
# #                 cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    
# #     h = fl.shape[0]
# #     if is_stable:
# #         cv2.putText(show_l, "STABLE - Press SPACE", (10, h - 20),
# #                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
# #     else:
# #         cv2.putText(show_l, "FOCUSING... hold still", (10, h - 20),
# #                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    
# #     combined = cv2.hconcat([show_l, show_r])
# #     if combined.shape[1] > 1400:
# #         sc = 1400 / combined.shape[1]
# #         combined = cv2.resize(combined, None, fx=sc, fy=sc)
    
# #     cv2.imshow("Mug Capture - SPACE (when stable) / Q", combined)
    
# #     key = cv2.waitKey(1) & 0xFF
# #     if key == ord(' '):
# #         if is_stable:
# #             frame_l = fl.copy()
# #             frame_r = fr.copy()
# #             print("  Captured! (focus was stable)")
# #             break
# #         else:
# #             print("  Wait! Focus not stable yet. Hold still!")
# #     elif key == ord('q'):
# #         break

# # cap_l.release()
# # cap_r.release()
# # cv2.destroyAllWindows()

# # if frame_l is None:
# #     print("  No photo captured!")
# #     exit()

# # stereo_dir = PROJECT_ROOT / 'stereo_pair'
# # os.makedirs(str(stereo_dir), exist_ok=True)
# # cv2.imwrite(str(stereo_dir / 'mug_left.png'), frame_l)
# # cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# # # ═══════════════════════
# # # RECTIFY
# # # ═══════════════════════
# # print("\n  Rectifying...")
# # left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
# # right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)

# # # ═══════════════════════
# # # DISPARITY
# # # ═══════════════════════
# # print("  Computing disparity...")
# # lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
# # rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# # block = 5
# # stereo_L = cv2.StereoSGBM_create(
# #     minDisparity=0, numDisparities=128, blockSize=block,
# #     P1=8 * 3 * block ** 2, P2=32 * 3 * block ** 2,
# #     disp12MaxDiff=1, uniquenessRatio=5,
# #     speckleWindowSize=200, speckleRange=2,
# #     preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
# # )

# # try:
# #     stereo_R = cv2.ximgproc.createRightMatcher(stereo_L)
# #     wls = cv2.ximgproc.createDisparityWLSFilter(stereo_L)
# #     wls.setLambda(8000)
# #     wls.setSigmaColor(1.5)
    
# #     dL = stereo_L.compute(lg, rg)
# #     dR = stereo_R.compute(rg, lg)
# #     disparity = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
# #     print("  Using WLS filtered disparity")
# # except:
# #     dL = stereo_L.compute(lg, rg)
# #     disparity = dL.astype(np.float32) / 16.0
# #     print("  Using basic disparity (WLS not available)")

# # # ═══════════════════════
# # # 3D POINTS
# # # ═══════════════════════
# # print("  Computing 3D points...")
# # points_3D = cv2.reprojectImageTo3D(disparity, Q)

# # # Check disparity quality
# # valid_disp = disparity[disparity > 0]
# # if len(valid_disp) > 0:
# #     print(f"\n  Disparity stats:")
# #     print(f"    Valid pixels: {len(valid_disp)} ({len(valid_disp)/disparity.size*100:.1f}%)")
# #     print(f"    Range: {valid_disp.min():.1f} to {valid_disp.max():.1f}")
    
# #     min_depth = f_from_Q * baseline / valid_disp.max()
# #     max_depth = f_from_Q * baseline / max(valid_disp.min(), 0.1)
# #     print(f"    Depth range: {min_depth*100:.0f}cm to {max_depth*100:.0f}cm")
# # else:
# #     print("\n  ERROR: No valid disparity!")
# #     print("  Add more texture to mug (stickers, tape, colored paper)")
# #     exit()

# # if len(valid_disp) / disparity.size < 0.02:
# #     print(f"  WARNING: Very few valid pixels ({len(valid_disp)/disparity.size*100:.1f}%)")
# #     print(f"  Add more texture to mug!")

# # # ═══════════════════════
# # # SHOW DISPARITY
# # # ═══════════════════════
# # fig, axes = plt.subplots(1, 3, figsize=(18, 5))

# # axes[0].imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
# # axes[0].set_title("Left (Rectified)")

# # axes[1].imshow(cv2.cvtColor(right_rect, cv2.COLOR_BGR2RGB))
# # axes[1].set_title("Right (Rectified)")

# # disp_vis = disparity.copy()
# # disp_vis[disparity <= 0] = 0
# # if disp_vis.max() > 0:
# #     axes[2].imshow(disp_vis, cmap='jet')
# # else:
# #     axes[2].imshow(disp_vis, cmap='gray')
# # axes[2].set_title("Disparity (Depth)")

# # plt.tight_layout()
# # plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=150)
# # plt.show()

# # # ═══════════════════════
# # # CLICK 4 POINTS
# # # ═══════════════════════

# # def get_3D(x, y, window=11):
# #     h, w = points_3D.shape[:2]
# #     half = window // 2
# #     patch = points_3D[max(0,y-half):min(h,y+half+1),
# #                       max(0,x-half):min(w,x+half+1)]
# #     ok = np.isfinite(patch[:,:,2]) & (patch[:,:,2] > 0) & (patch[:,:,2] < 20)
# #     if ok.sum() == 0:
# #         return None
# #     return np.array([np.median(patch[ok, i]) for i in range(3)])

# # print(f"\n  Click 4 points on the LEFT image:")
# # print(f"    1. LEFT edge of mug (click on colored/textured area!)")
# # print(f"    2. RIGHT edge of mug")
# # print(f"    3. BOTTOM of mug")
# # print(f"    4. TOP rim of mug")
# # print(f"")
# # print(f"  TIP: Click where disparity map has color (not dark areas)")

# # fig, axes = plt.subplots(1, 2, figsize=(18, 8))

# # axes[0].imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
# # axes[0].set_title("CLICK 4 POINTS HERE\n1.LEFT 2.RIGHT 3.BOTTOM 4.TOP",
# #                    fontsize=12, fontweight='bold')

# # disp_show = disparity.copy()
# # disp_show[disparity <= 0] = 0
# # if disp_show.max() > 0:
# #     axes[1].imshow(disp_show, cmap='jet')
# # else:
# #     axes[1].imshow(disp_show, cmap='gray')
# # axes[1].set_title("Disparity (reference)\nClick where you see color!",
# #                    fontsize=12)

# # plt.tight_layout()

# # clicks = plt.ginput(4, timeout=0)
# # plt.close()

# # if len(clicks) < 4:
# #     print("  ERROR: Need 4 clicks!")
# #     exit()

# # # Draw results
# # fig, ax = plt.subplots(figsize=(14, 9))
# # ax.imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))

# # labels = ["1.LEFT", "2.RIGHT", "3.BOTTOM", "4.TOP"]
# # clrs = ['red', 'red', 'lime', 'lime']

# # for pt, lbl, c in zip(clicks, labels, clrs):
# #     ax.plot(pt[0], pt[1], 'o', color=c, markersize=14,
# #             markeredgecolor='white', markeredgewidth=2)
# #     ax.annotate(lbl, (pt[0]+10, pt[1]-10), color='white', fontsize=11,
# #                fontweight='bold', bbox=dict(facecolor='black', alpha=0.8))

# # ax.plot([clicks[0][0], clicks[1][0]], [clicks[0][1], clicks[1][1]], 'r--', lw=3)
# # ax.plot([clicks[2][0], clicks[3][0]], [clicks[2][1], clicks[3][1]], 'g--', lw=3)

# # plt.tight_layout()
# # plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=150)
# # plt.show()

# # # ═══════════════════════
# # # 3D DISTANCES
# # # ═══════════════════════
# # print("\n  --- 3D Coordinates ---")

# # points = []
# # for i, (pt, lbl) in enumerate(zip(clicks, labels)):
# #     p = get_3D(int(pt[0]), int(pt[1]))
# #     points.append(p)
    
# #     if p is not None:
# #         px_y, px_x = int(pt[1]), int(pt[0])
# #         d = disparity[px_y, px_x] if (0 <= px_y < disparity.shape[0] and 
# #                                        0 <= px_x < disparity.shape[1]) else -1
# #         depth_cm = p[2] * 100
# #         print(f"  {lbl}: X={p[0]:.4f}m Y={p[1]:.4f}m Z={p[2]:.4f}m depth={depth_cm:.0f}cm disp={d:.1f}")
# #     else:
# #         px_y, px_x = int(pt[1]), int(pt[0])
# #         d = disparity[px_y, px_x] if (0 <= px_y < disparity.shape[0] and 
# #                                        0 <= px_x < disparity.shape[1]) else -1
# #         print(f"  {lbl}: FAILED (disp={d:.1f} at pixel [{px_x},{px_y}])")
# #         if d <= 0:
# #             print(f"         No depth here. Click on textured/colored area!")

# # p1, p2, p3, p4 = points

# # if any(p is None for p in points):
# #     fail_count = sum(1 for p in points if p is None)
# #     print(f"\n  {fail_count}/4 points failed!")
# #     print(f"  Tips:")
# #     print(f"  - Click on colored paper/stickers on the mug")
# #     print(f"  - Look at disparity map — click where there is color")
# #     print(f"  - Avoid clicking on plain white/dark areas")
# #     print(f"  - Add more texture to mug and try again")
# #     exit()

# # # ═══════════════════════
# # # CALCULATE!
# # # ═══════════════════════
# # width_m = np.linalg.norm(p1 - p2)
# # height_m = np.linalg.norm(p3 - p4)
# # width_cm = width_m * 100
# # height_cm = height_m * 100

# # err_w = abs(width_cm - TRUE_WIDTH_CM)
# # err_h = abs(height_cm - TRUE_HEIGHT_CM)

# # print(f"\n  {'=' * 55}")
# # print(f"  RESULTS")
# # print(f"  {'=' * 55}")
# # print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
# # print(f"  {'-' * 45}")
# # print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
# # print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
# # print(f"  {'-' * 45}")

# # if err_w <= 5.0 and err_h <= 5.0:
# #     print(f"  BOTH WITHIN 5cm — PASS!")
# # elif err_w <= 5.0:
# #     print(f"  WIDTH OK, HEIGHT needs improvement")
# # elif err_h <= 5.0:
# #     print(f"  HEIGHT OK, WIDTH needs improvement")
# # else:
# #     print(f"  Both measurements need improvement")

# # print(f"  {'=' * 55}")

# # # Save
# # with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
# #     json.dump({
# #         'width_cm': round(width_cm, 1),
# #         'height_cm': round(height_cm, 1),
# #         'true_width_cm': TRUE_WIDTH_CM,
# #         'true_height_cm': TRUE_HEIGHT_CM,
# #         'error_width_cm': round(err_w, 1),
# #         'error_height_cm': round(err_h, 1),
# #         'baseline_cm': round(baseline * 100, 2)
# #     }, f, indent=2)

# # print(f"\n  Saved: output/mug_measurements.json")
# # print(f"\n  STEP 8 DONE!")

# # if err_w <= 5.0 and err_h <= 5.0:
# #     print(f"  Next: python scripts/step9_capture_survey.py")

"""
FILE: scripts/step8_stereo_measure.py
NO distance input needed!
Auto-detects mug by finding closest object in disparity map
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

print("=" * 55)
print("  STEP 8: Stereo Measurement")
print("=" * 55)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ═══════════════════════
# INPUT — only mug size, no distance!
# ═══════════════════════
TRUE_HEIGHT_CM = float(input("  Mug HEIGHT (ruler, cm): "))
TRUE_WIDTH_CM = float(input("  Mug WIDTH/DIAMETER (ruler, cm): "))

os.makedirs(str(PROJECT_ROOT / 'output'), exist_ok=True)
with open(str(PROJECT_ROOT / 'output' / 'mug_ground_truth.json'), 'w') as f:
    json.dump({'height_cm': TRUE_HEIGHT_CM, 'width_cm': TRUE_WIDTH_CM}, f, indent=2)

# ═══════════════════════
# LOAD CALIBRATION
# ═══════════════════════
with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
    config = json.load(f)

LEFT_ID = config['left_cam_id']
RIGHT_ID = config['right_cam_id']

data = np.load(str(PROJECT_ROOT / 'output' / 'stereo_calib.npz'))
Q = data['Q']
map1_l = data['map1_left']
map2_l = data['map2_left']
map1_r = data['map1_right']
map2_r = data['map2_right']
baseline = float(data['baseline'][0])
f_from_Q = Q[2][3]

print(f"\n  Calibration loaded:")
print(f"    Baseline:     {baseline*100:.2f} cm")
print(f"    Focal length: {f_from_Q:.1f} px")

# ═══════════════════════
# CAPTURE
# ═══════════════════════
print(f"\n  Place mug in front of cameras")
print(f"  Make sure entire mug visible in BOTH cameras")
print(f"  Hold still, wait for STABLE, press SPACE")

cap_l = cv2.VideoCapture(LEFT_ID, cv2.CAP_DSHOW)
cap_r = cv2.VideoCapture(RIGHT_ID, cv2.CAP_DSHOW)

cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

cap_l.set(cv2.CAP_PROP_AUTOFOCUS, 0)
cap_r.set(cv2.CAP_PROP_AUTOFOCUS, 0)

time.sleep(2)
for _ in range(20):
    cap_l.read()
    cap_r.read()

blur_history_l = []
blur_history_r = []
STABLE_FRAMES = 30

frame_l, frame_r = None, None

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r:
        continue
    
    gray_l = cv2.cvtColor(fl, cv2.COLOR_BGR2GRAY)
    gray_r = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    
    bl_l = cv2.Laplacian(gray_l, cv2.CV_64F).var()
    bl_r = cv2.Laplacian(gray_r, cv2.CV_64F).var()
    
    blur_history_l.append(bl_l)
    blur_history_r.append(bl_r)
    if len(blur_history_l) > STABLE_FRAMES:
        blur_history_l.pop(0)
        blur_history_r.pop(0)
    
    is_stable = False
    if len(blur_history_l) >= STABLE_FRAMES:
        cv_l = np.std(blur_history_l) / max(np.mean(blur_history_l), 1) * 100
        cv_r = np.std(blur_history_r) / max(np.mean(blur_history_r), 1) * 100
        is_stable = max(cv_l, cv_r) < 5
    
    show_l = fl.copy()
    show_r = fr.copy()
    cv2.putText(show_l, "LEFT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
    cv2.putText(show_r, "RIGHT", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
    
    h = fl.shape[0]
    status = "STABLE - SPACE" if is_stable else "FOCUSING... hold still"
    color = (0, 255, 0) if is_stable else (0, 0, 255)
    cv2.putText(show_l, status, (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    
    combined = cv2.hconcat([show_l, show_r])
    if combined.shape[1] > 1400:
        sc = 1400 / combined.shape[1]
        combined = cv2.resize(combined, None, fx=sc, fy=sc)
    
    cv2.imshow("Capture - SPACE/Q", combined)
    key = cv2.waitKey(1) & 0xFF
    
    if key == ord(' ') and is_stable:
        frame_l = fl.copy()
        frame_r = fr.copy()
        print("  Captured!")
        break
    elif key == ord(' ') and not is_stable:
        print("  Wait! Not stable yet. Hold still!")
    elif key == ord('q'):
        break

cap_l.release()
cap_r.release()
cv2.destroyAllWindows()

if frame_l is None:
    print("  No capture!")
    exit()

stereo_dir = PROJECT_ROOT / 'stereo_pair'
os.makedirs(str(stereo_dir), exist_ok=True)
cv2.imwrite(str(stereo_dir / 'mug_left.png'), frame_l)
cv2.imwrite(str(stereo_dir / 'mug_right.png'), frame_r)

# ═══════════════════════
# RECTIFY + DISPARITY
# ═══════════════════════
print("\n  Processing...")
left_rect = cv2.remap(frame_l, map1_l, map2_l, cv2.INTER_LINEAR)
right_rect = cv2.remap(frame_r, map1_r, map2_r, cv2.INTER_LINEAR)

lg = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
rg = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)

# Use large numDisparities to handle any distance
num_disp = 256  # covers close to far
block = 5

stereo_L = cv2.StereoSGBM_create(
    minDisparity=0, numDisparities=num_disp, blockSize=block,
    P1=8 * 3 * block ** 2, P2=32 * 3 * block ** 2,
    disp12MaxDiff=1, uniquenessRatio=5,
    speckleWindowSize=200, speckleRange=2,
    preFilterCap=63, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY
)

try:
    stereo_R = cv2.ximgproc.createRightMatcher(stereo_L)
    wls = cv2.ximgproc.createDisparityWLSFilter(stereo_L)
    wls.setLambda(8000)
    wls.setSigmaColor(1.5)
    dL = stereo_L.compute(lg, rg)
    dR = stereo_R.compute(rg, lg)
    disparity = wls.filter(dL, lg, None, dR).astype(np.float32) / 16.0
    print("  WLS filter applied")
except:
    dL = stereo_L.compute(lg, rg)
    disparity = dL.astype(np.float32) / 16.0
    print("  Basic disparity (no WLS)")

points_3D = cv2.reprojectImageTo3D(disparity, Q)

# ═══════════════════════
# AUTO-DETECT MUG DEPTH
# ═══════════════════════
print("\n  Auto-detecting mug depth...")

# Build depth map (cm)
depth_map = np.zeros_like(disparity)
valid_mask = disparity > 0
depth_map[valid_mask] = f_from_Q * baseline / disparity[valid_mask] * 100  # cm

# Filter reasonable depth range (10cm to 500cm)
reasonable = (depth_map > 10) & (depth_map < 500)
valid_depths = depth_map[reasonable]

if len(valid_depths) == 0:
    print("  ERROR: No valid depth data!")
    print("  Add more texture to your mug")
    exit()

# The MUG is the CLOSEST object
# Find the peak of closest objects using histogram
hist, bin_edges = np.histogram(valid_depths, bins=100)

# Find the first significant peak (closest cluster of pixels)
threshold = hist.max() * 0.1  # at least 10% of max
mug_depth_cm = 0

for i in range(len(hist)):
    if hist[i] > threshold:
        mug_depth_cm = (bin_edges[i] + bin_edges[i+1]) / 2
        break

if mug_depth_cm == 0:
    mug_depth_cm = np.percentile(valid_depths, 10)  # 10th percentile = close

print(f"  Detected mug at approximately: {mug_depth_cm:.0f} cm")

# Create mug mask — pixels within ±30% of detected depth
depth_tolerance = mug_depth_cm * 0.4  # 40% tolerance
mug_mask = (depth_map > (mug_depth_cm - depth_tolerance)) & \
           (depth_map < (mug_depth_cm + depth_tolerance)) & \
           (depth_map > 0)

mug_pixel_count = mug_mask.sum()
print(f"  Mug pixels: {mug_pixel_count} ({mug_pixel_count/depth_map.size*100:.1f}%)")

# Expected disparity at mug depth
expected_disp = f_from_Q * baseline / (mug_depth_cm / 100.0)
print(f"  Expected disparity at mug: {expected_disp:.0f} pixels")

# ═══════════════════════
# SHOW WITH MUG HIGHLIGHTED
# ═══════════════════════
fig, axes = plt.subplots(2, 2, figsize=(16, 10))

# 1: Left image
axes[0][0].imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))
axes[0][0].set_title("Left Image")

# 2: Disparity
disp_vis = disparity.copy()
disp_vis[disparity <= 0] = 0
axes[0][1].imshow(disp_vis, cmap='jet')
axes[0][1].set_title("Disparity Map")

# 3: Depth map with range
depth_show = depth_map.copy()
depth_show[depth_show <= 0] = np.nan
im3 = axes[1][0].imshow(depth_show, cmap='jet_r',
                          vmin=max(10, mug_depth_cm - 50),
                          vmax=mug_depth_cm + 80)
axes[1][0].set_title(f"Depth (cm) - Mug at ~{mug_depth_cm:.0f}cm")
plt.colorbar(im3, ax=axes[1][0], label='cm')

# 4: Mug highlighted
mug_highlight = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
# Make non-mug areas darker
mug_highlight_dark = (mug_highlight * 0.3).astype(np.uint8)
mug_highlight_bright = mug_highlight.copy()
result = np.where(mug_mask[:,:,np.newaxis], mug_highlight_bright, mug_highlight_dark)
axes[1][1].imshow(result)
axes[1][1].set_title(f"MUG DETECTED (bright area)\nClick ONLY on the bright area!")

plt.suptitle(f"Mug detected at ~{mug_depth_cm:.0f}cm from camera", fontsize=14)
plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_disparity.png'), dpi=150)
plt.show()

# ═══════════════════════
# CLICK 4 POINTS
# ═══════════════════════

def get_3D(x, y, window=11):
    h, w = points_3D.shape[:2]
    half = window // 2
    patch = points_3D[max(0,y-half):min(h,y+half+1),
                      max(0,x-half):min(w,x+half+1)]
    ok = np.isfinite(patch[:,:,2]) & (patch[:,:,2] > 0) & (patch[:,:,2] < 20)
    if ok.sum() == 0:
        return None
    return np.array([np.median(patch[ok, i]) for i in range(3)])

def on_move(event):
    """Show depth when mouse moves"""
    if event.inaxes == ax_left and event.xdata is not None:
        x, y = int(event.xdata), int(event.ydata)
        if 0 <= y < depth_map.shape[0] and 0 <= x < depth_map.shape[1]:
            d = depth_map[y, x]
            disp_val = disparity[y, x]
            is_mug = mug_mask[y, x]
            
            if d > 0:
                status = "MUG" if is_mug else "BACKGROUND"
                color_txt = "GOOD!" if is_mug else "WRONG! Click on mug!"
                ax_left.set_xlabel(
                    f"Pixel[{x},{y}]  Depth={d:.0f}cm  Disp={disp_val:.1f}  "
                    f"{status} - {color_txt}"
                )
            else:
                ax_left.set_xlabel(f"Pixel[{x},{y}]  NO DEPTH")
            event.canvas.draw_idle()

print(f"\n  === CLICK 4 POINTS ===")
print(f"")
print(f"  Mug detected at ~{mug_depth_cm:.0f}cm")
print(f"  Click ONLY on the BRIGHT areas (that is the mug!)")
print(f"  Move mouse to check: bottom of window shows depth")
print(f"    'MUG - GOOD!' = correct spot")
print(f"    'BACKGROUND - WRONG!' = do not click here")
print(f"")
print(f"  Click order:")
print(f"    1. LEFT edge of mug")
print(f"    2. RIGHT edge of mug")
print(f"    3. BOTTOM of mug")
print(f"    4. TOP rim of mug")

fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(18, 9))

# Left: image with mug highlighted
mug_overlay = cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB).copy()
dark_overlay = (mug_overlay * 0.3).astype(np.uint8)
display_img = np.where(mug_mask[:,:,np.newaxis], mug_overlay, dark_overlay)

# Add green border around mug area
contours_mask = mug_mask.astype(np.uint8) * 255
contours, _ = cv2.findContours(contours_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
cv2.drawContours(display_img, contours, -1, (0, 255, 0), 2)

ax_left.imshow(display_img)
ax_left.set_title(f"CLICK 4 POINTS ON THE MUG (bright area)\n"
                   f"Move mouse to check depth", fontsize=12, fontweight='bold')
ax_left.set_xlabel("Move mouse here to check depth before clicking")

# Right: depth map
depth_show2 = depth_map.copy()
depth_show2[depth_show2 <= 0] = np.nan
im = ax_right.imshow(depth_show2, cmap='jet_r',
                      vmin=max(10, mug_depth_cm - 50),
                      vmax=mug_depth_cm + 80)
ax_right.set_title(f"Depth Map (cm)\nMug = ~{mug_depth_cm:.0f}cm", fontsize=12)
plt.colorbar(im, ax=ax_right, label='Depth (cm)')

fig.canvas.mpl_connect('motion_notify_event', on_move)

plt.tight_layout()
clicks = plt.ginput(4, timeout=0)
plt.close()

if len(clicks) < 4:
    print("  ERROR: Need 4 clicks!")
    exit()

# Draw
fig, ax = plt.subplots(figsize=(14, 9))
ax.imshow(cv2.cvtColor(left_rect, cv2.COLOR_BGR2RGB))

labels = ["1.LEFT", "2.RIGHT", "3.BOTTOM", "4.TOP"]
clrs = ['red', 'red', 'lime', 'lime']

for pt, lbl, c in zip(clicks, labels, clrs):
    ax.plot(pt[0], pt[1], 'o', color=c, markersize=14,
            markeredgecolor='white', markeredgewidth=2)
    px_y, px_x = int(pt[1]), int(pt[0])
    d = depth_map[px_y, px_x] if (0 <= px_y < depth_map.shape[0] and 
                                    0 <= px_x < depth_map.shape[1]) else 0
    ax.annotate(f"{lbl} ({d:.0f}cm)", (pt[0]+10, pt[1]-10),
               color='white', fontsize=10, fontweight='bold',
               bbox=dict(facecolor='black', alpha=0.8))

ax.plot([clicks[0][0], clicks[1][0]], [clicks[0][1], clicks[1][1]], 'r--', lw=3)
ax.plot([clicks[2][0], clicks[3][0]], [clicks[2][1], clicks[3][1]], 'g--', lw=3)

plt.tight_layout()
plt.savefig(str(PROJECT_ROOT / 'output' / 'mug_measurement.png'), dpi=150)
plt.show()

# ═══════════════════════
# 3D DISTANCES
# ═══════════════════════
print("\n  --- 3D Coordinates ---")

points = []
warnings = 0

for i, (pt, lbl) in enumerate(zip(clicks, labels)):
    p = get_3D(int(pt[0]), int(pt[1]))
    points.append(p)
    
    if p is not None:
        depth_cm = p[2] * 100
        on_mug = False
        px_y, px_x = int(pt[1]), int(pt[0])
        if 0 <= px_y < mug_mask.shape[0] and 0 <= px_x < mug_mask.shape[1]:
            on_mug = mug_mask[px_y, px_x]
        
        status = "ON MUG" if on_mug else "BACKGROUND!"
        print(f"  {lbl}: depth={depth_cm:.0f}cm  {status}")
        
        if not on_mug:
            print(f"         WARNING: This point is NOT on the mug!")
            warnings += 1
    else:
        print(f"  {lbl}: FAILED - no depth!")
        warnings += 1

p1, p2, p3, p4 = points

if any(p is None for p in points):
    print(f"\n  Some points have no depth!")
    print(f"  Click on the BRIGHT areas (mug) in the highlighted image!")
    exit()

if warnings > 0:
    print(f"\n  {warnings} points might be on background, not mug!")
    print(f"  Results may be inaccurate.")
    ans = input("  Continue? (y/n): ")
    if ans.lower() != 'y':
        print("  Run again and click carefully on the mug!")
        exit()

# ═══════════════════════
# CALCULATE
# ═══════════════════════
width_m = float(np.linalg.norm(p1 - p2))
height_m = float(np.linalg.norm(p3 - p4))
width_cm = width_m * 100
height_cm = height_m * 100

err_w = abs(width_cm - TRUE_WIDTH_CM)
err_h = abs(height_cm - TRUE_HEIGHT_CM)

print(f"\n  {'=' * 55}")
print(f"  RESULTS")
print(f"  {'=' * 55}")
print(f"  {'':12} {'MEASURED':>10} {'TRUE':>10} {'ERROR':>10}")
print(f"  {'-' * 45}")
print(f"  {'WIDTH':<12} {width_cm:>8.1f}cm {TRUE_WIDTH_CM:>8.1f}cm {err_w:>8.1f}cm")
print(f"  {'HEIGHT':<12} {height_cm:>8.1f}cm {TRUE_HEIGHT_CM:>8.1f}cm {err_h:>8.1f}cm")
print(f"  {'-' * 45}")

if err_w <= 5.0 and err_h <= 5.0:
    print(f"  BOTH WITHIN 5cm -- PASS!")
elif err_w <= 5.0:
    print(f"  WIDTH OK, HEIGHT needs improvement")
elif err_h <= 5.0:
    print(f"  HEIGHT OK, WIDTH needs improvement")
else:
    print(f"  Both need improvement")

print(f"  {'=' * 55}")

# Save
with open(str(PROJECT_ROOT / 'output' / 'mug_measurements.json'), 'w') as f:
    json.dump({
        'width_cm': round(float(width_cm), 1),
        'height_cm': round(float(height_cm), 1),
        'true_width_cm': float(TRUE_WIDTH_CM),
        'true_height_cm': float(TRUE_HEIGHT_CM),
        'error_width_cm': round(float(err_w), 1),
        'error_height_cm': round(float(err_h), 1),
        'baseline_cm': round(float(baseline * 100), 2),
        'detected_mug_depth_cm': round(float(mug_depth_cm), 1)
    }, f, indent=2)

print(f"\n  Saved: output/mug_measurements.json")
print(f"\n  STEP 8 DONE!")

if err_w <= 5.0 and err_h <= 5.0:
    print(f"  Next: python scripts/step9_capture_survey.py")
else:
    print(f"\n  Tips:")
    print(f"  1. Click exactly on the BRIGHT area (mug)")
    print(f"  2. Add more stickers/tape to mug")
    print(f"  3. Make sure mug is well lit")
    print(f"  4. Run this script again")

















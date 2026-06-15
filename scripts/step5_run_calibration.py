
# # import cv2
# # import numpy as np
# # import glob
# # import os
# # from pathlib import Path

# # print("═" * 50)
# # print("  STEP 5: Stereo Calibration")
# # print("═" * 50)

# # # ═══════════════════════════════════════
# # # ★ printed square size ★
# # # ═══════════════════════════════════════
# # SQUARE_SIZE = 0.025    # ← METER 
# #                        # 25mm - 0.025
# #                        # 20mm - 0.020
# #                        # 30mm - 0.030
# # CHECKERBOARD = (9, 7)
# # # ═══════════════════════════════════════

# # # Object points
# # objp = np.zeros((CHECKERBOARD[0] * CHECKERBOARD[1], 3), np.float32)
# # objp[:, :2] = np.mgrid[0:CHECKERBOARD[0], 0:CHECKERBOARD[1]].T.reshape(-1, 2)
# # objp *= SQUARE_SIZE

# # objpoints = []
# # imgpoints_left = []
# # imgpoints_right = []
# # criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

# # # Resolve paths from project root so the script works from any CWD.
# # PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # # Load images
# # left_imgs  = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'left'  / '*.png')))
# # right_imgs = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'right' / '*.png')))
# # print(f"\n  Left images:  {len(left_imgs)}")
# # print(f"  Right images: {len(right_imgs)}")

# # if len(left_imgs) == 0:
# #     print("  no image in calib/left/ ")
# #     exit()

# # image_size = None
# # good = 0

# # print("\n  Corners ... (press any key to step through, Q to skip preview)")
# # for i, (lp, rp) in enumerate(zip(left_imgs, right_imgs)):
# #     left  = cv2.imread(lp, cv2.IMREAD_GRAYSCALE)
# #     right = cv2.imread(rp, cv2.IMREAD_GRAYSCALE)

# #     if image_size is None:
# #         image_size = left.shape[::-1]

# #     ret_l, c_l = cv2.findChessboardCorners(left,  CHECKERBOARD)
# #     ret_r, c_r = cv2.findChessboardCorners(right, CHECKERBOARD)

# #     if ret_l and ret_r:
# #         c_l = cv2.cornerSubPix(left,  c_l, (11,11), (-1,-1), criteria)
# #         c_r = cv2.cornerSubPix(right, c_r, (11,11), (-1,-1), criteria)
# #         objpoints.append(objp)
# #         imgpoints_left.append(c_l)
# #         imgpoints_right.append(c_r)
# #         good += 1
# #         print(f"    ✓ Pair {i+1}")
# #     else:
# #         print(f"    ✗ Pair {i+1} — skip (corners not found on both sides)")

# #     # Draw corners on colour copies and show side by side.
# #     vis_l = cv2.cvtColor(left,  cv2.COLOR_GRAY2BGR)
# #     vis_r = cv2.cvtColor(right, cv2.COLOR_GRAY2BGR)
# #     cv2.drawChessboardCorners(vis_l, CHECKERBOARD, c_l if ret_l else None, ret_l)
# #     cv2.drawChessboardCorners(vis_r, CHECKERBOARD, c_r if ret_r else None, ret_r)
# #     label_l = f"LEFT  Pair {i+1}: {'FOUND' if ret_l else 'NOT FOUND'}"
# #     label_r = f"RIGHT Pair {i+1}: {'FOUND' if ret_r else 'NOT FOUND'}"
# #     col_l = (0, 255, 0) if ret_l else (0, 0, 255)
# #     col_r = (0, 255, 0) if ret_r else (0, 0, 255)
# #     cv2.putText(vis_l, label_l, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, col_l, 2)
# #     cv2.putText(vis_r, label_r, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, col_r, 2)
# #     combined_corners = cv2.hconcat([vis_l, vis_r])
# #     if combined_corners.shape[1] > 1600:
# #         scale = 1600 / combined_corners.shape[1]
# #         combined_corners = cv2.resize(combined_corners, None, fx=scale, fy=scale)
# #     cv2.imshow("Corner Detection — any key=next  Q=skip all", combined_corners)
# #     key = cv2.waitKey(0) & 0xFF
# #     if key == ord('q'):
# #         cv2.destroyAllWindows()
# #         break
# # cv2.destroyAllWindows()

# # print(f"\n  good pairs: {good}/{len(left_imgs)}")

# # if good < 8:
# #     print(" less! take more photos(STEP 4)")
# #     exit()

# # # Individual calibration
# # print("\n  LEFT camera calibrating...")
# # ret_l, K1, D1, _, _ = cv2.calibrateCamera(
# #     objpoints, imgpoints_left, image_size, None, None)
# # print(f"    Error: {ret_l:.4f}")

# # print("  RIGHT camera calibrating...")
# # ret_r, K2, D2, _, _ = cv2.calibrateCamera(
# #     objpoints, imgpoints_right, image_size, None, None)
# # print(f"    Error: {ret_r:.4f}")

# # # Stereo calibration
# # print("  STEREO calibrating...")
# # flags = cv2.CALIB_FIX_INTRINSIC
# # s_criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-6)

# # ret_s, K1, D1, K2, D2, R, T, E, F = cv2.stereoCalibrate(
# #     objpoints, imgpoints_left, imgpoints_right,
# #     K1, D1, K2, D2, image_size,
# #     criteria=s_criteria, flags=flags
# # )

# # baseline = np.linalg.norm(T)

# # # Rectification
# # R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(
# #     K1, D1, K2, D2, image_size, R, T,
# #     flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
# # )

# # map1_l, map2_l = cv2.initUndistortRectifyMap(K1, D1, R1, P1, image_size, cv2.CV_32FC1)
# # map1_r, map2_r = cv2.initUndistortRectifyMap(K2, D2, R2, P2, image_size, cv2.CV_32FC1)

# # # Save
# # output_dir = PROJECT_ROOT / 'output'
# # os.makedirs(output_dir, exist_ok=True)
# # np.savez(str(output_dir / 'stereo_calib.npz'),
# #     K1=K1, D1=D1, K2=K2, D2=D2,
# #     R=R, T=T, Q=Q,
# #     image_size=np.array(image_size),
# #     map1_left=map1_l, map2_left=map2_l,
# #     map1_right=map1_r, map2_right=map2_r,
# #     baseline=np.array([baseline])
# # )

# # # Result
# # print(f"\n  ╔═══════════════════════════════════╗")
# # print(f"  ║  CALIBRATION RESULT               ║")
# # print(f"  ╠═══════════════════════════════════╣")
# # print(f"  ║  Stereo error: {ret_s:.4f}             ║")
# # print(f"  ║  Baseline: {baseline*100:.2f} cm              ║")

# # if ret_s < 0.5:
# #     print(f"  ║  ★ EXCELLENT!                     ║")
# # elif ret_s < 1.0:
# #     print(f"  ║  ✓ GOOD!                          ║")
# # else:
# #     print(f"  ║  ⚠️ Error                        ║")

# # print(f"  ╠═══════════════════════════════════╣")
# # print(f"  ║  LEFT  fx={K1[0,0]:.1f}  fy={K1[1,1]:.1f}")
# # print(f"  ║  RIGHT fx={K2[0,0]:.1f}  fy={K2[1,1]:.1f}")
# # print(f"  ╚═══════════════════════════════════╝")
# # print(f"\n  ✓ output/stereo_calib.npz save")

# # # Rectification check image
# # left_test = cv2.imread(left_imgs[0])
# # right_test = cv2.imread(right_imgs[0])
# # l_rect = cv2.remap(left_test, map1_l, map2_l, cv2.INTER_LINEAR)
# # r_rect = cv2.remap(right_test, map1_r, map2_r, cv2.INTER_LINEAR)

# # check = cv2.hconcat([l_rect, r_rect])
# # for y in range(0, check.shape[0], 30):
# #     cv2.line(check, (0, y), (check.shape[1], y), (0, 255, 0), 1)

# # cv2.imwrite(str(output_dir / 'rectification_check.png'), check)
# # cv2.imshow("Rectification Check", check)
# # print("\n  check green lines for features ")
# # print("  press any key to stop")
# # cv2.waitKey(0)
# # cv2.destroyAllWindows()

# # print("\n✓ STEP 5 DONE!")






# """
# FILE: scripts/step5_run_calibration.py
# FIXED for autofocus cameras — does NOT fix intrinsics
# Lets OpenCV re-estimate focal length during stereo calibration
# """

# import cv2
# import numpy as np
# import glob
# import os
# from pathlib import Path

# print("=" * 55)
# print("  STEP 5: Stereo Calibration (Autofocus Compatible)")
# print("=" * 55)

# PROJECT_ROOT = Path(__file__).resolve().parents[1]

# # ═══════════════════════════════════
# # INPUT
# # ═══════════════════════════════════

# print("""
#   Measure with a ruler:
#   1. Printed square size (should be 25mm if from step3)
#   2. Camera baseline (center to center distance)
# """)

# square_mm = float(input("  Printed square size (mm): "))
# SQUARE_SIZE = square_mm / 1000.0

# actual_baseline_cm = float(input("  Camera baseline (cm): "))

# CHECKERBOARD = (9, 7)

# print(f"\n  Square: {square_mm} mm = {SQUARE_SIZE} m")
# print(f"  Baseline: {actual_baseline_cm} cm")
# print(f"  Checkerboard: {CHECKERBOARD}")

# # ═══════════════════════════════════
# # PREPARE
# # ═══════════════════════════════════

# objp = np.zeros((CHECKERBOARD[0] * CHECKERBOARD[1], 3), np.float32)
# objp[:, :2] = np.mgrid[0:CHECKERBOARD[0], 0:CHECKERBOARD[1]].T.reshape(-1, 2)
# objp *= SQUARE_SIZE

# objpoints = []
# imgpoints_left = []
# imgpoints_right = []
# criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

# # ═══════════════════════════════════
# # LOAD IMAGES
# # ═══════════════════════════════════

# left_imgs  = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'left'  / '*.png')))
# right_imgs = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'right' / '*.png')))

# print(f"\n  Left: {len(left_imgs)}, Right: {len(right_imgs)}")

# if len(left_imgs) == 0:
#     print("  ERROR: No images! Run step4 first.")
#     exit()

# image_size = None
# good = 0

# print(f"\n  Finding corners... (any key=next, Q=skip)")

# for i, (lp, rp) in enumerate(zip(left_imgs, right_imgs)):
#     left  = cv2.imread(lp, cv2.IMREAD_GRAYSCALE)
#     right = cv2.imread(rp, cv2.IMREAD_GRAYSCALE)
    
#     if image_size is None:
#         image_size = left.shape[::-1]
    
#     ret_l, c_l = cv2.findChessboardCorners(left, CHECKERBOARD)
#     ret_r, c_r = cv2.findChessboardCorners(right, CHECKERBOARD)
    
#     if ret_l and ret_r:
#         c_l = cv2.cornerSubPix(left, c_l, (11,11), (-1,-1), criteria)
#         c_r = cv2.cornerSubPix(right, c_r, (11,11), (-1,-1), criteria)
#         objpoints.append(objp)
#         imgpoints_left.append(c_l)
#         imgpoints_right.append(c_r)
#         good += 1
#         print(f"    Pair {i+1}: FOUND")
#     else:
#         print(f"    Pair {i+1}: SKIP")
    
#     # Preview
#     vis_l = cv2.cvtColor(left, cv2.COLOR_GRAY2BGR)
#     vis_r = cv2.cvtColor(right, cv2.COLOR_GRAY2BGR)
#     if ret_l:
#         cv2.drawChessboardCorners(vis_l, CHECKERBOARD, c_l, ret_l)
#     if ret_r:
#         cv2.drawChessboardCorners(vis_r, CHECKERBOARD, c_r, ret_r)
    
#     combined = cv2.hconcat([vis_l, vis_r])
#     if combined.shape[1] > 1600:
#         sc = 1600 / combined.shape[1]
#         combined = cv2.resize(combined, None, fx=sc, fy=sc)
#     cv2.imshow("Corners - key=next, Q=skip", combined)
#     key = cv2.waitKey(0) & 0xFF
#     if key == ord('q'):
#         cv2.destroyAllWindows()
#         for j in range(i+1, len(left_imgs)):
#             l = cv2.imread(left_imgs[j], cv2.IMREAD_GRAYSCALE)
#             r = cv2.imread(right_imgs[j], cv2.IMREAD_GRAYSCALE)
#             rl, cl2 = cv2.findChessboardCorners(l, CHECKERBOARD)
#             rr, cr2 = cv2.findChessboardCorners(r, CHECKERBOARD)
#             if rl and rr:
#                 cl2 = cv2.cornerSubPix(l, cl2, (11,11), (-1,-1), criteria)
#                 cr2 = cv2.cornerSubPix(r, cr2, (11,11), (-1,-1), criteria)
#                 objpoints.append(objp)
#                 imgpoints_left.append(cl2)
#                 imgpoints_right.append(cr2)
#                 good += 1
#                 print(f"    Pair {j+1}: FOUND")
#             else:
#                 print(f"    Pair {j+1}: SKIP")
#         break

# cv2.destroyAllWindows()
# print(f"\n  Good pairs: {good}")

# if good < 8:
#     print("  Not enough! Take more photos.")
#     exit()

# # ═══════════════════════════════════════════════
# # INDIVIDUAL CALIBRATION — per-image focal length
# # ═══════════════════════════════════════════════

# print("\n  --- Individual Calibration ---")

# print("  LEFT camera...")
# ret_l, K1, D1, rvecs_l, tvecs_l = cv2.calibrateCamera(
#     objpoints, imgpoints_left, image_size, None, None)
# print(f"    RMS: {ret_l:.4f}  fx={K1[0][0]:.1f} fy={K1[1][1]:.1f}")

# print("  RIGHT camera...")
# ret_r, K2, D2, rvecs_r, tvecs_r = cv2.calibrateCamera(
#     objpoints, imgpoints_right, image_size, None, None)
# print(f"    RMS: {ret_r:.4f}  fx={K2[0][0]:.1f} fy={K2[1][1]:.1f}")

# fx_diff_pct = abs(K1[0][0] - K2[0][0]) / K1[0][0] * 100
# print(f"\n  Focal length diff: {fx_diff_pct:.1f}%")

# # ═══════════════════════════════════════════════════════
# # ★★★ STEREO CALIBRATION — AUTOFOCUS FRIENDLY ★★★
# # ═══════════════════════════════════════════════════════

# print("\n  --- Stereo Calibration (Autofocus Mode) ---")

# # ★★★ KEY CHANGE: Do NOT fix intrinsics! ★★★
# # Let stereo calibration RE-ESTIMATE focal length
# # This handles the fact that autofocus changed focal length

# # Method A: Full re-estimation (most robust for autofocus)
# print("  Trying Method A: Full re-estimation...")

# flags_A = 0  # No flags = re-estimate everything
# s_criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 300, 1e-7)

# ret_A, K1_A, D1_A, K2_A, D2_A, R_A, T_A, E_A, F_A = cv2.stereoCalibrate(
#     objpoints, imgpoints_left, imgpoints_right,
#     K1.copy(), D1.copy(), K2.copy(), D2.copy(), image_size,
#     criteria=s_criteria, flags=flags_A
# )
# bl_A = np.linalg.norm(T_A) * 100

# print(f"    Method A: error={ret_A:.4f}  baseline={bl_A:.2f}cm")

# # Method B: Use intrinsic guess but allow refinement
# print("  Trying Method B: Intrinsic guess + refinement...")

# flags_B = cv2.CALIB_USE_INTRINSIC_GUESS
# ret_B, K1_B, D1_B, K2_B, D2_B, R_B, T_B, E_B, F_B = cv2.stereoCalibrate(
#     objpoints, imgpoints_left, imgpoints_right,
#     K1.copy(), D1.copy(), K2.copy(), D2.copy(), image_size,
#     criteria=s_criteria, flags=flags_B
# )
# bl_B = np.linalg.norm(T_B) * 100

# print(f"    Method B: error={ret_B:.4f}  baseline={bl_B:.2f}cm")

# # Method C: Fix intrinsics (original method — probably fails with autofocus)
# print("  Trying Method C: Fixed intrinsics...")

# flags_C = cv2.CALIB_FIX_INTRINSIC
# ret_C, K1_C, D1_C, K2_C, D2_C, R_C, T_C, E_C, F_C = cv2.stereoCalibrate(
#     objpoints, imgpoints_left, imgpoints_right,
#     K1.copy(), D1.copy(), K2.copy(), D2.copy(), image_size,
#     criteria=s_criteria, flags=flags_C
# )
# bl_C = np.linalg.norm(T_C) * 100

# print(f"    Method C: error={ret_C:.4f}  baseline={bl_C:.2f}cm")

# # ═══════════════════════════════════════════════
# # PICK THE BEST METHOD
# # ═══════════════════════════════════════════════

# print(f"\n  --- Comparing Methods ---")
# print(f"  {'Method':<10} {'Error':<10} {'Baseline':<12} {'BL Error':<10}")
# print(f"  {'-'*42}")

# methods = {
#     'A (free)':  (ret_A, bl_A, K1_A, D1_A, K2_A, D2_A, R_A, T_A),
#     'B (guess)': (ret_B, bl_B, K1_B, D1_B, K2_B, D2_B, R_B, T_B),
#     'C (fixed)': (ret_C, bl_C, K1_C, D1_C, K2_C, D2_C, R_C, T_C),
# }

# best_name = None
# best_score = float('inf')

# for name, (err, bl, *_) in methods.items():
#     bl_err = abs(bl - actual_baseline_cm)
#     bl_err_pct = bl_err / actual_baseline_cm * 100
    
#     # Score = weighted combination of error and baseline accuracy
#     score = err + bl_err_pct / 10
    
#     marker = ""
#     if score < best_score:
#         best_score = score
#         best_name = name
#         marker = " <-- BEST"
    
#     print(f"  {name:<10} {err:<10.4f} {bl:<10.2f}cm {bl_err:<8.2f}cm{marker}")

# print(f"\n  Selected: Method {best_name}")

# # Use the best method's results
# ret_s, bl_cm, K1, D1, K2, D2, R, T = methods[best_name]
# baseline = np.linalg.norm(T)

# # ═══════════════════════════════════════════════
# # RESULTS
# # ═══════════════════════════════════════════════

# bl_error = abs(bl_cm - actual_baseline_cm)
# bl_error_pct = bl_error / actual_baseline_cm * 100

# print(f"\n  {'=' * 55}")
# print(f"  RESULTS (Method {best_name})")
# print(f"  {'=' * 55}")
# print(f"  Stereo Error:      {ret_s:.4f}")

# if ret_s < 0.5:
#     print(f"  Quality:           EXCELLENT")
# elif ret_s < 1.0:
#     print(f"  Quality:           GOOD")
# elif ret_s < 3.0:
#     print(f"  Quality:           OK")
# else:
#     print(f"  Quality:           BAD ({ret_s:.1f})")

# print(f"  Baseline (calib):  {bl_cm:.2f} cm")
# print(f"  Baseline (ruler):  {actual_baseline_cm:.1f} cm")
# print(f"  Baseline Error:    {bl_error:.2f} cm ({bl_error_pct:.1f}%)")

# if bl_error_pct < 5:
#     print(f"  Baseline:          CORRECT!")
# elif bl_error_pct < 15:
#     print(f"  Baseline:          Close enough")
# else:
#     print(f"  Baseline:          WRONG ({bl_error_pct:.0f}% off)")

# print(f"  LEFT  Focal:       fx={K1[0,0]:.1f}")
# print(f"  RIGHT Focal:       fx={K2[0,0]:.1f}")
# print(f"  {'=' * 55}")

# # ═══════════════════════════════════════════════
# # SAVE
# # ═══════════════════════════════════════════════

# if ret_s > 5.0 or bl_error_pct > 30:
#     print(f"\n  WARNING: Results are not great!")
#     print(f"  Tips:")
#     print(f"  - Retake photos using step4_autofocus_friendly.py")
#     print(f"  - Hold board STILL for 5 sec before each capture")
#     print(f"  - Keep same distance (50-80cm) for all captures")
#     ans = input("  Save anyway? (y/n): ")
#     if ans.lower() != 'y':
#         exit()

# # Rectification
# R1, R2, P1, P2, Q, roi1, roi2 = cv2.stereoRectify(
#     K1, D1, K2, D2, image_size, R, T,
#     flags=cv2.CALIB_ZERO_DISPARITY, alpha=0
# )

# map1_l, map2_l = cv2.initUndistortRectifyMap(
#     K1, D1, R1, P1, image_size, cv2.CV_32FC1)
# map1_r, map2_r = cv2.initUndistortRectifyMap(
#     K2, D2, R2, P2, image_size, cv2.CV_32FC1)

# # Q matrix info
# f_from_Q = Q[2][3]
# B_from_Q = -1.0 / Q[3][2] if Q[3][2] != 0 else 0

# print(f"\n  Q Matrix Info:")
# print(f"    Focal (Q):    {f_from_Q:.1f} px")
# print(f"    Baseline (Q): {abs(B_from_Q)*100:.2f} cm")
# print(f"    Depth formula: Z = {f_from_Q:.0f} x {abs(B_from_Q):.4f} / disparity")

# # Save
# output_dir = PROJECT_ROOT / 'output'
# os.makedirs(output_dir, exist_ok=True)

# np.savez(str(output_dir / 'stereo_calib.npz'),
#     K1=K1, D1=D1, K2=K2, D2=D2,
#     R=R, T=T, Q=Q,
#     image_size=np.array(image_size),
#     map1_left=map1_l, map2_left=map2_l,
#     map1_right=map1_r, map2_right=map2_r,
#     baseline=np.array([baseline])
# )

# print(f"\n  SAVED: output/stereo_calib.npz")

# # Rectification check
# left_test = cv2.imread(left_imgs[0])
# right_test = cv2.imread(right_imgs[0])
# l_rect = cv2.remap(left_test, map1_l, map2_l, cv2.INTER_LINEAR)
# r_rect = cv2.remap(right_test, map1_r, map2_r, cv2.INTER_LINEAR)

# check = cv2.hconcat([l_rect, r_rect])
# for y in range(0, check.shape[0], 30):
#     cv2.line(check, (0, y), (check.shape[1], y), (0, 255, 0), 1)

# if check.shape[1] > 1600:
#     sc = 1600 / check.shape[1]
#     check = cv2.resize(check, None, fx=sc, fy=sc)

# cv2.imwrite(str(output_dir / 'rectification_check.png'), check)
# cv2.imshow("Rectification Check", check)
# print(f"\n  Check: features align on green lines?")
# print(f"  Press any key...")
# cv2.waitKey(0)
# cv2.destroyAllWindows()

# # Final
# all_good = ret_s < 3.0 and bl_error_pct < 20

# if all_good:
#     print(f"\n  CALIBRATION OK!")
#     print(f"  Next: python scripts/step8_stereo_measure.py")
# else:
#     print(f"\n  CALIBRATION NEEDS IMPROVEMENT!")
#     print(f"  - Retake photos with step4_autofocus_friendly.py")
#     print(f"  - Hold board still longer before capture")

# print(f"\n  DONE!")


#!/usr/bin/env python3
"""
# FILE: scripts/step5_run_calibration_fixed.py

# Fixes the "individual calibration great, stereo error huge" problem.
# Root cause: findChessboardCorners can return the corner list starting
# from either end (180-degree ambiguity of a plain checkerboard). When the
# LEFT list starts top-left and the RIGHT list starts bottom-right, every
# correspondence is scrambled -> stereo RMS ~20 px and a nonsense baseline.

# Fix: force a consistent corner ordering on BOTH images before matching,
# use CALIB_FIX_INTRINSIC (correct for the FIXED-FOCUS C270 — no autofocus),
# then print a per-pair error so bad pairs can be dropped.
# """

import cv2
import numpy as np
import glob
import os
from pathlib import Path

print("=" * 55)
print("  STEP 5: Stereo Calibration (correspondence-fixed)")
print("=" * 55)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ---- config -------------------------------------------------------------
SQUARE_SIZE = 0.025          # 25 mm in meters
CHECKERBOARD = (9, 7)        # inner corners (cols, rows)
ACTUAL_BASELINE_CM = 7.5     # your ruler measurement
DROP_THRESHOLD_PX = 1.0      # drop pairs whose per-pair error exceeds this
criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

# ---- helpers ------------------------------------------------------------
def reorder_corners(corners):
    """Force index 0 to be the top-left-most corner (smallest x+y).
    Removes the 180-degree start-point ambiguity so LEFT and RIGHT
    lists describe the same physical corners in the same order."""
    pts = corners.reshape(-1, 2)
    if pts[0, 0] + pts[0, 1] > pts[-1, 0] + pts[-1, 1]:
        corners = corners[::-1].copy()
    return corners

def pair_epipolar_error(ptsL, ptsR, F):
    """Average symmetric distance of corners to their epipolar lines (px).
    A correctly-matched pair is ~sub-pixel; a flipped/desynced pair is huge."""
    pL = ptsL.reshape(-1, 2)
    pR = ptsR.reshape(-1, 2)
    lR = cv2.computeCorrespondEpilines(pL.reshape(-1, 1, 2), 1, F).reshape(-1, 3)
    lL = cv2.computeCorrespondEpilines(pR.reshape(-1, 1, 2), 2, F).reshape(-1, 3)
    err, n = 0.0, 0
    for i in range(len(pL)):
        err += abs(pR[i, 0]*lR[i, 0] + pR[i, 1]*lR[i, 1] + lR[i, 2])
        err += abs(pL[i, 0]*lL[i, 0] + pL[i, 1]*lL[i, 1] + lL[i, 2])
        n += 2
    return err / n

# ---- object points ------------------------------------------------------
objp = np.zeros((CHECKERBOARD[0] * CHECKERBOARD[1], 3), np.float32)
objp[:, :2] = np.mgrid[0:CHECKERBOARD[0], 0:CHECKERBOARD[1]].T.reshape(-1, 2)
objp *= SQUARE_SIZE

# ---- load + detect ------------------------------------------------------
left_imgs  = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'left'  / '*.png')))
right_imgs = sorted(glob.glob(str(PROJECT_ROOT / 'calib' / 'right' / '*.png')))
print(f"\n  Left: {len(left_imgs)}, Right: {len(right_imgs)}")
if not left_imgs:
    print("  ERROR: no images."); raise SystemExit

objpoints, ptsL, ptsR, names = [], [], [], []
image_size = None

for lp, rp in zip(left_imgs, right_imgs):
    L = cv2.imread(lp, cv2.IMREAD_GRAYSCALE)
    R = cv2.imread(rp, cv2.IMREAD_GRAYSCALE)
    if image_size is None:
        image_size = L.shape[::-1]
    rl, cl = cv2.findChessboardCorners(L, CHECKERBOARD)
    rr, cr = cv2.findChessboardCorners(R, CHECKERBOARD)
    if rl and rr:
        cl = cv2.cornerSubPix(L, cl, (11, 11), (-1, -1), criteria)
        cr = cv2.cornerSubPix(R, cr, (11, 11), (-1, -1), criteria)
        # *** the fix: consistent ordering on BOTH sides ***
        cl = reorder_corners(cl)
        cr = reorder_corners(cr)
        objpoints.append(objp)
        ptsL.append(cl)
        ptsR.append(cr)
        names.append(os.path.basename(lp))

print(f"  Good pairs: {len(objpoints)}")
if len(objpoints) < 8:
    print("  Not enough pairs."); raise SystemExit

# ---- individual calibration (intrinsics) --------------------------------
ret_l, K1, D1, *_ = cv2.calibrateCamera(objpoints, ptsL, image_size, None, None)
ret_r, K2, D2, *_ = cv2.calibrateCamera(objpoints, ptsR, image_size, None, None)
print(f"\n  LEFT  RMS {ret_l:.4f}  fx={K1[0,0]:.1f}")
print(f"  RIGHT RMS {ret_r:.4f}  fx={K2[0,0]:.1f}")

# ---- stereo calibration (fixed intrinsics — C270 is fixed-focus) --------
s_criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-6)
ret_s, K1, D1, K2, D2, Rmat, T, E, F = cv2.stereoCalibrate(
    objpoints, ptsL, ptsR, K1, D1, K2, D2, image_size,
    criteria=s_criteria, flags=cv2.CALIB_FIX_INTRINSIC)

baseline_cm = np.linalg.norm(T) * 100
print(f"\n  Stereo RMS: {ret_s:.4f} px")
print(f"  Baseline:   {baseline_cm:.2f} cm  (ruler: {ACTUAL_BASELINE_CM} cm)")

# ---- per-pair diagnostic ------------------------------------------------
print("\n  Per-pair epipolar error (flags scrambled/desynced pairs):")
errs = [pair_epipolar_error(l, r, F) for l, r in zip(ptsL, ptsR)]
for name, e in zip(names, errs):
    flag = "  <-- DROP" if e > DROP_THRESHOLD_PX else ""
    print(f"    {name}: {e:.3f} px{flag}")

# ---- optional: drop outliers and recalibrate ----------------------------
keep = [i for i, e in enumerate(errs) if e <= DROP_THRESHOLD_PX]
if 0 < len(keep) < len(objpoints):
    print(f"\n  Recalibrating on {len(keep)}/{len(objpoints)} clean pairs...")
    op = [objpoints[i] for i in keep]
    pl = [ptsL[i] for i in keep]
    pr = [ptsR[i] for i in keep]
    ret_s, K1, D1, K2, D2, Rmat, T, E, F = cv2.stereoCalibrate(
        op, pl, pr, K1, D1, K2, D2, image_size,
        criteria=s_criteria, flags=cv2.CALIB_FIX_INTRINSIC)
    baseline_cm = np.linalg.norm(T) * 100
    print(f"  New stereo RMS: {ret_s:.4f} px")
    print(f"  New baseline:   {baseline_cm:.2f} cm")

# ---- verdict ------------------------------------------------------------
print("\n  " + "=" * 45)
if ret_s < 1.0 and abs(baseline_cm - ACTUAL_BASELINE_CM) < 1.0:
    print("  FIXED — correspondence is correct now.")
elif ret_s < 1.0:
    print("  Stereo RMS good, but baseline still off:")
    print("  check your ruler measurement and SQUARE_SIZE.")
else:
    print("  Still high after the ordering fix -> likely DESYNC.")
    print("  The two C270s caught different board poses.")
    print("  Recapture: hold board dead still, grab L+R back-to-back.")
print("  " + "=" * 45)

# ---- rectify + save -----------------------------------------------------
R1, R2, P1, P2, Q, _, _ = cv2.stereoRectify(
    K1, D1, K2, D2, image_size, Rmat, T,
    flags=cv2.CALIB_ZERO_DISPARITY, alpha=0)
m1l, m2l = cv2.initUndistortRectifyMap(K1, D1, R1, P1, image_size, cv2.CV_32FC1)
m1r, m2r = cv2.initUndistortRectifyMap(K2, D2, R2, P2, image_size, cv2.CV_32FC1)

out = PROJECT_ROOT / 'output'
os.makedirs(out, exist_ok=True)
np.savez(str(out / 'stereo_calib.npz'),
         K1=K1, D1=D1, K2=K2, D2=D2, R=Rmat, T=T, Q=Q,
         image_size=np.array(image_size),
         map1_left=m1l, map2_left=m2l, map1_right=m1r, map2_right=m2r,
         baseline=np.array([np.linalg.norm(T)]))
print(f"\n  Saved: output/stereo_calib.npz")
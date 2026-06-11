import numpy as np
import cv2
import os

print("═" * 50)
print("  STEP 3: make Checkerboard ")
print("═" * 50)

rows = 6
cols = 9
square_mm = 25

squares_h = rows + 1
squares_w = cols + 1
px = 100

img = np.ones((squares_h * px, squares_w * px), dtype=np.uint8) * 255

for i in range(squares_h):
    for j in range(squares_w):
        if (i + j) % 2 == 0:
            img[i*px:(i+1)*px, j*px:(j+1)*px] = 0

os.makedirs('output', exist_ok=True)
cv2.imwrite('output/checkerboard(9,6).png', img)

print(f"\n  ✓ output/checkerboard(9,6).png saved")
print(f"  Inner corners: {cols}×{rows}")
print(f"  Target square size: {square_mm}mm")
print()
print()
print("✓ STEP 3 DONE!")
print("  Next: python scripts/step4_capture_calib.py")
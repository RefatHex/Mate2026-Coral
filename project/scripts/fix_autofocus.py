"""
FILE: scripts/fix_autofocus.py
Check autofocus status and try to turn it OFF
"""

import cv2
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

with open(str(PROJECT_ROOT / 'output' / 'camera_config.json'), 'r') as f:
    config = json.load(f)

LEFT_ID = config['left_cam_id']
RIGHT_ID = config['right_cam_id']

print("=" * 55)
print("  AUTOFOCUS CHECK AND FIX")
print("=" * 55)

for name, cam_id in [("LEFT", LEFT_ID), ("RIGHT", RIGHT_ID)]:
    print(f"\n  --- {name} Camera (ID={cam_id}) ---")
    
    cap = cv2.VideoCapture(cam_id, cv2.CAP_DSHOW)
    
    if not cap.isOpened():
        print(f"    ERROR: Cannot open camera {cam_id}")
        continue
    
    # Read current settings
    af_before = cap.get(cv2.CAP_PROP_AUTOFOCUS)
    focus_before = cap.get(cv2.CAP_PROP_FOCUS)
    
    print(f"    BEFORE:")
    print(f"      Autofocus: {af_before} (0=OFF, 1=ON)")
    print(f"      Focus:     {focus_before}")
    
    # Try to turn OFF autofocus
    cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    
    # Set fixed focus (try different values)
    # Lower value = focus farther away
    # Higher value = focus closer
    # 30-50 is usually good for 30-100cm distance
    cap.set(cv2.CAP_PROP_FOCUS, 40)
    
    # Read settings again
    af_after = cap.get(cv2.CAP_PROP_AUTOFOCUS)
    focus_after = cap.get(cv2.CAP_PROP_FOCUS)
    
    print(f"    AFTER:")
    print(f"      Autofocus: {af_after} (0=OFF, 1=ON)")
    print(f"      Focus:     {focus_after}")
    
    if af_after == 0:
        print(f"    OK: Autofocus turned OFF!")
    else:
        print(f"    WARNING: Autofocus could not be turned off via code!")
        print(f"    You need to do it MANUALLY (see below)")
    
    cap.release()

print(f"""
  {'=' * 55}
  
  If autofocus could NOT be turned off via code:
  
  WINDOWS MANUAL METHOD:
  ──────────────────────
  1. Open Windows Settings
  2. Bluetooth & devices → Cameras
  3. Click your camera
  4. Find "Focus" or "Autofocus" option
  5. Switch to MANUAL
  6. Set focus so checkerboard is sharp at 30-80cm
  
  OR try this:
  1. Open "Camera" app in Windows
  2. Go to Settings (gear icon)
  3. Look for focus options
  
  OR try AMCAP software:
  1. Download AMCAP (free camera tool)
  2. Options → Video Capture Filter
  3. Camera Control tab
  4. Uncheck "Auto" next to Focus
  5. Set focus slider manually
  
  {'=' * 55}
""")
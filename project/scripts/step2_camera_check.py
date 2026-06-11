import cv2
import json
import os
from pathlib import Path

print("═" * 50)
print("  STEP 2: Camera Check")
print("═" * 50)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
output_dir = PROJECT_ROOT / 'output'
config_path = output_dir / 'camera_config.json'

# Camera খোঁজো
found = []
for i in range(10):
    # Use default backend — CAP_DSHOW cannot capture by index on some Windows systems.
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            print(f"  Camera {i}: ✓ ({w}x{h})")
            found.append(i)
        cap.release()

if len(found) < 2:
    print("\n need 2 camera ")
    exit()

LEFT_ID = found[1]
RIGHT_ID = found[0]

print(f"\n  LEFT  camera = {LEFT_ID}")
print(f"  RIGHT camera = {RIGHT_ID}")
print("  Display order: LEFT | RIGHT")

config = {
    'left_cam_id': LEFT_ID,
    'right_cam_id': RIGHT_ID,
    'width': 640,
    'height': 480
}

os.makedirs(output_dir, exist_ok=True)
with open(config_path, 'w') as f:
    json.dump(config, f, indent=2)

print(f"  Camera config saved: {config_path}")

# Live preview
print("\n  Live preview... Q = quit")

cap_l = cv2.VideoCapture(LEFT_ID)
cap_r = cv2.VideoCapture(RIGHT_ID)
cap_l.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap_l.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap_r.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap_r.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

while True:
    ret_l, fl = cap_l.read()
    ret_r, fr = cap_r.read()
    if not ret_l or not ret_r:
        break

    left_view = fl.copy()
    right_view = fr.copy()

    cv2.putText(left_view, f"LEFT (ID={LEFT_ID})", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(right_view, f"RIGHT (ID={RIGHT_ID})", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    # Always show LEFT panel first, then RIGHT panel.
    combined = cv2.hconcat([left_view, right_view])
    cv2.imshow("Camera Check - Q to quit", combined)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap_l.release()
cap_r.release()
cv2.destroyAllWindows()
print("\n✓ STEP 2 DONE — Camera OK!")
print("  Next: python scripts/step3_make_checkerboard.py")
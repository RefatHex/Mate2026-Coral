
import cv2
import os
import json
import time

print("═" * 50)
print("  STEP 9: Survey Photos ")
print("═" * 50)

with open('output/camera_config.json', 'r') as f:
    config = json.load(f)

CAM_ID = config['left_cam_id']  
SAVE_DIR = 'survey_photos'
os.makedirs(SAVE_DIR, exist_ok=True)

cap = cv2.VideoCapture(CAM_ID)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

count = 0

print(f"\n  Camera: {CAM_ID}")

print()
print("  SPACE = Photo,  Q = quit")
print("═" * 50)

while True:
    ret, frame = cap.read()
    if not ret:
        break
    
    show = frame.copy()
    angle = (count % 24) * 15
    round_n = (count // 24) + 1
    
    cv2.putText(show, f"Photo: {count}  Round: {round_n}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.putText(show, f"Mug ~{angle} deg ghorao", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    
    if count > 0 and count % 24 == 0:
        cv2.putText(show, "CAMERA HEIGHT CHANGE KORO!", (10, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    cv2.putText(show, "SPACE=Photo  Q=Done", (10, 460),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    cv2.imshow("Survey Capture", show)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        cv2.imwrite(os.path.join(SAVE_DIR, f'mug_{count:04d}.jpg'),
                    frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
        count += 1
        print(f"  ✓ Photo {count}")
        time.sleep(0.2)
    elif key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

print(f"\n  total: {count} photod")
if count >= 50:
    print("  ✓ perfect!")
else:
    print(f"  ⚠️ ts=ake more photos")

print("\n✓ STEP 9 DONE!")

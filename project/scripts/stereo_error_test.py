import cv2
import numpy as np

cap_left = cv2.VideoCapture(0)
cap_right = cv2.VideoCapture(1)

cap_left.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap_left.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

cap_right.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap_right.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

orb = cv2.ORB_create(2000)
bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

while True:
    ret1, frame_left = cap_left.read()
    ret2, frame_right = cap_right.read()

    if not ret1 or not ret2:
        print("Camera read failed")
        break

    gray_left = cv2.cvtColor(frame_left, cv2.COLOR_BGR2GRAY)
    gray_right = cv2.cvtColor(frame_right, cv2.COLOR_BGR2GRAY)

    kp1, des1 = orb.detectAndCompute(gray_left, None)
    kp2, des2 = orb.detectAndCompute(gray_right, None)

    vertical_errors = []
    horizontal_errors = []

    if des1 is not None and des2 is not None:
        matches = bf.match(des1, des2)
        matches = sorted(matches, key=lambda x: x.distance)

        for m in matches[:50]:
            x1, y1 = kp1[m.queryIdx].pt
            x2, y2 = kp2[m.trainIdx].pt

            vertical_errors.append(abs(y1 - y2))
            horizontal_errors.append(abs(x1 - x2))

        avg_vertical_error = np.mean(vertical_errors) if vertical_errors else 0
        avg_horizontal_error = np.mean(horizontal_errors) if horizontal_errors else 0
    else:
        avg_vertical_error = 0
        avg_horizontal_error = 0

    # Status text
    status_text1 = f"Vertical Error: {avg_vertical_error:.2f} px"
    status_text2 = f"Horizontal Error: {avg_horizontal_error:.2f} px"

    if avg_vertical_error < 2:
        alignment_status = "GOOD ALIGNMENT"
        color = (0, 255, 0)
    elif avg_vertical_error < 5:
        alignment_status = "OK"
        color = (0, 255, 255)
    else:
        alignment_status = "MISALIGNED"
        color = (0, 0, 255)

    cv2.putText(frame_left, status_text1, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

    cv2.putText(frame_left, status_text2, (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,255,255), 2)

    cv2.putText(frame_left, alignment_status, (20, 120),
                cv2.FONT_HERSHEY_SIMPLEX, 1, color, 3)

    combined = np.hstack((frame_left, frame_right))

    height = combined.shape[0]
    width = combined.shape[1]
    for y in range(0, height, 60):
        cv2.line(combined, (0, y), (width, y), (255, 0, 0), 1)

    cv2.imshow("Stereo Alignment Test", combined)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap_left.release()
cap_right.release()
cv2.destroyAllWindows()
import cv2

cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # force DirectShow on Windows

if not cap.isOpened():
    print("❌ Camera not opened")
else:
    print("✅ Camera opened successfully")
    ret, frame = cap.read()
    if ret:
        print("✅ Frame captured, size:", frame.shape)
    else:
        print("⚠️ Camera opened but no frames received")

cap.release()

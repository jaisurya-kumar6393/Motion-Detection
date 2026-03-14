"""
Camera Diagnostic Tool
This script helps identify camera issues and suggests solutions
"""

import cv2
import sys
import platform

print("=" * 60)
print("🔍 CAMERA DIAGNOSTIC TOOL")
print("=" * 60)

print(f"\n📋 System Information:")
print(f"   OS: {platform.system()} {platform.release()}")
print(f"   Python: {sys.version.split()[0]}")
print(f"   OpenCV: {cv2.__version__}")

print("\n" + "=" * 60)
print("🎥 Testing Camera Indexes (0-4)...")
print("=" * 60)

available_cameras = []

backends = []
if platform.system() == "Windows":
    backends = [
        (cv2.CAP_DSHOW, "DirectShow"),
        (cv2.CAP_MSMF, "Media Foundation"),
        (cv2.CAP_ANY, "Default")
    ]
elif platform.system() == "Linux":
    backends = [
        (cv2.CAP_V4L2, "V4L2"),
        (cv2.CAP_ANY, "Default")
    ]
else:  # macOS
    backends = [
        (cv2.CAP_AVFOUNDATION, "AVFoundation"),
        (cv2.CAP_ANY, "Default")
    ]

for index in range(5):
    print(f"\n📹 Testing Camera Index {index}:")
    
    for backend, backend_name in backends:
        print(f"   Trying with {backend_name}...", end=" ")
        
        try:
            cap = cv2.VideoCapture(index, backend)
            
            if cap.isOpened():
                ret, frame = cap.read()
                
                if ret and frame is not None:
                    h, w = frame.shape[:2]
                    print(f"✅ SUCCESS! Resolution: {w}x{h}")
                    
                    available_cameras.append({
                        'index': index,
                        'backend': backend_name,
                        'resolution': f"{w}x{h}"
                    })
                    
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    print(f"      FPS: {fps}")
                    print(f"      Backend Code: {backend}")
                    
                    cap.release()
                    break
                else:
                    print("⚠️ Opened but can't read frames")
                    cap.release()
            else:
                print("❌ Failed to open")
        except Exception as e:
            print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("📊 SUMMARY")
print("=" * 60)

if available_cameras:
    print(f"✅ Found {len(available_cameras)} working camera(s):\n")
    for cam in available_cameras:
        print(f"   Camera {cam['index']}: {cam['backend']} - {cam['resolution']}")
    
    print("\n💡 RECOMMENDATION:")
    print(f"   Use Camera Index: {available_cameras[0]['index']}")
    print(f"   Backend: {available_cameras[0]['backend']}")
    
    print("\n✅ Your camera is working! If the web app still shows 'Disconnected':")
    print("   1. Make sure no other app is using the camera")
    print("   2. Restart the Flask server")
    print("   3. Check browser console for errors (F12)")
    print("   4. Try accessing http://localhost:5000/api/test-camera")
else:
    print("❌ No working cameras found!\n")
    print("🔧 TROUBLESHOOTING STEPS:\n")
    
    if platform.system() == "Windows":
        print("   1. Check Windows Camera Privacy Settings:")
        print("      Settings > Privacy > Camera")
        print("      - Allow apps to access camera: ON")
        print("      - Allow desktop apps to access camera: ON")
        print()
        print("   2. Check Device Manager:")
        print("      - Open Device Manager")
        print("      - Look for 'Cameras' or 'Imaging Devices'")
        print("      - Ensure camera is not disabled")
        print()
        print("   3. Close other applications using camera:")
        print("      - Zoom, Teams, Skype, Discord, OBS")
        print()
        print("   4. Try updating camera drivers")
        print()
        print("   5. Restart your computer")
    
    elif platform.system() == "Linux":
        print("   1. Check if camera is detected:")
        print("      ls -l /dev/video*")
        print()
        print("   2. Check permissions:")
        print("      sudo usermod -a -G video $USER")
        print()
        print("   3. Install v4l-utils:")
        print("      sudo apt-get install v4l-utils")
        print("      v4l2-ctl --list-devices")
    
    else:  # macOS
        print("   1. Check System Preferences:")
        print("      Security & Privacy > Camera")
        print()
        print("   2. Grant terminal/Python camera access")
        print()
        print("   3. Close other apps using camera")

print("\n" + "=" * 60)

if available_cameras:
    print("\n🎬 Would you like to test the camera with a live preview? (y/n): ", end="")
    choice = input().lower()
    
    if choice == 'y':
        index = available_cameras[0]['index']
        print(f"\n📹 Opening camera {index}... Press 'q' to quit")
        
        cap = cv2.VideoCapture(index)
        
        if cap.isOpened():
            print("✅ Camera opened! Window should appear...")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("❌ Failed to read frame")
                    break
                
                frame = cv2.flip(frame, 1)
                
                cv2.putText(frame, "Camera Test - Press 'q' to quit", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.7, (0, 255, 0), 2)
                
                cv2.imshow("Camera Test", frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
            
            cap.release()
            cv2.destroyAllWindows()
            print("✅ Camera test complete!")
        else:
            print("❌ Failed to open camera")

print("\n" + "=" * 60)
print("✅ Diagnostic Complete!")
print("=" * 60)
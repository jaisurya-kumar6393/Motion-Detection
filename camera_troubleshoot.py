"""
Advanced Camera Troubleshooting Tool
Run this to identify camera issues
"""

import cv2
import sys
import platform
import subprocess

print("=" * 70)
print("🔍 ADVANCED CAMERA DIAGNOSTIC TOOL")
print("=" * 70)

# System Info
print(f"\n📋 System Information:")
print(f"   OS: {platform.system()} {platform.release()}")
print(f"   Python: {sys.version.split()[0]}")
print(f"   OpenCV: {cv2.__version__}")

# Check if running as admin (Windows)
if platform.system() == "Windows":
    try:
        import ctypes
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        print(f"   Admin Rights: {'Yes' if is_admin else 'No'}")
    except:
        print(f"   Admin Rights: Unknown")

print("\n" + "=" * 70)
print("🎥 Testing Camera Indexes...")
print("=" * 70)

available_cameras = []

# Define backends based on OS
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

# Test indexes 0-4
for index in range(5):
    print(f"\n🎬 Testing Camera Index {index}:")
    
    for backend, backend_name in backends:
        print(f"   Trying {backend_name}...", end=" ")
        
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
                        'backend_code': backend,
                        'resolution': f"{w}x{h}"
                    })
                    
                    # Get additional properties
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
                    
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

print("\n" + "=" * 70)
print("📊 DIAGNOSTIC SUMMARY")
print("=" * 70)

if available_cameras:
    print(f"\n✅ Found {len(available_cameras)} working camera(s):")
    for cam in available_cameras:
        print(f"\n   Camera Index: {cam['index']}")
        print(f"   Backend: {cam['backend']}")
        print(f"   Backend Code: {cam['backend_code']}")
        print(f"   Resolution: {cam['resolution']}")
    
    print("\n" + "=" * 70)
    print("💡 SOLUTION FOR YOUR FLASK APP:")
    print("=" * 70)
    best_cam = available_cameras[0]
    print(f"\nIn motion_detect_api.py, modify the initialize_camera function:")
    print(f"\n1. Use Camera Index: {best_cam['index']}")
    print(f"2. Use Backend Code: {best_cam['backend_code']}")
    print(f"\nRecommended code:")
    print(f"   self.cap = cv2.VideoCapture({best_cam['index']}, {best_cam['backend_code']})")
    
else:
    print("\n❌ NO WORKING CAMERAS FOUND!")
    print("\n" + "=" * 70)
    print("🔧 TROUBLESHOOTING STEPS:")
    print("=" * 70)
    
    if platform.system() == "Windows":
        print("\n1️⃣ CHECK WINDOWS CAMERA SETTINGS:")
        print("   • Press Win + I to open Settings")
        print("   • Go to: Privacy & Security > Camera")
        print("   • Enable: 'Let apps access your camera'")
        print("   • Enable: 'Let desktop apps access your camera'")
        
        print("\n2️⃣ CHECK DEVICE MANAGER:")
        print("   • Press Win + X > Device Manager")
        print("   • Look for 'Cameras' or 'Imaging Devices'")
        print("   • Right-click camera > Enable (if disabled)")
        print("   • Right-click camera > Update Driver")
        
        print("\n3️⃣ CHECK IF OTHER APPS ARE USING CAMERA:")
        print("   • Close: Zoom, Teams, Skype, Discord, OBS, Camera app")
        print("   • Open Task Manager (Ctrl+Shift+Esc)")
        print("   • End any process using the camera")
        
        print("\n4️⃣ TEST WITH WINDOWS CAMERA APP:")
        print("   • Press Win + S, search 'Camera'")
        print("   • If Camera app works, the issue is with Python/OpenCV")
        
        print("\n5️⃣ REINSTALL CAMERA DRIVERS:")
        print("   • Device Manager > Right-click camera > Uninstall")
        print("   • Restart computer (drivers will reinstall)")
        
        print("\n6️⃣ CHECK ANTIVIRUS/FIREWALL:")
        print("   • Temporarily disable antivirus")
        print("   • Add Python to antivirus exceptions")
        
    elif platform.system() == "Linux":
        print("\n1️⃣ CHECK IF CAMERA IS DETECTED:")
        print("   Run: ls -l /dev/video*")
        
        print("\n2️⃣ CHECK PERMISSIONS:")
        print("   Run: sudo usermod -a -G video $USER")
        print("   Then logout and login again")
        
        print("\n3️⃣ INSTALL V4L UTILS:")
        print("   Run: sudo apt-get install v4l-utils")
        print("   Run: v4l2-ctl --list-devices")
        
    else:  # macOS
        print("\n1️⃣ CHECK SYSTEM PREFERENCES:")
        print("   • System Preferences > Security & Privacy > Camera")
        print("   • Grant Terminal/Python camera access")
        
        print("\n2️⃣ RESET CAMERA PERMISSIONS:")
        print("   Run: tccutil reset Camera")

print("\n" + "=" * 70)

# Offer live test if camera found
if available_cameras:
    print("\n🎬 Would you like to test camera with live preview? (y/n): ", end="")
    try:
        choice = input().lower()
        
        if choice == 'y':
            best_cam = available_cameras[0]
            print(f"\n📹 Opening camera {best_cam['index']} with {best_cam['backend']}...")
            print("Press 'q' to quit")
            
            cap = cv2.VideoCapture(best_cam['index'], best_cam['backend_code'])
            
            if cap.isOpened():
                print("✅ Camera window should appear...")
                
                frame_count = 0
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        print("❌ Failed to read frame")
                        break
                    
                    frame_count += 1
                    frame = cv2.flip(frame, 1)
                    
                    # Add info overlay
                    cv2.putText(frame, f"Camera Test - Frame {frame_count}", 
                               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.7, (0, 255, 0), 2)
                    cv2.putText(frame, "Press 'q' to quit", 
                               (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 
                               0.7, (0, 255, 0), 2)
                    
                    cv2.imshow("Camera Test - Press 'q' to quit", frame)
                    
                    if cv2.waitKey(1) & 0xFF == ord('q'):
                        break
                
                cap.release()
                cv2.destroyAllWindows()
                print(f"✅ Camera test complete! Captured {frame_count} frames")
            else:
                print("❌ Failed to open camera for live test")
    except KeyboardInterrupt:
        print("\n⏹️ Test cancelled by user")

print("\n" + "=" * 70)
print("✅ Diagnostic Complete!")
print("=" * 70)

# Additional Windows-specific checks
if platform.system() == "Windows" and not available_cameras:
    print("\n" + "=" * 70)
    print("🔍 ADDITIONAL WINDOWS CHECKS:")
    print("=" * 70)
    
    print("\n📋 Checking for camera in Device Manager...")
    try:
        result = subprocess.run(
            ['powershell', '-Command', 
             'Get-PnpDevice | Where-Object {$_.Class -eq "Camera" -or $_.Class -eq "Image"}'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.stdout:
            print("✅ Camera devices found:")
            print(result.stdout)
        else:
            print("❌ No camera devices found in Device Manager")
    except Exception as e:
        print(f"⚠️ Could not check Device Manager: {e}")

print("\n💬 If still having issues, please provide:")
print("   1. Your OS and version")
print("   2. Camera model/type (built-in, USB, etc.)")
print("   3. Output from this diagnostic script")
print("   4. Whether Windows Camera app works")
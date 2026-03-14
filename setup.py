"""
Advanced Motion Detection System - Setup Script
Automatically installs and configures all dependencies
"""

import subprocess
import sys
import os
import platform

def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")

def install_package(package, optional=False):
    """Install a Python package using pip."""
    try:
        print(f"📦 Installing {package}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        print(f"✅ {package} installed successfully!")
        return True
    except subprocess.CalledProcessError:
        if optional:
            print(f"⚠️  {package} installation failed (optional feature)")
            return False
        else:
            print(f"❌ {package} installation failed!")
            return False

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required!")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def main():
    print_header("🚀 Advanced Motion Detection System - Setup")
    
    print("This script will install all required dependencies for the")
    print("Advanced Motion Detection System with hand gesture control.\n")
    
    # Check Python version
    print_header("📋 Checking Requirements")
    if not check_python_version():
        sys.exit(1)
    
    print(f"💻 Operating System: {platform.system()} {platform.release()}")
    print(f"🏗️  Architecture: {platform.machine()}")
    
    # Upgrade pip
    print_header("⬆️  Upgrading pip")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
        print("✅ pip upgraded successfully!")
    except:
        print("⚠️  Could not upgrade pip, continuing anyway...")
    
    # Install core dependencies
    print_header("📦 Installing Core Dependencies")
    
    core_packages = [
        "opencv-python>=4.8.0",
        "numpy>=1.24.0",
        "Flask>=2.3.0",
        "flask-cors>=4.0.0",
        "mediapipe>=0.10.0",
        "pyautogui>=0.9.54",
        "Pillow>=9.5.0",
        "requests>=2.31.0"
    ]
    
    success = True
    for package in core_packages:
        if not install_package(package):
            success = False
    
    if not success:
        print("\n❌ Some core packages failed to install!")
        print("   Please install them manually using:")
        print("   pip install -r requirements.txt")
        sys.exit(1)
    
    # Install optional features
    print_header("🎯 Installing Optional Features")
    
    # Voice Control
    print("\n🎤 Voice Control (Optional)")
    print("   This enables voice command features")
    response = input("   Install voice control? (y/n): ").lower()
    
    if response == 'y':
        voice_packages = ["SpeechRecognition>=3.10.0", "pyaudio>=0.2.13"]
        for package in voice_packages:
            install_package(package, optional=True)
    
    # System Control (Volume/Brightness)
    if platform.system() == "Windows":
        print("\n⚙️  System Control (Optional)")
        print("   This enables volume and brightness control")
        response = input("   Install system control? (y/n): ").lower()
        
        if response == 'y':
            system_packages = [
                "pycaw>=20230407",
                "comtypes>=1.2.0",
                "screen-brightness-control>=0.21.0"
            ]
            for package in system_packages:
                install_package(package, optional=True)
    elif platform.system() == "Linux":
        print("\n⚙️  System Control (Optional)")
        print("   This enables volume and brightness control")
        response = input("   Install system control? (y/n): ").lower()
        
        if response == 'y':
            system_packages = [
                "pulsectl>=22.0.0",
                "screen-brightness-control>=0.21.0"
            ]
            for package in system_packages:
                install_package(package, optional=True)
    
    # Test camera
    print_header("📷 Testing Camera")
    print("Checking if camera is accessible...")
    
    try:
        import cv2
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print("✅ Camera test successful!")
                print(f"   Resolution: {frame.shape[1]}x{frame.shape[0]}")
            else:
                print("⚠️  Camera opened but cannot read frames")
                print("   You may need to check camera permissions")
            cap.release()
        else:
            print("❌ Cannot open camera")
            print("   Please check:")
            print("   1. Camera is connected")
            print("   2. No other app is using camera")
            print("   3. Camera permissions are granted")
    except Exception as e:
        print(f"❌ Camera test failed: {e}")
    
    # Create necessary directories
    print_header("📁 Creating Directories")
    directories = ["motion_captures", "screenshots", "logs"]
    for dir_name in directories:
        if not os.path.exists(dir_name):
            os.makedirs(dir_name)
            print(f"✅ Created {dir_name}/ directory")
        else:
            print(f"ℹ️  {dir_name}/ directory already exists")
    
    # Summary
    print_header("✨ Setup Complete!")
    
    print("🎉 Installation finished successfully!")
    print("\n📋 Next Steps:")
    print("   1. Test your camera:")
    print("      python diagnose_camera.py")
    print("\n   2. Start the server:")
    print("      python motion_detect_api.py")
    print("\n   3. Open your browser:")
    print("      http://localhost:5000")
    print("\n   4. Read the documentation:")
    print("      Check FEATURES.md for complete feature guide")
    
    print("\n💡 Tips:")
    print("   • Use Ctrl+C to stop the server")
    print("   • Check console for any errors")
    print("   • Ensure good lighting for hand tracking")
    print("   • Keep hand 1-2 feet from camera")
    
    print("\n⌨️  Keyboard Shortcuts:")
    print("   Ctrl+S: Start/Stop Detection")
    print("   Ctrl+M: Toggle Mouse Control")
    print("   Ctrl+W: Toggle Air Writing")
    print("   Ctrl+K: Toggle Virtual Keyboard")
    print("   Ctrl+V: Toggle Voice Control")
    
    print("\n" + "=" * 70)
    print("  🚀 Ready to launch! Run: python motion_detect_api.py")
    print("=" * 70 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Setup failed with error: {e}")
        print("   Please check the error message and try again")
        sys.exit(1)
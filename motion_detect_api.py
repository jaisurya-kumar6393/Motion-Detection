"""
Advanced Motion Detection + Hand Gesture Tracking System
Complete Merged Version with All Features - IMPROVED MOUSE CONTROL
"""

import cv2
import numpy as np
import os
import time
import threading
import math
from datetime import datetime
from collections import deque
from flask import Flask, jsonify, send_from_directory, Response
from flask_cors import CORS
import mediapipe as mp
import pyautogui

# Configure PyAutoGUI
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.001

# Optional imports for advanced features
try:
    import speech_recognition as sr
    SPEECH_AVAILABLE = True
except:
    SPEECH_AVAILABLE = False
    print("⚠️  speech_recognition not available. Voice control disabled.")

try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from comtypes import CLSCTX_ALL
    import screen_brightness_control as sbc
    SYSTEM_CONTROL_AVAILABLE = True
except:
    SYSTEM_CONTROL_AVAILABLE = False
    print("⚠️  System control libraries not available.")

# ===== Flask App =====
app = Flask(__name__)
CORS(app)


# ===== Motion Detection Engine =====
class SimpleMotionDetector:
    def __init__(self, sensitivity=5000, output_dir="motion_captures"):
        self.cap = None
        self.output_dir = output_dir
        self.sensitivity = sensitivity
        self.camera_initialized = False
        self.last_error = None
        os.makedirs(self.output_dir, exist_ok=True)

        # MediaPipe setup
        try:
            self.hands = mp.solutions.hands.Hands(
                max_num_hands=1,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.mp_draw = mp.solutions.drawing_utils
            print("✅ MediaPipe initialized successfully")
        except Exception as e:
            print(f"❌ MediaPipe initialization error: {e}")
            self.hands = None
            
        self.hand_position = None
        self.hand_landmarks_full = None
        
        # Mouse control state
        self.mouse_control_active = False
        self.last_pinch_state = False
        self.last_mouse_x = 0
        self.last_mouse_y = 0
        
        # Air writing state
        self.air_writing_active = False
        self.writing_points = deque(maxlen=500)
        self.recognized_text = ""
        
        # Virtual keyboard state
        self.keyboard_active = False
        self.typed_text = ""
        
        # Gesture recognition state
        self.last_gesture = None
        self.gesture_cooldown = 0
        
        # Volume control (if available)
        if SYSTEM_CONTROL_AVAILABLE:
            try:
                devices = AudioUtilities.GetSpeakers()
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                self.volume_control = interface.QueryInterface(IAudioEndpointVolume)
            except:
                self.volume_control = None
        else:
            self.volume_control = None
        
        # Voice recognition state
        self.voice_control_active = False
        self.recognizer = sr.Recognizer() if SPEECH_AVAILABLE else None
        self.last_voice_command = None

    def initialize_camera(self, camera_index=0):
        """Initialize camera with multiple backend attempts."""
        print(f"\n📹 Attempting to open camera at index {camera_index}...")
        
        if self.cap:
            try:
                self.cap.release()
                time.sleep(0.5)
            except:
                pass
        
        backends = [
            (cv2.CAP_DSHOW, "DirectShow (Recommended for Windows)"),
            (cv2.CAP_MSMF, "Media Foundation"),
            (cv2.CAP_ANY, "Default Backend")
        ]
        
        for backend, name in backends:
            print(f"   📡 Trying {name}...")
            try:
                self.cap = cv2.VideoCapture(camera_index, backend)
                time.sleep(0.3)
                
                if self.cap.isOpened():
                    for attempt in range(3):
                        ret, frame = self.cap.read()
                        if ret and frame is not None:
                            h, w = frame.shape[:2]
                            print(f"   ✅ SUCCESS with {name}")
                            print(f"   📐 Resolution: {w}x{h}")
                            
                            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                            self.cap.set(cv2.CAP_PROP_FPS, 30)
                            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                            
                            self.camera_initialized = True
                            self.last_error = None
                            return True
                        time.sleep(0.1)
                    
                    print(f"   ⚠️  Camera opened but cannot read frames")
                    self.cap.release()
                else:
                    print(f"   ❌ Failed to open with {name}")
                    
            except Exception as e:
                print(f"   ❌ Exception with {name}: {e}")
                self.last_error = str(e)
        
        print("\n❌ ALL CAMERA INITIALIZATION ATTEMPTS FAILED")
        self.camera_initialized = False
        self.last_error = "Failed to initialize camera with all backends"
        return False

    def is_camera_available(self):
        """Check if camera is available."""
        if not self.cap or not self.cap.isOpened():
            return False
        try:
            ret, frame = self.cap.read()
            return ret and frame is not None
        except:
            return False

    def get_background(self, frames_to_average=10):
        """Dummy calibration for gesture mode."""
        if not self.cap or not self.cap.isOpened():
            print("⚠️  Camera not initialized")
            return False
        print("✅ Background calibration skipped (gesture mode)")
        return True

    def calculate_distance(self, point1, point2):
        """Calculate Euclidean distance between two landmarks."""
        return np.sqrt((point1.x - point2.x)**2 + (point1.y - point2.y)**2)

    def is_pinching(self, hand_landmarks):
        """Detect if thumb and index finger are pinched."""
        if not hand_landmarks:
            return False
        try:
            thumb_tip = hand_landmarks.landmark[4]
            index_tip = hand_landmarks.landmark[8]
            distance = self.calculate_distance(thumb_tip, index_tip)
            return distance < 0.05
        except:
            return False
    
    def recognize_gesture(self, hand_landmarks):
        """Recognize specific hand gestures."""
        if not hand_landmarks:
            return None
        
        try:
            thumb_tip = hand_landmarks.landmark[4]
            index_tip = hand_landmarks.landmark[8]
            middle_tip = hand_landmarks.landmark[12]
            ring_tip = hand_landmarks.landmark[16]
            pinky_tip = hand_landmarks.landmark[20]
            
            index_base = hand_landmarks.landmark[5]
            middle_base = hand_landmarks.landmark[9]
            ring_base = hand_landmarks.landmark[13]
            pinky_base = hand_landmarks.landmark[17]
            
            index_extended = index_tip.y < index_base.y
            middle_extended = middle_tip.y < middle_base.y
            ring_extended = ring_tip.y < ring_base.y
            pinky_extended = pinky_tip.y < pinky_base.y
            
            if index_extended and middle_extended and not ring_extended and not pinky_extended:
                return "PEACE"
            elif not index_extended and not middle_extended and not ring_extended and not pinky_extended:
                return "FIST"
            elif index_extended and middle_extended and ring_extended and pinky_extended:
                return "PALM"
            elif index_extended and not middle_extended and not ring_extended and not pinky_extended:
                return "POINT"
            elif not index_extended and not middle_extended and not ring_extended and pinky_extended:
                return "PINKY"
            elif index_extended and pinky_extended and not middle_extended and not ring_extended:
                return "ROCK"
            
            return None
        except:
            return None
    
    def control_volume(self, hand_landmarks, frame_width):
        """Control system volume with hand distance."""
        if not self.volume_control or not hand_landmarks:
            return None
        try:
            thumb = hand_landmarks.landmark[4]
            pinky = hand_landmarks.landmark[20]
            distance = self.calculate_distance(thumb, pinky)
            volume_level = np.clip(distance * 5, 0.0, 1.0)
            self.volume_control.SetMasterVolumeLevelScalar(volume_level, None)
            return int(volume_level * 100)
        except:
            return None
    
    def control_brightness(self, hand_landmarks):
        """Control screen brightness with hand height."""
        if not SYSTEM_CONTROL_AVAILABLE or not hand_landmarks:
            return None
        try:
            wrist = hand_landmarks.landmark[0]
            brightness_level = int((1.0 - wrist.y) * 100)
            brightness_level = np.clip(brightness_level, 10, 100)
            sbc.set_brightness(brightness_level)
            return brightness_level
        except:
            return None

    def process_frame(self):
        """Process frame and detect hand gestures."""
        if not self.cap or not self.cap.isOpened():
            return None, None

        try:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                return None, None

            frame = cv2.flip(frame, 1)
            
            if not self.hands:
                cv2.putText(frame, "MediaPipe Error", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                return frame, None
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(frame_rgb)

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    self.hand_landmarks_full = hand_landmarks
                    
                    self.mp_draw.draw_landmarks(
                        frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS,
                        mp.solutions.drawing_utils.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                        mp.solutions.drawing_utils.DrawingSpec(color=(255, 0, 0), thickness=2)
                    )
                    
                    h, w, _ = frame.shape
                    index_finger_tip = hand_landmarks.landmark[8]
                    cx, cy = int(index_finger_tip.x * w), int(index_finger_tip.y * h)
                    self.hand_position = (cx, cy)
                    
                    cv2.circle(frame, (cx, cy), 12, (255, 0, 255), -1)
                    cv2.circle(frame, (cx, cy), 15, (255, 255, 0), 3)
                    cv2.putText(frame, "INDEX", (cx - 30, cy - 20), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)
                    
                    # Gesture recognition with cooldown
                    gesture = self.recognize_gesture(hand_landmarks)
                    if gesture and time.time() > self.gesture_cooldown:
                        self.last_gesture = gesture
                        self.gesture_cooldown = time.time() + 1.0
                        
                        if gesture == "PEACE":
                            pyautogui.screenshot(f"screenshot_{int(time.time())}.png")
                            cv2.putText(frame, "SCREENSHOT!", (10, 150), 
                                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                        elif gesture == "FIST":
                            if self.volume_control:
                                self.volume_control.SetMute(1, None)
                                cv2.putText(frame, "MUTED!", (10, 150),
                                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 3)
                        elif gesture == "PALM":
                            if self.volume_control:
                                self.volume_control.SetMute(0, None)
                                cv2.putText(frame, "UNMUTED!", (10, 150),
                                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 3)
                    
                    if gesture:
                        cv2.putText(frame, f"Gesture: {gesture}", (w - 200, 30),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
                    
                    # Air writing
                    if self.air_writing_active:
                        self.writing_points.append((cx, cy))
                        for i in range(1, len(self.writing_points)):
                            if self.writing_points[i-1] and self.writing_points[i]:
                                cv2.line(frame, self.writing_points[i-1], 
                                        self.writing_points[i], (0, 255, 255), 3)
                        cv2.putText(frame, "AIR WRITING", (10, h - 50),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    
                    # Virtual keyboard
                    if self.keyboard_active:
                        cv2.putText(frame, f"Typed: {self.typed_text}", (10, h - 50),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
                    
                    # Mouse control - IMPROVED WITH SMOOTH INTERPOLATION
                    if self.mouse_control_active:
                        try:
                            screen_w, screen_h = pyautogui.size()
                            
                            # Map hand position (640x480) to screen coordinates
                            target_x = np.interp(cx, [0, w], [0, screen_w])
                            target_y = np.interp(cy, [0, h], [0, screen_h])
                            
                            # Smooth interpolation for cursor movement (0.7 = smoothing factor)
                            self.last_mouse_x = self.last_mouse_x + (target_x - self.last_mouse_x) * 0.7
                            self.last_mouse_y = self.last_mouse_y + (target_y - self.last_mouse_y) * 0.7
                            
                            # Move mouse with minimal latency
                            try:
                                pyautogui.moveTo(int(self.last_mouse_x), int(self.last_mouse_y), duration=0)
                            except:
                                pass  # Skip if pyautogui fails
                            
                            is_pinch = self.is_pinching(hand_landmarks)
                            if is_pinch and not self.last_pinch_state:
                                pyautogui.click()
                                cv2.putText(frame, "CLICK!", (10, 120),
                                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 3)
                            self.last_pinch_state = is_pinch
                            
                            cv2.putText(frame, "MOUSE CONTROL ON", (10, h - 20),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                        except Exception as e:
                            print(f"Mouse control error: {e}")
            else:
                self.hand_position = None
                self.hand_landmarks_full = None

            return frame, self.hand_position
            
        except Exception as e:
            print(f"Frame processing error: {e}")
            return None, None


# ===== Motion Server =====
class MotionServer:
    def __init__(self):
        self.detector = SimpleMotionDetector()
        self.running = False
        self.thread = None
        self.history = []
        self.motion_detected = False

    def start(self):
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()

    def stop(self):
        self.running = False
        self.detector.mouse_control_active = False
        if self.detector.cap:
            try:
                self.detector.cap.release()
            except:
                pass
        cv2.destroyAllWindows()
        self.detector.camera_initialized = False

    def run(self):
        if not self.detector.initialize_camera():
            print("❌ Could not start motion server")
            self.running = False
            return

        self.detector.get_background()
        print("✅ Motion server running...")
        
        consecutive_failures = 0
        while self.running:
            frame, _ = self.detector.process_frame()
            if frame is None:
                consecutive_failures += 1
                if consecutive_failures > 10:
                    print("⚠️  Too many failures, reconnecting...")
                    self.detector.initialize_camera()
                    consecutive_failures = 0
                time.sleep(0.1)
                continue
            else:
                consecutive_failures = 0
            time.sleep(0.03)


# ===== Flask Routes =====
motion_server = MotionServer()


@app.route("/api/start-detection", methods=["POST"])
def start_detection():
    try:
        print("\n▶️  Start detection requested")
        
        if motion_server.detector.cap:
            motion_server.detector.cap.release()
            time.sleep(0.5)

        if not motion_server.detector.initialize_camera(0):
            error_msg = motion_server.detector.last_error or "Camera not available"
            print(f"❌ Failed: {error_msg}")
            return jsonify({"success": False, "error": error_msg})

        print("✅ Camera started successfully")
        motion_server.detector.get_background()
        motion_server.running = True
        return jsonify({"success": True, "message": "Camera initialized"})

    except Exception as e:
        print(f"⚠️  Error: {e}")
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/stop-detection", methods=["POST"])
def stop_detection():
    motion_server.stop()
    print("🛑 Detection stopped")
    return jsonify({"success": True})


@app.route("/api/mouse-control/start", methods=["POST"])
def start_mouse_control():
    try:
        if not motion_server.detector.camera_initialized:
            return jsonify({"success": False, "error": "Camera not initialized"})
        motion_server.detector.mouse_control_active = True
        print("🖱️  Mouse control started")
        return jsonify({"success": True, "message": "Mouse control enabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/mouse-control/stop", methods=["POST"])
def stop_mouse_control():
    try:
        motion_server.detector.mouse_control_active = False
        motion_server.detector.last_pinch_state = False
        print("🛑 Mouse control stopped")
        return jsonify({"success": True, "message": "Mouse control disabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/air-writing/start", methods=["POST"])
def start_air_writing():
    try:
        if not motion_server.detector.camera_initialized:
            return jsonify({"success": False, "error": "Camera not initialized"})
        motion_server.detector.air_writing_active = True
        motion_server.detector.writing_points.clear()
        print("✍️  Air writing started")
        return jsonify({"success": True, "message": "Air writing enabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/air-writing/stop", methods=["POST"])
def stop_air_writing():
    try:
        motion_server.detector.air_writing_active = False
        print("🛑 Air writing stopped")
        return jsonify({"success": True, "message": "Air writing disabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/air-writing/clear", methods=["POST"])
def clear_air_writing():
    try:
        motion_server.detector.writing_points.clear()
        return jsonify({"success": True, "message": "Writing cleared"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/keyboard/start", methods=["POST"])
def start_virtual_keyboard():
    try:
        if not motion_server.detector.camera_initialized:
            return jsonify({"success": False, "error": "Camera not initialized"})
        motion_server.detector.keyboard_active = True
        motion_server.detector.typed_text = ""
        print("⌨️  Virtual keyboard started")
        return jsonify({"success": True, "message": "Virtual keyboard enabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/keyboard/stop", methods=["POST"])
def stop_virtual_keyboard():
    try:
        motion_server.detector.keyboard_active = False
        print("🛑 Virtual keyboard stopped")
        return jsonify({"success": True, "message": "Virtual keyboard disabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/keyboard/text")
def get_typed_text():
    try:
        return jsonify({
            "text": motion_server.detector.typed_text,
            "active": motion_server.detector.keyboard_active
        })
    except Exception as e:
        return jsonify({"text": "", "active": False, "error": str(e)})


@app.route("/api/gesture")
def get_gesture():
    try:
        return jsonify({
            "gesture": motion_server.detector.last_gesture,
            "timestamp": time.time()
        })
    except Exception as e:
        return jsonify({"gesture": None, "error": str(e)})


@app.route("/api/voice/start", methods=["POST"])
def start_voice_control():
    try:
        if not SPEECH_AVAILABLE:
            return jsonify({"success": False, "error": "Speech recognition not available"})
        motion_server.detector.voice_control_active = True
        print("🎤 Voice control started")
        return jsonify({"success": True, "message": "Voice control enabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/voice/stop", methods=["POST"])
def stop_voice_control():
    try:
        motion_server.detector.voice_control_active = False
        print("🛑 Voice control stopped")
        return jsonify({"success": True, "message": "Voice control disabled"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/voice/command")
def get_voice_command():
    try:
        return jsonify({
            "command": motion_server.detector.last_voice_command,
            "active": motion_server.detector.voice_control_active
        })
    except Exception as e:
        return jsonify({"command": None, "active": False, "error": str(e)})


@app.route("/api/status")
def status():
    try:
        camera_available = motion_server.detector.is_camera_available()
        return jsonify({
            "motion_detected": motion_server.motion_detected,
            "sensitivity": motion_server.detector.sensitivity,
            "history": motion_server.history,
            "camera_initialized": motion_server.detector.camera_initialized,
            "camera_available": camera_available,
            "running": motion_server.running,
            "mouse_control_active": motion_server.detector.mouse_control_active,
            "last_error": motion_server.detector.last_error
        })
    except Exception as e:
        return jsonify({"error": str(e)}, 500)


@app.route("/api/hand")
def hand_position():
    try:
        pos = motion_server.detector.hand_position
        if pos:
            return jsonify({"x": pos[0], "y": pos[1]})
        return jsonify({"x": None, "y": None})
    except Exception as e:
        return jsonify({"x": None, "y": None, "error": str(e)})


def generate_frames():
    fps_time = time.time()
    fps_counter = 0
    current_fps = 0
    
    while True:
        try:
            if motion_server.detector.cap and motion_server.detector.cap.isOpened():
                frame, hand_pos = motion_server.detector.process_frame()
                if frame is None:
                    time.sleep(0.1)
                    continue

                fps_counter += 1
                if time.time() - fps_time > 1:
                    current_fps = fps_counter
                    fps_counter = 0
                    fps_time = time.time()

                cv2.putText(frame, f"FPS: {current_fps}", (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

                if hand_pos:
                    cv2.circle(frame, hand_pos, 20, (0, 255, 255), 2)
                    cv2.putText(frame, f"Index: ({hand_pos[0]}, {hand_pos[1]})", (10, 60),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)

                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            else:
                time.sleep(0.5)
        except Exception as e:
            print(f"⚠️  Frame generation error: {e}")
            time.sleep(0.5)


@app.route('/video_feed')
def video_feed():
    try:
        return Response(generate_frames(),
                        mimetype='multipart/x-mixed-replace; boundary=frame')
    except Exception as e:
        return f"Video feed error: {e}", 500


@app.route("/api/test-camera")
def test_camera():
    result = motion_server.detector.initialize_camera(0)
    if result:
        ret, frame = motion_server.detector.cap.read()
        return jsonify({
            "success": True,
            "message": "Camera is working!",
            "frame_read": ret,
            "resolution": f"{frame.shape[1]}x{frame.shape[0]}" if ret and frame is not None else None
        })
    else:
        return jsonify({
            "success": False,
            "message": "Camera initialization failed",
            "error": motion_server.detector.last_error
        })


@app.route("/")
def root():
    return send_from_directory(".", "index.html")


@app.route("/enhanced")
def enhanced():
    return send_from_directory(".", "enhanced_interface.html")


@app.route("/<path:path>")
def static_proxy(path):
    return send_from_directory(".", path)


if __name__ == "__main__":
    print("🚀 Starting Advanced Hand Tracking Server...")
    print("=" * 70)
    
    print("\n📷 Testing camera availability...")
    if motion_server.detector.initialize_camera(0):
        print("✅ Camera test successful!")
        print("👆 Tracking: INDEX FINGER TIP")
        print("🖱️  Mouse control available")
    else:
        print("❌ Camera test failed!")
    
    print("\n" + "=" * 70)
    print(f"🌐 Server starting at http://localhost:5000")
    print("=" * 70 + "\n")
    
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
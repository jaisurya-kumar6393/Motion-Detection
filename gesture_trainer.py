"""
Gesture Training Tool
Interactive tool to practice and perfect hand gestures
"""

import cv2
import mediapipe as mp
import numpy as np
import time

class GestureTrainer:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        
        self.gestures = {
            "PEACE": "✌️ Peace Sign - Extend index & middle fingers",
            "FIST": "✊ Fist - Close all fingers",
            "PALM": "✋ Open Palm - Extend all fingers",
            "POINT": "👆 Point - Extend index finger only",
            "PINCH": "🤏 Pinch - Thumb & index together",
            "ROCK": "🤘 Rock - Extend index & pinky",
            "PINKY": "🤙 Pinky - Extend pinky only"
        }
        
        self.current_gesture_index = 0
        self.gesture_keys = list(self.gestures.keys())
        self.score = 0
        self.attempts = 0
        
    def calculate_distance(self, point1, point2):
        """Calculate Euclidean distance between two landmarks."""
        return np.sqrt((point1.x - point2.x)**2 + (point1.y - point2.y)**2)
    
    def recognize_gesture(self, hand_landmarks):
        """Recognize specific hand gestures."""
        if not hand_landmarks:
            return None
        
        try:
            # Get finger tip and base positions
            thumb_tip = hand_landmarks.landmark[4]
            index_tip = hand_landmarks.landmark[8]
            middle_tip = hand_landmarks.landmark[12]
            ring_tip = hand_landmarks.landmark[16]
            pinky_tip = hand_landmarks.landmark[20]
            
            # Base landmarks
            index_base = hand_landmarks.landmark[5]
            middle_base = hand_landmarks.landmark[9]
            ring_base = hand_landmarks.landmark[13]
            pinky_base = hand_landmarks.landmark[17]
            
            # Check if fingers are extended
            index_extended = index_tip.y < index_base.y
            middle_extended = middle_tip.y < middle_base.y
            ring_extended = ring_tip.y < ring_base.y
            pinky_extended = pinky_tip.y < pinky_base.y
            
            # Pinch detection
            pinch_distance = self.calculate_distance(thumb_tip, index_tip)
            is_pinching = pinch_distance < 0.05
            
            # Gesture recognition
            if is_pinching:
                return "PINCH"
            elif index_extended and middle_extended and not ring_extended and not pinky_extended:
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
    
    def draw_ui(self, frame, detected_gesture):
        """Draw training UI on frame."""
        h, w, _ = frame.shape
        
        # Semi-transparent overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 120), (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
        
        # Title
        cv2.putText(frame, "GESTURE TRAINING MODE", (w//2 - 200, 40),
                   cv2.FONT_HERSHEY_BOLD, 1, (0, 255, 255), 3)
        
        # Current gesture to practice
        current_gesture = self.gesture_keys[self.current_gesture_index]
        gesture_desc = self.gestures[current_gesture]
        cv2.putText(frame, f"Practice: {gesture_desc}", (20, 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Score
        cv2.putText(frame, f"Score: {self.score}/{self.attempts}", (20, 110),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        
        # Detection status
        if detected_gesture:
            if detected_gesture == current_gesture:
                color = (0, 255, 0)  # Green for correct
                text = f"✓ CORRECT! {detected_gesture}"
            else:
                color = (0, 165, 255)  # Orange for detected but wrong
                text = f"Detected: {detected_gesture}"
        else:
            color = (0, 0, 255)  # Red for no detection
            text = "No gesture detected"
        
        cv2.putText(frame, text, (20, h - 80),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
        
        # Instructions
        cv2.putText(frame, "Space: Confirm | N: Next | Q: Quit", (20, h - 40),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
        
        # Progress bar
        progress = (self.current_gesture_index + 1) / len(self.gesture_keys)
        bar_width = int(progress * (w - 40))
        cv2.rectangle(frame, (20, h - 20), (w - 20, h - 10), (50, 50, 50), -1)
        cv2.rectangle(frame, (20, h - 20), (20 + bar_width, h - 10), (0, 255, 0), -1)
        
        return frame
    
    def run(self):
        """Run the training session."""
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not cap.isOpened():
            print("❌ Failed to open camera")
            return
        
        print("\n" + "=" * 70)
        print("  🎯 GESTURE TRAINING MODE")
        print("=" * 70)
        print("\n📋 Instructions:")
        print("   • Practice each gesture shown on screen")
        print("   • Press SPACE when you've made the correct gesture")
        print("   • Press N to skip to next gesture")
        print("   • Press Q to quit training")
        print("\n" + "=" * 70 + "\n")
        
        last_detection = None
        detection_start = None
        confirmed_gesture = False
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame = cv2.flip(frame, 1)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(rgb_frame)
            
            detected_gesture = None
            
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    # Draw hand landmarks
                    self.mp_draw.draw_landmarks(
                        frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                        self.mp_draw.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
                        self.mp_draw.DrawingSpec(color=(255, 0, 0), thickness=2)
                    )
                    
                    # Recognize gesture
                    detected_gesture = self.recognize_gesture(hand_landmarks)
            
            # Check if gesture held for 1 second
            if detected_gesture == last_detection:
                if detection_start is None:
                    detection_start = time.time()
                elif time.time() - detection_start > 1.0 and not confirmed_gesture:
                    # Auto-confirm if held for 1 second
                    current_gesture = self.gesture_keys[self.current_gesture_index]
                    if detected_gesture == current_gesture:
                        self.score += 1
                        print(f"✅ Correct! {detected_gesture}")
                    else:
                        print(f"❌ Wrong gesture. Expected: {current_gesture}, Got: {detected_gesture}")
                    
                    self.attempts += 1
                    confirmed_gesture = True
                    
                    # Move to next gesture
                    time.sleep(0.5)
                    self.current_gesture_index = (self.current_gesture_index + 1) % len(self.gesture_keys)
                    detection_start = None
                    confirmed_gesture = False
                    
                    # Check if completed all gestures
                    if self.current_gesture_index == 0 and self.attempts > 0:
                        print("\n" + "=" * 70)
                        print("  🎉 TRAINING COMPLETE!")
                        print("=" * 70)
                        print(f"\n   Final Score: {self.score}/{self.attempts}")
                        print(f"   Accuracy: {(self.score/self.attempts)*100:.1f}%")
                        print("\n" + "=" * 70 + "\n")
                        self.score = 0
                        self.attempts = 0
            else:
                detection_start = None
                confirmed_gesture = False
            
            last_detection = detected_gesture
            
            # Draw UI
            frame = self.draw_ui(frame, detected_gesture)
            
            cv2.imshow("Gesture Training", frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('n'):
                # Skip to next gesture
                self.current_gesture_index = (self.current_gesture_index + 1) % len(self.gesture_keys)
                detection_start = None
                confirmed_gesture = False
            elif key == ord(' '):
                # Manual confirm
                current_gesture = self.gesture_keys[self.current_gesture_index]
                if detected_gesture == current_gesture:
                    self.score += 1
                    print(f"✅ Correct! {detected_gesture}")
                else:
                    print(f"❌ Wrong gesture. Expected: {current_gesture}, Got: {detected_gesture}")
                
                self.attempts += 1
                self.current_gesture_index = (self.current_gesture_index + 1) % len(self.gesture_keys)
                detection_start = None
                confirmed_gesture = False
        
        cap.release()
        cv2.destroyAllWindows()
        
        print("\n👋 Training session ended")
        if self.attempts > 0:
            print(f"   Final Score: {self.score}/{self.attempts}")
            print(f"   Accuracy: {(self.score/self.attempts)*100:.1f}%")


if __name__ == "__main__":
    trainer = GestureTrainer()
    trainer.run()
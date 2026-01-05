from flask import Flask, render_template, Response, send_file, jsonify
import cv2
import mediapipe as mp
import time
import os
import numpy as np

mp_hands = mp.solutions.hands
mp_face = mp.solutions.face_mesh
hands = mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
face = mp_face.FaceMesh(refine_landmarks=True)

app = Flask(__name__)

# Creates folder 'static' to hold all photos and the frame
if not os.path.exists('static'):
    os.makedirs('static')

class BoothState: 
    current_slot = 1
    countdown_start = 0 
    is_counting = False
    camera_on = True

state = BoothState()
cap = cv2.VideoCapture(0)

def detect_gesture(frame, slot):
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) # opencv parses in rgb

    if slot == 1: # left hand peace sign
        results = hands.process(rgb)
        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0].landmark # left hand
            index_up = landmarks[8].y < landmarks[6].y
            middle_up = landmarks[12].y < landmarks[10].y
            ring_down = landmarks[16].y > landmarks[14].y
            pinky_down = landmarks[20].y > landmarks[18].y

            if index_up and middle_up and ring_down and pinky_down:
                return True
    elif slot == 2: # hand heart
        results = hands.process(rgb)
        if results.multi_hand_landmarks and len(results.multi_hand_landmarks) == 2:
            hand_1 = results.multi_hand_landmarks[0].landmark[8]
            hand_2 = results.multi_hand_landmarks[1].landmark[8]
            dist = abs(hand_1.x - hand_2.x) + abs(hand_1.y - hand_2.y)

            if dist < 0.200: 
                return True
    elif slot == 3: # smile
        results = face.process(rgb)
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark
            face_height = abs(landmarks[10].y - landmarks[152].y)
            mouth_width = abs(landmarks[78].x - landmarks[308].x) 

            if (mouth_width / face_height) > 0.220:
                return True
            
    return False

def gen_frames():
    global cap
    while True:
        if not state.camera_on:
            time.sleep(0.5) # Wait a bit and check again
            continue

        if cap is None or not cap.isOpened():
            cap = cv2.VideoCapture(0)
            
        success, frame = cap.read()
        if not success:
            continue
            
        frame = cv2.flip(frame, 1)
        display_frame = frame.copy() 

        # CHANGED: Instead of returning/releasing, we just bypass detection logic
        if state.current_slot <= 3:
            if state.is_counting:
                time_passed = time.time() - state.countdown_start
                remaining = 3 - int(time_passed)

                if remaining > 0:
                    cv2.putText(display_frame, str(remaining), (250, 300), 
                                cv2.FONT_HERSHEY_DUPLEX, 5, (255, 255, 255), 10)
                else:
                    cv2.imwrite(f'static/slot_{state.current_slot}.jpg', frame)
                    state.current_slot += 1
                    state.is_counting = False
            else:
                if detect_gesture(frame, state.current_slot):
                    state.is_counting = True
                    state.countdown_start = time.time()
        
        # Always yield the frame so the 'live_feed' never breaks
        ret, buffer = cv2.imencode('.jpg', display_frame)
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route("/")
def index():
    return render_template("index.html")

@app.route('/live_feed')
def live_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/get_state')
def get_state():
    return jsonify({"current_slot": state.current_slot})

@app.route('/download_strip') # Gemini helped me a lot here </3 especially with the cropping
def download_strip():
    overlay = cv2.imread('static/IMG_9900.PNG', cv2.IMREAD_UNCHANGED)

    h, w, _ = overlay.shape 
    canvas = np.full((h, w, 3), 255, dtype=np.uint8)

    # Setup dimensions (1.1x scaling)
    slot_w = min(int(w * 0.95 * 1.1), w) 
    slot_h = int(h * 0.24 * 1.1)
    x_pos = (w - slot_w) // 2
    y_positions = [int(h * 0.0291), int(h * 0.303), int(h * 0.583)]

    for i in range(3):
        path = f'static/slot_{i+1}.jpg'

        img = cv2.imread(path)
        img_h, img_w = img.shape[:2]
        target_aspect = slot_w / slot_h
        current_aspect = img_w / img_h
    
        if current_aspect > target_aspect:
            new_width = int(img_h * target_aspect)
            offset = (img_w - new_width) // 2
            img = img[:, offset:offset + new_width]
        else:
            # Image is too tall, crop the top/bottom
            new_height = int(img_w / target_aspect)
            offset = (img_h - new_height) // 2
            img = img[offset:offset + new_height, :]

        resized = cv2.resize(img, (slot_w, slot_h))
        y = y_positions[i]
        canvas[y : y + slot_h, x_pos : x_pos + slot_w] = resized

    # Apply Usagi frame
    alpha = overlay[:, :, 3][:, :, None] / 255.0
    final = (overlay[:, :, :3] * alpha + canvas * (1 - alpha)).astype(np.uint8)
    
    cv2.imwrite('static/final_strip.jpg', final)
    return send_file('static/final_strip.jpg', as_attachment=True)

@app.route('/stop_camera')
def stop_camera():
    global cap
    state.camera_on = False
    if cap is not None:
        cap.release() 
        cap = None   
    return {"status": "camera off"}

@app.route('/reset_booth')
def reset_booth():
    state.camera_on = True
    state.current_slot = 1
    state.is_counting = False
    
    for i in range(1, 4):
        file_path = f"static/slot_{i}.jpg"
        if os.path.exists(file_path):
            os.remove(file_path)
    
    return jsonify({"status": "success"})

if __name__ == "__main__":
    app.run()
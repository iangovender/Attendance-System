import cv2
import os
import numpy as np
from datetime import datetime

def capture_face(student_id, student_number, upload_folder):
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        return None, "Camera not available"

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    # Create a named window with specific properties for popup-like appearance
    window_name = 'Face Scan - Student Authentication'
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 800, 600)

    GREEN = (0, 255, 0)
    RED = (0, 0, 255)
    WHITE = (255, 255, 255)
    BLUE = (255, 165, 0)
    DARK_OVERLAY = (0, 0, 0)
    
    countdown = 0
    face_detected = False
    capture_ready = False
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        frame = cv2.flip(frame, 1)
        
        # Convert to grayscale for face detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        
        overlay = frame.copy()
        
        if len(faces) > 0:
            face_detected = True
            # Draw face detection rectangle
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x-10, y-10), (x+w+10, y+h+10), GREEN, 3)

                corner_length = 30
                corner_thickness = 4
                
                # Top-left corner
                cv2.line(frame, (x-10, y-10), (x-10+corner_length, y-10), GREEN, corner_thickness)
                cv2.line(frame, (x-10, y-10), (x-10, y-10+corner_length), GREEN, corner_thickness)
                
                # Top-right corner
                cv2.line(frame, (x+w+10, y-10), (x+w+10-corner_length, y-10), GREEN, corner_thickness)
                cv2.line(frame, (x+w+10, y-10), (x+w+10, y-10+corner_length), GREEN, corner_thickness)
                
                # Bottom-left corner
                cv2.line(frame, (x-10, y+h+10), (x-10+corner_length, y+h+10), GREEN, corner_thickness)
                cv2.line(frame, (x-10, y+h+10), (x-10, y+h+10-corner_length), GREEN, corner_thickness)
                
                # Bottom-right corner
                cv2.line(frame, (x+w+10, y+h+10), (x+w+10-corner_length, y+h+10), GREEN, corner_thickness)
                cv2.line(frame, (x+w+10, y+h+10), (x+w+10, y+h+10-corner_length), GREEN, corner_thickness)

                cv2.putText(frame, 'FACE DETECTED', (x, y-20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, GREEN, 2)
                
            capture_ready = True
        else:
            face_detected = False
            capture_ready = False
            height, width = frame.shape[:2]
            cv2.putText(frame, 'SCANNING...', (width//2-100, height//2), cv2.FONT_HERSHEY_SIMPLEX, 1, BLUE, 2)

            scan_y = (int(datetime.now().timestamp() * 100) % height)
            cv2.line(frame, (0, scan_y), (width, scan_y), BLUE, 2)

        cv2.rectangle(frame, (0, 0), (frame.shape[1], 80), DARK_OVERLAY, -1)
        cv2.rectangle(frame, (0, frame.shape[0]-80), (frame.shape[1], frame.shape[0]), DARK_OVERLAY, -1)

        alpha = 0.7
        frame = cv2.addWeighted(overlay, alpha, frame, 1-alpha, 0)

        cv2.putText(frame, 'STUDENT FACE AUTHENTICATION', (50, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, WHITE, 2)
        cv2.putText(frame, f'Student: {student_number}', (50, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, WHITE, 2)
        
        # instructions
        if capture_ready:
            cv2.putText(frame, 'Press SPACE to CAPTURE', (50, frame.shape[0]-50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, GREEN, 2)
        else:
            cv2.putText(frame, 'Position your face in the frame', (50, frame.shape[0]-50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, WHITE, 2)
            
        cv2.putText(frame, 'Press ESC to EXIT', (50, frame.shape[0]-20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WHITE, 2)
        
        # status indicator
        status_color = GREEN if face_detected else RED
        status_text = "READY" if face_detected else "NOT DETECTED"
        cv2.circle(frame, (frame.shape[1]-100, 50), 15, status_color, -1)
        cv2.putText(frame, status_text, (frame.shape[1]-180, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 2)
        
        cv2.imshow(window_name, frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == 32:  # Space to capture
            if len(faces) > 0:
                x, y, w, h = faces[0]
                padding = 20
                y_start = max(0, y - padding)
                y_end = min(frame.shape[0], y + h + padding)
                x_start = max(0, x - padding)
                x_end = min(frame.shape[1], x + w + padding)
                
                face_img = frame[y_start:y_end, x_start:x_end]
                
                # Create filename with student number
                filename = f"student_{student_number}.jpg"
                filepath = os.path.join(upload_folder, filename)
                
                # Save the image
                cv2.imwrite(filepath, face_img)
                cap.release()
                cv2.destroyAllWindows()
                
                return filename, "Face captured successfully"
            else:
                # Flash message when no face detected
                temp_frame = frame.copy()
                cv2.putText(temp_frame, 'NO FACE DETECTED!', (frame.shape[1]//2-150, frame.shape[0]//2), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, RED, 3)
                cv2.imshow(window_name, temp_frame)
                cv2.waitKey(1000)
                
        elif key == 27:  # ESC to quit
            break
    
    cap.release()
    cv2.destroyAllWindows()
    return None, "Capture cancelled"

def verify_face(image_path, student_number, upload_folder):
    """Enhanced face verification with better detection"""
    image = cv2.imread(image_path)
    if image is None:
        return False, "Invalid image file"

    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2GRAY)
  
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    profile_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_profileface.xml')
 
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    
    # If no frontal faces found, try profile detection
    if len(faces) == 0:
        faces = profile_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    
    if len(faces) > 0:
        # Check image quality
        height, width = gray.shape
        if width < 100 or height < 100:
            return False, "Image too small for proper recognition"
            
        # Check if face is reasonably sized relative to image
        largest_face = max(faces, key=lambda x: x[2] * x[3])
        face_area = largest_face[2] * largest_face[3]
        image_area = width * height
        face_ratio = face_area / image_area
        
        if face_ratio < 0.01:  # Face is too small
            return False, "Face too small in image"
            
        return True, "Face verified successfully"
    else:
        return False, "No face detected in the image"
import cv2
import os

def capture_face():
    cap = cv2.VideoCapture(0)  # Laptop camera
    ret, frame = cap.read()
   
    cap.release()
    return frame  
# face_engine/register_face.py

import face_recognition
import pickle
import cv2
import numpy as np

MIN_BLUR_THRESHOLD = 100  # Adjusted for better practical results
MIN_BRIGHTNESS_THRESHOLD = 50
MAX_BRIGHTNESS_THRESHOLD = 200


def _is_image_good_quality(image):
    """
    Check if an image is not too blurry or too dark/bright.
    Returns (is_good, message)
    """
    # 1. Blur Check (Laplacian Variance)
    # Convert to grayscale for blur detection
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

    if laplacian_var < MIN_BLUR_THRESHOLD:
        return (False, f"Image too blurry (Clarity Score: {laplacian_var:.2f}). Please use a clearer photo.")

    # 2. Brightness Check
    mean_brightness = np.mean(image)
    if not (MIN_BRIGHTNESS_THRESHOLD < mean_brightness < MAX_BRIGHTNESS_THRESHOLD):
        return (False, f"Image lighting is poor (Brightness: {mean_brightness:.2f}). Please use a photo with balanced lighting.")

    return (True, "Image quality is good.")


def capture_and_encode_face(image_path):
    """
    Takes image path.
    Performs quality checks and face encoding.
    Returns a tuple: (success, data_or_message)
    - On success: (True, encoding_blob)
    - On failure: (False, error_message)
    """

    # Use OpenCV to load image for quality checks
    image_cv = cv2.imread(image_path)
    if image_cv is None:
        return (False, "Could not read the image file. It might be corrupted or in an unsupported format.")

    # --- Quality Check ---
    is_good, message = _is_image_good_quality(image_cv)
    if not is_good:
        return (False, message)
    # ---------------------

    # Convert from BGR (OpenCV) to RGB (face_recognition)
    image_rgb = cv2.cvtColor(image_cv, cv2.COLOR_BGR2RGB)
    
    # Now, find faces and encodings using the quality-checked image
    face_locations = face_recognition.face_locations(image_rgb)
    
    if len(face_locations) == 0:
        return (False, "No face was detected in the photo. Please ensure your face is clearly visible.")
    
    if len(face_locations) > 1:
        return (False, f"Multiple faces ({len(face_locations)}) were detected. Please upload a photo of just one person.")

    # If we get here, there is exactly one face. Now encode it.
    # We can reuse the location to be slightly more efficient
    encodings = face_recognition.face_encodings(image_rgb, known_face_locations=face_locations)
    
    # Convert numpy array to bytes (for MySQL)
    encoding_blob = pickle.dumps(encodings[0])
    
    return (True, encoding_blob)

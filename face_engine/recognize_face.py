import cv2
import face_recognition
import pickle
import time
import threading
import numpy as np
from database.db import fetch_all_students

# =================================================================
# 🧠 THREAD-SAFE LIVE ATTENDANCE SESSION CLASS
# =================================================================

class LiveSession:
    def __init__(self, subject, period, camera_source=0, tolerance=0.6, learning_rate=0.1):
        # --- Session Details ---
        self.subject = subject
        self.period = period
        self.camera_source = camera_source
        self.tolerance = tolerance
        self.learning_rate = learning_rate # How much to adapt to new encodings

        # --- Internal State ---
        self.last_frame = None
        self.last_status = "Initializing..."
        self.is_running = False
        
        # --- Using threading.Event for safer stop signal ---
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        # --- Results ---
        self.present = {}  # roll -> name

        # --- Student Data ---
        self.known_encodings = []
        self.known_names = []
        self.known_rolls = []

    def _load_students(self):
        """Loads all registered student encodings from the database."""
        students = fetch_all_students()
        if not students:
            self.last_status = "Error: No students are registered in the database."
            print(f"⚠️ [SESSION:{self.subject}] No students found in DB.")
            return False

        for name, roll, encoding_blob in students:
            encoding = pickle.loads(encoding_blob)
            self.known_encodings.append(encoding)
            self.known_names.append(name)
            self.known_rolls.append(str(roll))
        
        print(f"✅ [SESSION:{self.subject}] Loaded {len(self.known_encodings)} students.")
        return True

    def start(self):
        """Starts the face recognition process in a background thread."""
        if self.is_running:
            print(f"⚠️ [SESSION:{self.subject}] Already running.")
            return
        
        # Load student data before starting the camera
        if not self._load_students():
            return # Stop if no students are loaded

        self.is_running = True
        self._stop_event.clear()
        
        # The main recognition logic will run in this thread
        thread = threading.Thread(target=self._run_recognition_loop, daemon=True)
        thread.start()
        print(f"🚀 [SESSION:{self.subject}] Thread started.")

    def stop(self):
        """Signals the recognition loop to stop."""
        self._stop_event.set()
        print(f"🛑 [SESSION:{self.subject}] Stop signal sent.")

    def get_status(self):
        """Returns the current status of the session for the UI."""
        with self._lock:
            return {
                "status": self.last_status,
                "is_running": self.is_running and not self._stop_event.is_set(),
                "present": [
                    {"roll": r, "name": self.present[r]}
                    for r in sorted(self.present)
                ]
            }

    def _run_recognition_loop(self):
        """The main loop that captures frames and performs face recognition."""
        print(f"📷 [SESSION:{self.subject}] Using camera: {self.camera_source}")
        
        cap = None
        try:
            cap = cv2.VideoCapture(self.camera_source)

            if not cap.isOpened():
                raise IOError(f"Cannot open camera with index {self.camera_source}")

        except Exception as e:
            self.last_status = f"Error: Camera {self.camera_source} not accessible. {e}"
            self.is_running = False
            print(f"❌ [SESSION:{self.subject}] Failed to open camera: {e}")
            if cap:
                cap.release()
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        self.last_status = "Camera running... Show your face."

        last_seen_time = {}
        frame_count = 0
        PROCESS_EVERY_N_FRAMES = 1  # Process every frame for better accuracy

        while not self._stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                with self._lock:
                    self.last_status = "Error: Camera frame failed."
                break

            frame_count += 1
            with self._lock:
                self.last_frame = frame.copy()

            if frame_count % PROCESS_EVERY_N_FRAMES == 0:
                # Resize for faster processing, then convert to RGB
                small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
                rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
                
                face_locations = face_recognition.face_locations(rgb_frame)
                face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

                with self._lock:
                    if not face_encodings:
                        self.last_status = "No face detected in view."
                    else:
                        for face_encoding in face_encodings:
                            matches = face_recognition.compare_faces(
                                self.known_encodings,
                                face_encoding,
                                tolerance=self.tolerance
                            )
                            
                            name, roll = "Unknown", None

                            if True in matches:
                                idx = matches.index(True)
                                name, roll = self.known_names[idx], self.known_rolls[idx]

                                # --- Debounce: Don't process the same person too frequently ---
                                if time.time() - last_seen_time.get(roll, 0) < 3: # 3 sec debounce
                                    self.last_status = f"{name} recently detected."
                                    continue
                                
                                last_seen_time[roll] = time.time()

                                # --- ADAPTIVE LEARNING ---
                                # Update the known encoding with this new, successful match
                                # self._update_known_encoding(roll, idx, face_encoding)
                                
                                # --- MARK ATTENDANCE ---
                                if roll not in self.present:
                                    self.present[roll] = name
                                    self.last_status = f"✅ Detected: {name} ({roll})"
                                    print(f"✅ [SESSION:{self.subject}] Marked Present: {name} ({roll})")
                                else:
                                    self.last_status = f"{name} is already marked present."
                            else:
                                self.last_status = "❌ Unknown face detected."
        
        # --- Cleanup ---
        cap.release()
        with self._lock:
            self.is_running = False
            self.last_frame = None  # Clear the frame
            self.last_status = "Session stopped."
        print(f"🛑 [SESSION:{self.subject}] Recognition loop finished and camera released.")


# =================================================================
# 🌐 FRAME GENERATOR FOR BROWSER STREAM
# =================================================================

def generate_frames_from_session(session):
    """
    Yields JPEG-encoded frames from a LiveSession instance.
    """
    while True:
        # If session is stopped or frame is not available, wait.
        if not session or not session.is_running or session.last_frame is None:
            time.sleep(0.1)
            continue

        frame_with_info = session.last_frame
        
        # If frame is available, try to draw on it
        if frame_with_info is not None:
            # We can add text overlay here if needed in the future
            font = cv2.FONT_HERSHEY_SIMPLEX
            # cv2.putText(frame_with_info, session.last_status, (10, 30), font, 1, (255, 255, 255), 2, cv2.LINE_AA)
            pass

        ret, buffer = cv2.imencode(".jpg", frame_with_info)
        
        if not ret:
            continue
        
        frame_bytes = buffer.tobytes()
        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
        )

import warnings
warnings.filterwarnings("ignore")

import os
import threading
import time
import json
from datetime import datetime
from flask import (
    Flask,
    request,
    jsonify,
    render_template,
    Response,
    redirect,
    url_for
)
from apscheduler.schedulers.background import BackgroundScheduler

from database.db import (
    delete_attendance_record, 
    delete_all_attendance,
    insert_student,
    insert_attendance,
    delete_student_by_roll,
    fetch_attendance_data
)
from config import SECRET_KEY, load_app_settings, SETTINGS_FILE

_app_settings = load_app_settings()
AUTO_CHECKOUT_ENABLED = _app_settings["AUTO_CHECKOUT_ENABLED"]
AUTO_CHECKOUT_DELAY = _app_settings["AUTO_CHECKOUT_DELAY"]
from face_engine.register_face import capture_and_encode_face
from face_engine.recognize_face import LiveSession, generate_frames_from_session
from reports.checkout import auto_checkout_students
import cv2

# ==================================================
# 🚀 FLASK APP SETUP
# ==================================================

app = Flask(__name__)
app.secret_key = SECRET_KEY

UPLOAD_FOLDER = "uploads/students"
REPORT_FOLDER = "reports"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

# --- Thread-Safe Session Management ---
# A dictionary to hold all active LiveSession objects
# Key: f"{subject}_{period}"
active_sessions = {}
sessions_lock = threading.Lock()
# ------------------------------------

def cleanup_stale_sessions():
    """Periodically cleans up sessions that are no longer running."""
    while True:
        time.sleep(60)  # Check every 60 seconds
        with sessions_lock:
            stale_keys = [
                key for key, session in active_sessions.items()
                if not session.is_running
            ]
            for key in stale_keys:
                print(f"🧹 Cleaning up stale session: {key}")
                del active_sessions[key]

def get_session_key(data):
    """Generates a unique key for a session from request data."""
    subject = data.get("subject")
    period = data.get("period")
    if not subject or not period:
        return None, None, None
    return f"{subject}_{period}", subject, period

# ==================================================
# 🏠 BASIC UI ROUTES
# ==================================================

@app.route("/")
def root():
    return redirect(url_for("home_ui"))

@app.route("/home")
def home_ui():
    return render_template("home.html")

@app.route("/register-ui")
def register_ui():
    return render_template("register.html")

@app.route("/live-ui")
def live_ui():
    return render_template("live.html")

@app.route("/delete-ui")
def delete_ui():
    return render_template("delete.html")

@app.route("/data-ui")
def data_ui():
    records = fetch_attendance_data()
    fixed_records = []
    for row in records:
        if len(row) == 7:
            name, roll, subject, period, date, time_val, checkout_time_val = row
        else:
            name, roll, subject, period, date, time_val = row
            checkout_time_val = None

        # Format entry time
        if hasattr(time_val, "seconds"):
            total_seconds = time_val.seconds
            hours, minutes, seconds = total_seconds // 3600, (total_seconds % 3600) // 60, total_seconds % 60
            time_24 = f"{hours:02}:{minutes:02}:{seconds:02}"
            display_time = datetime.strptime(time_24, "%H:%M:%S").strftime("%I:%M:%S %p")
        else:
            time_24 = str(time_val)
            display_time = time_24

        # Format checkout time
        display_checkout_time = "Present"
        if checkout_time_val:
            if hasattr(checkout_time_val, "seconds"):
                total_seconds = checkout_time_val.seconds
                hours, minutes, seconds = total_seconds // 3600, (total_seconds % 3600) // 60, total_seconds % 60
                checkout_time_24 = f"{hours:02}:{minutes:02}:{seconds:02}"
                display_checkout_time = datetime.strptime(checkout_time_24, "%H:%M:%S").strftime("%I:%M:%S %p")
            else:
                display_checkout_time = str(checkout_time_val)

        fixed_records.append((name, roll, subject, period, date, display_time, display_checkout_time, time_24))
    return render_template("data.html", records=fixed_records)

@app.route("/settings-ui")
def settings_ui():
    return render_template(
        "settings.html", 
        auto_checkout_enabled=_app_settings["AUTO_CHECKOUT_ENABLED"], 
        auto_checkout_delay=_app_settings["AUTO_CHECKOUT_DELAY"]
    )

@app.route("/attendance-txt-ui")
def attendance_txt_ui():
    return render_template("attendance_view.html")


# ==================================================
# 🎥 LIVE CAMERA & SESSION MANAGEMENT API
# ==================================================

@app.route("/get-cameras")
def get_cameras():
    """
    Returns a list of available video capture devices.
    This is a simplified approach. A more robust solution might involve using a library like `pygrabber` on Windows.
    """
    cameras = []
    index = 0
    while index < 10:  # Check up to 10 possible camera indices
        cap = cv2.VideoCapture(index)
        if cap.isOpened():
            cameras.append({
                "index": index,
                "name": f"Camera {index}"
            })
            cap.release()
        index += 1
    return jsonify(cameras)


@app.route("/start-attendance", methods=["POST"])
def start_attendance():
    data = request.json
    session_key, subject, period = get_session_key(data)

    if not session_key:
        return jsonify({"error": "Subject and Period are mandatory"}), 400

    with sessions_lock:
        if session_key in active_sessions and active_sessions[session_key].is_running:
            return jsonify({"error": f"Session for {subject} - Period {period} is already running"}), 409

        camera = int(data.get("camera", 0))
        tolerance = float(data.get("tolerance", 0.6))

        # Create a new session object and store it
        session = LiveSession(subject, period, camera, tolerance, learning_rate=0.1)
        active_sessions[session_key] = session
        session.start()

    return jsonify({"status": "Session started", "session_key": session_key})

@app.route("/stop-attendance", methods=["POST"])
def stop_attendance():
    try:
        if request.is_json:
            data = request.json
        else:
            data = json.loads(request.data)
    except (json.JSONDecodeError, TypeError):
        return jsonify({"error": "Invalid request body"}), 400

    session_key, subject, period = get_session_key(data)
    
    with sessions_lock:
        if not session_key or session_key not in active_sessions:
            return jsonify({"error": "Session not found"}), 404

        session = active_sessions[session_key]
        session.stop()

        # --- Save to DB ---
        total_saved = 0
        for roll, name in sorted(session.present.items()):
            insert_attendance(name, roll, session.subject, session.period)
            total_saved += 1
        
        # --- Generate TXT Report ---
        file_path = os.path.join(REPORT_FOLDER, "attendance.txt")
        with open(file_path, "w") as f:
            f.write(f"Subject: {session.subject}\n")
            f.write(f"Period: {session.period}\n")
            f.write(f"Date: {datetime.now().strftime('%d-%m-%Y')}\n\n")
            f.write("--- Attendance List ---\n")
            for i, (roll, name) in enumerate(sorted(session.present.items()), 1):
                f.write(f"{i}) Name: {name} | Roll: {roll}\n")
            f.write("-----------------------\n")
            f.write(f"Total Present: {len(session.present)}\n")

        # --- Clean up session ---
        # The background thread will handle this
        # if session_key in active_sessions:
        #     del active_sessions[session_key]

    return jsonify({"message": f"Session stopped. Attendance report generated for {total_saved} students.", "total": total_saved})


@app.route("/live-status")
def live_status():
    session_key = request.args.get("session_key")
    with sessions_lock:
        if not session_key or session_key not in active_sessions:
            # Return a default "idle" state if no session key is provided
            return jsonify({
                "status": "No active session selected.",
                "is_running": False,
                "present": []
            })

        session = active_sessions[session_key]
        return jsonify(session.get_status())

@app.route("/video-feed")
def video_feed():
    session_key = request.args.get("session_key")
    with sessions_lock:
        if not session_key or session_key not in active_sessions:
            # Here you could stream a "No Signal" image
            return Response("No active session found.", status=404)

        session = active_sessions[session_key]
        return Response(
            generate_frames_from_session(session),
            mimetype="multipart/x-mixed-replace; boundary=frame"
        )

@app.route("/active-sessions")
def get_active_sessions():
    """An endpoint to see what sessions are running."""
    with sessions_lock:
        return jsonify(list(active_sessions.keys()))


# ==================================================
# 👤 STUDENT & DATA MANAGEMENT
# ==================================================

@app.route("/register", methods=["POST"])
def register_student():
    name, roll = request.form.get("name"), str(request.form.get("roll", "")).strip()
    file = request.files.get("photo")

    if not all([name, roll, file]):
        return jsonify({"error": "Missing name, roll, or photo"}), 400

    image_path = os.path.join(UPLOAD_FOLDER, f"{roll}.jpg")
    file.save(image_path)

    success, data_or_message = capture_and_encode_face(image_path)
    if not success:
        os.remove(image_path)
        return jsonify({"error": data_or_message}), 400

    insert_student(name, roll, image_path, data_or_message)
    return jsonify({"message": f"Student '{name}' registered successfully"})

@app.route("/delete-student", methods=["POST"])
def delete_student():
    roll = request.json.get("roll")
    if not roll:
        return jsonify({"error": "Roll number required"}), 400

    image_path = delete_student_by_roll(roll)
    if image_path and os.path.exists(image_path):
        os.remove(image_path)
    
    return jsonify({"message": f"Student with roll {roll} deleted"})


# ==================================================
# ⚙️ SETTINGS MANAGEMENT
# ==================================================

@app.route("/save-settings", methods=["POST"])
def save_settings():
    settings = request.json
    
    # Read the current config
    with open("config.py", "r") as f:
        config_lines = f.readlines()

    # Update the values
    new_config_lines = []
    for line in config_lines:
        if line.strip().startswith("AUTO_CHECKOUT_ENABLED"):
            new_config_lines.append(f"AUTO_CHECKOUT_ENABLED = {settings['autoCheckoutEnabled']}\n")
        elif line.strip().startswith("AUTO_CHECKOUT_DELAY"):
            new_config_lines.append(f"AUTO_CHECKOUT_DELAY = {settings['autoCheckoutDelay']}\n")
        else:
            new_config_lines.append(line)

    # Write the updated config
    try:
        with open(SETTINGS_FILE, "w") as f:
            json.dump(_app_settings, f, indent=4)
    except Exception as e:
        return jsonify({"error": f"Error saving settings to file: {e}"}), 500
        
    # Dynamically update the scheduler with new settings
    # Ensure the job exists before trying to remove/reschedule
    if scheduler.get_job('auto_checkout_job'):
        scheduler.remove_job('auto_checkout_job')

    if _app_settings["AUTO_CHECKOUT_ENABLED"]:
        scheduler.add_job(
            auto_checkout_students, 
            'interval', 
            minutes=_app_settings["AUTO_CHECKOUT_DELAY"], 
            id='auto_checkout_job'
        )
        if not scheduler.running:
            scheduler.start() # Start if it was stopped
        print(f"✅ Auto-checkout enabled. Will run every {_app_settings['AUTO_CHECKOUT_DELAY']} minutes.")
    else:
        print("ℹ️ Auto-checkout is disabled.")

    return jsonify({"message": "Settings saved successfully."})


# ==================================================
# 🗑 ATTENDANCE RECORD DELETION
# ==================================================

@app.route("/delete-attendance", methods=["POST"])
def delete_attendance():
    data = request.json
    if not all(k in data for k in ["roll", "subject", "period", "date", "time"]):
        return jsonify({"error": "Missing data for deletion"}), 400
    
    delete_attendance_record(data["roll"], data["subject"], data["period"], data["date"], data["time"])
    return jsonify({"message": "Attendance record deleted"})

@app.route("/delete-all-attendance", methods=["POST"])
def delete_all_attendance_route():
    delete_all_attendance()
    clear_attendance_txt()  # Also clear the TXT file
    return redirect(url_for("data_ui"))


# ==================================================
# 📄 EXPORT & REPORTING
# ==================================================

@app.route("/export-attendance", methods=["POST"])
def export_attendance():
    session_key, subject, period = get_session_key(request.json)
    with sessions_lock:
        if not session_key or session_key not in active_sessions:
            return jsonify({"error": "Cannot export: Session not found or not active"}), 404

        session = active_sessions[session_key]
        present_dict = session.present
        file_path = os.path.join(REPORT_FOLDER, "attendance.txt")

        with open(file_path, "w") as f:
            f.write(f"Subject: {subject}\nPeriod: {period}\nDate: {datetime.now().strftime('%d-%m-%Y')}\n\n")
            f.write("--- Attendance List ---\n")
            for i, (roll, name) in enumerate(sorted(present_dict.items()), 1):
                f.write(f"{i}) Name: {name} | Roll: {roll}\n")
            f.write("-----------------------\n")
            f.write(f"Total Present: {len(present_dict)}\n")

    return jsonify({"message": "Attendance TXT report generated", "file": file_path})

@app.route("/clear-attendance-txt", methods=["POST"])
def clear_attendance_txt():
    file_path = os.path.join(REPORT_FOLDER, "attendance.txt")
    if os.path.exists(file_path):
        try:
            open(file_path, "w").close()
            return jsonify({"message": "Attendance TXT cleared"})
        except Exception as e:
            return jsonify({"error": f"Error clearing file: {e}"}), 500
    return jsonify({"message": "Attendance TXT file does not exist."})


@app.route("/attendance-txt")
def attendance_txt():
    file_path = os.path.join(REPORT_FOLDER, "attendance.txt")
    try:
        with open(file_path, "r") as f:
            lines = f.readlines()
        
        if not lines:
            return jsonify({"error": "File is empty"}), 404

        # --- Parse the TXT file ---
        subject = lines[0].split(":")[1].strip()
        period = lines[1].split(":")[1].strip()
        date = lines[2].split(":")[1].strip()
        
        students = []
        # Student lines start after the "--- Attendance List ---" header
        student_lines = [line for line in lines if "Name:" in line and "Roll:" in line]

        for line in student_lines:
            parts = line.strip().split("|")
            name = parts[0].split(":")[1].strip()
            roll = parts[1].split(":")[1].strip()
            students.append({"name": name, "roll": roll})
            
        total_present = len(students)

        return jsonify({
            "subject": subject,
            "period": period,
            "date": date,
            "students": students,
            "total_present": total_present
        })

    except FileNotFoundError:
        return jsonify({"error": "No attendance report found."}), 404
    except (IndexError, ValueError) as e:
        # This catches errors from malformed txt files
        return jsonify({"error": f"Error parsing attendance file: {e}"}), 500


# ==================================================
# 🏁 MAIN ENTRY
# ==================================================
scheduler = BackgroundScheduler(daemon=True)

if __name__ == "__main__":
    # Start the background thread for cleaning up stale sessions
    cleanup_thread = threading.Thread(target=cleanup_stale_sessions, daemon=True)
    cleanup_thread.start()

    # --- Auto Checkout Scheduler ---
    if _app_settings["AUTO_CHECKOUT_ENABLED"]:
        scheduler.add_job(auto_checkout_students, 'interval', minutes=_app_settings["AUTO_CHECKOUT_DELAY"], id='auto_checkout_job')
        scheduler.start()
        print(f"✅ Auto-checkout enabled. Will run every {_app_settings['AUTO_CHECKOUT_DELAY']} minutes.")
    else:
        print("ℹ️ Auto-checkout is disabled.")

    app.run(debug=False, host="0.0.0.0")


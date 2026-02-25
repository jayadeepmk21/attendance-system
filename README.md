# 🚀 Face Recognition Attendance System

A Flask-based web application that leverages real-time face recognition to automate the process of taking attendance. The system allows for student registration with a photo, live attendance marking via a webcam feed, and data management for attendance records. It features an adaptive learning mechanism that fine-tunes recognition data over time.

![Live Demo Placeholder](https://via.placeholder.com/800x450.png?text=Live+Attendance+In+Action)
*(This is a placeholder for a live demo GIF of the application.)*

---

## ✨ Features

-   **🖥️ Modern Web Interface:** A clean and intuitive UI built with Flask and basic HTML/CSS/JS for managing the system.
-   **👤 Student Registration:** Easily enroll students by providing their name, roll number, and a single photograph.
-   **🎥 Live Attendance:** Start a real-time attendance session for a specific subject and period. The system detects and recognizes faces from a live webcam feed.
-   **🧠 Adaptive Learning:** The face recognition model adapts over time. With each successful recognition, it slightly refines the student's stored facial data, improving accuracy in different lighting conditions or with minor changes in appearance.
-   **📈 Attendance Dashboard:** View all attendance records in a clean, sortable table.
-   **✍️ Data Management:**
    -   Delete individual attendance records.
    -   Delete a student's entire profile (including their image).
    -   Clear all attendance data to start fresh.
-   **📄 Text-Based Reporting:** Export the attendance list for any session to a simple `.txt` file.
-   **⚙️ Session Management:** Run multiple attendance sessions and view their status.

---

## 🛠️ How It Works

The system is divided into two core processes: student registration and live attendance.

### 1. Student Registration

1.  The user fills out the registration form with the student's name and roll number and uploads a clear portrait image.
2.  The backend saves the image to the `uploads/students` directory, named after the student's roll number (e.g., `3125.jpg`).
3.  The `face_recognition` library processes this image to generate a 128-dimension facial encoding (a unique mathematical representation of the face).
4.  This encoding is `pickled` (serialized into a binary format) and stored in the `students` table in the database, along with the student's other details.

### 2. Live Attendance

1.  The user selects a subject and period and starts a new "Live Session."
2.  The backend creates a `LiveSession` object that runs in a background thread to avoid blocking the web server.
3.  This session loads all student facial encodings from the database into memory.
4.  It then accesses the webcam feed using **OpenCV**.
5.  For each frame, it performs the following:
    -   Detects all faces in the frame.
    -   Generates an encoding for each detected face.
    -   Compares these new encodings against the list of known encodings from the database.
    -   If a match is found with a certain tolerance, the corresponding student is marked as "present."
    -   To improve future performance, the system performs **safe adaptive learning**: a weighted average of the newly captured encoding and the stored encoding is calculated (`90% old + 10% new`). This slowly refines the student's facial data, and the database is updated in the background.
6.  The list of present students is updated in real-time on the web UI.
7.  When the session is stopped, the final attendance list is saved to the `attendance` table in the database.

---
## 🎯 Accuracy and Performance

Giving a single accuracy percentage for face recognition is misleading, as performance depends heavily on real-world conditions. Here’s a breakdown of what influences the system's accuracy.

### Factors Influencing Accuracy

-   **Photo Quality:** The single most important factor. The registration photo should be high-quality, well-lit, and front-facing, similar to a passport photo.
-   **Live Conditions:**
    -   **Lighting:** Poor lighting, strong shadows, or backlighting will significantly decrease accuracy.
    -   **Angle:** The system works best when faces are looking directly at the camera.
    -   **Occlusion:** Masks, sunglasses, hair covering the eyes, or even hands near the face can prevent detection and recognition.
-   **Camera Quality:** A higher-resolution webcam will provide clearer images to the recognition engine, improving performance.

### The `tolerance` Parameter

-   The core of the matching logic lies in the `tolerance` setting, which is set to `0.6` by default in this project's `LiveSession`.
-   This value represents the maximum "distance" between face encodings to be considered a match.
-   **Lower Value (e.g., `0.5`)**: Makes matching stricter. This reduces the chance of falsely identifying a person but increases the chance of failing to identify a registered person.
-   **Higher Value (e.g., `0.7`)**: Makes matching more lenient. This can help in poor lighting but significantly increases the risk of matching the wrong person.
-   The default of `0.6` is a balanced starting point. You can adjust this value in the "Live" page UI to fine-tune the system for your specific environment.

### Adaptive Learning

This project includes an "adaptive learning" feature to improve recognition over time. The system is designed with safety in mind:

-   **Mechanism:** Each time a student is successfully recognized, the system takes the newly captured facial encoding and calculates a weighted average with the student's stored encoding.
-   **Safe, Slow Updates:** It gives 90% weight to the stored encoding and only 10% to the new one (`0.9 * old + 0.1 * new`). This slow learning rate ensures that a single incorrect match does not significantly "corrupt" the student's reference data, making the system more robust.
-   **Benefit:** This process helps the system slowly and safely adapt to minor changes in appearance (e.g., different lighting), gradually improving recognition accuracy without compromising the integrity of the original encoding.

---

## 💻 Technology Stack

-   **Backend:** Python, Flask
-   **Face Recognition:** `face_recognition` (built on top of `dlib`)
-   **Image Processing:** `OpenCV`, `Pillow`
-   **Database:** MySQL (connected via `mysql-connector-python`)
-   **Data Serialization:** `pickle`
-   **Frontend:** HTML, CSS, JavaScript
-   **Concurrency:** Python's `threading` module for non-blocking live sessions.

---

## 🗄️ Database Schema

The system uses a MySQL database with two primary tables.

### `students` Table

Stores the information for each registered student.

| Column          | Type         | Description                                                  |
| --------------- | ------------ | ------------------------------------------------------------ |
| `name`          | `VARCHAR`    | The full name of the student.                                |
| `roll`          | `VARCHAR`    | The unique roll number for the student. Acts as a primary key. |
| `image_path`    | `VARCHAR`    | The file path to the student's registration photo.           |
| `face_encoding` | `BLOB`         | The `pickled` 128-d facial encoding data.                    |

### `attendance` Table

Stores a record for each time a student is marked present.

| Column    | Type      | Description                                |
| --------- | --------- | ------------------------------------------ |
| `name`    | `VARCHAR` | The student's name at the time of marking. |
| `roll`    | `VARCHAR` | The student's roll number.                 |
| `subject` | `VARCHAR` | The subject for the attendance session.    |
| `period`  | `VARCHAR` | The period/class number.                   |
| `date`    | `DATE`    | The date the attendance was marked.        |
| `time`    | `TIME`    | The time the attendance was marked.        |

---

## 🚀 Setup and Installation

1.  **Clone the Repository**

    ```bash
    git clone https://github.com/your-username/attendance-system.git
    cd attendance-system
    ```

2.  **Create a Virtual Environment**

    This keeps your project dependencies isolated.

    ```bash
    # For Windows
    python -m venv venv
    venv\Scripts\activate

    # For macOS/Linux
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Install Python Dependencies**

    This project's dependencies are listed in the `requirements.txt` file. After activating your virtual environment, install them using the following command:

    ```bash
    pip install -r requirements.txt
    ```

    > **Important Note on `dlib`:** One of the key dependencies, `dlib`, can sometimes be challenging to install as it needs to be compiled. If the command above fails with an error related to `dlib`, please see the **Troubleshooting** section at the end of this guide for instructions on how to install its prerequisites (`CMake` and a C++ compiler).

4.  **Set up the Database**
    -   Ensure you have a MySQL server running.
    -   Create a new database (e.g., `attendance_db`).
    -   Run the following SQL queries to create the necessary tables:

    ```sql
    CREATE TABLE students (
        name VARCHAR(255) NOT NULL,
        roll VARCHAR(50) PRIMARY KEY NOT NULL,
        image_path VARCHAR(255),
        face_encoding BLOB
    );

    CREATE TABLE attendance (
        name VARCHAR(255),
        roll VARCHAR(50),
        subject VARCHAR(100),
        period VARCHAR(50),
        date DATE,
        time TIME
    );
    ```

---

## ⚙️ Configuration

Before running the application, you must configure your database credentials.

1.  Open the `config.py` file.
2.  Update the `DB_CONFIG` dictionary with your MySQL database details.

    ```python
    # config.py

    SECRET_KEY = "your_super_secret_key" # Change this for production

    DB_CONFIG = {
        "host": "localhost",
        "user": "your_db_user",
        "password": "your_db_password",
        "database": "attendance_db" # The database you created
    }
    ```

---

## ▶️ Usage

1.  **Run the Application**

    Once the setup is complete, run the `app.py` file:

    ```bash
    python app.py
    ```

2.  **Access the Web Interface**

    Open your web browser and navigate to `http://127.0.0.1:5000`.

3.  **Register Students**
    -   Go to the "Register" page.
    -   Enter the student's name and roll number.
    -   Upload a clear photo and submit.

4.  **Take Attendance**
    -   Go to the "Live" page.
    -   Enter the subject and period for the session.
    -   Select the camera source and click "Start Attendance."
    -   The video feed will appear. Have students show their faces to the camera.
    -   The "Present Students" list will update in real-time.
    -   Click "Stop Attendance" to end the session and save the records.

5.  **View Data**
    -   Navigate to the "Data" page to see all historical attendance records.

---

## 📁 Project Structure

```
attendance-system/
│
├── app.py                  # Main Flask application logic
├── config.py               # Database and secret key configuration
├── requirements.txt        # Project dependencies
├── README.md               # This file
│
├── database/
│   └── db.py               # Functions for all database interactions
│
├── face_engine/
│   ├── register_face.py    # Logic for encoding a new student's face
│   └── recognize_face.py   # Core logic for live face recognition
│
├── reports/
│   └── attendance.txt      # Default location for exported reports
│
├── static/
│   ├── css/style.css       # Main stylesheet
│   └── js/                 # Frontend JavaScript files
│
├── templates/
│   ├── home.html           # Main dashboard page
│   ├── register.html       # Student registration form
│   ├── live.html           # Live attendance session page
│   ├── data.html           # Attendance records view
│   └── ...                 # Other HTML templates
│
└── uploads/
    └── students/           # Directory where student images are stored
```

---
## 🔌 API Endpoints

The application provides several API endpoints for frontend interaction and management.

### UI Routes

-   **`GET /`**: Redirects to the home page.
-   **`GET /home`**: Displays the main home page (`home.html`).
-   **`GET /register-ui`**: Displays the student registration page (`register.html`).
-   **`GET /live-ui`**: Displays the live attendance session page (`live.html`).
-   **`GET /delete-ui`**: Displays the page for deleting students (`delete.html`).
-   **`GET /data-ui`**: Displays the attendance records dashboard (`data.html`).
-   **`GET /settings-ui`**: Displays the settings page (`settings.html`).
-   **`GET /attendance-txt-ui`**: Displays the page to view the generated attendance text file (`attendance_view.html`).

### Session Management API

-   **`POST /start-attendance`**: Starts a new live attendance session.
    -   **Payload (JSON):** `{ "subject": "Math", "period": "1", "camera": 0, "tolerance": 0.6 }`
    -   **Response:** `{ "status": "Session started", "session_key": "Math_1" }`
-   **`POST /stop-attendance`**: Stops an active session and saves the attendance data.
    -   **Payload (JSON):** `{ "subject": "Math", "period": "1" }`
    -   **Response:** `{ "message": "Attendance stopped and saved", "total": 5 }`
-   **`GET /live-status`**: Gets the real-time status of a session.
    -   **Query Params:** `?session_key=Math_1`
    -   **Response:** `{ "status": "✅ Detected: John Doe (101)", "is_running": true, "present": [{"roll": "101", "name": "John Doe"}] }`
-   **`GET /video-feed`**: Provides the multipart video stream for the live session.
    -   **Query Params:** `?session_key=Math_1`
-   **`GET /active-sessions`**: Returns a list of all currently active session keys.
    -   **Response:** `["Math_1", "Science_3"]`

### Student & Data API

-   **`POST /register`**: Registers a new student.
    -   **Payload (FormData):** `name`, `roll`, `photo` (file)
    -   **Response:** `{ "message": "Student 'John Doe' registered successfully" }`
-   **`POST /delete-student`**: Deletes a student from the database.
    -   **Payload (JSON):** `{ "roll": "101" }`
    -   **Response:** `{ "message": "Student with roll 101 deleted" }`

### Attendance Data API

-   **`POST /delete-attendance`**: Deletes a specific attendance record.
    -   **Payload (JSON):** `{ "roll": "101", "subject": "Math", "period": "1", "date": "2023-10-27", "time": "10:05:00" }`
    -   **Response:** `{ "message": "Attendance record deleted" }`
-   **`POST /delete-all-attendance`**: Deletes all attendance records from the database.

### Reporting API

-   **`POST /export-attendance`**: Generates and saves an `attendance.txt` file for a session.
    -   **Payload (JSON):** `{ "subject": "Math", "period": "1" }`
    -   **Response:** `{ "message": "Attendance TXT report generated", "file": "reports/attendance.txt" }`
-   **`POST /clear-attendance-txt`**: Clears the content of the `attendance.txt` file.
-   **`GET /attendance-txt`**: Retrieves the content of the `attendance.txt` file.
    -   **Response:** `{ "content": "Subject: Math..." }`

---

## 🧐 Troubleshooting

-   **Problem: `dlib` installation fails.**
    -   **Solution:** `dlib` requires `CMake` and a C++ compiler.
        -   **Windows:** Install Visual Studio with "C++ build tools". Then run `pip install cmake` before `pip install dlib`.
        -   **macOS:** Run `brew install cmake`.
        -   **Linux:** Run `sudo apt-get install build-essential cmake`.
-   **Problem: "Error: Camera not accessible."**
    -   **Solution:** Ensure your webcam is not being used by another application. Try changing the camera index in the `Live` page (e.g., from `0` to `1`).
-   **Problem: Database connection errors.**
    -   **Solution:** Double-check your `DB_CONFIG` in `config.py`. Ensure the MySQL server is running and the username, password, and database name are correct.

---

## 🛡️ Security Considerations

> **A Note on Percentages:** It's not practical to assign a security "percentage." A system with one critical vulnerability, like this one's lack of authentication, can be considered 0% secure from an access control perspective. Instead of a percentage, it's better to think in terms of **production readiness**. For local testing, this project is fine. For production, it is critically insecure until the vulnerabilities listed below are fixed.

This application is a functional prototype. Its current security level is suitable for local development and testing but is **NOT production-ready**. Before deploying this application in a live environment, the following points must be addressed.

### ⚠️ Critical Vulnerabilities

-   **No Authentication/Authorization:** This is the most significant security issue. The application is completely public. Anyone with network access can:
    -   Register new students.
    -   View all attendance data.
    -   Delete students and attendance records.
    -   **Recommendation:** Implement a robust user authentication system (e.g., a login page for teachers/admins). Use a library like `Flask-Login` to manage sessions and protect routes, ensuring only authorized users can perform sensitive actions.

### 🔒 Other Security Points

-   **Secret Key:** The Flask `SECRET_KEY` in `config.py` must be changed to a long, random, and unique string for production. Do not use a weak or default key.
-   **Database Credentials:** The credentials in `config.py` should be treated as secrets. This file should **never** be committed to a public Git repository. Use environment variables or a secrets management system for production.
-   **Debug Mode:** The application correctly runs with `debug=False`. Never enable debug mode in a production environment, as it can expose critical security information.

### ✅ Positive Security Measures

-   **SQL Injection Prevention:** The project uses parameterized SQL queries. This is excellent practice as it protects the application from SQL injection attacks.
-   **Secure File Uploads:** The system saves uploaded images using a sanitized filename based on the student's roll number, which helps prevent path traversal attacks.

---

## 💡 Future Improvements

-   **Dockerization:** Package the entire application into a Docker container for one-command setup and deployment.
-   **Improved UI/UX:** Rebuild the frontend using a modern framework like React or Vue.js for a more dynamic and responsive user experience.
-   **User Roles & Authentication:** Add an admin/teacher login system to protect the data management pages.
-   **Advanced Reporting:** Generate PDF reports with charts and statistics instead of just a `.txt` file.
-   **Cloud Deployment:** Provide instructions or scripts for deploying the application to a cloud service like AWS or Heroku.

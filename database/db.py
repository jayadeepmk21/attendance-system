import mysql.connector
from mysql.connector import pooling
from config import DB_CONFIG

# Create a connection pool
try:
    pool = pooling.MySQLConnectionPool(pool_name="my_pool",
                                       pool_size=5,
                                       **DB_CONFIG)
    print("Database connection pool created successfully.")
except mysql.connector.Error as err:
    print(f"Error creating connection pool: {err}")
    pool = None

def get_db_connection():
    if pool is None:
        raise Exception("Database connection pool is not available.")
    return pool.get_connection()


# ================== STUDENT REGISTER ==================

def insert_student(name, roll, image_path, face_encoding):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        INSERT INTO students (name, roll, image_path, face_encoding)
        VALUES (%s, %s, %s, %s)
        """
        cursor.execute(query, (name, roll, image_path, face_encoding))

        conn.commit()
        cursor.close()
    finally:
        if conn:
            conn.close()


def fetch_all_students():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT name, roll, face_encoding FROM students")
        rows = cursor.fetchall()

        cursor.close()
        return rows
    finally:
        if conn:
            conn.close()


# ================== DELETE STUDENT (STEP-B2) ==================

def delete_student_by_roll(roll):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1️⃣ image path nikaalo
        cursor.execute(
            "SELECT image_path FROM students WHERE roll = %s",
            (roll,)
        )
        row = cursor.fetchone()

        if row is None:
            cursor.close()
            return None   # student not found

        image_path = row[0]

        # 2️⃣ student delete karo
        cursor.execute(
            "DELETE FROM students WHERE roll = %s",
            (roll,)
        )

        conn.commit()
        cursor.close()

        return image_path
    finally:
        if conn:
            conn.close()


# ================== ATTENDANCE ==================

def insert_attendance(name, roll, subject, period):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        INSERT INTO attendance (name, roll, subject, period, date, time)
        VALUES (%s, %s, %s, %s, CURDATE(), CURTIME())
        """
        cursor.execute(query, (name, roll, subject, period))

        conn.commit()
        cursor.close()
    finally:
        if conn:
            conn.close()


def fetch_attendance_data():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        SELECT name, roll, subject, period, date, time
        FROM attendance
        ORDER BY date DESC, time DESC
        """
            
        cursor.execute(query)
        rows = cursor.fetchall()

        cursor.close()
        return rows
    finally:
        if conn:
            conn.close()

def delete_attendance_record(roll, subject, period, date, time):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            DELETE FROM attendance
            WHERE roll = %s
            AND subject = %s
            AND period = %s
            AND date = %s
            AND time = %s
        """

        cursor.execute(query, (roll, subject, period, date, time))

        conn.commit()
        cursor.close()
    finally:
        if conn:
            conn.close()


def delete_all_attendance():
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("TRUNCATE TABLE attendance")

        conn.commit()
        cursor.close()
    finally:
        if conn:
            conn.close()


def checkout_all_present_students():
    # conn = None
    # try:
    #     conn = get_db_connection()
    #     cursor = conn.cursor()

    #     query = """
    #     UPDATE attendance
    #     SET checkout_time = CURTIME()
    #     WHERE checkout_time IS NULL
    #     """
    #     cursor.execute(query)
    #     num_rows = cursor.rowcount

    #     conn.commit()
    #     cursor.close()
    #     return num_rows
    # finally:
    #     if conn:
    #         conn.close()
    return 0
